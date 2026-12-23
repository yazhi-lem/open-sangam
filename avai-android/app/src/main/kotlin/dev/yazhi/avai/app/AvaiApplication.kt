package dev.yazhi.avai.app

import android.app.Application
import android.util.Log
import androidx.room.Room
import dev.yazhi.avai.app.data.AvaiDatabase
import dev.yazhi.avai.app.data.ContentReportEntity
import dev.yazhi.avai.app.data.MIGRATION_1_2
import dev.yazhi.avai.app.local.LlamaEngine
import dev.yazhi.avai.app.local.LocalModelFile
import dev.yazhi.avai.app.local.LocalModelStore
import dev.yazhi.avai.core.corpus.Corpus
import dev.yazhi.avai.core.debate.DebateOrchestrator
import dev.yazhi.avai.core.model.ChatModel
import dev.yazhi.avai.core.model.ChatRequest
import dev.yazhi.avai.core.model.FailoverModel
import dev.yazhi.avai.core.model.OnDeviceModel
import dev.yazhi.avai.core.model.OpenAiCompatibleModel
import dev.yazhi.avai.core.model.UnconfiguredModel
import dev.yazhi.avai.core.report.HttpReportSink
import dev.yazhi.avai.core.report.ReportDesk
import dev.yazhi.avai.core.report.ReportOutbox
import dev.yazhi.avai.core.studio.PoetryStudio
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Deferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.async
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.launch
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

class AvaiApplication : Application() {
    lateinit var container: AppContainer
        private set

    override fun onCreate() {
        super.onCreate()
        container = AppContainer(this)
    }
}

/** Where the on-device model stands. */
sealed interface EngineState {
    data object Off : EngineState
    data class Loading(val name: String) : EngineState
    data class Ready(val name: String) : EngineState
    data class Failed(val name: String, val error: Throwable) : EngineState
}

/** The model every screen talks to; the container swaps what is behind it. */
private class ModelHolder(@Volatile var current: ChatModel) : ChatModel {
    override val label: String get() = current.label
    override fun stream(request: ChatRequest): Flow<String> = current.stream(request)
}

/** The app's single object graph. */
class AppContainer(app: Application) {
    /** Lives as long as the process; work that must not stop when a screen goes away runs here. */
    val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    /** Parsed once, off the main thread; ~7 MB of verse and urai. */
    val corpus: Deferred<Corpus> = scope.async(Dispatchers.IO) {
        Corpus.fromJson(app.assets.open("corpus.json").bufferedReader(Charsets.UTF_8).use { it.readText() })
    }

    val db: AvaiDatabase = Room.databaseBuilder(app, AvaiDatabase::class.java, "avai.db")
        .addMigrations(MIGRATION_1_2)
        .build()

    val localModels = LocalModelStore(app)

    /** A self-hosted endpoint, only if this build was given one. Off by default. */
    private val remote: ChatModel? = buildRemote()

    private val holder = ModelHolder(remote ?: UnconfiguredModel)
    val model: ChatModel = holder

    private val engineLock = Mutex()
    private var engine: LlamaEngine? = null
    private var onDevice: OnDeviceModel? = null
    private val _engine = MutableStateFlow<EngineState>(EngineState.Off)
    val engineState: StateFlow<EngineState> = _engine

    init {
        // Bring the chosen model up at start, if there is one and it fits.
        localModels.active()?.takeIf { localModels.fits(it) }?.let { m -> scope.launch { loadLocal(m) } }
    }

    /**
     * Reports of model output (Play's AI-Generated Content policy). Delivered to
     * AVAI_REPORT_URL; a build without it keeps reports on the phone until one is set.
     */
    val reports: ReportDesk = ReportDesk(
        outbox = object : ReportOutbox {
            override suspend fun add(json: String, createdAt: Long) =
                db.reports().insert(ContentReportEntity(json = json, createdAt = createdAt))
            override suspend fun pending(limit: Int) = db.reports().pending(limit).map { it.id to it.json }
            override suspend fun remove(id: Long) = db.reports().delete(id)
            override suspend fun trimTo(keep: Int) = db.reports().trimTo(keep)
        },
        // Null unless AVAI_REPORT_URL is an absolute https URL: reports then stay on the phone.
        sink = HttpReportSink.forUrl(BuildConfig.AVAI_REPORT_URL),
    )

    /** Report-link state that outlives any one screen. */
    val filings = ReportFilings(reports, scope)

    init {
        // Deliver anything filed while offline. Also retried each time a report is filed.
        scope.launch(Dispatchers.IO) {
            try {
                reports.flush()
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                Log.w("Avai", "report flush failed", e)
            }
        }
    }

    suspend fun debate() = DebateOrchestrator(model, corpus.await())
    suspend fun studio() = PoetryStudio(model, corpus.await())

    /** Loads [m] into memory and makes it the model every pulavar speaks through. */
    suspend fun loadLocal(m: LocalModelFile) = engineLock.withLock {
        releaseLocked()
        _engine.value = EngineState.Loading(m.name)
        try {
            val e = withContext(Dispatchers.IO) { LlamaEngine.load(m.file, localModels.contextTokens(), localModels.threads()) }
            val od = OnDeviceModel(e, label = m.name.removeSuffix(".gguf"))
            engine = e
            onDevice = od
            holder.current = od
            localModels.setActive(m)
            _engine.value = EngineState.Ready(m.name)
        } catch (t: Throwable) {
            _engine.value = EngineState.Failed(m.name, t)
        }
    }

    /** Frees the on-device model's memory; pulavars go quiet (or to the endpoint, if this build has one). */
    suspend fun unloadLocal() = engineLock.withLock {
        releaseLocked()
        _engine.value = EngineState.Off
    }

    private suspend fun releaseLocked() {
        holder.current = remote ?: UnconfiguredModel
        val od = onDevice
        val e = engine
        onDevice = null
        engine = null
        if (e != null) {
            if (od != null) od.shutdown { e.close() } else e.close()
        }
    }

    private fun buildRemote(): ChatModel? {
        val url = BuildConfig.AVAI_MODEL_URL
        if (url.isBlank()) return null
        val primary = OpenAiCompatibleModel(url, BuildConfig.AVAI_MODEL_PRIMARY)
        val fallback = BuildConfig.AVAI_MODEL_FALLBACK
        return if (fallback.isBlank()) primary else FailoverModel(primary, OpenAiCompatibleModel(url, fallback))
    }
}

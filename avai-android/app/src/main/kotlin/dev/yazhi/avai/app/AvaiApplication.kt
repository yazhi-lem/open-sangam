package dev.yazhi.avai.app

import android.app.Application
import android.util.Log
import androidx.room.Room
import dev.yazhi.avai.app.data.AvaiDatabase
import dev.yazhi.avai.app.data.ContentReportEntity
import dev.yazhi.avai.app.data.MIGRATION_1_2
import dev.yazhi.avai.core.corpus.Corpus
import dev.yazhi.avai.core.debate.DebateOrchestrator
import dev.yazhi.avai.core.model.ChatModel
import dev.yazhi.avai.core.model.FailoverModel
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
import kotlinx.coroutines.launch

class AvaiApplication : Application() {
    lateinit var container: AppContainer
        private set

    override fun onCreate() {
        super.onCreate()
        container = AppContainer(this)
    }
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

    val model: ChatModel = buildModel()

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

    private fun buildModel(): ChatModel {
        val url = BuildConfig.AVAI_MODEL_URL
        if (url.isBlank()) return UnconfiguredModel
        val primary = OpenAiCompatibleModel(url, BuildConfig.AVAI_MODEL_PRIMARY)
        val fallback = BuildConfig.AVAI_MODEL_FALLBACK
        return if (fallback.isBlank()) primary else FailoverModel(primary, OpenAiCompatibleModel(url, fallback))
    }
}

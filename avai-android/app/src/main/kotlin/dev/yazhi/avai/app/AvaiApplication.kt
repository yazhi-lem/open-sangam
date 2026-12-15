package dev.yazhi.avai.app

import android.app.Application
import androidx.room.Room
import dev.yazhi.avai.app.data.AvaiDatabase
import dev.yazhi.avai.core.corpus.Corpus
import dev.yazhi.avai.core.debate.DebateOrchestrator
import dev.yazhi.avai.core.model.ChatModel
import dev.yazhi.avai.core.model.FailoverModel
import dev.yazhi.avai.core.model.OpenAiCompatibleModel
import dev.yazhi.avai.core.model.UnconfiguredModel
import dev.yazhi.avai.core.studio.PoetryStudio
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Deferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.async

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
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    /** Parsed once, off the main thread; ~7 MB of verse and urai. */
    val corpus: Deferred<Corpus> = scope.async(Dispatchers.IO) {
        Corpus.fromJson(app.assets.open("corpus.json").bufferedReader(Charsets.UTF_8).use { it.readText() })
    }

    val db: AvaiDatabase = Room.databaseBuilder(app, AvaiDatabase::class.java, "avai.db").build()

    val model: ChatModel = buildModel()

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

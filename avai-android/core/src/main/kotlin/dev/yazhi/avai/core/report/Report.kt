package dev.yazhi.avai.core.report

import dev.yazhi.avai.core.model.ModelError
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.io.IOException
import java.net.HttpURLConnection
import java.net.SocketTimeoutException
import java.net.URI

/**
 * In-app reporting of model output.
 *
 * Google Play's AI-Generated Content policy asks every app that generates
 * content with AI to let the reader report or flag offensive output without
 * leaving the app. A report carries only the flagged model text, its citations,
 * the reason the reader picked and the reader's optional note — never the
 * reader's own question, name or any device identifier.
 */

/** Why the reader flagged the text. [code] is the wire value and must not change. */
enum class ReportReason(val code: String) {
    OFFENSIVE("offensive"),
    FALSE_CLAIM("false_claim"),
    BAD_CITATION("bad_citation"),
    OTHER("other");

    companion object {
        fun byCode(code: String): ReportReason? = entries.firstOrNull { it.code == code }
    }
}

/** Where in the app the flagged text was shown. [code] is the wire value. */
enum class ReportSurface(val code: String) {
    ROOM_TURN("room_turn"),
    STUDIO_POEM("studio_poem"),
    STUDIO_CRITIQUE("studio_critique"),
}

@Serializable
data class ContentReport(
    val surface: String,
    val reason: String,
    /** The pulavar persona that spoke, if any. */
    val pulavar: String? = null,
    /** The model text being reported, as the reader saw it. */
    val content: String,
    /** Corpus ids the text cited. */
    val citations: List<String> = emptyList(),
    /** The reader's optional note. */
    val note: String = "",
    val appVersion: String,
    val createdAt: Long,
) {
    fun toJson(): String = wire.encodeToString(serializer(), this)

    companion object {
        const val MAX_CONTENT = 8_000
        const val MAX_NOTE = 1_000

        fun of(
            surface: ReportSurface,
            reason: ReportReason,
            content: String,
            appVersion: String,
            pulavar: String? = null,
            citations: List<String> = emptyList(),
            note: String = "",
            now: Long = System.currentTimeMillis(),
        ) = ContentReport(
            surface = surface.code,
            reason = reason.code,
            pulavar = pulavar?.takeIf { it.isNotBlank() },
            content = content.trim().take(MAX_CONTENT),
            citations = citations.filter { it.isNotBlank() }.distinct(),
            note = note.trim().take(MAX_NOTE),
            appVersion = appVersion,
            createdAt = now,
        )

        fun fromJson(text: String): ContentReport = wire.decodeFromString(serializer(), text)

        private val wire = Json { ignoreUnknownKeys = true; encodeDefaults = true }
    }
}

/** Where reports go. Throws [ModelError] on failure, like the chat seam. */
fun interface ReportSink {
    suspend fun send(report: ContentReport)
}

/**
 * POSTs one report as JSON to [url], a Yazhi-run endpoint set at build time
 * (`AVAI_REPORT_URL`). No key is stored in the app.
 */
class HttpReportSink(
    private val url: String,
    private val connectTimeoutMs: Int = 10_000,
    private val readTimeoutMs: Int = 15_000,
) : ReportSink {
    override suspend fun send(report: ContentReport) = withContext(Dispatchers.IO) {
        val conn = try {
            (URI(url).toURL().openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = connectTimeoutMs
                readTimeout = readTimeoutMs
                doOutput = true
                setRequestProperty("Content-Type", "application/json; charset=utf-8")
            }
        } catch (e: IOException) {
            throw ModelError.Network(e)
        }
        try {
            conn.outputStream.use { it.write(report.toJson().toByteArray(Charsets.UTF_8)) }
            val status = conn.responseCode
            if (status !in 200..299) throw ModelError.Http(status, "")
        } catch (e: SocketTimeoutException) {
            throw ModelError.Timeout()
        } catch (e: IOException) {
            throw ModelError.Network(e)
        } finally {
            conn.disconnect()
        }
    }
}

/** The phone-side queue of reports not yet delivered. The app backs it with Room. */
interface ReportOutbox {
    suspend fun add(json: String, createdAt: Long): Long
    suspend fun pending(): List<Pair<Long, String>>
    suspend fun remove(id: Long)
}

/** What happened to a report the reader just filed. */
enum class Filed { SENT, QUEUED }

/**
 * Files reports: every report goes into the outbox first, so a report made
 * offline is not lost, and leaves the phone only once it is delivered. With no
 * [sink] (a build without `AVAI_REPORT_URL`) reports wait in the outbox.
 */
class ReportDesk(private val outbox: ReportOutbox, private val sink: ReportSink?) {

    suspend fun file(report: ContentReport): Filed {
        val id = outbox.add(report.toJson(), report.createdAt)
        flush()
        return if (outbox.pending().any { it.first == id }) Filed.QUEUED else Filed.SENT
    }

    /** Sends what is waiting, oldest first; stops at the first failure. Returns how many were sent. */
    suspend fun flush(): Int {
        val sink = sink ?: return 0
        var sent = 0
        for ((id, json) in outbox.pending()) {
            val report = try {
                ContentReport.fromJson(json)
            } catch (e: Exception) {
                outbox.remove(id) // unreadable: never retried forever
                continue
            }
            try {
                sink.send(report)
            } catch (e: ModelError) {
                break
            }
            outbox.remove(id)
            sent++
        }
        return sent
    }
}

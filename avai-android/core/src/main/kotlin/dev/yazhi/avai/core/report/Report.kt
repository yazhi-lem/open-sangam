package dev.yazhi.avai.core.report

import dev.yazhi.avai.core.model.ModelError
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import kotlinx.serialization.SerializationException
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.io.IOException
import java.net.HttpURLConnection
import java.net.SocketTimeoutException
import java.net.URI
import java.text.BreakIterator
import java.util.UUID

/**
 * In-app reporting of model output.
 *
 * Google Play's AI-Generated Content policy asks every app that generates
 * content with AI to let the reader report or flag offensive output without
 * leaving the app. A report carries only the flagged model text, where it was
 * shown, its pulavar and citations, the reason the reader picked, the reader's
 * optional note, the app version, the time and a random report id — never the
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

/**
 * Cuts [text] to at most [max] UTF-16 units without splitting a grapheme
 * cluster, so a Tamil letter never loses its vowel sign or pulli and a
 * surrogate pair is never split.
 */
fun takeGraphemes(text: String, max: Int): String {
    if (text.length <= max) return text
    val it = BreakIterator.getCharacterInstance()
    it.setText(text)
    val end = it.preceding(max + 1).coerceAtLeast(0)
    return text.substring(0, end)
}

@Serializable
data class ContentReport(
    /** A random id per report, so the server can drop a resent duplicate. Not tied to the device or reader. */
    val id: String,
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
            id: String = UUID.randomUUID().toString(),
        ) = ContentReport(
            id = id,
            surface = surface.code,
            reason = reason.code,
            pulavar = pulavar?.trim()?.takeIf { it.isNotEmpty() },
            content = takeGraphemes(content.trim(), MAX_CONTENT),
            citations = citations.map { it.trim() }.filter { it.isNotEmpty() }.distinct(),
            note = takeGraphemes(note.trim(), MAX_NOTE),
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
 * POSTs one report as JSON to a Yazhi-run endpoint set at build time
 * (`AVAI_REPORT_URL`). No key is stored in the app. Build one with [forUrl],
 * which accepts only an absolute `https://` URL with a host.
 */
class HttpReportSink private constructor(
    private val uri: URI,
    private val connectTimeoutMs: Int,
    private val readTimeoutMs: Int,
) : ReportSink {

    companion object {
        /** The most response bytes read and thrown away after a send. */
        const val DRAIN_LIMIT = 64 * 1024

        private fun drain(s: java.io.InputStream) {
            val buf = ByteArray(8 * 1024)
            var left = DRAIN_LIMIT
            while (left > 0) {
                val n = s.read(buf, 0, minOf(buf.size, left))
                if (n < 0) return
                left -= n
            }
        }

        /** A sink for [url], or null when [url] is blank or not an absolute https URL. */
        fun forUrl(url: String, connectTimeoutMs: Int = 10_000, readTimeoutMs: Int = 15_000): HttpReportSink? =
            parse(url, "https")?.let { HttpReportSink(it, connectTimeoutMs, readTimeoutMs) }

        /** Tests only: lets a local http server stand in for the endpoint. */
        internal fun forTestUrl(url: String, connectTimeoutMs: Int = 2_000, readTimeoutMs: Int = 2_000): HttpReportSink =
            HttpReportSink(parse(url, "http")!!, connectTimeoutMs, readTimeoutMs)

        private fun parse(url: String, scheme: String): URI? {
            val uri = try {
                URI(url.trim())
            } catch (e: Exception) {
                return null
            }
            if (!uri.scheme.equals(scheme, ignoreCase = true) || uri.host.isNullOrBlank()) return null
            return uri
        }
    }

    override suspend fun send(report: ContentReport) = withContext(Dispatchers.IO) {
        val conn = try {
            (uri.toURL().openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                // A redirect would turn the POST into a GET and drop the body;
                // a 200 on the new target would then delete an undelivered report.
                instanceFollowRedirects = false
                connectTimeout = connectTimeoutMs
                readTimeout = readTimeoutMs
                doOutput = true
                setRequestProperty("Content-Type", "application/json; charset=utf-8")
            }
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            throw ModelError.Network(e)
        }
        try {
            conn.outputStream.use { it.write(report.toJson().toByteArray(Charsets.UTF_8)) }
            val status = conn.responseCode
            // Drain at most DRAIN_LIMIT bytes so the connection can be reused, without
            // buffering a large or misconfigured response.
            runCatching { (if (status < 400) conn.inputStream else conn.errorStream)?.use { drain(it) } }
            if (status !in 200..299) throw ModelError.Http(status, "")
        } catch (e: ModelError) {
            throw e
        } catch (e: SocketTimeoutException) {
            throw ModelError.Timeout()
        } catch (e: IOException) {
            throw ModelError.Network(e)
        } catch (e: CancellationException) {
            throw e
        } catch (e: RuntimeException) {
            throw ModelError.Network(e)
        } finally {
            conn.disconnect()
        }
    }
}

/** The phone-side queue of reports not yet delivered. The app backs it with Room. */
interface ReportOutbox {
    suspend fun add(json: String, createdAt: Long): Long
    /** Oldest first, at most [limit] rows. */
    suspend fun pending(limit: Int): List<Pair<Long, String>>
    suspend fun remove(id: Long)
    /** Removes the oldest rows until at most [keep] remain. */
    suspend fun trimTo(keep: Int)
}

/** What happened to a report the reader just filed. */
enum class Filed {
    /** Delivered and removed from the phone. */
    SENT,

    /** On the phone; delivery failed for now and will be tried again. */
    QUEUED,

    /** On the phone; this build has no report endpoint, so nothing will send it yet. */
    NOT_CONFIGURED,
}

/**
 * Files reports: every report goes into the outbox first, so a report made
 * offline is not lost, and leaves the phone only once it is delivered. With no
 * [sink] (a build without a valid `AVAI_REPORT_URL`) reports stay in the
 * outbox and the reader is told nothing will send them yet.
 *
 * One [Mutex] guards filing and flushing, so two passes never read the same
 * rows and post them twice.
 */
class ReportDesk(private val outbox: ReportOutbox, private val sink: ReportSink?) {
    private val lock = Mutex()

    suspend fun file(report: ContentReport): Filed = lock.withLock {
        val id = outbox.add(report.toJson(), report.createdAt)
        outbox.trimTo(MAX_PENDING)
        if (sink == null) return@withLock Filed.NOT_CONFIGURED
        if (id in flushLocked()) Filed.SENT else Filed.QUEUED
    }

    /** Sends what is waiting, oldest first. Returns how many were delivered. */
    suspend fun flush(): Int = lock.withLock { flushLocked().size }

    /**
     * Only a rejection of this report's own payload (400, 413, 415, 422) drops
     * that row, so one bad report cannot block the rest. Every other failure
     * (network, timeout, a redirect, 5xx, and also 401, 403, 404, 405, 408, 429,
     * which would fail every row alike) stops the pass and keeps every row.
     */
    private suspend fun flushLocked(): Set<Long> {
        val sink = sink ?: return emptySet()
        val delivered = mutableSetOf<Long>()
        while (true) {
            val batch = outbox.pending(BATCH)
            if (batch.isEmpty()) return delivered
            for ((id, json) in batch) {
                val report = try {
                    ContentReport.fromJson(json)
                } catch (e: SerializationException) {
                    outbox.remove(id) // unreadable: never retried forever
                    continue
                } catch (e: IllegalArgumentException) {
                    outbox.remove(id)
                    continue
                }
                try {
                    sink.send(report)
                } catch (e: ModelError.Http) {
                    if (isPermanent(e.status)) {
                        outbox.remove(id)
                        continue
                    }
                    return delivered
                } catch (e: ModelError) {
                    return delivered
                }
                outbox.remove(id)
                delivered += id
            }
        }
    }

    companion object {
        /** The most reports kept on the phone; the oldest go first. */
        const val MAX_PENDING = 50

        /** Rows read from the outbox at a time. */
        const val BATCH = 10

        /** Statuses that reject this one report's payload, not the endpoint as a whole. */
        val PAYLOAD_REJECTIONS = setOf(400, 413, 415, 422)

        fun isPermanent(status: Int) = status in PAYLOAD_REJECTIONS
    }
}

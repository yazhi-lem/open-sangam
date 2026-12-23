package dev.yazhi.avai.core

import com.sun.net.httpserver.HttpServer
import dev.yazhi.avai.core.model.ModelError
import dev.yazhi.avai.core.report.ContentReport
import dev.yazhi.avai.core.report.Filed
import dev.yazhi.avai.core.report.HttpReportSink
import dev.yazhi.avai.core.report.ReportDesk
import dev.yazhi.avai.core.report.ReportOutbox
import dev.yazhi.avai.core.report.ReportReason
import dev.yazhi.avai.core.report.ReportSink
import dev.yazhi.avai.core.report.ReportSurface
import dev.yazhi.avai.core.report.takeGraphemes
import kotlinx.coroutines.async
import kotlinx.coroutines.awaitAll
import kotlinx.coroutines.delay
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.yield
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.jsonObject
import java.net.InetSocketAddress
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertNotEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue

private class MemoryOutbox : ReportOutbox {
    val rows = linkedMapOf<Long, String>()
    private var next = 1L
    override suspend fun add(json: String, createdAt: Long): Long = next++.also { rows[it] = json }
    override suspend fun pending(limit: Int): List<Pair<Long, String>> {
        yield() // let a concurrent caller interleave, as Room would
        return rows.entries.take(limit).map { it.key to it.value }
    }
    override suspend fun remove(id: Long) { rows.remove(id) }
    override suspend fun trimTo(keep: Int) { while (rows.size > keep) rows.remove(rows.keys.first()) }
}

private fun sample(note: String = "", content: String = "  ஒரு புலவர் மறுமொழி [kurunthokai_040]  ") = ContentReport.of(
    surface = ReportSurface.ROOM_TURN, reason = ReportReason.OFFENSIVE,
    content = content, appVersion = "0.1.0",
    pulavar = "kapilar", citations = listOf("kurunthokai_040", " kurunthokai_040 ", ""), note = note, now = 42,
)

class ReportTest {
    @Test
    fun `wire codes are stable`() {
        assertEquals(listOf("offensive", "false_claim", "bad_citation", "other"), ReportReason.entries.map { it.code })
        assertEquals(listOf("room_turn", "studio_poem", "studio_critique"), ReportSurface.entries.map { it.code })
        assertEquals(ReportReason.BAD_CITATION, ReportReason.byCode("bad_citation"))
        assertNull(ReportReason.byCode("nope"))
    }

    @Test
    fun `report is trimmed, capped and round-trips`() {
        val r = sample(note = "x".repeat(ContentReport.MAX_NOTE + 50))
        assertEquals("ஒரு புலவர் மறுமொழி [kurunthokai_040]", r.content)
        assertEquals(listOf("kurunthokai_040"), r.citations)
        assertEquals(ContentReport.MAX_NOTE, r.note.length)
        assertEquals(r, ContentReport.fromJson(r.toJson()))
    }

    @Test
    fun `each report gets its own random id`() {
        assertNotEquals(sample().id, sample().id)
    }

    @Test
    fun `truncation never splits a Tamil letter`() {
        // கோ = க + ோ: a cut between them would leave a bare consonant.
        val word = "கோ"
        val text = "அ".repeat(ContentReport.MAX_CONTENT - 1) + word
        val cut = sample(content = text).content
        assertTrue(cut.length <= ContentReport.MAX_CONTENT)
        assertTrue(cut.endsWith("அ"), "the split letter is dropped whole")
        assertEquals("க்", takeGraphemes("க்ஷ", 2))
        assertEquals("", takeGraphemes("😀", 1)) // never half a surrogate pair
    }

    @Test
    fun `report carries no reader question or identity fields`() {
        val keys = Json.parseToJsonElement(sample().toJson()).jsonObject.keys
        assertEquals(setOf("id", "surface", "reason", "pulavar", "content", "citations", "note", "appVersion", "createdAt"), keys)
    }

    @Test
    fun `sent report leaves the outbox`() = runTest {
        val outbox = MemoryOutbox()
        val got = mutableListOf<ContentReport>()
        assertEquals(Filed.SENT, ReportDesk(outbox, ReportSink { got += it }).file(sample()))
        assertEquals(1, got.size)
        assertTrue(outbox.rows.isEmpty())
    }

    @Test
    fun `without a sink the reader is told nothing will send it`() = runTest {
        val outbox = MemoryOutbox()
        assertEquals(Filed.NOT_CONFIGURED, ReportDesk(outbox, null).file(sample()))
        assertEquals(1, outbox.rows.size)
    }

    @Test
    fun `failed send keeps the report and a later flush delivers it`() = runTest {
        val outbox = MemoryOutbox()
        var online = false
        val got = mutableListOf<ContentReport>()
        val desk = ReportDesk(outbox, ReportSink { if (!online) throw ModelError.Timeout() else got += it })
        assertEquals(Filed.QUEUED, desk.file(sample()))
        assertEquals(Filed.QUEUED, desk.file(sample(note = "second")))
        online = true
        assertEquals(2, desk.flush())
        assertEquals(listOf("", "second"), got.map { it.note })
        assertTrue(outbox.rows.isEmpty())
    }

    @Test
    fun `a permanent rejection does not block newer reports`() = runTest {
        val outbox = MemoryOutbox()
        val got = mutableListOf<String>()
        var online = false
        val desk = ReportDesk(outbox, ReportSink {
            if (!online) throw ModelError.Network(Exception("down"))
            if (it.note == "bad") throw ModelError.Http(422, "") else got += it.note
        })
        desk.file(sample(note = "bad"))
        desk.file(sample(note = "good"))
        online = true
        assertEquals(1, desk.flush())
        assertEquals(listOf("good"), got)
        assertTrue(outbox.rows.isEmpty())
    }

    @Test
    fun `server errors and rate limits keep every row`() = runTest {
        for (status in listOf(500, 503, 429, 408, 302, 401, 403, 404, 405)) {
            val outbox = MemoryOutbox()
            val desk = ReportDesk(outbox, ReportSink { throw ModelError.Http(status, "") })
            assertEquals(Filed.QUEUED, desk.file(sample()))
            assertEquals(1, outbox.rows.size, "status $status")
        }
    }

    @Test
    fun `only payload rejections drop a row`() {
        for (s in listOf(400, 413, 415, 422)) assertTrue(ReportDesk.isPermanent(s), "$s")
        for (s in listOf(401, 403, 404, 405, 408, 409, 429, 500, 302)) assertFalse(ReportDesk.isPermanent(s), "$s")
    }

    @Test
    fun `an auth or route error keeps the whole outbox`() = runTest {
        val outbox = MemoryOutbox()
        var status = 0
        val desk = ReportDesk(outbox, ReportSink { if (status != 0) throw ModelError.Http(status, "") })
        status = 503
        repeat(3) { desk.file(sample(note = "n$it")) }
        for (s in listOf(401, 403, 404, 405)) {
            status = s
            assertEquals(0, desk.flush())
            assertEquals(3, outbox.rows.size, "status $s")
        }
    }

    @Test
    fun `concurrent flushes never post a report twice`() = runTest {
        val outbox = MemoryOutbox()
        val got = mutableListOf<String>()
        var online = false
        val desk = ReportDesk(outbox, ReportSink {
            if (!online) throw ModelError.Timeout()
            delay(10); got += it.id
        })
        repeat(5) { desk.file(sample()) }
        online = true
        (1..4).map { async { desk.flush() } }.awaitAll()
        assertEquals(5, got.size)
        assertEquals(5, got.toSet().size)
    }

    @Test
    fun `the outbox keeps at most MAX_PENDING reports, dropping the oldest`() = runTest {
        val outbox = MemoryOutbox()
        val desk = ReportDesk(outbox, null)
        repeat(ReportDesk.MAX_PENDING + 5) { desk.file(sample(note = "n$it")) }
        assertEquals(ReportDesk.MAX_PENDING, outbox.rows.size)
        assertEquals("n5", ContentReport.fromJson(outbox.rows.values.first()).note)
    }

    @Test
    fun `unreadable rows are dropped, not retried forever`() = runTest {
        val outbox = MemoryOutbox()
        outbox.add("not json", 1)
        assertEquals(0, ReportDesk(outbox, ReportSink { }).flush())
        assertTrue(outbox.rows.isEmpty())
    }

    @Test
    fun `only absolute https urls make a sink`() {
        assertNull(HttpReportSink.forUrl(""))
        assertNull(HttpReportSink.forUrl("http://reports.yazhi.dev/v1/reports"))
        assertNull(HttpReportSink.forUrl("file:///etc/passwd"))
        assertNull(HttpReportSink.forUrl("/v1/reports"))
        assertNull(HttpReportSink.forUrl("https://"))
        assertNull(HttpReportSink.forUrl("ht tps://bad url"))
        assertTrue(HttpReportSink.forUrl("  https://reports.yazhi.dev/v1/reports \n") != null)
    }

    private fun server(status: Int, seen: MutableList<Triple<String, String?, String>>): HttpServer =
        HttpServer.create(InetSocketAddress("127.0.0.1", 0), 0).apply {
            createContext("/r") { ex ->
                seen += Triple(ex.requestMethod, ex.requestHeaders.getFirst("Content-Type"),
                    ex.requestBody.readBytes().toString(Charsets.UTF_8))
                if (status in 300..399) ex.responseHeaders.add("Location", "/elsewhere")
                ex.sendResponseHeaders(status, -1)
                ex.close()
            }
            createContext("/big") { ex ->
                ex.requestBody.readBytes()
                ex.sendResponseHeaders(200, 0)
                ex.responseBody.use { out -> val chunk = ByteArray(64 * 1024); repeat(64) { out.write(chunk) } }
                ex.close()
            }
            createContext("/elsewhere") { ex -> seen += Triple("REDIRECTED", null, ""); ex.sendResponseHeaders(200, -1); ex.close() }
            start()
        }

    @Test
    fun `http sink posts the report as UTF-8 JSON`() = runTest {
        val seen = mutableListOf<Triple<String, String?, String>>()
        val s = server(204, seen)
        try {
            HttpReportSink.forTestUrl("http://127.0.0.1:${s.address.port}/r").send(sample())
            val (method, type, body) = seen.single()
            assertEquals("POST", method)
            assertEquals("application/json; charset=utf-8", type)
            assertEquals(sample().content, ContentReport.fromJson(body).content)
        } finally { s.stop(0) }
    }

    @Test
    fun `http sink reads only a bounded part of a large response`() = runTest {
        val s = server(200, mutableListOf())
        try {
            HttpReportSink.forTestUrl("http://127.0.0.1:${s.address.port}/big", readTimeoutMs = 5_000).send(sample())
        } finally { s.stop(0) }
    }

    @Test
    fun `http sink maps errors and never follows a redirect`() = runTest {
        for ((status, check) in listOf<Pair<Int, (Throwable) -> Boolean>>(
            422 to { it is ModelError.Http && it.status == 422 },
            503 to { it is ModelError.Http && it.status == 503 },
            302 to { it is ModelError.Http && it.status == 302 },
        )) {
            val seen = mutableListOf<Triple<String, String?, String>>()
            val s = server(status, seen)
            try {
                val e = assertFailsWith<ModelError> { HttpReportSink.forTestUrl("http://127.0.0.1:${s.address.port}/r").send(sample()) }
                assertTrue(check(e), "status $status gave $e")
                assertTrue(seen.none { it.first == "REDIRECTED" })
            } finally { s.stop(0) }
        }
        // Nothing listens on port 9: a network error, not a crash.
        assertFailsWith<ModelError.Network> { HttpReportSink.forTestUrl("http://127.0.0.1:9/r").send(sample()) }
    }
}

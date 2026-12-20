package dev.yazhi.avai.core

import dev.yazhi.avai.core.model.ModelError
import dev.yazhi.avai.core.report.ContentReport
import dev.yazhi.avai.core.report.Filed
import dev.yazhi.avai.core.report.ReportDesk
import dev.yazhi.avai.core.report.ReportOutbox
import dev.yazhi.avai.core.report.ReportReason
import dev.yazhi.avai.core.report.ReportSink
import dev.yazhi.avai.core.report.ReportSurface
import kotlinx.coroutines.test.runTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

private class MemoryOutbox : ReportOutbox {
    val rows = linkedMapOf<Long, String>()
    private var next = 1L
    override suspend fun add(json: String, createdAt: Long): Long = next++.also { rows[it] = json }
    override suspend fun pending(): List<Pair<Long, String>> = rows.map { it.key to it.value }
    override suspend fun remove(id: Long) { rows.remove(id) }
}

private fun sample(note: String = "") = ContentReport.of(
    surface = ReportSurface.ROOM_TURN, reason = ReportReason.OFFENSIVE,
    content = "  ஒரு புலவர் மறுமொழி [kurunthokai_040]  ", appVersion = "0.1.0",
    pulavar = "kapilar", citations = listOf("kurunthokai_040", "kurunthokai_040", ""), note = note, now = 42,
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
    fun `report carries no reader question or identity fields`() {
        val keys = Regex("\"(\\w+)\":").findAll(sample().toJson()).map { it.groupValues[1] }.toSet()
        assertEquals(setOf("surface", "reason", "pulavar", "content", "citations", "note", "appVersion", "createdAt"), keys)
    }

    @Test
    fun `sent report leaves the outbox`() = runTest {
        val outbox = MemoryOutbox()
        val got = mutableListOf<ContentReport>()
        val filed = ReportDesk(outbox, ReportSink { got += it }).file(sample())
        assertEquals(Filed.SENT, filed)
        assertEquals(1, got.size)
        assertTrue(outbox.rows.isEmpty())
    }

    @Test
    fun `without a sink the report waits on the phone`() = runTest {
        val outbox = MemoryOutbox()
        assertEquals(Filed.QUEUED, ReportDesk(outbox, null).file(sample()))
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
    fun `unreadable rows are dropped, not retried forever`() = runTest {
        val outbox = MemoryOutbox()
        outbox.add("not json", 1)
        assertEquals(0, ReportDesk(outbox, ReportSink { }).flush())
        assertFalse(outbox.rows.isNotEmpty())
    }
}

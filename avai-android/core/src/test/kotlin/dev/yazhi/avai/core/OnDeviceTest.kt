package dev.yazhi.avai.core

import dev.yazhi.avai.core.mandapam.MandapamPlan
import dev.yazhi.avai.core.mandapam.MandapamPlan.Target
import dev.yazhi.avai.core.model.ChatMessage
import dev.yazhi.avai.core.model.ChatRequest
import dev.yazhi.avai.core.model.LocalEngine
import dev.yazhi.avai.core.model.LocalReason
import dev.yazhi.avai.core.model.ModelError
import dev.yazhi.avai.core.model.OnDeviceModel
import dev.yazhi.avai.core.model.ThinkFilter
import dev.yazhi.avai.core.model.Utf8Stream
import dev.yazhi.avai.core.pulavar.Pulavar
import kotlinx.coroutines.flow.take
import kotlinx.coroutines.flow.toList
import kotlinx.coroutines.test.runTest
import kotlin.math.PI
import kotlin.math.cos
import kotlin.math.sin
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertTrue

/** Feeds fixed byte chunks; records what it was asked and how far the caller let it run. */
private class ScriptedEngine(
    private val chunks: List<ByteArray>,
    private val fail: LocalReason? = null,
    private val pauseMs: Long = 0,
) : LocalEngine {
    var seen: List<ChatMessage> = emptyList()
    var delivered = 0
    override fun generate(messages: List<ChatMessage>, temperature: Float, maxTokens: Int, onBytes: (ByteArray) -> Boolean) {
        seen = messages
        fail?.let { throw ModelError.LocalFailed(it) }
        for (c in chunks) {
            delivered++
            if (pauseMs > 0) Thread.sleep(pauseMs)
            if (!onBytes(c)) return
        }
    }
}

/** Splits [s] into chunks of [n] bytes, deliberately cutting through letters. */
private fun bytesOf(s: String, n: Int): List<ByteArray> = s.toByteArray(Charsets.UTF_8).toList().chunked(n).map { it.toByteArray() }

class OnDeviceTest {
    private val verse = "யாதும் ஊரே யாவரும் கேளிர்"

    @Test
    fun utf8StreamNeverSplitsATamilLetter() {
        for (n in 1..7) {
            val s = Utf8Stream()
            val parts = bytesOf(verse, n).map { s.feed(it) }
            parts.forEach { p -> assertTrue('\uFFFD' !in p, "chunk size $n broke a letter: $p") }
            assertEquals(verse, parts.joinToString("") + s.finish())
        }
    }

    @Test
    fun thinkBlocksAreRemovedEvenWhenTagsAreSplit() {
        val raw = "<think>\nயோசிக்கிறேன்\n</think>\n\nகபிலர் சொல்வது [kurunthokai_040] <b>சரி</b>"
        for (n in 1..9) {
            val f = ThinkFilter()
            val out = raw.chunked(n).joinToString("") { f.feed(it) } + f.finish()
            assertEquals("கபிலர் சொல்வது [kurunthokai_040] <b>சரி</b>", out, "chunk size $n")
        }
    }

    @Test
    fun streamsDecodedTextAndAddsNoThinkAndJsonNote() = runTest {
        val engine = ScriptedEngine(bytesOf("<think></think>$verse", 4))
        val model = OnDeviceModel(engine, "adhan-test")
        val request = ChatRequest(
            listOf(ChatMessage(ChatMessage.Role.SYSTEM, "அமைப்பு"), ChatMessage(ChatMessage.Role.USER, "வினா")),
            json = true,
        )
        assertEquals(verse, model.stream(request).toList().joinToString(""))
        assertTrue(engine.seen.last().content.endsWith("/no_think"))
        assertTrue("JSON" in engine.seen.first().content)
        assertEquals(2, engine.seen.size)
    }

    @Test
    fun stopsGeneratingWhenTheReaderStopsListening() = runTest {
        val engine = ScriptedEngine(List(50) { "அ".toByteArray(Charsets.UTF_8) }, pauseMs = 10)
        OnDeviceModel(engine, "t", noThink = false).stream(ChatRequest(listOf(ChatMessage(ChatMessage.Role.USER, "x")))).take(3).toList()
        assertTrue(engine.delivered < 50, "engine kept going after the collector left: ${engine.delivered}")
    }

    @Test
    fun engineFailureReachesTheCaller() = runTest {
        val model = OnDeviceModel(ScriptedEngine(emptyList(), fail = LocalReason.PROMPT_TOO_LONG), "t")
        val e = assertFailsWith<ModelError.LocalFailed> { model.stream(ChatRequest(listOf(ChatMessage(ChatMessage.Role.USER, "x")))).toList() }
        assertEquals(LocalReason.PROMPT_TOO_LONG, e.reason)
    }
}

class MandapamPlanTest {
    @Test
    fun threeHundredPillarsInsideTheirDecks() {
        val pillars = MandapamPlan.pillars()
        assertEquals(300, pillars.size)
        MandapamPlan.LAYERS.forEach { assertEquals(it.count, MandapamPlan.ringCounts(it).sum()) }
        assertTrue(pillars.all { kotlin.math.hypot(it.x, it.y) < MandapamPlan.STEPS.last() })
    }

    @Test
    fun everyPulavarHasOneSeatAndATapFindsThem() {
        val seats = MandapamPlan.seats()
        assertEquals(Pulavar.entries.toSet(), seats.map { it.pulavar }.toSet())
        seats.forEach { s -> assertEquals(Target.SeatOf(s.pulavar), MandapamPlan.hit(s.x + 0.4, s.y - 0.3, 1.0, peak = true)) }
        assertEquals(Target.Lamp, MandapamPlan.hit(0.2, 0.1, 0.5, peak = true))
    }

    @Test
    fun wholeHallViewSendsTheCentreToThePeakAndTheRingToTheGrounds() {
        assertEquals(Target.Peak, MandapamPlan.hit(3.0, 2.0, 1.0, peak = false))
        assertEquals(null, MandapamPlan.hit(40.0, 0.0, 1.0, peak = false))
        MandapamPlan.ZONES.forEach { z ->
            val r = (MandapamPlan.GROUND_INNER + MandapamPlan.WORLD) / 2
            assertEquals(Target.Ground(z.thinaiKey), MandapamPlan.hit(cos(z.mid) * r, sin(z.mid) * r, 1.0, peak = false))
        }
        assertEquals(6, MandapamPlan.ZONES.size)
        assertEquals(2 * PI, MandapamPlan.ZONES.sumOf { it.sweep }, 1e-9)
    }

    @Test
    fun lotusOutlineStaysBetweenNotchAndPetal() {
        MandapamPlan.lotusOutline(MandapamPlan.PLINTH).forEach {
            val r = kotlin.math.hypot(it.x, it.y)
            assertTrue(r <= MandapamPlan.PLINTH + 1e-9 && r >= MandapamPlan.PLINTH * 0.88 - 1e-9)
        }
    }
}

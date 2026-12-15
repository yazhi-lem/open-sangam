package dev.yazhi.avai.core

import dev.yazhi.avai.core.corpus.Corpus
import dev.yazhi.avai.core.corpus.Segment
import dev.yazhi.avai.core.corpus.segments
import java.io.File
import java.time.LocalDate
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNotNull
import kotlin.test.assertNull
import kotlin.test.assertTrue

class CorpusTest {
    private val corpus: Corpus by lazy {
        Corpus.fromJson(File(System.getProperty("avai.corpus")).readText())
    }

    @Test fun packsTheSixWorks() {
        assertEquals(setOf("kurunthokai", "natrinai", "akananooru", "kalithokai", "purananooru", "thirukkural"),
            corpus.artifacts.map { it.work }.toSet())
        assertEquals(1330, corpus.artifacts.count { it.work == "thirukkural" })
        assertTrue(corpus.artifacts.all { it.text.isNotBlank() })
    }

    @Test fun signatureLineGivesThePoet() {
        assertEquals("கபிலர்", corpus["natrinai_001"]?.poet)
        assertTrue(corpus["natrinai_001"]!!.verse.lines().last().startsWith("சிறுமை"))
    }

    @Test fun dailyIsStableForADate() {
        val d = LocalDate.of(2026, 12, 15)
        assertEquals(corpus.daily(d).id, corpus.daily(d).id)
        val week = (0L..5L).map { corpus.daily(d.plusDays(it)).work }.toSet()
        assertEquals(6, week.size)
    }

    @Test fun citationsResolveOnlyRealIds() {
        val c = corpus.citations("கபிலர் சொல்வது [natrinai_001]; ஆனால் [kurunthokai_999] இல்லை.")
        assertNotNull(c[0].artifact)
        assertNull(c[1].artifact)
        val seg = segments("முன் [natrinai_001] பின்", corpus)
        assertEquals(3, seg.size)
        assertTrue(seg[1] is Segment.Cite)
    }

    @Test fun searchFindsYaadhumOore() {
        val hits = corpus.search("யாதும் ஊரே யாவரும் கேளிர்", limit = 3)
        assertEquals("purananooru_192", hits.first().id)
    }
}

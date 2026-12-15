package dev.yazhi.avai.core

import dev.yazhi.avai.core.corpus.Corpus
import dev.yazhi.avai.core.corpus.SangamArtifact
import dev.yazhi.avai.core.debate.DebateEvent
import dev.yazhi.avai.core.debate.DebateOrchestrator
import dev.yazhi.avai.core.model.ChatModel
import dev.yazhi.avai.core.model.ChatRequest
import dev.yazhi.avai.core.model.FailoverModel
import dev.yazhi.avai.core.model.ModelError
import dev.yazhi.avai.core.model.OpenAiCompatibleModel
import dev.yazhi.avai.core.model.SseEvent
import dev.yazhi.avai.core.model.UnconfiguredModel
import dev.yazhi.avai.core.model.parseSseLine
import dev.yazhi.avai.core.pulavar.Pulavar
import dev.yazhi.avai.core.studio.parseComposition
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.toList
import kotlinx.coroutines.test.runTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertTrue

private class Scripted(override val label: String, private val parts: List<String>, private val failFirst: Boolean = false, private val wait: Long = 0) : ChatModel {
    val requests = mutableListOf<ChatRequest>()
    override fun stream(request: ChatRequest): Flow<String> = flow {
        requests += request
        if (wait > 0) delay(wait)
        if (failFirst) throw ModelError.Http(503, "busy")
        parts.forEach { emit(it) }
    }
}

class ModelTest {
    private val corpus = Corpus(listOf(
        SangamArtifact(id = "kurunthokai_002", work = "kurunthokai", number = 2, tinai = "kurinji", poet = "இறையனார்", text = "கொங்குதேர் வாழ்க்கை அஞ்சிறைத் தும்பி"),
    ))

    @Test fun sseParsing() {
        assertEquals(SseEvent.Delta("அவை"), parseSseLine("""data: {"choices":[{"delta":{"content":"அவை"}}]}"""))
        assertEquals(SseEvent.Done, parseSseLine("data: [DONE]"))
        assertEquals(SseEvent.Skip, parseSseLine(": keep-alive"))
        assertEquals(SseEvent.Skip, parseSseLine("""data: {"choices":[{"delta":{"role":"assistant"}}]}"""))
    }

    @Test fun requestCarriesNoKey() {
        val body = OpenAiCompatibleModel("https://example.invalid", "m").body(ChatRequest(emptyList(), json = true))
        assertTrue("\"stream\":true" in body && "json_object" in body)
        assertTrue("key" !in body.lowercase())
    }

    @Test fun unconfiguredFailsVisibly() = runTest {
        assertFailsWith<ModelError.NotConfigured> { UnconfiguredModel.stream(ChatRequest(emptyList())).toList() }
    }

    @Test fun failoverUsesFallbackWhenPrimaryFails() = runTest {
        val m = FailoverModel(Scripted("a", listOf("x"), failFirst = true), Scripted("b", listOf("ஆம்")))
        assertEquals(listOf("ஆம்"), m.stream(ChatRequest(emptyList())).toList())
    }

    @Test fun failoverUsesFallbackOnSlowFirstToken() = runTest {
        val m = FailoverModel(Scripted("a", listOf("late"), wait = 10_000), Scripted("b", listOf("விரைவு")), firstTokenTimeoutMs = 100)
        assertEquals(listOf("விரைவு"), m.stream(ChatRequest(emptyList())).toList())
    }

    @Test fun failoverKeepsPrimaryWhenItAnswers() = runTest {
        val m = FailoverModel(Scripted("a", listOf("ஒன்று", "இரண்டு")), Scripted("b", listOf("no")))
        assertEquals(listOf("ஒன்று", "இரண்டு"), m.stream(ChatRequest(emptyList())).toList())
    }

    @Test fun debateRoundPassesTheTranscriptOn() = runTest {
        val model = Scripted("s", listOf("கருத்து ", "[kurunthokai_002]"))
        val events = DebateOrchestrator(model, corpus).round(
            topic = "தும்பி", anchor = corpus["kurunthokai_002"],
            speakers = listOf(Pulavar.KABILAR, Pulavar.NAKKEERAR),
            seated = listOf(Pulavar.KABILAR, Pulavar.NAKKEERAR), history = emptyList(),
        ).toList()
        val finished = events.filterIsInstance<DebateEvent.TurnFinished>()
        assertEquals(2, finished.size)
        assertTrue(finished.all { it.citations.single().verified })
        // நக்கீரர் hears கபிலர்
        assertTrue("கபிலர்: கருத்து" in model.requests[1].messages.last().content)
        // the evidence and the grounding rule travel in the system prompt
        assertTrue("[kurunthokai_002]" in model.requests[0].messages.first().content)
        assertTrue("கற்பனைச் செய்யுளோ" in model.requests[0].messages.first().content)
    }

    @Test fun debateStopsOnFailure() = runTest {
        val events = DebateOrchestrator(Scripted("s", emptyList(), failFirst = true), corpus).round(
            "x", null, listOf(Pulavar.AVVAIYAR, Pulavar.KANIYAN), listOf(Pulavar.AVVAIYAR, Pulavar.KANIYAN), emptyList(),
        ).toList()
        assertTrue(events.last() is DebateEvent.Failed)
        assertEquals(1, events.count { it is DebateEvent.TurnStarted })
    }

    @Test fun compositionParsesFencedJson() {
        val c = parseComposition("```json\n{\"title\":\"மழை\",\"lines\":[\"ஒன்று\",\"இரண்டு\"],\"porul\":\"பொருள்\"}\n```")
        assertEquals(2, c.lines.size)
        assertFailsWith<ModelError.BadReply> { parseComposition("இல்லை") }
    }
}

package dev.yazhi.avai.core.debate

import dev.yazhi.avai.core.corpus.Citation
import dev.yazhi.avai.core.corpus.Corpus
import dev.yazhi.avai.core.corpus.SangamArtifact
import dev.yazhi.avai.core.model.ChatMessage
import dev.yazhi.avai.core.model.ChatModel
import dev.yazhi.avai.core.model.ChatRequest
import dev.yazhi.avai.core.pulavar.Pulavar
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow

/** One spoken turn in a room: the reader (pulavar == null) or a pulavar. */
data class Turn(val pulavar: Pulavar?, val text: String)

sealed interface DebateEvent {
    data class TurnStarted(val pulavar: Pulavar) : DebateEvent
    data class Delta(val pulavar: Pulavar, val text: String) : DebateEvent
    data class TurnFinished(val pulavar: Pulavar, val text: String, val citations: List<Citation>) : DebateEvent
    data class Failed(val pulavar: Pulavar, val error: Throwable) : DebateEvent
}

/**
 * Runs a multi-pulavar round. Each pulavar speaks in turn; a finished turn is
 * added to the transcript the next pulavar reads, so they answer each other.
 * Every turn gets its own evidence from the bundled corpus.
 */
class DebateOrchestrator(private val model: ChatModel, private val corpus: Corpus) {

    fun round(
        topic: String,
        anchor: SangamArtifact?,
        speakers: List<Pulavar>,
        seated: List<Pulavar>,
        history: List<Turn>,
    ): Flow<DebateEvent> = flow {
        val transcript = history.toMutableList()
        for (p in speakers) {
            emit(DebateEvent.TurnStarted(p))
            val evidence = evidenceFor(p, topic, anchor, transcript)
            val request = ChatRequest(
                messages = listOf(
                    ChatMessage(ChatMessage.Role.SYSTEM, Prompts.pulavarSystem(p, evidence, seated - p)),
                    ChatMessage(ChatMessage.Role.USER, userTurn(p, topic, anchor, transcript)),
                ),
            )
            val text = StringBuilder()
            try {
                model.stream(request).collect {
                    text.append(it)
                    emit(DebateEvent.Delta(p, it))
                }
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                emit(DebateEvent.Failed(p, e))
                return@flow
            }
            val said = text.toString().trim()
            emit(DebateEvent.TurnFinished(p, said, corpus.citations(said)))
            transcript += Turn(p, said)
        }
    }

    internal fun evidenceFor(p: Pulavar, topic: String, anchor: SangamArtifact?, transcript: List<Turn>): List<SangamArtifact> {
        val lastWords = transcript.takeLast(2).joinToString(" ") { it.text }
        val query = "$topic $lastWords"
        val own = corpus.search(query, limit = 2, poetLike = p.poetLike, tinai = p.homeTinai)
        val general = corpus.search(query, limit = 4)
        return (listOfNotNull(anchor) + own + general).distinctBy { it.id }.take(5)
    }

    private fun userTurn(p: Pulavar, topic: String, anchor: SangamArtifact?, transcript: List<Turn>): String = buildString {
        appendLine("அவையின் பொருள்: $topic")
        anchor?.let { appendLine("மையப் பாடல்: [${it.id}] ${it.label}") }
        appendLine()
        if (transcript.isEmpty()) {
            appendLine("இதுவரை யாரும் பேசவில்லை.")
        } else {
            appendLine("இதுவரை அவையில்:")
            transcript.takeLast(8).forEach { t ->
                appendLine("${t.pulavar?.nameTa ?: "வினவுநர்"}: ${t.text}")
            }
        }
        appendLine()
        append("இப்போது ${p.nameTa} ஆகிய உமது முறை.")
    }
}

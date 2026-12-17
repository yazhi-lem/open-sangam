package dev.yazhi.avai.core.model

import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.channelFlow
import kotlinx.coroutines.launch

/**
 * Tries [primary]; if it fails, ends with no text, or gives no first token
 * within [firstTokenTimeoutMs], the turn is answered by [fallback] instead.
 *
 * A failure after the first token is not retried: the reader has already seen
 * part of the answer, and splicing two models' text would mislead them.
 */
class FailoverModel(
    private val primary: ChatModel,
    private val fallback: ChatModel,
    private val firstTokenTimeoutMs: Long = 8_000,
) : ChatModel {
    override val label: String = "${primary.label} → ${fallback.label}"

    override fun stream(request: ChatRequest): Flow<String> = channelFlow {
        var started = false
        val usePrimary = try {
            coroutineScope {
                val watchdog = launch {
                    delay(firstTokenTimeoutMs)
                    if (!started) throw FirstTokenTimeout()
                }
                primary.stream(request).collect {
                    started = true
                    watchdog.cancel()
                    send(it)
                }
                watchdog.cancel()
            }
            started
        } catch (e: CancellationException) {
            throw e
        } catch (e: Exception) {
            if (started) throw e
            false
        }
        if (!usePrimary) fallback.stream(request).collect { send(it) }
    }

    private class FirstTokenTimeout : Exception("no first token")
}

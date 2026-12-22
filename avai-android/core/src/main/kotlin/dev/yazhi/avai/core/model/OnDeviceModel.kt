package dev.yazhi.avai.core.model

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.trySendBlocking
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.channelFlow
import kotlinx.coroutines.isActive
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext

/**
 * A language model that runs inside this process: no network, nothing leaves the phone.
 *
 * The Android app backs it with llama.cpp over JNI (`LlamaEngine`); tests back it
 * with a scripted engine. Calls are blocking and run on [Dispatchers.IO].
 */
interface LocalEngine {
    /**
     * Formats [messages] with the model's own chat template, then generates.
     * Each decoded piece is handed to [onBytes] as raw UTF-8 (a piece can end in
     * the middle of a Tamil letter). Generation stops when [onBytes] returns false.
     * Throws [ModelError.LocalFailed] on failure.
     */
    fun generate(messages: List<ChatMessage>, temperature: Float, maxTokens: Int, onBytes: (ByteArray) -> Boolean)
}

/**
 * [ChatModel] over a [LocalEngine]. One generation runs at a time (one model
 * context on the phone); a second caller waits its turn.
 *
 * [noThink] appends Qwen3's `/no_think` switch to the last user turn, and any
 * `<think>…</think>` block is removed from the stream either way, so the
 * reader only sees the answer.
 */
class OnDeviceModel(
    private val engine: LocalEngine,
    override val label: String,
    private val noThink: Boolean = true,
) : ChatModel {
    private val lock = Mutex()

    override fun stream(request: ChatRequest): Flow<String> = channelFlow {
        val messages = prepare(request)
        val utf8 = Utf8Stream()
        val think = ThinkFilter()
        lock.withLock {
            withContext(Dispatchers.IO) {
                engine.generate(messages, request.temperature.toFloat(), request.maxTokens) { bytes ->
                    val text = think.feed(utf8.feed(bytes))
                    if (text.isNotEmpty()) trySendBlocking(text).isSuccess && isActive else isActive
                }
            }
        }
        val rest = think.feed(utf8.finish()) + think.finish()
        if (rest.isNotEmpty()) send(rest)
    }

    /** Waits for any running generation, then runs [release] (e.g. freeing the native engine). */
    suspend fun shutdown(release: () -> Unit) = lock.withLock { release() }

    internal fun prepare(request: ChatRequest): List<ChatMessage> {
        val out = request.messages.toMutableList()
        if (request.json) {
            val i = out.indexOfFirst { it.role == ChatMessage.Role.SYSTEM }
            val note = "விடையை ஒரே ஒரு JSON பொருளாக மட்டும் தருக; அதற்கு முன்னும் பின்னும் எதுவும் எழுத வேண்டா."
            if (i >= 0) out[i] = out[i].copy(content = out[i].content + "\n\n" + note)
            else out.add(0, ChatMessage(ChatMessage.Role.SYSTEM, note))
        }
        if (noThink) {
            val i = out.indexOfLast { it.role == ChatMessage.Role.USER }
            if (i >= 0) out[i] = out[i].copy(content = out[i].content + " /no_think")
        }
        return out
    }
}

/**
 * Turns a stream of UTF-8 byte chunks into text without splitting a letter:
 * bytes of an unfinished sequence wait for the next chunk.
 */
class Utf8Stream {
    private var pending = ByteArray(0)

    fun feed(bytes: ByteArray): String {
        val all = pending + bytes
        val cut = completePrefix(all)
        pending = all.copyOfRange(cut, all.size)
        return String(all, 0, cut, Charsets.UTF_8)
    }

    /** Whatever is left; a broken tail becomes U+FFFD rather than vanishing. */
    fun finish(): String = String(pending, Charsets.UTF_8).also { pending = ByteArray(0) }

    private fun completePrefix(b: ByteArray): Int {
        // Walk back over at most three continuation bytes to the last lead byte.
        var i = b.size
        var back = 0
        while (i > 0 && back < 4) {
            val v = b[i - 1].toInt() and 0xFF
            if (v and 0xC0 != 0x80) {
                val need = when {
                    v < 0x80 -> 1
                    v and 0xE0 == 0xC0 -> 2
                    v and 0xF0 == 0xE0 -> 3
                    v and 0xF8 == 0xF0 -> 4
                    else -> 1 // invalid lead: let the decoder replace it
                }
                return if (back + 1 >= need) b.size else i - 1
            }
            i--
            back++
        }
        return b.size
    }
}

/** Drops `<think>…</think>` spans from streamed text, even when a tag is split across chunks. */
class ThinkFilter {
    private val buf = StringBuilder()
    private var inside = false
    private var trimLeading = false

    fun feed(text: String): String {
        buf.append(text)
        val out = StringBuilder()
        while (true) {
            if (trimLeading && !inside) {
                while (buf.isNotEmpty() && buf[0].isWhitespace()) buf.deleteCharAt(0)
                if (buf.isNotEmpty()) trimLeading = false
            }
            val tag = if (inside) CLOSE else OPEN
            val at = buf.indexOf(tag)
            if (at >= 0) {
                if (!inside) out.append(buf, 0, at)
                buf.delete(0, at + tag.length)
                inside = !inside
                if (!inside) trimLeading = true
                continue
            }
            // Keep a tail that could be the start of a tag; release the rest.
            val keep = partialTagSuffix(buf, tag)
            val release = buf.length - keep
            if (!inside) out.append(buf, 0, release)
            buf.delete(0, release)
            return out.toString()
        }
    }

    fun finish(): String = (if (inside) "" else buf.toString()).also { buf.clear(); inside = false; trimLeading = false }

    private fun partialTagSuffix(s: CharSequence, tag: String): Int {
        val str = s.toString()
        for (n in minOf(tag.length - 1, str.length) downTo 1) {
            if (str.endsWith(tag.substring(0, n))) return n
        }
        return 0
    }

    private companion object {
        const val OPEN = "<think>"
        const val CLOSE = "</think>"
    }
}

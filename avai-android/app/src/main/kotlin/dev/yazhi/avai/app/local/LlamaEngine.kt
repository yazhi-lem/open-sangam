package dev.yazhi.avai.app.local

import dev.yazhi.avai.core.model.ChatMessage
import dev.yazhi.avai.core.model.LocalEngine
import dev.yazhi.avai.core.model.LocalReason
import dev.yazhi.avai.core.model.ModelError
import java.io.Closeable
import java.io.File

/**
 * llama.cpp in this process, through `libavai_llama.so` (app/src/main/cpp).
 * One instance holds one GGUF model and one context; [close] frees both.
 * Not thread-safe on its own: OnDeviceModel serialises calls.
 */
class LlamaEngine private constructor(private var handle: Long) : LocalEngine, Closeable {

    /** Called from native code with each generated piece; return false to stop. */
    fun interface PieceSink {
        fun onPiece(bytes: ByteArray): Boolean
    }

    override fun generate(messages: List<ChatMessage>, temperature: Float, maxTokens: Int, onBytes: (ByteArray) -> Boolean) {
        check(handle != 0L) { "engine closed" }
        val roles = Array(messages.size) { messages[it].role.wire.toByteArray(Charsets.UTF_8) }
        val contents = Array(messages.size) { messages[it].content.toByteArray(Charsets.UTF_8) }
        when (val status = nativeGenerate(handle, roles, contents, temperature, maxTokens, PieceSink(onBytes))) {
            OK -> Unit
            ERR_PROMPT_TOO_LONG -> throw ModelError.LocalFailed(LocalReason.PROMPT_TOO_LONG)
            else -> throw ModelError.LocalFailed(LocalReason.DECODE_FAILED, "status $status")
        }
    }

    override fun close() {
        if (handle != 0L) nativeFree(handle)
        handle = 0L
    }

    companion object {
        private const val OK = 0
        private const val ERR_PROMPT_TOO_LONG = -2

        init {
            System.loadLibrary("avai_llama")
        }

        /** Loads [file]; slow (seconds) and memory-heavy, so call it off the main thread. */
        fun load(file: File, contextTokens: Int, threads: Int): LlamaEngine {
            val h = nativeLoad(file.absolutePath, contextTokens, threads)
            if (h == 0L) throw ModelError.LocalFailed(LocalReason.LOAD_FAILED, file.name)
            return LlamaEngine(h)
        }

        @JvmStatic private external fun nativeLoad(path: String, nCtx: Int, nThreads: Int): Long
        @JvmStatic private external fun nativeFree(handle: Long)
        @JvmStatic private external fun nativeGenerate(
            handle: Long,
            roles: Array<ByteArray>,
            contents: Array<ByteArray>,
            temperature: Float,
            maxTokens: Int,
            sink: PieceSink,
        ): Int
    }
}

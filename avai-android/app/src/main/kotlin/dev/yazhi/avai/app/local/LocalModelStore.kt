package dev.yazhi.avai.app.local

import android.app.ActivityManager
import android.content.Context
import android.net.Uri
import android.provider.OpenableColumns
import java.io.File
import java.io.IOException

/** A GGUF file the app can run. */
data class LocalModelFile(val file: File) {
    val name: String get() = file.name
    val bytes: Long get() = file.length()
}

/**
 * Where on-device models live and which one is in use.
 *
 * Models sit in the app's own external files folder
 * (`Android/data/dev.yazhi.avai.app/files/models/`), so a GGUF can be imported
 * from the phone's storage in the app, or copied there over USB with
 * `adb push`. Nothing is downloaded: the app never fetches a model.
 */
class LocalModelStore(private val context: Context) {
    private val prefs = context.getSharedPreferences("avai_local_model", Context.MODE_PRIVATE)

    val dir: File = File(context.getExternalFilesDir(null) ?: context.filesDir, "models").apply { mkdirs() }

    fun models(): List<LocalModelFile> =
        dir.listFiles { f -> f.isFile && f.name.endsWith(".gguf", ignoreCase = true) }
            .orEmpty().sortedBy { it.name }.map { LocalModelFile(it) }

    /** The chosen model, or the only one present, or null. */
    fun active(): LocalModelFile? {
        val all = models()
        return all.firstOrNull { it.name == prefs.getString(KEY_ACTIVE, null) } ?: all.singleOrNull()
    }

    fun setActive(m: LocalModelFile?) = prefs.edit().putString(KEY_ACTIVE, m?.name).apply()

    fun delete(m: LocalModelFile) {
        if (prefs.getString(KEY_ACTIVE, null) == m.name) setActive(null)
        m.file.delete()
    }

    /** The phone's total memory in bytes. */
    fun totalRam(): Long {
        val info = ActivityManager.MemoryInfo()
        (context.getSystemService(Context.ACTIVITY_SERVICE) as ActivityManager).getMemoryInfo(info)
        return info.totalMem
    }

    /** A model larger than ~45% of RAM will be killed or thrash once the context is added. */
    fun fits(m: LocalModelFile): Boolean = m.bytes < totalRam() * 45 / 100

    /**
     * Prompt + reply budget in tokens. A pulavar turn carries up to five verses
     * and the last eight turns, and Tamil costs many tokens per word, so 8192
     * where memory allows (the KV cache of a 4B model at 8192 is about 1.2 GB),
     * else 4096 and long rooms may hit the limit.
     */
    fun contextTokens(): Int = if (totalRam() >= 7L * 1024 * 1024 * 1024) 8192 else 4096

    /** Threads for generation: the big cores, roughly; never all of them. */
    fun threads(): Int = (Runtime.getRuntime().availableProcessors() - 2).coerceIn(2, 6)

    /**
     * Copies a GGUF the reader picked (Storage Access Framework) into [dir].
     * Checks the GGUF magic first, so a wrong file fails fast. [onProgress]
     * gets bytes copied so far. Blocking; call it off the main thread.
     */
    fun import(uri: Uri, onProgress: (Long, Long) -> Unit): LocalModelFile {
        val resolver = context.contentResolver
        var name = "model.gguf"
        var size = -1L
        resolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE), null, null, null)?.use { c ->
            if (c.moveToFirst()) {
                c.getString(0)?.let { name = it }
                if (!c.isNull(1)) size = c.getLong(1)
            }
        }
        val safeName = name.replace(Regex("[^A-Za-z0-9._-]"), "_").let { if (it.endsWith(".gguf", true)) it else "$it.gguf" }
        val target = File(dir, safeName)
        val partial = File(dir, "$safeName.part")
        try {
            copyGguf(uri, partial, size, onProgress)
        } catch (e: Exception) {
            partial.delete()
            throw e
        }
        if (!partial.renameTo(target)) throw IOException("rename failed")
        return LocalModelFile(target)
    }

    private fun copyGguf(uri: Uri, partial: File, size: Long, onProgress: (Long, Long) -> Unit) {
        context.contentResolver.openInputStream(uri)?.use { input ->
            val magic = ByteArray(4)
            if (input.read(magic) != 4 || String(magic, Charsets.US_ASCII) != "GGUF") throw NotGguf()
            partial.outputStream().use { out ->
                out.write(magic)
                val buf = ByteArray(1 shl 20)
                var copied = 4L
                while (true) {
                    val n = input.read(buf)
                    if (n < 0) break
                    out.write(buf, 0, n)
                    copied += n
                    onProgress(copied, size)
                }
            }
        } ?: throw IOException("cannot open $uri")
    }

    class NotGguf : IOException("not a GGUF file")

    private companion object {
        const val KEY_ACTIVE = "active"
    }
}

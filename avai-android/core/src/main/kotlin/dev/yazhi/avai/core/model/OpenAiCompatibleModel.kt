package dev.yazhi.avai.core.model

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.flowOn
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.buildJsonArray
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.contentOrNull
import kotlinx.serialization.json.jsonArray
import kotlinx.serialization.json.jsonObject
import kotlinx.serialization.json.jsonPrimitive
import kotlinx.serialization.json.put
import java.io.IOException
import java.net.HttpURLConnection
import java.net.SocketTimeoutException
import java.net.URI

/**
 * Streams chat completions from an OpenAI-compatible `/v1/chat/completions`
 * endpoint over server-sent events.
 *
 * [baseUrl] is the server root (e.g. `https://api.yazhi.dev`); the path is
 * appended here. There is no API key parameter on purpose.
 */
class OpenAiCompatibleModel(
    private val baseUrl: String,
    private val model: String,
    private val connectTimeoutMs: Int = 10_000,
    private val readTimeoutMs: Int = 30_000,
) : ChatModel {
    override val label: String = model

    override fun stream(request: ChatRequest): Flow<String> = flow {
        val url = URI(baseUrl.trimEnd('/') + "/v1/chat/completions").toURL()
        val conn = try {
            (url.openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = connectTimeoutMs
                readTimeout = readTimeoutMs
                doOutput = true
                setRequestProperty("Content-Type", "application/json; charset=utf-8")
                setRequestProperty("Accept", "text/event-stream")
            }
        } catch (e: IOException) {
            throw ModelError.Network(e)
        }
        try {
            try {
                conn.outputStream.use { it.write(body(request).toByteArray(Charsets.UTF_8)) }
            } catch (e: SocketTimeoutException) {
                throw ModelError.Timeout()
            } catch (e: IOException) {
                throw ModelError.Network(e)
            }
            val status = try { conn.responseCode } catch (e: SocketTimeoutException) {
                throw ModelError.Timeout()
            } catch (e: IOException) {
                throw ModelError.Network(e)
            }
            if (status !in 200..299) {
                val err = conn.errorStream?.bufferedReader(Charsets.UTF_8)?.use { it.readText() }.orEmpty()
                throw ModelError.Http(status, err.take(500))
            }
            try {
                conn.inputStream.bufferedReader(Charsets.UTF_8).useLines { lines ->
                    for (line in lines) {
                        currentCoroutineContext().ensureActive()
                        when (val event = parseSseLine(line)) {
                            SseEvent.Done -> return@useLines
                            is SseEvent.Delta -> emit(event.text)
                            SseEvent.Skip -> Unit
                        }
                    }
                }
            } catch (e: SocketTimeoutException) {
                throw ModelError.Timeout()
            } catch (e: IOException) {
                throw ModelError.Network(e)
            }
        } finally {
            conn.disconnect()
        }
    }.flowOn(Dispatchers.IO)

    internal fun body(request: ChatRequest): String = buildJsonObject {
        put("model", model)
        put("stream", true)
        put("temperature", request.temperature)
        put("max_tokens", request.maxTokens)
        put("messages", buildJsonArray {
            request.messages.forEach { m ->
                add(buildJsonObject { put("role", m.role.wire); put("content", m.content) })
            }
        })
        if (request.json) put("response_format", buildJsonObject { put("type", "json_object") })
    }.toString()
}

internal sealed interface SseEvent {
    data class Delta(val text: String) : SseEvent
    data object Done : SseEvent
    data object Skip : SseEvent
}

private val json = Json { ignoreUnknownKeys = true }

/** Parses one SSE line of a chat-completions stream. */
internal fun parseSseLine(line: String): SseEvent {
    if (!line.startsWith("data:")) return SseEvent.Skip
    val data = line.removePrefix("data:").trim()
    if (data == "[DONE]") return SseEvent.Done
    if (data.isEmpty()) return SseEvent.Skip
    val obj = runCatching { json.parseToJsonElement(data).jsonObject }.getOrNull() ?: return SseEvent.Skip
    val choice = (obj["choices"] as? JsonArray)?.firstOrNull() as? JsonObject ?: return SseEvent.Skip
    val delta = choice["delta"] as? JsonObject ?: choice["message"] as? JsonObject ?: return SseEvent.Skip
    val text = (delta["content"] as? JsonPrimitive)?.contentOrNull ?: return SseEvent.Skip
    return if (text.isEmpty()) SseEvent.Skip else SseEvent.Delta(text)
}

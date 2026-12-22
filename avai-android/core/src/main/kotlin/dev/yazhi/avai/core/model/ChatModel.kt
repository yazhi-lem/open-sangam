package dev.yazhi.avai.core.model

import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.flow

/**
 * The one seam between the app and any language model.
 *
 * The app ships with [OpenAiCompatibleModel], which talks to a self-hosted
 * endpoint (yazhi-api's HTTP shim, or any OpenAI-compatible server). Another
 * backend — Firebase AI Logic, an on-device model — implements this interface
 * and nothing else in the app changes. No key is ever stored in the app: the
 * endpoint authenticates the device on the server side.
 */
interface ChatModel {
    /** A short, non-secret label for the backend, shown in the about screen. */
    val label: String

    /** Streams the reply as text deltas. Throws [ModelError] on failure. */
    fun stream(request: ChatRequest): Flow<String>
}

data class ChatMessage(val role: Role, val content: String) {
    enum class Role(val wire: String) { SYSTEM("system"), USER("user"), ASSISTANT("assistant") }
}

data class ChatRequest(
    val messages: List<ChatMessage>,
    /** Ask for a JSON object reply (structured composer and critique output). */
    val json: Boolean = false,
    val temperature: Double = 0.7,
    val maxTokens: Int = 900,
)

/** Why a model call failed. The app turns each into a Tamil message with a retry button. */
sealed class ModelError(message: String, cause: Throwable? = null) : Exception(message, cause) {
    /** No endpoint was configured for this build. */
    class NotConfigured : ModelError("model endpoint not configured")

    /** The network was unreachable or the connection dropped. */
    class Network(cause: Throwable) : ModelError("network: ${cause.message}", cause)

    /** No first token within the allowed time. */
    class Timeout : ModelError("timed out waiting for the model")

    /** The endpoint answered with an HTTP error. */
    class Http(val status: Int, val body: String) : ModelError("http $status")

    /** The reply was not what the caller asked for (e.g. not JSON). */
    class BadReply(detail: String) : ModelError("bad reply: $detail")

    /** The on-device model could not load or run (out of memory, prompt longer than its context). */
    class LocalFailed(val reason: LocalReason, detail: String = "") : ModelError("on-device: $reason $detail")
}

/** Why the on-device engine stopped, so the app can say it plainly in Tamil. */
enum class LocalReason { LOAD_FAILED, PROMPT_TOO_LONG, DECODE_FAILED }

/** Used when a build has no endpoint: every call fails visibly, never silently. */
object UnconfiguredModel : ChatModel {
    override val label: String = "இணைப்பு அமைக்கப்படவில்லை"
    override fun stream(request: ChatRequest): Flow<String> = flow { throw ModelError.NotConfigured() }
}

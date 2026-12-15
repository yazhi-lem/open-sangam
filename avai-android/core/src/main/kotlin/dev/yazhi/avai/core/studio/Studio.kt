package dev.yazhi.avai.core.studio

import dev.yazhi.avai.core.corpus.Corpus
import dev.yazhi.avai.core.corpus.SangamArtifact
import dev.yazhi.avai.core.corpus.Thinai
import dev.yazhi.avai.core.debate.Prompts
import dev.yazhi.avai.core.model.ChatMessage
import dev.yazhi.avai.core.model.ChatModel
import dev.yazhi.avai.core.model.ChatRequest
import dev.yazhi.avai.core.model.ModelError
import dev.yazhi.avai.core.yaappu.PaForm
import dev.yazhi.avai.core.yaappu.YaappuReport
import dev.yazhi.avai.core.yaappu.analyse
import kotlinx.coroutines.flow.fold
import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json

/** A composed poem, as the model returns it. */
@Serializable
data class Composition(val title: String, val lines: List<String>, val porul: String) {
    val text: String get() = lines.joinToString("\n")
}

/** One critique card from தொல்காப்பியர் or நக்கீரர். */
@Serializable
data class CritiqueCard(val pulavar: String, val heading: String, val body: String, val suggestion: String = "")

@Serializable
private data class CritiqueReply(val cards: List<CritiqueCard>)

private val json = Json { ignoreUnknownKeys = true; isLenient = true }

/** Pulls the JSON object out of a reply, tolerating a ```json fence. */
internal fun jsonObjectText(reply: String): String {
    val start = reply.indexOf('{')
    val end = reply.lastIndexOf('}')
    if (start < 0 || end <= start) throw ModelError.BadReply("no JSON object")
    return reply.substring(start, end + 1)
}

fun parseComposition(reply: String): Composition =
    runCatching { json.decodeFromString<Composition>(jsonObjectText(reply)) }
        .getOrElse { throw ModelError.BadReply(it.message ?: "composition") }
        .also { if (it.lines.isEmpty()) throw ModelError.BadReply("no lines") }

fun parseCritique(reply: String): List<CritiqueCard> =
    runCatching { json.decodeFromString<CritiqueReply>(jsonObjectText(reply)).cards }
        .getOrElse { throw ModelError.BadReply(it.message ?: "critique") }

/**
 * The poetry studio: the thinai-guided composer and the யாப்பு workbench.
 * Meter facts always come from the local [analyse]; the model only explains
 * them and suggests revisions.
 */
class PoetryStudio(private val model: ChatModel, private val corpus: Corpus) {

    suspend fun compose(thinai: Thinai, form: PaForm, feeling: String): Pair<Composition, YaappuReport> {
        val examples = examplesFor(thinai, feeling)
        val system = """
            நீர் சங்க மரபில் பாடல் புனையக் கற்றுத்தரும் அவைப் புலவர்.
            ${Prompts.RULES}

            திணை: ${thinai.nameTa}. நிலம்: ${thinai.nilam}. பொழுது: ${thinai.pozhuthu}.
            கருப்பொருள்: ${thinai.karu.joinToString("; ") { "${it.first}: ${it.second}" }}.
            உரிப்பொருள்: ${thinai.uri}.
            பா வடிவம்: ${form.ta}. ${formRule(form)}

            மாதிரிக்கு (நடையை உணர மட்டும்; வரிகளைப் படியெடுக்க வேண்டா):
            ${Prompts.evidenceBlock(examples)}

            புதிய பாடலை நீரே புனைக; அது சங்கப் பாடல் என்று கூறவோ எப்புலவர் பெயரையும் சூட்டவோ வேண்டா.
            விடையை JSON பொருளாக மட்டும் தருக: {"title": "…", "lines": ["…"], "porul": "எளிய பொழிப்புரை"}
        """.trimIndent()
        val reply = collect(ChatRequest(
            messages = listOf(
                ChatMessage(ChatMessage.Role.SYSTEM, system),
                ChatMessage(ChatMessage.Role.USER, "உணர்வுக் கரு: $feeling"),
            ),
            json = true,
        ))
        val poem = parseComposition(reply)
        return poem to analyse(poem.text, form)
    }

    suspend fun critique(poem: String, form: PaForm, thinai: Thinai?): Pair<YaappuReport, List<CritiqueCard>> {
        val report = analyse(poem, form)
        val system = """
            நீங்கள் தொல்காப்பியரும் நக்கீரரும்: ஒரு பாடலின் யாப்பையும் இலக்கணத்தையும் ஆய்ந்து திருத்தம் சொல்பவர்கள்.
            ${Prompts.RULES}

            கீழே உள்ள யாப்பு அளவீடுகள் செயலியால் கணக்கிடப்பட்டவை; அவற்றை உண்மையாகக் கொண்டு விளக்குக, மாற்றிச் சொல்ல வேண்டா.
            தொல்காப்பியர் அசை, சீர், தளை, எதுகை, மோனை பற்றியும்; நக்கீரர் சொல்லாட்சி, திணைப் பொருத்தம், பொருள் தெளிவு பற்றியும் பேசுவர்.
            விடையை JSON பொருளாக மட்டும் தருக:
            {"cards": [{"pulavar": "tholkappiyar" அல்லது "nakkeerar", "heading": "…", "body": "…", "suggestion": "திருத்தப் பரிந்துரை"}]}
        """.trimIndent()
        val user = buildString {
            appendLine("பா வடிவம்: ${form.ta}")
            thinai?.let { appendLine("திணை: ${it.nameTa} (உரிப்பொருள்: ${it.uri})") }
            appendLine("பாடல்:")
            appendLine(poem)
            appendLine()
            appendLine(describe(report))
        }
        val reply = collect(ChatRequest(
            messages = listOf(
                ChatMessage(ChatMessage.Role.SYSTEM, system),
                ChatMessage(ChatMessage.Role.USER, user),
            ),
            json = true,
            temperature = 0.3,
        ))
        return report to parseCritique(reply)
    }

    private fun examplesFor(thinai: Thinai, feeling: String): List<SangamArtifact> {
        val key = thinai.key.takeIf { it != "puram" }
        val works = if (key == null) setOf("purananooru") else null
        return corpus.search(feeling, limit = 2, tinai = key, works = works)
            .ifEmpty { corpus.artifacts.filter { a -> (key == null && a.work == "purananooru") || a.tinai == key }.take(2) }
    }

    private suspend fun collect(request: ChatRequest): String =
        model.stream(request).fold(StringBuilder()) { acc, s -> acc.append(s) }.toString()

    companion object {
        fun formRule(form: PaForm): String = when (form) {
            PaForm.KURAL_VENBA -> "இரண்டு அடிகள்: முதலடி நான்கு சீர், ஈற்றடி மூன்று சீர்; வெண்டளை மட்டும்; ஈற்றுச் சீர் நாள், மலர், காசு, பிறப்பு வாய்பாட்டில் முடிய வேண்டும்."
            PaForm.AASIRIYAPPA -> "நான்கு சீர் அளவடிகள், குறைந்தது மூன்று அடிகள்; இயற்சீர் மிகுந்து வர வேண்டும்; ஏகாரத்தில் முடிவது மரபு."
            PaForm.PUTHUKAVITHAI -> "யாப்பு வரையறை இல்லை; ஆனால் சங்கச் சொல்லாட்சியும் திணை மரபும் தொடர வேண்டும்."
        }

        /** The local report as plain Tamil facts, for the model to explain. */
        fun describe(r: YaappuReport): String = buildString {
            appendLine("யாப்பு அளவீடுகள்:")
            r.lines.forEachIndexed { i, line ->
                appendLine("${i + 1}ஆம் அடி: " + line.seers.joinToString(" · ") { s ->
                    "${s.word} (${s.asai.joinToString("+") { it.ta }} = ${s.vaaypaadu})"
                })
                if (line.monaiWith.isNotEmpty()) appendLine("  மோனை: முதற்சீருடன் ${line.monaiWith.joinToString(", ")}ஆம் சீர்")
            }
            if (r.etukai.isNotEmpty()) appendLine("எதுகை: " + r.etukai.joinToString(", ") { "${it.first + 1}–${it.second + 1} அடிகள்" })
            appendLine("தளைகள்: " + r.thalai.joinToString("; ") { "${it.from + 1}–${it.to + 1}: ${it.name}" })
            if (r.faults.isEmpty()) appendLine("வடிவ நெறி: பிழையில்லை.")
            else r.faults.forEach { appendLine("பிழை: $it") }
        }.trim()
    }
}

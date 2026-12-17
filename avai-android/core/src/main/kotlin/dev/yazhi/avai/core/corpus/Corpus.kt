package dev.yazhi.avai.core.corpus

import kotlinx.serialization.Serializable
import kotlinx.serialization.json.Json
import java.time.LocalDate

/** One verse of the bundled Open Sangam corpus (a சங்கப் பேழை). */
@Serializable
data class SangamArtifact(
    val id: String,
    val work: String,
    val number: Int? = null,
    val tinai: String = "unknown",
    val poet: String? = null,
    val title: String? = null,
    val text: String,
    val urai: String? = null,
    val source: String? = null,
) {
    val workTa: String get() = WORK_TA[work] ?: work
    val tinaiTa: String? get() = TINAI_TA[tinai]

    /** "குறுந்தொகை 40" */
    val label: String get() = if (number != null) "$workTa $number" else workTa

    /** The verse without its trailing "- poet." signature line. */
    val verse: String get() = text.replace(Regex("""\n\s*-\s*[^\n]+$"""), "").trim()
}

val WORK_TA = mapOf(
    "kurunthokai" to "குறுந்தொகை",
    "natrinai" to "நற்றிணை",
    "akananooru" to "அகநானூறு",
    "kalithokai" to "கலித்தொகை",
    "purananooru" to "புறநானூறு",
    "thirukkural" to "திருக்குறள்",
)

val TINAI_TA = mapOf(
    "kurinji" to "குறிஞ்சி",
    "mullai" to "முல்லை",
    "marutam" to "மருதம்",
    "neytal" to "நெய்தல்",
    "palai" to "பாலை",
)

/** A citation a pulavar made: `[kurunthokai_040]`. [artifact] is null when the id is not in the corpus. */
data class Citation(val id: String, val artifact: SangamArtifact?) {
    val verified: Boolean get() = artifact != null
}

private val CITATION = Regex("""\[([a-z]+_\d{1,4})]""")

class Corpus(val artifacts: List<SangamArtifact>) {
    private val byId = artifacts.associateBy { it.id }

    operator fun get(id: String): SangamArtifact? = byId[id]

    val size: Int get() = artifacts.size

    /**
     * The day's artifact. Deterministic for a date so every reader sees the same
     * verse; it walks the five anthologies and the குறள் in turn.
     */
    fun daily(date: LocalDate): SangamArtifact {
        val day = date.toEpochDay()
        val works = WORK_TA.keys.toList()
        val work = works[Math.floorMod(day, works.size.toLong()).toInt()]
        val pool = artifacts.filter { it.work == work }.ifEmpty { artifacts }
        val index = Math.floorMod(day / works.size * 7919 + 13, pool.size.toLong()).toInt()
        return pool[index]
    }

    /**
     * Keyword retrieval over the verses. Tamil words inflect, so a query word
     * matches on its first four letters. Good enough to ground a turn; the
     * production path is the Open Sangam retriever.
     */
    fun search(
        query: String,
        limit: Int = 4,
        tinai: String? = null,
        poetLike: String? = null,
        works: Set<String>? = null,
    ): List<SangamArtifact> {
        val stems = query.split(Regex("[^\\u0B80-\\u0BFF]+"))
            .filter { it.length >= 2 }
            .map { it.take(4) }
            .distinct()
        return artifacts.asSequence()
            .filter { works == null || it.work in works }
            .filter { tinai == null || it.tinai == tinai }
            .map { a ->
                var score = stems.count { a.text.contains(it) }.toDouble()
                if (poetLike != null && a.poet?.contains(poetLike) == true) score += 1.5
                a to score
            }
            .filter { it.second > 0 }
            .sortedWith(compareByDescending<Pair<SangamArtifact, Double>> { it.second }.thenBy { it.first.id })
            .take(limit)
            .map { it.first }
            .toList()
    }

    /** Every `[id]` in [text], each resolved against the corpus. */
    fun citations(text: String): List<Citation> =
        CITATION.findAll(text).map { it.groupValues[1] }.distinct().map { Citation(it, byId[it]) }.toList()

    companion object {
        private val json = Json { ignoreUnknownKeys = true }

        fun fromJson(text: String): Corpus = Corpus(json.decodeFromString<List<SangamArtifact>>(text))
    }
}

/**
 * Splits a pulavar's text into plain runs and citation markers, so the UI can
 * draw a citation pill where the model wrote `[id]`.
 */
sealed interface Segment {
    data class Text(val text: String) : Segment
    data class Cite(val citation: Citation) : Segment
}

fun segments(text: String, corpus: Corpus): List<Segment> {
    val out = ArrayList<Segment>()
    var last = 0
    for (m in CITATION.findAll(text)) {
        if (m.range.first > last) out += Segment.Text(text.substring(last, m.range.first))
        val id = m.groupValues[1]
        out += Segment.Cite(Citation(id, corpus[id]))
        last = m.range.last + 1
    }
    if (last < text.length) out += Segment.Text(text.substring(last))
    return out
}

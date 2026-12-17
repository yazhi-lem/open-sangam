package dev.yazhi.avai.core.yaappu

import dev.yazhi.avai.core.tamil.Letter
import dev.yazhi.avai.core.tamil.LetterKind
import dev.yazhi.avai.core.tamil.tamilLetters
import dev.yazhi.avai.core.tamil.tamilWords

/**
 * Deterministic யாப்பு analysis: letters → அசை → சீர் → தளை, plus எதுகை and மோனை.
 *
 * This runs on the device and needs no model. The pulavars' critique is built on
 * top of this report, so a meter claim in the app always comes from here.
 *
 * Known simplifications (stated in the UI as well): குற்றியலுகரம், குற்றியலிகரம்,
 * ஐகாரக் குறுக்கம் and அளபெடை are not discounted; every written letter counts.
 */
enum class Asai(val ta: String) { NER("நேர்"), NIRAI("நிரை") }

enum class PaForm(val ta: String) {
    KURAL_VENBA("குறள் வெண்பா"),
    AASIRIYAPPA("ஆசிரியப்பா"),
    PUTHUKAVITHAI("புதுக்கவிதை"),
}

data class Seer(val word: String, val asai: List<Asai>) {
    /** வாய்பாடு: தேமா, புளிமா, கூவிளங்காய் … */
    val vaaypaadu: String get() = seerName(asai)

    /** ஈரசைச் சீர் (இயற்சீர்). */
    val isIyarseer: Boolean get() = asai.size == 2

    /** மூவசைச் சீர் ending in நேர் (காய்ச்சீர்). */
    val isKaay: Boolean get() = asai.size == 3 && asai.last() == Asai.NER

    /** மூவசைச் சீர் ending in நிரை (கனிச்சீர்). */
    val isKani: Boolean get() = asai.size == 3 && asai.last() == Asai.NIRAI
}

data class Thalai(val from: Int, val to: Int, val name: String) {
    val isVenThalai: Boolean get() = name == IYARSEER_VENTHALAI || name == VENSEER_VENTHALAI
}

data class LineReport(val text: String, val seers: List<Seer>, val monaiWith: List<Int>)

data class YaappuReport(
    val form: PaForm,
    val lines: List<LineReport>,
    val thalai: List<Thalai>,
    /** Pairs of consecutive line indices whose first words share எதுகை. */
    val etukai: List<Pair<Int, Int>>,
    /** Rule breaks for the chosen form, in Tamil. Empty means the form holds. */
    val faults: List<String>,
) {
    val seers: List<Seer> get() = lines.flatMap { it.seers }
    val holds: Boolean get() = faults.isEmpty()
}

const val IYARSEER_VENTHALAI = "இயற்சீர் வெண்டளை"
const val VENSEER_VENTHALAI = "வெண்சீர் வெண்டளை"
const val NERONDRU_AASIRIYATHALAI = "நேரொன்றாசிரியத்தளை"
const val NIRAIONDRU_AASIRIYATHALAI = "நிரையொன்றாசிரியத்தளை"
const val KALITHALAI = "கலித்தளை"
const val ONDRIYA_VANJITHALAI = "ஒன்றிய வஞ்சித்தளை"
const val ONDRAATHA_VANJITHALAI = "ஒன்றாத வஞ்சித்தளை"

private data class Syllable(val long: Boolean, var ottru: Int = 0)

/** Splits one word into அசை. */
fun asaiOf(word: String): List<Asai> {
    val syllables = ArrayList<Syllable>()
    for (l in tamilLetters(word)) {
        if (l.isSyllabic) syllables += Syllable(l.isLong)
        else syllables.lastOrNull()?.let { it.ottru++ } // மெய், ஆய்தம் close the syllable
    }
    val out = ArrayList<Asai>()
    var i = 0
    while (i < syllables.size) {
        val s = syllables[i]
        if (!s.long && s.ottru == 0 && i + 1 < syllables.size) {
            out += Asai.NIRAI; i += 2 // குறில் + குறில்/நெடில் (+ ஒற்று)
        } else {
            out += Asai.NER; i += 1 // குறில், நெடில் (+ ஒற்று)
        }
    }
    return out
}

fun seerName(asai: List<Asai>): String {
    val base = when (asai.take(2)) {
        listOf(Asai.NER, Asai.NER) -> "தேமா"
        listOf(Asai.NIRAI, Asai.NER) -> "புளிமா"
        listOf(Asai.NIRAI, Asai.NIRAI) -> "கருவிளம்"
        listOf(Asai.NER, Asai.NIRAI) -> "கூவிளம்"
        else -> null
    }
    return when (asai.size) {
        0 -> "—"
        1 -> if (asai[0] == Asai.NER) "நாள்" else "மலர்"
        2 -> base!!
        // தேமா → தேமாங்காய்; கருவிளம் → கருவிளங்காய்
        3 -> base!!.removeSuffix("ம்") + "ங்" + if (asai[2] == Asai.NER) "காய்" else "கனி"
        else -> "நாலசைச் சீர்"
    }
}

/** The தளை between two consecutive சீர். */
fun thalaiBetween(a: Seer, b: Seer): String {
    val next = b.asai.firstOrNull() ?: Asai.NER
    return when {
        a.isKani -> if (next == Asai.NIRAI) ONDRIYA_VANJITHALAI else ONDRAATHA_VANJITHALAI
        a.isKaay || a.asai.size > 3 -> if (next == Asai.NER) VENSEER_VENTHALAI else KALITHALAI
        else -> {
            // மா (ends நேர்) and விளம் (ends நிரை); a one-asai seer behaves by its asai.
            val endsNer = a.asai.lastOrNull() != Asai.NIRAI
            when {
                endsNer && next == Asai.NIRAI -> IYARSEER_VENTHALAI
                !endsNer && next == Asai.NER -> IYARSEER_VENTHALAI
                endsNer -> NERONDRU_AASIRIYATHALAI
                else -> NIRAIONDRU_AASIRIYATHALAI
            }
        }
    }
}

private val VOWEL_GROUPS = listOf(setOf('அ', 'ஆ', 'ஐ', 'ஔ'), setOf('இ', 'ஈ', 'எ', 'ஏ'), setOf('உ', 'ஊ', 'ஒ', 'ஓ'))
private val CONSONANT_KIN = listOf(setOf('ச', 'த'), setOf('ஞ', 'ந'), setOf('ம', 'வ'))

private fun sameGroup(a: Char?, b: Char?) =
    a == b || VOWEL_GROUPS.any { a in it && b in it }

private fun kinConsonant(a: Char?, b: Char?) =
    a == b || CONSONANT_KIN.any { a in it && b in it }

/** மோனை: the first letters agree (same or kin consonant, vowel of the same group). */
fun monai(a: String, b: String): Boolean {
    val x = tamilLetters(a).firstOrNull() ?: return false
    val y = tamilLetters(b).firstOrNull() ?: return false
    if (x.kind == LetterKind.UYIR || y.kind == LetterKind.UYIR) {
        return x.kind == y.kind && sameGroup(x.vowel, y.vowel)
    }
    return kinConsonant(x.consonant, y.consonant) && sameGroup(x.vowel, y.vowel)
}

/** எதுகை: the second letters agree and the first letters have the same length. */
fun etukai(a: String, b: String): Boolean {
    val x = tamilLetters(a)
    val y = tamilLetters(b)
    if (x.size < 2 || y.size < 2) return false
    if (x[0].isLong != y[0].isLong) return false
    return secondKey(x[1]) == secondKey(y[1])
}

private fun secondKey(l: Letter): Any? = l.consonant ?: l.vowel

fun analyse(poem: String, form: PaForm): YaappuReport {
    val lines = poem.lines().map { it.trim() }.filter { tamilWords(it).isNotEmpty() }
    val lineReports = lines.map { line ->
        val words = tamilWords(line)
        val seers = words.map { Seer(it, asaiOf(it)) }
        val monaiWith = (1 until words.size).filter { monai(words[0], words[it]) }.map { it + 1 }
        LineReport(line, seers, monaiWith)
    }
    val flat = lineReports.flatMap { it.seers }
    val thalai = (0 until flat.size - 1).map { Thalai(it, it + 1, thalaiBetween(flat[it], flat[it + 1])) }
    val etukaiPairs = (0 until lineReports.size - 1).filter { i ->
        val a = lineReports[i].seers.firstOrNull()?.word
        val b = lineReports[i + 1].seers.firstOrNull()?.word
        a != null && b != null && etukai(a, b)
    }.map { it to it + 1 }

    val faults = when (form) {
        PaForm.KURAL_VENBA -> kuralFaults(lineReports, flat, thalai)
        PaForm.AASIRIYAPPA -> aasiriyappaFaults(lineReports, flat)
        PaForm.PUTHUKAVITHAI -> emptyList()
    }
    return YaappuReport(form, lineReports, thalai, etukaiPairs, faults)
}

private fun kuralFaults(lines: List<LineReport>, flat: List<Seer>, thalai: List<Thalai>): List<String> {
    val f = ArrayList<String>()
    if (lines.size != 2) f += "குறள் வெண்பா இரண்டு அடிகள் கொண்டது; இங்கு ${lines.size} அடிகள் உள்ளன."
    lines.getOrNull(0)?.let { if (it.seers.size != 4) f += "முதல் அடியில் நான்கு சீர்கள் வேண்டும்; இங்கு ${it.seers.size}." }
    lines.getOrNull(1)?.let { if (it.seers.size != 3) f += "ஈற்றடியில் மூன்று சீர்கள் வேண்டும்; இங்கு ${it.seers.size}." }
    flat.dropLast(1).forEachIndexed { i, s ->
        if (s.isKani) f += "${i + 1}ஆம் சீர் «${s.word}» கனிச்சீர்; வெண்பாவில் கனிச்சீர் வாராது."
        if (s.asai.size == 1) f += "${i + 1}ஆம் சீர் «${s.word}» ஓரசைச் சீர்; அது ஈற்றுச் சீராக மட்டுமே வரும்."
        if (s.asai.size > 3) f += "${i + 1}ஆம் சீர் «${s.word}» நாலசைச் சீர்; வெண்பாவில் வாராது."
    }
    thalai.filterNot { it.isVenThalai }.forEach {
        f += "${it.from + 1}–${it.to + 1}ஆம் சீர்களிடையே ${it.name}; வெண்பாவில் வெண்டளை மட்டுமே வரும்."
    }
    flat.lastOrNull()?.let { last ->
        val endsInU = tamilLetters(last.word).lastOrNull()?.vowel == 'உ'
        val ok = last.asai.size == 1 || (last.asai.size == 2 && endsInU)
        if (!ok) f += "ஈற்றுச் சீர் «${last.word}» நாள், மலர், காசு, பிறப்பு என்னும் வாய்பாட்டில் ஒன்றாக முடிய வேண்டும்."
    }
    return f
}

private fun aasiriyappaFaults(lines: List<LineReport>, flat: List<Seer>): List<String> {
    val f = ArrayList<String>()
    if (lines.size < 3) f += "ஆசிரியப்பா குறைந்தது மூன்று அடிகள் கொண்டது; இங்கு ${lines.size}."
    lines.forEachIndexed { i, line ->
        val penultimate = i == lines.size - 2
        val ok = line.seers.size == 4 || (penultimate && line.seers.size == 3)
        if (!ok) f += "${i + 1}ஆம் அடியில் ${line.seers.size} சீர்கள்; அளவடி நான்கு சீர் கொண்டது."
    }
    val other = flat.count { !it.isIyarseer }
    if (flat.isNotEmpty() && other * 2 > flat.size) {
        f += "சீர்களில் பெரும்பாலானவை ஈரசைச் சீர்கள் அல்ல; ஆசிரியப்பாவில் இயற்சீரே மிகுந்து வரும்."
    }
    return f
}

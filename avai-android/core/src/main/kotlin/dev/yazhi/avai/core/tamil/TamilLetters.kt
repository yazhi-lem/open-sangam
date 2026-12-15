package dev.yazhi.avai.core.tamil

import java.text.Normalizer

/** What kind of Tamil letter (எழுத்து) a [Letter] is. */
enum class LetterKind { UYIR, MEI, UYIRMEI, AYTHAM }

/**
 * One written Tamil letter: a vowel, a consonant with pulli, a consonant with
 * its vowel, or the ஆய்தம். [vowel] is the independent vowel the letter carries
 * (அ for a bare consonant); it is null for a மெய் and the ஆய்தம்.
 */
data class Letter(
    val text: String,
    val kind: LetterKind,
    val consonant: Char?,
    val vowel: Char?,
) {
    /** நெடில்: the letter carries a long vowel (ஆ ஈ ஊ ஏ ஐ ஓ ஔ). */
    val isLong: Boolean get() = vowel != null && vowel in LONG_VOWELS

    /** A letter that opens a syllable (உயிர் or உயிர்மெய்). */
    val isSyllabic: Boolean get() = kind == LetterKind.UYIR || kind == LetterKind.UYIRMEI
}

private const val PULLI = '்'
private const val AYTHAM = 'ஃ'
private val LONG_VOWELS = setOf('ஆ', 'ஈ', 'ஊ', 'ஏ', 'ஐ', 'ஓ', 'ஔ')

/** Vowel sign → the independent vowel it stands for. */
private val SIGN_TO_VOWEL = mapOf(
    'ா' to 'ஆ', 'ி' to 'இ', 'ீ' to 'ஈ', 'ு' to 'உ', 'ூ' to 'ஊ',
    'ெ' to 'எ', 'ே' to 'ஏ', 'ை' to 'ஐ', 'ொ' to 'ஒ', 'ோ' to 'ஓ',
    'ௌ' to 'ஔ',
)

fun isTamilVowel(c: Char) = c in 'அ'..'ஔ'
fun isTamilConsonant(c: Char) = c in 'க'..'ஹ'
fun isTamilChar(c: Char) = c in '஀'..'௿'

/** Splits Tamil text into letters. Anything that is not a Tamil letter is dropped. */
fun tamilLetters(text: String): List<Letter> {
    val s = Normalizer.normalize(text, Normalizer.Form.NFC)
    val out = ArrayList<Letter>(s.length)
    var i = 0
    while (i < s.length) {
        val c = s[i]
        when {
            isTamilVowel(c) -> out += Letter(c.toString(), LetterKind.UYIR, null, c)
            c == AYTHAM -> out += Letter(c.toString(), LetterKind.AYTHAM, null, null)
            isTamilConsonant(c) -> {
                val next = s.getOrNull(i + 1)
                when {
                    next == PULLI -> {
                        out += Letter("$c$PULLI", LetterKind.MEI, c, null); i++
                    }
                    next != null && next in SIGN_TO_VOWEL -> {
                        out += Letter("$c$next", LetterKind.UYIRMEI, c, SIGN_TO_VOWEL.getValue(next)); i++
                    }
                    else -> out += Letter(c.toString(), LetterKind.UYIRMEI, c, 'அ')
                }
            }
        }
        i++
    }
    return out
}

/** The share of letters in [text] that are Latin. Used to flag mixed-script output. */
fun latinShare(text: String): Double {
    val letters = text.filter { it.isLetter() }
    if (letters.isEmpty()) return 0.0
    return letters.count { it in 'A'..'Z' || it in 'a'..'z' }.toDouble() / letters.length
}

/** Splits a line into words: runs of Tamil characters. */
fun tamilWords(line: String): List<String> =
    line.split(Regex("[^\\u0B80-\\u0BFF]+")).filter { w -> w.any { isTamilConsonant(it) || isTamilVowel(it) } }

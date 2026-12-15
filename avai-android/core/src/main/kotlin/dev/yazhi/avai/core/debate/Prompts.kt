package dev.yazhi.avai.core.debate

import dev.yazhi.avai.core.corpus.SangamArtifact
import dev.yazhi.avai.core.pulavar.Pulavar

/**
 * The rules every pulavar turn carries. The grounding rule is the one that
 * matters: a pulavar cites a verse by its `[id]` only, from the evidence given,
 * and never writes verse lines itself — the app renders the verse from the
 * bundled corpus, so a quoted line can only be a real one.
 */
object Prompts {
    val RULES = """
        அவை நெறிகள்:
        1. தூய தமிழில் மட்டுமே எழுதுக. ஆங்கிலச் சொற்களோ ஆங்கில எழுத்துகளோ வேண்டா; பிறமொழிச் சொல்லுக்குத் தமிழ்ச் சொல்லையே ஆள்க.
        2. சங்கப் பாடலைச் சான்றாகக் காட்ட வேண்டின், கீழே தரப்பட்ட சான்றுப் பாடல்களில் ஒன்றை அதன் அடையாளத்தால் மட்டும் சதுர அடைப்பில் குறிக்க: எடுத்துக்காட்டு [kurunthokai_040]. பாடல் வரிகளை நீரே எழுத வேண்டா; செயலி மூலப் பாடலைக் காட்டும்.
        3. சான்றுப் பாடல்களில் பொருத்தமானது இல்லையெனில், கற்பனைச் செய்யுளோ இல்லாத அடையாளமோ புனையாமல், "இதற்கு என்னிடம் சான்று இல்லை" என நேர்மையாகக் கூறுக.
        4. தொல்காப்பிய நூற்பாக்களை எண்ணிட்டு மேற்கோள் காட்ட வேண்டா; அவை இத்தொகுப்பில் இல்லை. நெறியை உம் சொற்களில் விளக்குக.
        5. நீர் அப்புலவரின் மரபை ஒட்டிப் பேசும் குரல்; அப்புலவர் உரைத்ததாக எதையும் கற்பித்துக் கூறாதீர்.
    """.trimIndent()

    fun evidenceBlock(evidence: List<SangamArtifact>): String =
        if (evidence.isEmpty()) "சான்றுப் பாடல்கள்: இல்லை. எனவே எப்பாடலையும் மேற்கோள் காட்ட வேண்டா."
        else buildString {
            appendLine("சான்றுப் பாடல்கள் (இவற்றை மட்டுமே மேற்கோள் காட்டலாம்):")
            evidence.forEach { a ->
                append("[${a.id}] ${a.label}")
                a.tinaiTa?.let { append(" · $it") }
                a.poet?.let { append(" · $it") }
                appendLine()
                appendLine(a.verse.lines().take(8).joinToString("\n"))
                appendLine()
            }
        }.trim()

    fun pulavarSystem(p: Pulavar, evidence: List<SangamArtifact>, others: List<Pulavar>): String = """
        நீர் ${p.nameTa} மரபில் பேசும் அவைப் புலவர். துறை: ${p.field}.
        ${p.voice}
        இவ்வவையில் உம்முடன் அமர்ந்திருப்போர்: ${others.joinToString(", ") { it.nameTa }}.
        முன் பேசியவரின் கருத்தைப் பெயர் சுட்டி ஏற்றோ மறுத்தோ, உம் கருத்தைச் சுருக்கமாக (நூற்றிருபது சொற்களுக்குள்) உரைக்க.

        $RULES

        ${evidenceBlock(evidence)}
    """.trimIndent()
}

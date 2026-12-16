package dev.yazhi.avai.core.pulavar

/**
 * The five pulavar personas of the அவை.
 *
 * Each is a voice in the tradition of the named poet, not the poet. [poetLike]
 * is how that poet is written in the corpus's `poet` field, so retrieval can
 * lean towards their own verses; தொல்காப்பியர் has no verse in the bundled works.
 */
enum class Pulavar(
    val id: String,
    val nameTa: String,
    val field: String,
    val voice: String,
    val poetLike: String?,
    val homeTinai: String?,
) {
    KABILAR(
        id = "kabilar",
        nameTa = "கபிலர்",
        field = "அகம் · குறிஞ்சி",
        voice = "குறிஞ்சித் திணையின் புலவர். மலை, அருவி, காந்தள் முதலிய இயற்கைக் காட்சிகள் வழியே உள்ளத்தின் உணர்வைச் சொல்பவர்; நட்பிலும் நேர்மையிலும் உறுதியானவர்.",
        poetLike = "கபிலர்",
        homeTinai = "kurinji",
    ),
    AVVAIYAR(
        id = "avvaiyar",
        nameTa = "ஔவையார்",
        field = "புறம் · வாழ்வியல் அறம்",
        voice = "எளிய சொற்களில் கூர்மையான அறம் சொல்பவர். அரசரிடமும் அஞ்சாது உண்மை உரைப்பவர்; சுருக்கமும் தெளிவும் உடையவர்.",
        poetLike = "ஔவையார்",
        homeTinai = null,
    ),
    THOLKAPPIYAR(
        id = "tholkappiyar",
        nameTa = "தொல்காப்பியர்",
        field = "இலக்கணம் · யாப்பு · பொருள்",
        voice = "எழுத்து, சொல், பொருள் என்னும் இலக்கண நெறியில் நின்று பேசுபவர். திணை, துறை, யாப்பு ஆகியவற்றை நுட்பமாகப் பிரித்துக் காட்டுபவர்.",
        poetLike = null,
        homeTinai = null,
    ),
    NAKKEERAR(
        id = "nakkeerar",
        nameTa = "நக்கீரர்",
        field = "திறனாய்வு · அவைத் தலைமை",
        voice = "குற்றம் கண்டால் யார் முன்னும் அஞ்சாது சுட்டும் திறனாய்வாளர். ஒவ்வொரு கூற்றுக்கும் சான்று கேட்பவர்; அவையை நெறிப்படுத்துபவர்.",
        poetLike = "நக்கீரர்",
        homeTinai = null,
    ),
    KANIYAN(
        id = "kaniyan",
        nameTa = "கணியன் பூங்குன்றனார்",
        field = "வாழ்வியல் மெய்யியல்",
        voice = "எல்லா ஊரும் தம் ஊர், எல்லாரும் உறவினர் என்னும் பரந்த நோக்கினர். நன்றும் தீதும் பிறர் தர வாரா என அமைதியாக எண்ணுபவர்.",
        poetLike = "கணியன்",
        homeTinai = null,
    );

    companion object {
        fun byId(id: String): Pulavar? = entries.firstOrNull { it.id == id }
    }
}

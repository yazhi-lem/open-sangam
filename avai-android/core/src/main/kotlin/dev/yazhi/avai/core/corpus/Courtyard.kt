package dev.yazhi.avai.core.corpus

import dev.yazhi.avai.core.pulavar.Pulavar

/** The three halls of the அவை. */
enum class Hall(val key: String, val nameTa: String, val gloss: String) {
    AKAM("akam", "அகம்", "காதலும் உள்ளமும்"),
    PURAM("puram", "புறம்", "வாழ்வியலும் அறமும்"),
    MOZHI("mozhi", "மொழி", "தமிழும் யாப்பும்"),
}

/** A ready-made debate room. */
data class RoomPreset(val title: String, val hall: Hall, val seated: List<Pulavar>)

val ROOM_PRESETS: List<RoomPreset> = listOf(
    RoomPreset("பிரிவில் காதல் வலுக்குமா, தளருமா?", Hall.AKAM, listOf(Pulavar.KABILAR, Pulavar.NAKKEERAR, Pulavar.AVVAIYAR)),
    RoomPreset("இயற்கை உள்ளத்தைப் பேசுமா?", Hall.AKAM, listOf(Pulavar.KABILAR, Pulavar.THOLKAPPIYAR)),
    RoomPreset("செல்வமா, ஈகையா — எது பெருமை?", Hall.PURAM, listOf(Pulavar.AVVAIYAR, Pulavar.KANIYAN, Pulavar.NAKKEERAR)),
    RoomPreset("யாதும் ஊரே: இன்றைய உலகில் பொருந்துமா?", Hall.PURAM, listOf(Pulavar.KANIYAN, Pulavar.AVVAIYAR, Pulavar.KABILAR, Pulavar.NAKKEERAR)),
    RoomPreset("யாப்பு இன்றைய கவிதைக்குத் தேவையா?", Hall.MOZHI, listOf(Pulavar.THOLKAPPIYAR, Pulavar.NAKKEERAR, Pulavar.KABILAR)),
    RoomPreset("புதுச் சொற்களைத் தமிழ் எப்படி ஆக்க வேண்டும்?", Hall.MOZHI, listOf(Pulavar.THOLKAPPIYAR, Pulavar.AVVAIYAR)),
)

/** The courtyard's question for the day's artifact, by its திணை. */
fun reflectionPrompt(a: SangamArtifact): String = when (a.tinai) {
    "kurinji" -> "இப்பாடலில் இயற்கைக் காட்சி எந்த உள்ள உணர்வைச் சுமந்து வருகிறது? உங்கள் வாழ்வில் அத்தகைய ஒரு கணம் உண்டா?"
    "mullai" -> "காத்திருத்தலின் பொறுமையை இப்பாடல் எப்படிக் காட்டுகிறது? நீங்கள் எதற்காகக் காத்திருக்கிறீர்கள்?"
    "marutam" -> "ஊடல் உறவை வலுப்படுத்துமா, வலுவிழக்கச் செய்யுமா? இப்பாடல் என்ன சொல்கிறது?"
    "neytal" -> "இப்பாடலில் கடலும் கரையும் எந்த ஏக்கத்தைப் பேசுகின்றன?"
    "palai" -> "பிரிவும் பயணமும் ஒருவரை எப்படி மாற்றுகின்றன? இப்பாடலின் வழி எண்ணிப் பாருங்கள்."
    else -> when (a.work) {
        "thirukkural" -> "இக்குறள் சொல்லும் அறத்தை இன்று ஒரு செயலில் எப்படிக் கடைப்பிடிக்கலாம்?"
        "purananooru" -> "இப்பாடல் சொல்லும் வாழ்வியல் நோக்கு இன்றைய வாழ்வுக்குப் பொருந்துமா?"
        else -> "இப்பாடலில் உங்களை நின்று நிதானிக்கச் செய்த வரி எது? ஏன்?"
    }
}

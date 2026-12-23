package dev.yazhi.avai.app.ui

import dev.yazhi.avai.core.model.LocalReason
import dev.yazhi.avai.core.model.ModelError

/**
 * Every string the app itself shows, in one place, so the native Tamil review
 * can read the whole surface from one file. Unsigned: see avai-android/README.md.
 * Pulavar names, thinai cards and yaappu messages live in :core with the data
 * they describe.
 */
object Ta {
    const val APP = "அவை"
    const val TAB_MANDAPAM = "மண்டபம்"
    const val TAB_COURTYARD = "முற்றம்"
    const val TAB_ROOMS = "அவை அறைகள்"
    const val TAB_STUDIO = "பாடல் புனைவு"
    const val TAB_ARCHIVE = "ஓலைச்சுவடி"

    // முற்றம்
    const val TODAY = "இன்றைய சங்கப் பேழை"
    const val REFLECT_HINT = "உங்கள் சிந்தனையை எழுதுங்கள்…"
    const val SAVE_REFLECTION = "சிந்தனையைச் சேமி"
    const val SAVED = "சேமிக்கப்பட்டது"
    const val DEBATE_THIS = "அவையில் விவாதி"
    const val BOOKMARK = "விருப்பக் குறியிடு"
    const val UNBOOKMARK = "விருப்பக் குறியை நீக்கு"
    const val COUNCIL = "புலவர் குழுமம்"
    const val QUICK_TOPICS = "விரைவு விவாதத் தலைப்புகள்"
    const val URAI = "உரை"
    const val SHOW_URAI = "உரையைக் காட்டு"
    const val HIDE_URAI = "உரையை மறை"
    const val NO_POET = "புலவர் குறிப்பு இல்லை"
    const val LOADING_CORPUS = "சுவடிகளைத் திறக்கிறது…"

    // அவை அறைகள்
    const val NEW_ROOM = "புதிய விவாத அரங்கு"
    const val ROOM_TITLE_HINT = "விவாதப் பொருள்"
    const val CHOOSE_PULAVARS = "அவையில் அமர்வோர் (இரண்டு முதல் நான்கு)"
    const val CREATE = "அரங்கைத் தொடங்கு"
    const val CANCEL = "விலகு"
    const val READY_ROOMS = "தயார்நிலை அறைகள்"
    const val YOUR_ROOMS = "உங்கள் அரங்குகள்"
    const val MESSAGE_HINT = "உங்கள் கருத்தோ கேள்வியோ…"
    const val SEND = "அனுப்பு"
    const val NEXT_ROUND = "தொடர் சுற்று"
    const val ASK_ONLY = "இவரிடம் மட்டும் கேள்"
    const val YOU = "நீங்கள்"
    const val BACK = "பின்செல்"
    const val ROOM_EMPTY = "அவை கூடியுள்ளது. உங்கள் கருத்தை முன்வையுங்கள்; புலவர்கள் ஒருவர் பின் ஒருவராகப் பதிலுரைப்பர்."
    const val PICK_ROOM = "ஓர் அரங்கைத் தேர்ந்தெடுங்கள்"
    const val DELETE = "நீக்கு"
    fun speaking(name: String) = "$name உரைக்கிறார்…"

    // சான்று
    const val CITATION_MISSING = "சான்று கிடைக்கவில்லை"
    const val CITATION_MISSING_LONG = "இவ்வடையாளம் செயலியில் உள்ள சங்கத் தொகுப்பில் இல்லை. இது புனையப்பட்ட மேற்கோளாக இருக்கலாம்; நம்ப வேண்டா."
    const val SOURCE = "மூலம்: திறந்த சங்கம் தொகுப்பு"
    const val CLOSE = "மூடு"

    // பாடல் புனைவு
    const val COMPOSER = "திணைப் பாடல் ஆக்கம்"
    const val WORKBENCH = "யாப்பு & இலக்கண ஆய்வு"
    const val CHOOSE_THINAI = "திணையைத் தேர்ந்தெடுங்கள்"
    const val MUDHAL = "முதற்பொருள்"
    const val KARU = "கருப்பொருள்"
    const val URI = "உரிப்பொருள்"
    const val NILAM = "நிலம்"
    const val POZHUTHU = "பொழுது"
    const val FORM = "பா வடிவம்"
    const val FEELING_HINT = "உணர்வுக் கரு: எ.கா. மழைக்காலத்தில் வராத தலைவனுக்காகக் காத்திருத்தல்"
    const val COMPOSE = "பாடல் புனை"
    const val COMPOSING = "புனைகிறது…"
    const val PORUL = "பொருளுரை"
    const val SAVE_POEM = "பாடலைச் சேமி"
    const val SEND_TO_AUDIT = "யாப்பு ஆய்வுக்கு அனுப்பு"
    const val POEM_HINT = "உங்கள் பாடலை இங்கே எழுதுங்கள்; ஒவ்வோர் அடியும் புதிய வரியில்."
    const val MEASURE = "யாப்பு அளவிடு"
    const val ASK_PULAVARS = "புலவர் ஆய்வு கேள்"
    const val AUDITING = "தொல்காப்பியரும் நக்கீரரும் ஆய்கின்றனர்…"
    const val ASAI_SEER = "அசையும் சீரும்"
    const val THALAI = "தளை"
    const val ETUKAI = "எதுகை"
    const val MONAI = "மோனை"
    const val FORM_HOLDS = "வடிவ நெறி பிழையின்றி அமைந்துள்ளது."
    const val FAULTS = "வடிவ நெறிப் பிழைகள்"
    const val SUGGESTION = "திருத்தம்"
    const val GENERATED_NOTE = "இது மாதிரி புனைந்த புதிய பாடல்; சங்கப் பாடல் அன்று."
    const val METER_NOTE = "குற்றியலுகரம், அளபெடை முதலியவை இவ்வளவீட்டில் கழிக்கப்படவில்லை; ஒவ்வோர் எழுத்தும் எண்ணப்படுகிறது."
    const val NONE = "இல்லை"
    fun etukaiLines(a: Int, b: Int) = "$a–$b அடிகள்"
    fun lineN(n: Int) = "${n}ஆம் அடி"
    fun monaiWith(seers: List<Int>) = "முதற்சீருடன் ${seers.joinToString(", ")}ஆம் சீர்"

    // ஓலைச்சுவடி
    const val POEMS = "பாடல்கள்"
    const val REFLECTIONS = "சிந்தனைக் குறிப்புகள்"
    const val DEBATES = "கடந்த விவாதங்கள்"
    const val SHARE = "பகிர்"
    const val EMPTY_POEMS = "இன்னும் பாடல் எதுவும் சேமிக்கப்படவில்லை. பாடல் புனைவுப் பகுதியில் உங்கள் முதல் பாடலை எழுதுங்கள்."
    const val EMPTY_REFLECTIONS = "சிந்தனைக் குறிப்பு எதுவும் இல்லை. முற்றத்தில் இன்றைய பேழையைப் படித்து உங்கள் எண்ணத்தை எழுதுங்கள்."
    const val EMPTY_DEBATES = "இன்னும் விவாதம் எதுவும் இல்லை. அவை அறைகளில் ஒன்றில் நுழையுங்கள்."

    // மண்டபம்
    const val MANDAPAM = "அவை மண்டபம்"
    const val MANDAPAM_HINT = "நடுவில் உள்ள விளக்கைத் தொட்டால் அவை மேடைக்குச் செல்லலாம்; சுற்றியுள்ள திணை நிலங்களைத் தொட்டால் அந்நிலத்தில் பாடல் புனையலாம்."
    const val PEAK = "அவை மேடை"
    const val PEAK_HINT = "ஒரு புலவரின் இருக்கையைத் தொட்டு அவருடன் அவையைத் தொடங்குங்கள். நடு விளக்கு இன்றைய பாடலுக்கு அழைத்துச் செல்லும்."
    const val WHOLE_HALL = "முழு மண்டபம்"
    const val GROUNDS = "திணை நிலங்கள்"
    const val SEATS = "புலவர் இருக்கைகள்"
    const val LAMP = "குத்துவிளக்கு · இன்றைய பாடல்"
    const val CONVENE = "இவருடன் அவை கூட்டு"
    const val TOPIC_HINT = "எதைப் பற்றிப் பேசலாம்?"
    fun pillars(n: Int) = "$n தூண்கள் · மூன்று அடுக்குகள்"

    // சாதன அறிவு (கைப்பேசியிலேயே இயங்கும் மாதிரி)
    const val MODELS = "சாதன அறிவு"
    const val MODELS_INTRO = "புலவர்கள் இக்கைப்பேசியிலேயே இயங்கும் மொழி மாதிரி வழியே பேசுகின்றனர். நீங்கள் எழுதுவதும் அவர்கள் உரைப்பதும் கைப்பேசியை விட்டு வெளியேறுவதில்லை; இணைய இணைப்பு தேவையில்லை."
    const val NO_MODELS = "இன்னும் மாதிரிக் கோப்பு எதுவும் இல்லை. GGUF வடிவக் கோப்பைச் சேமிப்பகத்திலிருந்து சேர்க்கலாம், அல்லது கணினியிலிருந்து கீழ்க்காணும் கோப்புறைக்கு நகலெடுக்கலாம்."
    const val IMPORT = "மாதிரிக் கோப்பைச் சேர்"
    const val IMPORTING = "நகலெடுக்கிறது…"
    const val LOAD = "இயக்கு"
    const val UNLOAD = "நிறுத்து"
    const val ACTIVE = "இயங்குகிறது"
    const val LOADING = "நினைவகத்தில் ஏற்றுகிறது…"
    const val OFF = "மாதிரி இயங்கவில்லை"
    const val TOO_BIG = "இக்கைப்பேசியின் நினைவகத்துக்கு இம்மாதிரி பெரிது; இயக்கினால் செயலி நின்றுபோகலாம்."
    const val FOLDER = "கோப்புறை"
    const val NOT_GGUF = "இது GGUF மாதிரிக் கோப்பு அன்று."
    fun ram(gb: String) = "கைப்பேசி நினைவகம்: $gb GB"
    fun size(gb: String) = "$gb GB"
    fun onDevice(name: String) = "சாதனத்தில்: $name"

    // புகார் (Play AI-Generated Content policy)
    const val REPORT = "புகாரளி"
    const val REPORTING = "அனுப்புகிறது…"
    const val REPORT_TITLE = "இதைப் பற்றிப் புகாரளிக்க"
    const val REPORT_WHY = "என்ன குறை?"
    const val REASON_OFFENSIVE = "இழிவான அல்லது தகாத சொல்"
    const val REASON_FALSE = "தவறான கூற்று"
    const val REASON_CITATION = "சான்று பொருந்தவில்லை"
    const val REASON_OTHER = "வேறு காரணம்"
    const val REPORT_NOTE_HINT = "மேலும் சொல்ல விரும்பினால் (விருப்பம்)"
    const val REPORT_WHAT_GOES = "நீங்கள் புகாரளிக்கும் உரை, அது தோன்றிய பகுதி, அதைத் தந்த புலவர், அது சுட்டிய சான்றுகள், நீங்கள் தேர்ந்த காரணம், உங்கள் குறிப்பு, செயலியின் பதிப்பு, நேரம், ஒரு புகார் எண் ஆகியவை மட்டுமே யாழிக்குச் செல்லும். உங்கள் கேள்வியோ பெயரோ அனுப்பப்படாது."
    const val REPORT_SENT = "புகார் அனுப்பப்பட்டது. நன்றி."
    const val REPORT_QUEUED = "புகார் கைப்பேசியில் சேமிக்கப்பட்டது; இணைப்பு கிடைத்ததும் அனுப்பப்படும்."
    const val REPORT_NOT_CONFIGURED = "புகார் கைப்பேசியில் சேமிக்கப்பட்டது. இப்பதிப்பில் புகார் அனுப்பும் இணைப்பு இன்னும் அமைக்கப்படவில்லை; அது அமைந்த பதிப்பில் அனுப்பப்படும்."
    const val REPORT_FAILED = "புகாரைச் சேமிக்க இயலவில்லை. மீண்டும் முயலுங்கள்."
    fun noteCount(used: Int, max: Int) = "$used / $max"
    const val NOTE_CLIPPED = "ஒட்டிய உரை மிக நீளம்; வரம்பு வரை மட்டும் சேர்க்கப்பட்டது."

    // பிழை
    const val RETRY = "மீண்டும் முயற்சி"
    fun error(e: Throwable): String = when (e) {
        is ModelError.NotConfigured -> "புலவர் மாதிரி இன்னும் இயங்கவில்லை. மண்டபத்தின் «சாதன அறிவு» பகுதியில் ஒரு மாதிரியை இயக்குங்கள். அதுவரை பாடல்களைப் படிக்கலாம், யாப்பை அளவிடலாம்."
        is ModelError.LocalFailed -> when (e.reason) {
            LocalReason.LOAD_FAILED -> "மாதிரியை நினைவகத்தில் ஏற்ற முடியவில்லை. கோப்பு சிதைந்திருக்கலாம், அல்லது நினைவகம் போதாமல் இருக்கலாம்."
            LocalReason.PROMPT_TOO_LONG -> "இவ்வவையின் உரையாடல் மாதிரியின் நினைவு எல்லையைத் தாண்டிவிட்டது. புதிய அரங்கைத் தொடங்குங்கள்."
            LocalReason.DECODE_FAILED -> "மாதிரி இடையில் நின்றுவிட்டது. மீண்டும் முயலுங்கள்."
        }
        is ModelError.Network -> "இணையத் தொடர்பு கிடைக்கவில்லை. இணைப்பைச் சரிபார்த்து மீண்டும் முயலுங்கள்."
        is ModelError.Timeout -> "புலவர் மாதிரி விடையளிக்கத் தாமதமாகிறது. சற்றுக் கழித்து மீண்டும் முயலுங்கள்."
        is ModelError.Http -> "சேவையகம் பிழை தந்தது (நிலைக் குறி ${e.status})."
        is ModelError.BadReply -> "மாதிரியின் விடை எதிர்பார்த்த வடிவில் இல்லை. மீண்டும் முயலுங்கள்."
        else -> "எதிர்பாராத பிழை நேர்ந்தது. மீண்டும் முயலுங்கள்."
    }
}

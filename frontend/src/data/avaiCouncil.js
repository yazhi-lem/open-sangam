/**
 * avaiCouncil.js — the words and people of the சங்க அவை app (/avai).
 *
 * All the app's own copy lives here, in Tamil only (data from the backend,
 * such as a record id or a cite-as line, is shown as it comes). Keep it தனித்தமிழ்:
 * no Sanskrit or English loans in visible text. Check a word against
 * `data/knowledge/tani_tamil_lexicon.json` (open-sangam#183) before adding it.
 * All wording here is a draft for a native reviewer.
 *
 * Personas, prompts and backend workflows stay in `pulavars.js`; this file adds
 * only what the app shows: a short role, the emblem letter, and topics.
 */
import { STARTER_GROUPS } from './avaiStarters.generated.js'

import { POEM_TA_NAME } from './poemNames.js'

/** The convener and the four who speak in a discussion (DiscussionPulavar in the API). */
export const CONVENER_ID = 'nakkirar'
export const DISCUSSANT_IDS = ['avvaiyar', 'kapilar', 'paranar', 'tholkappiyar']
export const COUNCIL_IDS = [CONVENER_ID, ...DISCUSSANT_IDS]

/**
 * Each poet's bubble: the name, a two-word role and the first letter shown in
 * the emblem. No faces and no emoji: a letter in a bubble.
 */
export const COUNCIL = {
  nakkirar: { id: 'nakkirar', name: 'நக்கீரர்', letter: 'ந', role: 'அவைத் தலைவர்', hue: 'bronze' },
  avvaiyar: { id: 'avvaiyar', name: 'ஔவையார்', letter: 'ஔ', role: 'அறமும் வாழ்வும்', hue: 'antique' },
  kapilar: { id: 'kapilar', name: 'கபிலர்', letter: 'க', role: 'குறிஞ்சியும் இயற்கையும்', hue: 'metallic' },
  paranar: { id: 'paranar', name: 'பரணர்', letter: 'ப', role: 'வரலாறும் காட்சியும்', hue: 'deep' },
  tholkappiyar: { id: 'tholkappiyar', name: 'தொல்காப்பியர்', letter: 'தொ', role: 'இலக்கணமும் மரபும்', hue: 'gold' },
}

/** The poet for an id from the backend, or a neutral stand-in for an unknown one. */
export function councilMember(id) {
  return COUNCIL[id] || { id: id || 'avai', name: 'அவை', letter: 'அ', role: '', hue: 'bronze' }
}

/**
 * Suggested topics, grouped. Each is a full Tamil sentence that can go to
 * POST /avai/discuss as the topic or to POST /avai/ask as the question.
 * `poet` is who to ask when the reader picks "ask one poet": a poet with
 * their own poems on that tiṇai in the corpus (data/texts), or தொல்காப்பியர்
 * for a grammar question. Checked 2026-12-07 against the corpus `poet` field.
 */
export const TOPIC_GROUPS = [
  {
    id: 'akam',
    title: 'அகம்',
    hint: 'காதலும் பிரிவும்',
    topics: [
      { text: 'முல்லையில் காத்திருத்தல்: தலைவி எப்படி ஆற்றியிருக்கிறாள்?', poet: 'tholkappiyar' },
      { text: 'குறிஞ்சியில் களவுக் காதல்: இரவுக் குறியும் அதன் அச்சமும்', poet: 'kapilar' },
      { text: 'நெய்தலில் இரங்கல்: கடலும் கானலும் துயரைப் பேசுவது எப்படி?', poet: 'nakkirar' },
      { text: 'பாலையில் பிரிவு: வெம்மையும் வழியும் சொல்லும் பொருள்', poet: 'avvaiyar' },
      { text: 'மருதத்தில் ஊடல்: தலைவியின் சினம் எப்படி வெளிப்படுகிறது?', poet: 'paranar' },
    ],
  },
  {
    id: 'puram',
    title: 'புறம்',
    hint: 'உறவும் மானமும் புகழும் வாழ்க்கை நெறியும்',
    topics: [
      { text: 'நல்ல ஊர் எது? “எவ்வழி நல்லவர் ஆடவர்” — ஔவை சொல்லும் வாழ்க்கை நெறி', poet: 'avvaiyar' },
      { text: 'தன்மானம்: “எத்திசைச் செல்லினும் அத்திசைச் சோறே” — தலைநிமிர்ந்து வாழ்வது எப்படி?', poet: 'avvaiyar' },
      { text: 'கொடை: பாரியும் கபிலரும் — புலவர்க்கும் வள்ளலுக்கும் உள்ள உறவு', poet: 'kapilar' },
      { text: 'பதிற்றுப்பத்து: சேர மன்னரைக் கபிலரும் பரணரும் பாடிய முறை', poet: 'kapilar' },
      { text: 'போர்க்களமும் மறமும்: பரணர் பாடிய வெற்றியும் இழப்பும்', poet: 'paranar' },
    ],
  },
  {
    id: 'iyarkai',
    title: 'இயற்கை',
    hint: 'நிலமும் கருப்பொருளும்',
    topics: [
      { text: 'மழையும் அருவியும்: குறிஞ்சி மலையில் கார் காலம்', poet: 'kapilar' },
      { text: 'யானையும் வேங்கை மலரும்: குறிஞ்சிப் பாடல்களின் உள்ளுறை', poet: 'kapilar' },
      { text: 'நெல்லும் நீர்த்துறையும்: மருத நில மக்களின் வாழ்க்கை', poet: 'paranar' },
    ],
  },
  {
    id: 'ilakkanam',
    title: 'இலக்கணம்',
    hint: 'பொருளும் கூற்றும்',
    topics: [
      { text: 'முதல், கரு, உரி: ஒரு பாடலை எப்படிப் பிரித்துப் பார்ப்பது?', poet: 'tholkappiyar' },
      { text: 'தோழியின் கூற்று: அகப்பாடல்களில் அவள் ஆற்றும் பங்கு', poet: 'tholkappiyar' },
      { text: 'உள்ளுறையும் இறைச்சியும்: மறைத்துச் சொல்லும் நுட்பம்', poet: 'tholkappiyar' },
    ],
  },
  ...STARTER_GROUPS,
]

/** Stage headings for a discussion transcript (DiscussionStage in the API). */
export const STAGE_LABELS = {
  opening: 'தொடக்க உரை',
  challenge: 'மறுமொழிச் சுற்று',
  summary: 'நக்கீரர் தொகுப்புரை',
}

/** Why a turn was set aside (TurnRejection in the API), as the reader sees it. */
export const REJECTION_LABELS = {
  no_own_evidence: 'தம் பாடல்களில் சான்று கிட்டவில்லை',
  abstained: 'சான்று போதாமையால் விலகி நின்றார்',
  harness_rejected: 'முப்பால் நெறி இந்த உரையை ஏற்கவில்லை',
  not_own_poems: 'தம் பாடலைச் சான்றாகக் காட்டவில்லை',
  speaker_error: 'இம்முறை பேச இயலவில்லை',
}

/** Split `kurunthokai_40` (or `kurunthokai:40`) into work and number. */
function splitVerseId(verseId) {
  const parts = String(verseId).split(/[_:]/)
  const last = parts[parts.length - 1]
  // Corpus ids are zero-padded (natrinai_001) while the reader matches the
  // unpadded section number (1), so drop leading zeros.
  if (parts.length > 1 && /^\d+$/.test(last)) {
    return { work: parts.slice(0, -1).join('_'), num: last.replace(/^0+(?=\d)/, '') }
  }
  return { work: String(verseId), num: '' }
}

/** Tamil name and number for a verse id such as `kurunthokai_40`; an unknown work keeps its id. */
export function verseLabel(verseId) {
  if (!verseId) return ''
  const { work, num } = splitVerseId(verseId)
  const name = POEM_TA_NAME[work]
  if (!name) return String(verseId)
  return num ? `${name} ${num}` : name
}

/** Reader link for a verse id: `/book/<work>/<number>`. */
export function verseLink(verseId) {
  if (!verseId) return '/book'
  const { work, num } = splitVerseId(verseId)
  return num ? `/book/${work}/${num}` : `/book/${work}`
}

/**
 * A date as day.month.year in digits. Month names in Tamil use would be
 * English loans (டிசம்பர்) or a different calendar (மார்கழி), so digits.
 */
export function formatDate(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return String(iso).slice(0, 10)
  return `${d.getDate()}.${d.getMonth() + 1}.${d.getFullYear()}`
}

/** All visible app text. */
export const COPY = {
  appName: 'சங்க அவை',
  appShort: 'அவை',
  home: 'திறந்த சங்கம்',
  tabs: { home: 'முகப்பு', ask: 'கேள்', discuss: 'அவை', records: 'பதிவுகள்' },
  /** அகம் is the dark, inner room; புறம் the light, outer one. The pair is also the app's theme. */
  modes: {
    label: 'அகமா புறமா',
    agam: {
      name: 'அகம்',
      traits: 'இருள் · உள் · மறை · தன்னுள்',
      lead: 'அகம் உங்கள் உள்ளத்தைத் தாங்கும். தனிவாழ்விலும் காதலிலும் சங்க அகப்பாடல்கள் துணை நிற்கும்.',
      switchTo: 'அகத்துக்குச் செல்',
    },
    puram: {
      name: 'புறம்',
      traits: 'ஒளி · வெளி · பொது · ஊர்',
      lead: 'புறம் வெளியுலகின் அவை. உறவு, மானம், புகழ், வாழ்க்கைத் திறன் எல்லாம் சங்கப் பாடல்களிலிருந்து எடுத்து, அன்றாட வாழ்வுக்கு வழி காட்டும்.',
      switchTo: 'புறத்துக்குச் செல்',
    },
  },
  mandapam: {
    title: 'அவை மண்டபம்',
    motto: 'உணர்ந்து வாழ்',
    courtyard: 'எல்லா உரையாடலுக்கும் சொற்போருக்கும் ஒரு தமிழ் முற்றம்; சங்கப் பாடலும் புலவரும் சான்று.',
    sceneLabel:
      'மூன்று தட்டைப் படிநிலைகளில் முந்நூறு கல் தூண்கள் நிற்கும் அவை மண்டபம். உச்சித் தாமரை முடியின் மேல் ஒளிபுகும் குமிழி மிதக்கிறது. சுற்றிலும் ஐந்திணை நிலங்கள்.',
    enter: 'மண்டபத்துள் நுழை',
    back: 'முகப்புக்குத் திரும்பு',
    dragHint: 'இழுத்துச் சுற்றிப் பாருங்கள் · விசைகளால் நகரலாம்',
    pillars: 'முந்நூறு கல் தூண்கள்',
    views: {
      mandapam: 'மண்டபம்',
      peak: 'அவை உச்சி',
      gopuram: 'தாமரைக் கோபுரம்',
      world: 'உலகம்',
    },
    controls: {
      up: 'மேலே செல்',
      down: 'கீழே செல்',
      zoomIn: 'அருகே காண்',
      zoomOut: 'தொலைவில் காண்',
      orbit: 'சுழற்சி',
      lamps: 'விளக்கு',
      reset: 'தொடக்கக் காட்சி',
      close: 'மூடு',
    },
    interactive: {
      bubbleTitle: 'அவைக் குமிழி',
      bubbleNote: 'தாமரைக் கோபுரத்தின் மேல் மிதக்கும் ஒளிபுகும் குமிழி. அவை கூடும் இடத்தின் அடையாளம்.',
      lampTitle: 'குத்துவிளக்கு',
      lampOn: 'அவை விளக்குகள் எரிகின்றன',
      lampOff: 'அவை விளக்குகள் அணைந்துள்ளன',
      askPoet: 'இப்புலவரிடம் கேள்',
    },
  },
  /** சங்க நூலகம்: the pre-reads below the மண்டபம், one every three days (data/avaiPrereads.js). */
  library: {
    title: 'சங்க அறிவு நூலகம்',
    lead: 'மூன்று நாளுக்கு ஒரு முன்வாசிப்பு. அவைக்கு வருமுன் படித்து வாருங்கள்.',
    next: (date) => `அடுத்த முன்வாசிப்பு ${date} அன்று`,
    minutes: (n) => `${n} மணித்துளி வாசிப்பு`,
    all: 'எல்லா முன்வாசிப்புகளும்',
    empty: 'இன்னும் முன்வாசிப்பு இல்லை.',
    back: 'நூலகம்',
    verses: 'இதில் பேசப்படும் பாடல்கள்',
    discuss: 'இதைப் பற்றி அவையைக் கூட்டு',
    draft: 'வரைவு: தமிழ் மீள்பார்வைக்குக் காத்திருக்கிறது',
    notFound: 'இந்த முன்வாசிப்பு கிடைக்கவில்லை, அல்லது அதன் நாள் இன்னும் வரவில்லை.',
  },
  /** ஔவை உலகம்: the zones around the மண்டபம் (data/avaiWorld.js). */
  world: {
    title: 'ஔவை உலகம்',
    lead: 'மைய அவையைச் சுற்றி ஐந்திணை நிலங்களும் அக, புறக் கூடங்களும் தாமரை இதழ்களாக விரியும் உலகம்.',
    zonesTitle: 'உலகின் பகுதிகள்',
    showWorld: 'உலகை முழுதாகக் காண்',
    showMandapam: 'மண்டபத்தருகே செல்',
    zones: {
      centre: { name: 'மைய அவை', theme: 'நேரடிச் சொற்போர், பொது அவைகள்' },
      welcome: { name: 'வரவேற்புச் சோலை', theme: 'வழிகாட்டல், ஓய்வு, எல்லோர்க்கும் வழி' },
      marutham: { name: 'மருதம்', theme: 'வயலும் நீரும், ஊர் வாழ்வு, ஊடல்' },
      neithal: { name: 'நெய்தல்', theme: 'கடற்கரை, கலம், இரங்கல்' },
      puram: { name: 'புறக் கூடம்', theme: 'தலைமை, கொடை, போர், புகழ்' },
      palai: { name: 'பாலை', theme: 'வறண்ட வழி, பிரிதல், தாங்குதல்' },
      commons: { name: 'கற்றல் முற்றம்', theme: 'நூலகம், கற்றல், படைப்பு' },
      kurinji: { name: 'குறிஞ்சி', theme: 'மலை வழிகள், புணர்தல், மலைச் சூழல்' },
      agam: { name: 'அகக் கூடம்', theme: 'காதல், உணர்வு, உள்ளம்' },
      mullai: { name: 'முல்லை', theme: 'காடும் மேய்ச்சலும், இருத்தல், பொறுமை' },
    },
  },
  status: {
    checking: 'அவையின் நிலை பார்க்கப்படுகிறது',
    live: 'அவை கூடியுள்ளது',
    offline: 'அவை இப்போது கூடவில்லை',
  },
  onboarding: {
    steps: [
      {
        title: 'சங்க அவைக்கு வருக',
        body: 'நக்கீரர் தலைமையில் ஔவையார், கபிலர், பரணர், தொல்காப்பியர் கூடும் அவை இது. இங்குச் சொல்லப்படும் ஒவ்வொரு கருத்துக்கும் சங்கப் பாடலே சான்று.',
      },
      {
        title: 'புலவர்களை அறிந்துகொள்ளுங்கள்',
        body: 'ஒவ்வொருவரும் தம் பாடல்களிலிருந்தே பேசுவர். சான்று இல்லையேல் விலகி நிற்பர்; புனைந்து சொல்லார்.',
      },
      {
        title: 'எப்படித் தொடங்கலாம்?',
        body: 'மூன்று வழிகள் உண்டு. எதையும் எப்போதும் மாற்றிக்கொள்ளலாம்.',
      },
    ],
    paths: {
      ask: { title: 'ஒரு புலவரிடம் கேளுங்கள்', body: 'ஒரு வினா, ஒரு புலவர், சான்றுடன் விடை.' },
      discuss: {
        title: 'அவையைக் கூட்டுங்கள்',
        body: 'ஒரு தலைப்பை முன்வையுங்கள். புலவர்கள் தம்முள் உரையாடுவர், நக்கீரர் தொகுத்துரைப்பார்.',
      },
      records: {
        title: 'பதிவுகளைப் பாருங்கள்',
        body: 'ஒவ்வொரு அவையும் சான்றுகளுடன் சேமிக்கப்படும்; குறிப்பு எழுதலாம், பதிவிறக்கலாம்.',
      },
    },
    next: 'அடுத்து',
    back: 'பின்செல்',
    skip: 'நேராக அவைக்குச் செல்',
    stepOf: (n, total) => `படி ${n} / ${total}`,
  },
  /**
   * The 30-second அவை introduction shown before a first discussion
   * (components/avai/app/AvaiIntro.jsx). One entry per scene, in the order
   * of SCENE_IDS in components/avai/app/introTimeline.js.
   */
  intro: {
    label: 'அவை அறிமுகம்',
    scenes: [
      {
        title: 'தமிழ்',
        body: 'இரண்டாயிரம் ஆண்டுகளுக்கு மேலாக இடையறாது பேசப்பட்டும் எழுதப்பட்டும் வரும் மொழி.',
      },
      {
        title: 'சங்க காலம்',
        body: 'நூற்றுக்கணக்கான புலவர்கள் பாடிய ஈராயிரத்துக்கும் மேற்பட்ட பாடல்கள், எட்டுத்தொகையும் பத்துப்பாட்டுமாகத் தொகுக்கப்பட்டுள்ளன.',
        marks: ['எட்டுத்தொகை', 'பத்துப்பாட்டு'],
      },
      {
        title: 'அகமும் புறமும்',
        body: 'காதலும் பிரிவும் அகம்; கொடையும் போரும் புறம். அகப்பாடல்கள் ஐந்து திணை நிலங்களில் நிகழ்கின்றன.',
        marks: ['குறிஞ்சி', 'முல்லை', 'மருதம்', 'நெய்தல்', 'பாலை'],
      },
      {
        title: 'சங்க அவை',
        body: 'நக்கீரர் அவையைக் கூட்டுகிறார். ஔவையார், கபிலர், பரணர், தொல்காப்பியர் ஒரு தலைப்பைப் பற்றி உரையாடுகின்றனர்.',
      },
      {
        title: 'அவையின் நெறிகள்',
        body: '',
        rules: [
          'ஒவ்வொருவரும் தம் பாடல்களையே சான்றாகக் காட்டுவர்.',
          'சான்று இல்லையேல் விலகி நிற்பர்; புனைந்து சொல்லார்.',
          'ஒன்று முதல் மூன்று சுற்றுகள்: முதலில் தொடக்க உரை, பின் மறுமொழிகள்.',
          'தூய தமிழ்: பிறமொழிச் சொல் கலவாத உரை.',
        ],
      },
      {
        title: 'தொகுப்புரை',
        body: 'இறுதியில் நக்கீரர், அவையில் காட்டிய பாடல்களை மட்டுமே கொண்டு தொகுத்துரைப்பார். ஒவ்வொரு அவையும் சான்றுகளுடன் பதிவாகும்.',
      },
    ],
    skip: 'தவிர்',
    pause: 'நிறுத்து',
    play: 'தொடர்',
    prev: 'முந்தைய காட்சி',
    next: 'அடுத்த காட்சி',
    replay: 'மீண்டும் காண்',
    start: 'அவையைத் தொடங்கு',
    sceneOf: (n, total) => `காட்சி ${n} / ${total}`,
    open: 'அவை அறிமுகத்தைக் காண்',
  },
  homeView: {
    greeting: 'இன்று எதைப் பற்றிப் பேசலாம்?',
    lead: 'ஒரு தலைப்பைத் தொடுங்கள், அல்லது உங்கள் சொற்களில் எழுதுங்கள்.',
    council: 'அவையோர்',
    topics: 'தலைப்புகள்',
    askOne: 'புலவரிடம் கேள்',
    convene: 'அவையைக் கூட்டு',
    recent: 'அண்மைப் பதிவுகள்',
    allRecords: 'எல்லாப் பதிவுகளும்',
    guide: 'வழிகாட்டியை மீண்டும் காண்',
  },
  ask: {
    title: 'புலவரிடம் கேள்',
    choose: 'யாரிடம் கேட்கலாம்?',
    placeholder: 'உங்கள் வினாவை எழுதுங்கள்…',
    send: 'வினவு',
    thinking: (name) => `${name} சான்று தேடுகிறார்…`,
    empty: (name) => `${name} உங்கள் வினாவுக்குக் காத்திருக்கிறார்.`,
    tryThese: 'இவற்றில் ஒன்றைக் கேட்கலாம்',
    abstained: 'சான்று போதாமையால் விடை தவிர்க்கப்பட்டது',
    cited: 'சான்றுகள்',
    newThread: 'புதிய உரையாடல்',
    toRecord: 'பதிவாகக் காண்',
    offline: 'அவை இப்போது விடையளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவுங்கள்.',
  },
  discuss: {
    title: 'அவையைக் கூட்டு',
    lead: 'ஒரு தலைப்பை முன்வையுங்கள். புலவர்கள் தம் பாடல்களைச் சான்றாகக் காட்டி உரையாடுவர்.',
    placeholder: 'அவை முன் வைக்கும் தலைப்பு…',
    rounds: 'சுற்றுகள்',
    roundsHint: ['தொடக்க உரை மட்டும்', 'ஒரு மறுமொழிச் சுற்று', 'இரண்டு மறுமொழிச் சுற்றுகள்'],
    members: 'அவையோர்',
    membersHint: 'குறைந்தது இருவர் வேண்டும்',
    start: 'அவையைக் கூட்டு',
    convening: 'நக்கீரர் அவையைக் கூட்டுகிறார்…',
    patience: 'ஒவ்வொரு புலவரும் தம் பாடல்களில் சான்று தேடுகிறார். இது ஓரிரு மணித்துளிகள் ஆகலாம்.',
    notOpen: 'அவை கூடும் முறை இன்னும் இங்குத் திறக்கப்படவில்லை. அதுவரை ஒரு புலவரிடம் கேட்கலாம்.',
    failed: 'அவை கூட இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் முயலுங்கள்.',
    allSilent: 'எந்தப் புலவரும் சான்றுடன் பேச இயலவில்லை. தலைப்பை வேறு சொற்களில் முன்வையுங்கள்.',
    setAside: 'ஒதுக்கப்பட்டது',
    respondsTo: (name) => `${name} உரைக்கு மறுமொழி`,
    round: (n) => `சுற்று ${n}`,
    citedAll: 'அவையில் காட்டிய பாடல்கள்',
    again: 'புதிய தலைப்பு',
    saved: 'இந்த அவை பதிவுகளில் சேமிக்கப்பட்டது',
    openRecord: 'பதிவைத் திற',
  },
  /**
   * The ஓலைச் சுவடி made when an அவை closes (components/avai/app/OlaiSuvadi.jsx):
   * the session's gist on palm leaves, shown on the page and saved as an image.
   */
  suvadi: {
    title: 'ஓலைச் சுவடி',
    lead: 'அவை நிறைவுற்றது. அதன் சுருக்கம் இதோ ஓலைச் சுவடியாக: ஒவ்வொரு புலவரின் இறுதி உரையும் தொகுப்புரையும் சான்றுப் பாடல்களும்.',
    leaves: (n) => (n === 1 ? `${n} ஏடு கொண்ட சுவடி` : `${n} ஏடுகள் கொண்ட சுவடி`),
    question: 'வினா',
    silent: 'சான்றுடன் பேச இயலாமையால் விலகி நின்றார்.',
    colophon: 'சங்கப் பாடல்களைச் சான்றாகக் கொண்டு, செயற்கை நுண்ணறிவுப் புலவர்கள் உரைத்தவை இவை. ஆய்வுக்கு மூலப் பாடலைப் படித்து உறுதிசெய்க.',
    download: 'சுவடியைப் படமாகப் பதிவிறக்கு',
    share: 'சுவடியைப் பகிர்',
    drawing: 'சுவடி எழுதப்படுகிறது…',
    failed: 'சுவடியைப் படமாக்க இயலவில்லை. மீண்டும் முயலுங்கள்.',
  },
  records: {
    title: 'பதிவுகள்',
    lead: 'ஒவ்வொரு வினாவும் அவையும் சான்றுகளுடன் இங்குச் சேரும்.',
    empty: 'இன்னும் பதிவு இல்லை. ஒரு வினா கேளுங்கள் அல்லது அவையைக் கூட்டுங்கள்.',
    kindAsk: 'வினா',
    kindDiscuss: 'அவை',
    local: 'பதிவுகள் இந்தக் கருவியிலேயே சேமிக்கப்படுகின்றன.',
    turns: (n) => (n === 1 ? `${n} உரை` : `${n} உரைகள்`),
    verses: (n) => (n === 1 ? `${n} பாடல்` : `${n} பாடல்கள்`),
    download: 'பதிவிறக்கு',
    formats: { markdown: 'எழுத்து (.md)', json: 'தரவு (.json)', bibtex: 'நூற்பட்டியல் (.bib)' },
    citeAs: 'இப்படிச் சுட்டுக',
    copy: 'படியெடு',
    copied: 'படியெடுத்தாயிற்று',
    notes: 'குறிப்புகள்',
    noNotes: 'இன்னும் குறிப்பு இல்லை.',
    notePlaceholder: 'உங்கள் குறிப்பு…',
    noteAuthor: 'உங்கள் பெயர் (விருப்பம்)',
    noteVerse: 'எந்தப் பாடல் பற்றி? (விருப்பம்)',
    addNote: 'குறிப்பைச் சேர்',
    noteFailed: 'குறிப்பைச் சேர்க்க இயலவில்லை.',
    noServerCopy: 'அவையின் நிலையான பதிவு இன்னும் கிடைக்கவில்லை. இந்தக் கருவியில் சேமித்த படியைக் காட்டுகிறோம்.',
    remove: 'இந்தக் கருவியிலிருந்து நீக்கு',
    back: 'பதிவுகள்',
    question: 'வினா',
    answer: 'விடை',
    notFound: 'இந்தப் பதிவு கிடைக்கவில்லை.',
  },
}

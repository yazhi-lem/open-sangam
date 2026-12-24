/**
 * pulavars.js — display-only extras for the Sangam Avai poets.
 *
 * The roster is NOT here. Which poets exist, their canonical names and their
 * workflows come from `GET /avai/capabilities` (agents/avai/health.py), merged
 * onto these extras by `data/pulavarRoster.js`. This file only carries what a
 * backend has no business owning: an emblem, a palette, presentation copy and
 * starter prompts. An id missing from this map still renders — the merge fills
 * neutral defaults — and an entry here that the backend does not serve is never
 * shown.
 *
 * `nameTa` / `nameEn` are fallbacks for the offline display roster only; the
 * backend's `tamil_name` / `english_name` always win when capabilities load.
 */
import { AVAI_MARK_BRONZE } from './avaiBrand.js'


/** Presentation extras, keyed by poet id. Not a roster: see the module doc. */
export const PULAVAR_DISPLAY = {
  nakkirar: {
    nameTa: 'நக்கீரர்',
    nameEn: 'Nakkirar',
    titleTa: 'தலைமைப் புலவர் & சங்கத் தலைவர்',
    titleEn: 'Chief Critic & Convener',
    roleTa: 'தலைமைக் கழகம் • நெறிப்படுத்தல்',
    roleEn: 'Assembly Moderator & Literary Judge',
    bioTa: 'மதுரைத் தமிழ்ச் சங்கத்தின் முதன்மைப் புலவர்; வழுவாத இலக்கிய விவாதங்களுக்கும் இறையனார் களவியல் உரைக்கும் புகழ்பெற்றவர்.',
    bioEn: 'The fierce convener of the Madurai Tamil Sangam, renowned for uncompromising literary critique and debate.',
    avatarEmoji: '👑',
    imageUrl: '/brand/avai/avatars/nakkirar.png',
    tinai: 'அனைத்துத் திணைகள்',
    tinaiEn: 'All 5 Tiṇai',
    tag: 'தலைமை • Convener',
    accentColor: '#d97706',
    borderLight: 'border-amber-500/30',
    bgLight: 'bg-amber-500/10',
    suggestedPrompts: [
      {
        ta: 'சங்க இலக்கியத்தின் கட்டமைப்பு மற்றும் எட்டுத்தொகை, பத்துப்பாட்டு சிறப்புகள் யாவை?',
        en: 'What are the structure and features of Ettuthokai and Pattuppattu?',
      },
      {
        ta: 'இறையனார் அகப்பொருள் உரையும் சங்க அவையின் விவாத மரபுகளும் பற்றி கூறுக.',
        en: 'Explain the Iraiyanar Akapporul commentary and debate traditions.',
      },
      {
        ta: 'புலவர்களின் பாடல்களில் அமைந்த நயங்களையும் திறனாய்வு முறைகளையும் விளக்குக.',
        en: 'Explain the aesthetic evaluation and poetic critique of Sangam verse.',
      },
    ],
  },
  avvaiyar: {
    nameTa: 'ஔவையார்',
    nameEn: 'Avvaiyar',
    titleTa: 'தத்துவ & வாழ்வியல் புலவர்',
    titleEn: 'Sage & Ethical Philosopher',
    roleTa: 'வினா-விடை • இலக்கிய விளக்கம்',
    roleEn: 'Q&A, Tiṇai Wisdom & Verse Commentary',
    bioTa: 'சங்க காலத்தின் பெருமதிப்புக்குரிய மூதாட்டி; அதியமானின் உற்ற தோழி; புறவாழ்வின் வீரத்தையும் அகவாழ்வின் அன்பையும் தத்துவமாய் உணர்த்தியவர்.',
    bioEn: 'Venerable elder poetess of classical Tamil, confidante of king Athiyaman, master of ethics, philosophy, and tiṇai poetry.',
    avatarEmoji: '👵',
    imageUrl: '/brand/avai/avatars/avvaiyar.png',
    tinai: 'புறம் & அறம்',
    tinaiEn: 'Puram & Ethics',
    tag: 'வினா-விடை • Q&A',
    accentColor: '#059669',
    borderLight: 'border-emerald-500/30',
    bgLight: 'bg-emerald-500/10',
    suggestedPrompts: [
      {
        ta: 'குறுந்தொகை 40 (செம்புலப் பெயல் நீர் போல) பாடலின் மெய்ப்பொருளை விளக்குக.',
        en: 'Explain the deep meaning of Kurunthokai 40 (Red earth and pouring rain).',
      },
      {
        ta: 'புறநானூறு 192 (யாதும் ஊரே யாவரும் கேளிர்) பாடலின் தத்துவ நோக்கு என்ன?',
        en: 'What is the universal philosophy behind Purananooru 192?',
      },
      {
        ta: 'அதியமானுக்கு நெல்லிக்கனி அளித்த வரலாற்றுப் பின்னணியையும் நட்பையும் கூறுக.',
        en: 'Narrate the history of Athiyaman giving the rare gooseberry to Avvaiyar.',
      },
    ],
  },
  kapilar: {
    nameTa: 'கபிலர்',
    nameEn: 'Kapilar',
    titleTa: 'குறிஞ்சிக் கோ & பாடல் தேடல்',
    titleEn: 'Master of Kurinji & Nature Retrieval',
    roleTa: 'இயற்கை • பாடல் தேடல்',
    roleEn: 'Ecosystems, Mountain Imagery & Verse Retrieval',
    bioTa: 'சங்கத் தொகுப்பில் மிக அதிகப் பாடல்களை இயற்றிய இயற்கைக் கவிஞர்; பாரியின் ஆருயிர் நண்பர்; குறிஞ்சி நிலத்தின் பேரழகை வடித்தவர்.',
    bioEn: 'Supreme nature poet of Sangam Tamil, composer of the most verses in the corpus, intimate friend of patron-king Pari.',
    avatarEmoji: '🏔️',
    imageUrl: '/brand/avai/avatars/kapilar.png',
    tinai: 'குறிஞ்சி & முல்லை',
    tinaiEn: 'Kurinji (Mountain) & Mullai',
    tag: 'பாடல் தேடல் • Discovery',
    accentColor: '#2563eb',
    borderLight: 'border-blue-500/30',
    bgLight: 'bg-blue-500/10',
    suggestedPrompts: [
      {
        ta: 'குறிஞ்சி நில மலர்கள் மற்றும் அருவிகளை விவரிக்கும் பாடல்களைத் தேடித் தருக.',
        en: 'Find verses celebrating Kurinji flowers, waterfalls, and mountain peaks.',
      },
      {
        ta: 'மழையையும் மேகங்களையும் கார் காலத்தையும் வருணிக்கும் முல்லைப் பாடல்கள் எவை?',
        en: 'Which Mullai verses depict the monsoon rains, waiting, and clouds?',
      },
      {
        ta: 'வேங்கை மலரும் யானையும் இடம்பெறும் உள்ளுறைப் பாடல்களைத் தொகுத்துக் கூறுக.',
        en: 'Retrieve metaphor-rich verses featuring Vengai blossoms and elephants.',
      },
    ],
  },
  tholkappiyar: {
    nameTa: 'தொல்காப்பியர்',
    nameEn: 'Tholkappiyar',
    titleTa: 'பேரிலக்கண ஆசிரியர் & ஆய்வாளர்',
    titleEn: 'Master Grammarian & Structural Analyst',
    roleTa: 'இலக்கணம் • சூழல் ஆய்வு',
    roleEn: 'Scenario Extraction (Muthal/Karu/Uri)',
    bioTa: 'தொல்காப்பியத்தை இயற்றிய பேரறிஞர்; தமிழ் இலக்கணத்தின் தந்தை; அகப்பொருள் மற்றும் புறப்பொருள் நாடகக் கட்டமைப்பை வரையறுத்தவர்.',
    bioEn: 'The father of Tamil grammar and poetics; codifier of Muthal-Karu-Uri porul framework and dramatic conventions.',
    avatarEmoji: '📜',
    imageUrl: '/brand/avai/avatars/tholkappiyar.png',
    tinai: 'இலக்கண மரபுகள்',
    tinaiEn: 'Grammar & Poetics',
    tag: 'சூழல் ஆய்வு • Structure',
    accentColor: '#7c3aed',
    borderLight: 'border-purple-500/30',
    bgLight: 'bg-purple-500/10',
    suggestedPrompts: [
      {
        ta: 'நற்றிணை 1 ஆம் பாடலின் முதல், கரு, உரிப் பொருள் கட்டமைப்பை பிரித்தாய்க.',
        en: 'Extract the Muthal, Karu, and Uri-porul structure of Natrinai 1.',
      },
      {
        ta: 'தலைவி, தலைவன் மற்றும் தோழியின் கூற்றுகளுக்கான இலக்கண விதிகள் யாவை?',
        en: 'What are the grammatical rules for speeches by Hero, Heroine, and Friend?',
      },
      {
        ta: 'ஐந்திணைகளுக்கும் உரிய உரிப்பொருள்களையும் அவற்றின் உள்ளுறை இறைச்சியையும் விளக்குக.',
        en: 'Explain Uri-porul and covert metaphors across the five tiṇai landscapes.',
      },
    ],
  },
  paranar: {
    nameTa: 'பரணர்',
    nameEn: 'Paranar',
    titleTa: 'வரலாற்றுச் சித்தர் & காட்சி வடிவாளர்',
    titleEn: 'Visualizer & Historical Imagery',
    roleTa: 'காட்சி உருவாக்கம் • வரலாற்றுப் பதிவுகள்',
    roleEn: 'Visual Prompting & Historical Scene Generation',
    bioTa: 'கபிலரின் சமகாலத்தவர்; அரசர்களின் போர்களையும் வரலாற்று நிகழ்வுகளையும் நுட்பமான காட்சிக் காட்சிகளாகப் பாடுவதில் நிகரற்றவர்.',
    bioEn: 'Contemporary of Kapilar, master of vivid historical accounts, cinematic landscapes, and poetic scene recreation.',
    avatarEmoji: '🎨',
    imageUrl: '/brand/avai/avatars/paranar.png',
    tinai: 'வரலாறு / காட்சி',
    tinaiEn: 'Historical Imagery & Seashore',
    tag: 'காட்சி • Visualizer',
    accentColor: '#db2777',
    borderLight: 'border-pink-500/30',
    bgLight: 'bg-pink-500/10',
    suggestedPrompts: [
      {
        ta: 'நெய்தல் நிலத்துக் கடற்கரையும் அந்திமாலையும் கொண்ட ஒரு காட்சியமைப்பை வரைக.',
        en: 'Visualize the evening seashore scene of Neythal with crashing waves.',
      },
      {
        ta: 'பாலை நிலத்தின் கடும் வெப்பமும் மான்களும் உலவும் காட்சியைச் சித்தரிக்கவும்.',
        en: 'Paint a vivid scene of the shimmering heat and mirages in Palai.',
      },
      {
        ta: 'சங்க காலத் துறைமுகத்தில் மரக்கலங்கள் வரும் காட்சியை விவரித்து உருவாக்குக.',
        en: 'Visualize an ancient Tamil harbor alive with merchant vessels.',
      },
    ],
  },
}

/**
 * The அவை mode, not a poet: sending no pulavar lets the backend's
 * classify_message pick one. Kept apart so it can never be merged into the
 * poet roster.
 */
export const ASSEMBLY_ID = 'swarm'

export const ASSEMBLY_DISPLAY = {
  swarm: {
    nameTa: 'சங்க அவை',
    nameEn: 'Sangam Avai Swarm',
    titleTa: 'ஒருங்கிணைந்த புலவர் பேரவை',
    titleEn: 'Full Council Multi-Agent Mesh',
    roleTa: 'ஒருங்கிணைப்பு • பல புலவர் விவாதம்',
    roleEn: 'Multi-Poet Swarm Collaboration',
    bioTa: 'நக்கீரர் தலைமை தாங்க, ஔவையார், கபிலர், தொல்காப்பியர், பரணர் ஆகியோர் இணைந்து ஒருமித்து பதிலளிக்கும் முழுச் சங்க அவை.',
    bioEn: 'The interconnected council where Nakkirar coordinates Avvaiyar, Kapilar, Tholkappiyar, and Paranar dynamically.',
    avatarEmoji: '🏛️',
    imageUrl: AVAI_MARK_BRONZE,
    tinai: 'முழுச் சங்கம்',
    tinaiEn: 'Entire Sangam Corpus',
    tag: 'முழுப் பேரவை • Swarm',
    accentColor: '#ea580c',
    borderLight: 'border-orange-500/30',
    bgLight: 'bg-orange-500/10',
    suggestedPrompts: [
      {
        ta: 'முல்லைத் திணையின் காதலும் காத்திருத்தலும் — இலக்கணம், பாடல், காட்சி மூன்றையும் விளக்குங்கள்.',
        en: 'Synthesize Mullai poetics: grammatical rules, verse examples, and visual scene.',
      },
      {
        ta: 'கபிலரும் பரணரும் இணைந்து பாடிய பாணியின் சிறப்புகளை ஒப்பிட்டு விளக்குக.',
        en: 'Compare and synthesize the collaborative poetics of Kapilar and Paranar.',
      },
      {
        ta: 'சங்க காலத்தில் மன்னர்களும் புலவர்களும் ஆற்றிய கொடை மரபை அவையில் விவாதிக்கவும்.',
        en: 'Convene the assembly to discuss the patronage and generosity of Sangam kings.',
      },
    ],
  },
}

export const TINAI_FILTER_OPTIONS = [
  { id: '', labelTa: 'அனைத்துத் திணைகள்', labelEn: 'All Tiṇai' },
  { id: 'kurinji', labelTa: 'குறிஞ்சி', labelEn: 'Kurinji (Mountain)' },
  { id: 'mullai', labelTa: 'முல்லை', labelEn: 'Mullai (Forest)' },
  { id: 'marutham', labelTa: 'மருதம்', labelEn: 'Marutham (Pastoral)' },
  { id: 'neythal', labelTa: 'நெய்தல்', labelEn: 'Neythal (Seashore)' },
  { id: 'palai', labelTa: 'பாலை', labelEn: 'Palai (Desert)' },
]

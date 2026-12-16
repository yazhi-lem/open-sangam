// Content for the "Language of Sangam" showcase (Home + World overview).
// Dates follow mainstream epigraphy (Mahadevan, *Early Tamil Epigraphy*, 2003/2014);
// etymologies flagged `proposed` are widely cited but debated.

// Tamil-Brahmi (தமிழி) glyphs use the Unicode Brahmi block, incl. the
// Tamil-specific letters ḻa (𑀵), ṟa (𑀶), ṉa (𑀷).
export const SCRIPT_LETTERS = [
  { brahmi: '𑀅', tamil: 'அ', roman: 'a' },
  { brahmi: '𑀆', tamil: 'ஆ', roman: 'ā' },
  { brahmi: '𑀇', tamil: 'இ', roman: 'i' },
  { brahmi: '𑀉', tamil: 'உ', roman: 'u' },
  { brahmi: '𑀏', tamil: 'எ', roman: 'e' },
  { brahmi: '𑀓', tamil: 'க', roman: 'ka' },
  { brahmi: '𑀗', tamil: 'ங', roman: 'ṅa' },
  { brahmi: '𑀘', tamil: 'ச', roman: 'ca' },
  { brahmi: '𑀜', tamil: 'ஞ', roman: 'ña' },
  { brahmi: '𑀝', tamil: 'ட', roman: 'ṭa' },
  { brahmi: '𑀡', tamil: 'ண', roman: 'ṇa' },
  { brahmi: '𑀢', tamil: 'த', roman: 'ta' },
  { brahmi: '𑀦', tamil: 'ந', roman: 'na' },
  { brahmi: '𑀧', tamil: 'ப', roman: 'pa' },
  { brahmi: '𑀫', tamil: 'ம', roman: 'ma' },
  { brahmi: '𑀬', tamil: 'ய', roman: 'ya' },
  { brahmi: '𑀭', tamil: 'ர', roman: 'ra' },
  { brahmi: '𑀮', tamil: 'ல', roman: 'la' },
  { brahmi: '𑀯', tamil: 'வ', roman: 'va' },
  { brahmi: '𑀵', tamil: 'ழ', roman: 'ḻa', tamilOnly: true },
  { brahmi: '𑀴', tamil: 'ள', roman: 'ḷa' },
  { brahmi: '𑀶', tamil: 'ற', roman: 'ṟa', tamilOnly: true },
  { brahmi: '𑀷', tamil: 'ன', roman: 'ṉa', tamilOnly: true },
]

export const SCRIPT_TIMELINE = [
  { id: 'brahmi', ta: 'தமிழி', en: 'Tamil-Brahmi', era: 'c. 5th–3rd c. BCE → 3rd c. CE', note: { ta: 'குகைக் கல்வெட்டுகள், மட்பாண்டக் கீறல்கள்; சங்கப் பாடல்களின் காலம்.', en: 'Cave-bed inscriptions and pottery graffiti — the age of the Sangam poems.' } },
  { id: 'vatteluttu', ta: 'வட்டெழுத்து', en: 'Vaṭṭeḻuttu', era: 'c. 4th–11th c. CE', note: { ta: 'தமிழியிலிருந்து வளர்ந்த வட்ட வடிவ எழுத்து; நடுகற்களில் பரவலாக.', en: 'Rounded cursive descendant of Tamil-Brahmi; common on hero stones.' } },
  { id: 'pallava', ta: 'பல்லவ-தமிழ்', en: 'Pallava–Tamil', era: 'c. 7th–12th c. CE', note: { ta: 'பல்லவ/சோழ செப்பேடுகள்; இன்றைய தமிழ் எழுத்தின் நேரடி முன்னோடி.', en: 'Pallava & Chola copper plates; direct ancestor of today’s letters.' } },
  { id: 'modern', ta: 'இன்றைய தமிழ்', en: 'Modern Tamil', era: '16th c. → today', note: { ta: 'அச்சு (1578 முதல்) மற்றும் 1978 எழுத்துச் சீர்திருத்தம்.', en: 'Shaped by print (from 1578) and the 1978 script reform.' } },
]

export const INSCRIPTIONS = [
  { id: 'mangulam', ta: 'மாங்குளம்', en: 'Mangulam', place: { ta: 'மதுரை', en: 'near Madurai' }, era: 'c. 2nd c. BCE', note: { ta: 'பாண்டியன் நெடுஞ்செழியன் பெயரைக் குறிக்கும் சமணப் படுக்கைக் கல்வெட்டு.', en: 'Jain cave-bed grant naming the Pandya Neṭuñceḻiyaṉ.' } },
  { id: 'pugalur', ta: 'புகளூர்', en: 'Pugalur', place: { ta: 'கரூர்', en: 'Karur' }, era: 'c. 1st–2nd c. CE', note: { ta: 'மூன்று தலைமுறை சேர மன்னர்களைக் குறிப்பது — பதிற்றுப்பத்துடன் ஒத்துப்போகிறது.', en: 'Names three generations of Chera kings, echoing the Patiṟṟuppattu.' } },
  { id: 'keezhadi', ta: 'கீழடி', en: 'Keezhadi', place: { ta: 'சிவகங்கை', en: 'Sivaganga' }, era: { ta: 'கி.மு. 6–3 நூ. (விவாதத்தில்)', en: 'c. 6th–3rd c. BCE (dates debated)' }, note: { ta: 'பானை ஓடுகளில் தனிப்பெயர்கள் — நகர்ப்புற எழுத்தறிவுக்குச் சான்று.', en: 'Personal names on potsherds — evidence of everyday urban literacy.' } },
  { id: 'berenike', ta: 'பெரெனிகே', en: 'Berenike', place: { ta: 'எகிப்து', en: 'Red Sea, Egypt' }, era: 'c. 1st c. CE', note: { ta: '“கொற்றபூமான்” என்ற தமிழிப் பெயர் பொறித்த சாடி — கடல் வணிகச் சான்று.', en: 'Jar inscribed “koṟapūmāṉ” in Tamil-Brahmi — proof of Indian Ocean trade.' } },
]

// Sangam vocabulary — words that are rare or shifted in meaning today.
export const OLD_WORDS = [
  { word: 'கேளிர்', roman: 'kēḷir', en: 'kinsfolk', src: 'புறம் 192', weight: 5 },
  { word: 'அலர்', roman: 'alar', en: 'village gossip about lovers', src: 'அகம்', weight: 4 },
  { word: 'யாணர்', roman: 'yāṇar', en: 'fresh abundance', src: 'பதிற்று.', weight: 3 },
  { word: 'தோழி', roman: 'tōḻi', en: 'heroine’s confidante', src: 'அகம்', weight: 5 },
  { word: 'நாடன்', roman: 'nāṭaṉ', en: 'man of the hills (kuṟiñci)', src: 'குறுந்.', weight: 3 },
  { word: 'சேர்ப்பன்', roman: 'cērppaṉ', en: 'lord of the shore (neytal)', src: 'நற்.', weight: 3 },
  { word: 'ஊரன்', roman: 'ūraṉ', en: 'man of the riverine town (marutam)', src: 'ஐங்.', weight: 3 },
  { word: 'முந்நீர்', roman: 'munnīr', en: 'the ocean (“three waters”)', src: 'புறம்', weight: 2 },
  { word: 'இறைச்சி', roman: 'iṟaicci', en: 'implied meaning carried by nature imagery', src: 'தொல்.', weight: 4 },
  { word: 'உள்ளுறை', roman: 'uḷḷuṟai', en: 'hidden metaphor', src: 'தொல்.', weight: 4 },
  { word: 'கடும்பு', roman: 'kaṭumpu', en: 'family, retinue', src: 'புறம்', weight: 2 },
  { word: 'பாணர்', roman: 'pāṇar', en: 'travelling bards', src: 'ஆற்றுப்படை', weight: 4 },
]

// Languages in contact with Sangam Tamil.
export const CONTACT_LANGUAGES = [
  {
    id: 'prakrit', ta: 'பிராகிருதம்', en: 'Prakrit', color: '#b45309',
    note: { ta: 'சமண/பௌத்த துறவிகளின் மொழி; தமிழிக் கல்வெட்டுகளில் சில சொற்கள்.', en: 'Language of Jain & Buddhist monks; loanwords appear in Tamil-Brahmi grants.' },
    examples: [{ a: 'dhamma', b: 'தம்மம்', gloss: 'dharma' }],
  },
  {
    id: 'sanskrit', ta: 'வடமொழி', en: 'Sanskrit', color: '#7c3aed',
    note: { ta: 'தொல்காப்பியம் “வடசொல்” தமிழ் ஒலிக்கேற்பத் திரிய வேண்டும் என விதிக்கிறது.', en: 'Tolkāppiyam rules that vaṭacol (northern words) be reshaped to Tamil sounds.' },
    examples: [{ a: 'kamala', b: 'கமலம்', gloss: 'lotus' }],
  },
  {
    id: 'greek', ta: 'யவனம் (கிரேக்கம்/இலத்தீன்)', en: 'Greek & Latin', color: '#0d9488',
    note: { ta: 'அகம் 149: யவனர் கலங்கள் பொன் கொணர்ந்து முசிறியில் மிளகு ஏற்றின.', en: 'Akam 149: Yavana ships brought gold and left Muciṟi laden with pepper.' },
    examples: [{ a: 'oryza', b: 'அரிசி', gloss: 'rice', proposed: true }, { a: 'yavana', b: 'யவனர்', gloss: 'Ionian/westerner' }],
  },
  {
    id: 'semitic', ta: 'எபிரேயம்', en: 'Hebrew', color: '#e11d48',
    note: { ta: 'அரச வணிகக் குறிப்புகளில் தமிழ்ச் சொற்கள் இருப்பதாகக் கருதப்படுகிறது.', en: 'Tamil words are thought to appear in ancient trade records.' },
    examples: [{ a: 'tukki', b: 'தோகை', gloss: 'peacock', proposed: true }],
  },
]

/**
 * The Tamil name of each work, keyed by poem id.
 *
 * Kept apart from `poems.js` so the /avai app can label a verse without
 * importing the reader's poem loaders: those dynamic imports are what made
 * the Android shell carry ~100 MB of poem chunks it never opens (#215).
 */
export const POEM_TA_NAME = {
  'natrinai': 'நற்றிணை',
  'kurunthokai': 'குறுந்தொகை',
  'ainkurunooru': 'ஐங்குறுநூறு',
  'kalithokai': 'கலித்தொகை',
  'akananooru': 'அகநானூறு',
  'pathitrupathu': 'பதிற்றுப்பத்து',
  'purananooru': 'புறநானூறு',
  'paripadal': 'பரிபாடல்',
  'thirumurugatrupadai': 'திருமுருகாற்றுப்படை',
  'porunaratrupadai': 'பொருநராற்றுப்படை',
  'sirupanatrupadai': 'சிறுபாணாற்றுப்படை',
  'perumpanatrupadai': 'பெரும்பாணாற்றுப்படை',
  'malaipadukadam': 'மலைபடுகடாம்',
  'maduraikanchi': 'மதுரைக்காஞ்சி',
  'kurinjipattu': 'குறிஞ்சிப்பாட்டு',
  'pattinappalai': 'பட்டினப்பாலை',
  'mullaippattu': 'முல்லைப்பாட்டு',
  'thirukkural': 'திருக்குறள்',
  'naladiyar': 'நாலடியார்',
  'inna-narpathu': 'இன்னா நாற்பது',
  'kalavazhi-narpathu': 'களவழி நாற்பது',
  'iniyavai-narpathu': 'இனியவை நாற்பது',
  'kaar-narpathu': 'கார் நாற்பது',
  'ainthinai-aimpathu': 'ஐந்திணை ஐம்பது',
  'ainthinai-ezhupathu': 'ஐந்திணை எழுபது',
  'acharakkovai': 'ஆசாரக்கோவை',
  'pazhamozhi-nanuru': 'பழமொழி நானூறு',
  'sirupanjamulam': 'சிறுபஞ்சமூலம்',
  'muthumozhikkanchi': 'முதுமொழிக்காஞ்சி',
  'nanmanikkadikai': 'நான்மணிக்கடிகை',
  'kainnilai': 'கைந்நிலை',
  'thinaimalai-nurraimpathu': 'திணைமாலை நூற்றைம்பது',
  'thinaimozhi-aimpathu': 'திணைமொழி ஐம்பது',
  'thirikadugam': 'திரிகடுகம்',
  'elathi': 'ஏலாதி',
  'nedunalvadai': 'நெடுநல்வாடை',
  'manimekalai': 'மணிமேகலை',
  'ramavataram': 'கம்பராமாயணம்',
  'perunkathai': 'பெருங்கதை',
}

/**
 * avaiFallbackStrings.js — every user-visible string the browser itself writes.
 *
 * When the Avai backend cannot answer, the frontend produces the notice, so the
 * copy lives in the client and nobody reviews it in a translation file. It is
 * all here, in one place, so one reviewer can read one screen's worth of Tamil
 * instead of hunting through `avaiService.js`.
 *
 * Status: **needs-native-review**. Nothing in this file is claimed as
 * natively reviewed; #158 E3 stays open until a native Tamil speaker signs it.
 *
 * Register: formal product UI. Word choices made here:
 *   - சேவையகம் for "server" — the established technical Tamil term
 *     (`tamil-technical-terms`), not a Grantha loan to be purged.
 *   - விளக்கம் for "detail" — விவரம் is a வடமொழி noun; விளக்கம் is native and
 *     already used across the app.
 *   - கோப்பு for a shell file, and இயக்கு for the action — ஸ்கிரிப்ட் carries
 *     the Grantha letter ஸ and names the format rather than the action.
 *   - No English gloss *inside* the Tamil sentence. The English block under
 *     each notice stays: the notices are deliberately bilingual, so do not
 *     "purify" it away later. Technical detail a developer needs — the port,
 *     the service name — belongs in that English block or in `command`, never
 *     in a Tamil sentence.
 * Command lines and file paths stay in Latin script: they are code, not prose.
 *
 * Who reads what: `poetsResting` is what a **deployed visitor** sees when the
 * backend is down, and `backendError` is what they see when it refuses the
 * request — both are production copy and need native review. Only
 * `backendUnreachable` (with its how-to-start block) is developer-only: it
 * renders under `import.meta.env.DEV`.
 *
 * Placeholders use `{name}` and are filled by `format()` below.
 */

export const AVAI_FALLBACK_STRINGS = {
  backendError: {
    title: '⚠️ **சேவையகப் பிழை • Backend Error (HTTP {status})**',
    body: 'மன்னிக்கவும், சங்க அவை சேவையகம் கோரிக்கையைச் செயலாக்கும்போது பிழையைத் தந்துள்ளது (HTTP {status}).',
    detail: '**பிழை விளக்கம் / Error Details:** `{detail}`',
    english:
      'The Sangam Avai backend responded with an HTTP {status} error. Please check your query or verify backend service logs.',
  },

  backendUnreachable: {
    title: '⚠️ **அவை சேவையகம் இணைப்பிலில்லை • Avai Backend Unreachable**',
    body:
      'மன்னிக்கவும், சங்க அவை முகவர் சேவையகத்துடன் தொடர்புகொள்ள முடியவில்லை. நேரலைப் புலவர் உரையாடலைப் பெற, சேவையகம் இயங்குவதை உறுதிசெய்யவும்.',
    english:
      'The Sangam Avai agent backend (the multi-agent service on port 8080) is currently unreachable. Live poet inference and multi-agent debate require the backend service to be running.',
    howToTitle: '**சேவையகத்தை இயக்கும் முறை / How to start the backend:**',
    step1: '1. `agents/` அடைவிலிருந்து சேவையகத்தை இயக்கவும்:',
    command: '   `python -m uvicorn avai.api.app:app --host 127.0.0.1 --port 8080`',
    step1Alternative: '   (அல்லது `./start_open_sangam.sh` கோப்பை இயக்கவும்)',
    step2: '2. சேவையகம் இயங்கத் தொடங்கிய பிறகு, உங்கள் வினாவை **மீண்டும் எழுப்புங்கள்**.',
  },

  poetsResting: {
    title: '⚠️ **புலவர்கள் இப்போது ஓய்வில் உள்ளனர் • The poets are resting**',
    body:
      'மன்னிக்கவும், அவையால் இப்போது விடையளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவுங்கள்.',
    english:
      "Sangam Avai can't answer right now — it may be busy or briefly offline. Please try again in a minute. Meanwhile, every verse is still open in the [Library](/book).",
  },
}

/** Fill `{name}` placeholders. A missing value stays visible, never silently empty. */
export function format(template, values = {}) {
  return String(template).replace(/\{(\w+)\}/g, (match, key) =>
    key in values ? String(values[key]) : match,
  )
}

/**
 * pulavarRoster.js — merge the backend's poet roster with local display extras.
 *
 * `GET /avai/capabilities` owns *which* poets exist (`poets[]`, built from
 * `agents/avai/health.py`), their canonical names, their roles and their
 * workflows. `data/pulavars.js` owns only how a poet is presented. Neither file
 * carries a list of pulavar ids on its own; this module is where they meet.
 *
 * Pure and synchronous on purpose: it is unit-tested under node:test without a
 * DOM, and both the /avai page and the floating council build their roster here.
 */
import {
  ASSEMBLY_DISPLAY,
  ASSEMBLY_ID,
  PULAVAR_DISPLAY,
} from './pulavars.js'

export { ASSEMBLY_ID }

/** Tamil script (U+0B80–U+0BFF): the test that tells the two copy fields apart. */
const TAMIL_SCRIPT = /[\u0B80-\u0BFF]/

/**
 * The backend's `description` is whatever language the agent was written in —
 * Tamil, for every poet in `agents/avai/health.py`. A description may only fill
 * the field of the language it is actually written in: an English bio must not
 * receive Tamil prose (or the reverse) just because no extras were served.
 * Returning `''` loses a line of copy; printing the wrong language at a reader
 * is worse.
 */
function descriptionFor(description, { tamil }) {
  if (typeof description !== 'string' || !description.trim()) return ''
  return TAMIL_SCRIPT.test(description) === tamil ? description : ''
}

/** Neutral presentation used when the backend serves a poet we have no extras for. */
const DEFAULT_EXTRAS = {
  titleTa: '',
  titleEn: '',
  roleTa: '',
  roleEn: '',
  bioTa: '',
  bioEn: '',
  avatarEmoji: '🪶',
  imageUrl: null,
  tinai: '',
  tinaiEn: '',
  tag: '',
  accentColor: '#d97706',
  borderLight: 'border-line',
  bgLight: 'bg-surface-alt',
  suggestedPrompts: [],
}

/**
 * One render-ready poet: the backend's canonical field wins, the display extra
 * fills the rest, and a neutral default fills whatever is left. A poet the
 * frontend has never styled still renders — it just looks plain.
 */
export function mergePoet(poet = {}, extras = {}) {
  const style = { ...DEFAULT_EXTRAS, ...extras }
  const tamilName = poet.tamil_name || style.nameTa || poet.id || ''
  const englishName = poet.english_name || style.nameEn || poet.id || ''

  return {
    ...style,
    // Backend identity and role metadata, kept for callers that need it.
    // Display code must read roleTa / roleEn, never `role`.
    id: poet.id,
    role: poet.role || '',
    workflows: Array.isArray(poet.workflows) ? poet.workflows : [],
    tools: Array.isArray(poet.tools) ? poet.tools : [],
    description: poet.description || null,
    // Display fields, canonical source first.
    nameTa: tamilName,
    nameEn: englishName,
    titleTa: style.titleTa || tamilName,
    titleEn: style.titleEn || englishName,
    // `poet.role` is a machine token (`poem_recreation_and_search`), never
    // copy: a Tamil line must not fall back to it. Losing the role label is
    // better than printing an identifier at a reader.
    roleTa: style.roleTa || style.titleTa || tamilName,
    roleEn: style.roleEn || style.titleEn || englishName,
    bioTa: style.bioTa || descriptionFor(poet.description, { tamil: true }),
    bioEn: style.bioEn || descriptionFor(poet.description, { tamil: false }),
    suggestedPrompts: Array.isArray(style.suggestedPrompts) ? style.suggestedPrompts : [],
  }
}

/** The five poets (or however many the backend serves), in the backend's order. */
export function buildRoster(capabilities) {
  const poets = Array.isArray(capabilities?.poets) ? capabilities.poets : []
  return poets
    .filter((poet) => poet?.id)
    .map((poet) => mergePoet(poet, PULAVAR_DISPLAY[poet.id]))
}

/**
 * Display-only roster used when the API cannot be reached: the ids come from
 * the extras map, nothing here can route a message, and callers must label it
 * with the offline fallback source (see `offlineFallbackCapabilities`).
 */
export function buildOfflineRoster() {
  return Object.keys(PULAVAR_DISPLAY).map((id) => mergePoet({ id }, PULAVAR_DISPLAY[id]))
}

/**
 * A display-only stand-in for a deep-linked poet id whose roster has not
 * arrived yet (or whose id the backend will reject). It renders from the
 * extras only and is replaced as soon as the roster resolves.
 */
export function placeholderPoet(id) {
  return mergePoet({ id }, PULAVAR_DISPLAY[id])
}

/** The அவை mode as one render-ready entry (never part of the poet roster). */
export function assemblyEntry() {
  return mergePoet({ id: ASSEMBLY_ID }, ASSEMBLY_DISPLAY[ASSEMBLY_ID])
}

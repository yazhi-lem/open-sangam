/**
 * The one gate for shipping அவை's Tamil copy.
 *
 * Two builds can carry the app: the Cloudflare Pages site and the Android
 * shell. The site is gated by `VITE_ENABLE_AVAI: 'false'` in
 * `.github/workflows/deploy-cloudflare-pages.yml` and the APK was gated by a
 * hardcoded `'true'` — so an unsigned APK shipped 171 unreviewed strings (#214).
 *
 * Both now read the same worksheet, `docs/avai/TAMIL_REVIEW.md`, because a
 * second sign-off file is a second thing to forget to sign. This module answers
 * one question and takes no other input:
 *
 *     is the native Tamil review signed?
 *
 * Nobody can sign it from code. The reviewer types their name and a date into
 * the worksheet; until then a build runs with அவை switched off, and says so.
 *
 * The two fields are validated, not merely checked for being non-empty (#230):
 * the reviewer must read as a person's name, and the date must be a real
 * ``YYYY-MM-DD`` calendar date — the same rule ``data/knowledge/collection_facts.json``
 * records for ``reviewedOn``, so "TBD", "20-12-2026", "2026-02-30" and a bare
 * letter cannot sign a build.
 */
import { readFileSync } from 'node:fs'

export const REVIEW_DOC = new URL('../../docs/avai/TAMIL_REVIEW.md', import.meta.url)

/** An address that never resolves: the offline fallback for UI review builds. */
const OFFLINE_URL = 'https://avai-api.invalid'

// The worksheet's own placeholders. A reviewer who leaves one of these in place
// has not signed anything, and "TBD" is not a name. Bare ``unfilled`` is here
// too: it is the same admission as ``(unfilled)``.
const PLACEHOLDER = /^(?:|\(unfilled\)|_unfilled_|unfilled|todo|tbd|pending|n\/a|—|-+)$/i

// A reviewer is a person, so the field must read as a name: it starts with a
// letter (Latin or Tamil), then letters, combining marks and the punctuation a
// name can carry. A single letter, digits, punctuation alone, combining marks
// with no letter or a word that names nobody is not a sign-off.
const NAME_SHAPE = /^\p{L}[\p{L}\p{M} .'’-]*$/u
const NAMES_NOBODY = /^(?:anonymous|unknown|someone|somebody|anyone|nobody|guest|admin|system|bot|ai)$/i

// Punctuation a placeholder can wear (``TBD.``, ``pending.``). Stripped before
// the placeholder check only: a real name can end in an initial's full stop.
const TRAILING_PUNCTUATION = /[.\-–—'’]+$/u

// An audit date, validated as one: the textual shape is pinned before the
// calendar check, so `20261220`, `2026-1-1`, a locale format and a timestamp all
// fail, and so does a well-shaped day that does not exist.
const ISO_DATE = /^(\d{4})-(\d{2})-(\d{2})$/u

const fieldPattern = (name) => new RegExp(`^${name}:[ \\t]*(.*)$`, 'm')

/** True when ``value`` is a real ``YYYY-MM-DD`` calendar date. */
export function isRealIsoDate(value) {
  const match = ISO_DATE.exec(typeof value === 'string' ? value.trim() : '')
  if (!match) return false
  const year = Number(match[1])
  const month = Number(match[2])
  const day = Number(match[3])
  const parsed = new Date(Date.UTC(year, month - 1, day))
  return (
    parsed.getUTCFullYear() === year &&
    parsed.getUTCMonth() === month - 1 &&
    parsed.getUTCDate() === day
  )
}

/** True when ``value`` names a person: at least two letters, name characters only. */
export function isNamedReviewer(value) {
  const name = typeof value === 'string' ? value.trim() : ''
  const bare = name.replace(TRAILING_PUNCTUATION, '').trim()
  if (PLACEHOLDER.test(bare) || NAMES_NOBODY.test(bare)) return false
  if (!NAME_SHAPE.test(name)) return false
  // Count letters only: combining marks with no letter ("்்") are not a name.
  return name.replace(/[^\p{L}]/gu, '').length >= 2
}

/**
 * Read the sign-off fields out of the worksheet text.
 *
 * Only the first top-level `Reviewer:` / `Signed:` lines count. A `- Reviewer:`
 * bullet, a checklist line or a quoted example is not a sign-off: a build must
 * not be persuaded by the nearest line that looks like one. The committed
 * worksheet is checked for exactly one pair (`avaiReviewGate.test.mjs`).
 *
 * @returns {{signed: boolean, reviewer: string, signedOn: string, reason: string, problems: string[]}}
 *   `reason` is `signed`, `unsigned`, `document_empty` or `document_missing`.
 *   `problems` names each unusable field (`reviewer_missing`, `reviewer_invalid`,
 *   `reviewed_on_missing`, `reviewed_on_invalid`) so the build log can say which
 *   field stopped the sign-off rather than only that it did.
 */
export function readSignOff(docText) {
  const text = typeof docText === 'string' ? docText : ''
  if (!text.trim()) {
    return {
      signed: false,
      reviewer: '',
      signedOn: '',
      reason: 'document_empty',
      problems: ['document_empty'],
    }
  }
  const reviewer = (text.match(fieldPattern('Reviewer'))?.[1] ?? '').trim()
  const signedOn = (text.match(fieldPattern('Signed'))?.[1] ?? '').trim()

  const problems = []
  if (!isNamedReviewer(reviewer)) {
    problems.push(PLACEHOLDER.test(reviewer) ? 'reviewer_missing' : 'reviewer_invalid')
  }
  if (!isRealIsoDate(signedOn)) {
    problems.push(PLACEHOLDER.test(signedOn) ? 'reviewed_on_missing' : 'reviewed_on_invalid')
  }

  const signed = problems.length === 0
  return { signed, reviewer, signedOn, reason: signed ? 'signed' : 'unsigned', problems }
}

/** Same, read from disk. A missing worksheet is a missing sign-off, not a pass. */
export function readSignOffFile(docPath = REVIEW_DOC) {
  try {
    return readSignOff(readFileSync(docPath, 'utf8'))
  } catch (error) {
    return {
      signed: false,
      reviewer: '',
      signedOn: '',
      reason: 'document_missing',
      problems: ['document_missing'],
      detail: error.message,
    }
  }
}

// How each problem reads in a build log. A disabled build has to say what to
// fix, or the next contributor re-types a nearer placeholder and learns nothing.
const PROBLEM_TEXT = {
  document_empty: 'the worksheet is empty',
  reviewer_missing: 'Reviewer is empty',
  reviewer_invalid: 'Reviewer is not a person\u2019s name',
  reviewed_on_missing: 'Signed is empty',
  reviewed_on_invalid: 'Signed is not a real YYYY-MM-DD date',
}

/**
 * Decide what one build may do.
 *
 * The flag is derived, never passed in: an environment variable that could
 * force அவை on is the hole this module exists to close.
 *
 * @param {object} options
 * @param {string} [options.docText] worksheet text; read from `docPath` when absent
 * @param {string|URL} [options.docPath] worksheet location
 * @param {string} [options.apiUrl] the Avai API to bake in
 * @param {Record<string, string>} [options.env] process environment
 */
export function resolveBuildConfig({ docText, docPath = REVIEW_DOC, apiUrl, env = {} } = {}) {
  const signOff = docText === undefined ? readSignOffFile(docPath) : readSignOff(docText)
  const notes = []

  if (signOff.signed) {
    notes.push({
      level: 'info',
      text: `Avai enabled: the Tamil review is signed by ${signOff.reviewer} (${signOff.signedOn}).`,
    })
  } else {
    const why =
      signOff.reason === 'document_missing'
        ? `the worksheet ${String(docPath)} is missing`
        : 'the Tamil copy review is unsigned'
    const problems = (signOff.problems ?? [])
      .filter((code) => code !== 'document_missing')
      .map((code) => PROBLEM_TEXT[code] ?? code)
    notes.push({
      level: 'warn',
      text:
        `Avai disabled for this build: ${why}` +
        (problems.length ? ` (${problems.join('; ')})` : '') +
        ` (Reviewer: ${signOff.reviewer || 'empty'}, Signed: ${signOff.signedOn || 'empty'}).` +
        ' A named native reviewer signs docs/avai/TAMIL_REVIEW.md with a real' +
        ' YYYY-MM-DD date; no code and no environment variable can do it for them.',
    })
  }

  // An API URL is only needed by a build that actually ships அவை. Demanding one
  // for a disabled build is how a gated build fails for an unrelated reason.
  let resolvedUrl = apiUrl ?? env.VITE_AVAI_API_URL
  let fatal = false
  if (signOff.signed) {
    if (!resolvedUrl) {
      if (env.AVAI_ALLOW_OFFLINE === '1') {
        resolvedUrl = OFFLINE_URL
        notes.push({
          level: 'warn',
          text: `VITE_AVAI_API_URL is not set: baking in the offline fallback ${OFFLINE_URL}.`,
        })
      } else {
        fatal = true
        notes.push({
          level: 'error',
          text:
            'VITE_AVAI_API_URL is not set: the app would open in offline mode only.' +
            ' Set it to the deployed Avai API, or set AVAI_ALLOW_OFFLINE=1.',
        })
      }
    }
  } else {
    resolvedUrl = undefined
  }

  const viteEnv = { VITE_ENABLE_AVAI: signOff.signed ? 'true' : 'false' }
  if (resolvedUrl) viteEnv.VITE_AVAI_API_URL = resolvedUrl

  return { avaiEnabled: signOff.signed, signOff, viteEnv, notes, fatal }
}

/** Print this build's decisions, so a disabled APK says why in its own log. */
export function reportNotes(notes, { write = (line) => process.stderr.write(line) } = {}) {
  for (const note of notes) write(`${note.level}: ${note.text}\n`)
}

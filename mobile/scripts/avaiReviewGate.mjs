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
 */
import { readFileSync } from 'node:fs'

export const REVIEW_DOC = new URL('../../docs/avai/TAMIL_REVIEW.md', import.meta.url)

/** An address that never resolves: the offline fallback for UI review builds. */
const OFFLINE_URL = 'https://avai-api.invalid'

// The worksheet's own placeholders. A reviewer who leaves one of these in place
// has not signed anything, and "TBD" is not a name.
const PLACEHOLDER = /^(?:|\(unfilled\)|_unfilled_|todo|tbd|pending|n\/a|—|-+)$/i

const fieldPattern = (name) => new RegExp(`^${name}:[ \\t]*(.*)$`, 'm')

/**
 * Read the sign-off fields out of the worksheet text.
 *
 * Only the first top-level `Reviewer:` / `Signed:` lines count. The worksheet
 * also repeats both as `- Reviewer:` checklist bullets at the end, and a build
 * must not be persuaded by a bullet a reviewer ticked.
 *
 * @returns {{signed: boolean, reviewer: string, signedOn: string, reason: string}}
 *   `reason` is `signed`, `unsigned`, `document_empty` or `document_missing`.
 */
export function readSignOff(docText) {
  const text = typeof docText === 'string' ? docText : ''
  if (!text.trim()) {
    return { signed: false, reviewer: '', signedOn: '', reason: 'document_empty' }
  }
  const reviewer = (text.match(fieldPattern('Reviewer'))?.[1] ?? '').trim()
  const signedOn = (text.match(fieldPattern('Signed'))?.[1] ?? '').trim()
  const filled = !PLACEHOLDER.test(reviewer) && !PLACEHOLDER.test(signedOn)
  return { signed: filled, reviewer, signedOn, reason: filled ? 'signed' : 'unsigned' }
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
      detail: error.message,
    }
  }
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
    notes.push({
      level: 'warn',
      text:
        `Avai disabled for this build: ${why}` +
        ` (Reviewer: ${signOff.reviewer || 'empty'}, Signed: ${signOff.signedOn || 'empty'}).` +
        ' A named native reviewer signs docs/avai/TAMIL_REVIEW.md; no code and no' +
        ' environment variable can do it for them.',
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

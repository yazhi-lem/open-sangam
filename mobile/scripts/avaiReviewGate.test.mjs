/**
 * The Android shell must not carry unreviewed Tamil copy.
 *
 * The site keeps /avai off until a native reviewer signs
 * docs/avai/TAMIL_REVIEW.md. The APK had no such gate: `build-web.mjs` hardcoded
 * VITE_ENABLE_AVAI: 'true', so an APK built from an unsigned tree shipped the
 * app's Tamil anyway (#214).
 *
 * These tests pin the gate:
 *   - the sign-off is read from the one worksheet the site deploy already uses,
 *     so the APK and the site cannot disagree about whether the copy is signed;
 *   - an unusable sign-off (missing, placeholder, undated) disables Avai;
 *   - no environment variable can turn it back on.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

import { readSignOff, readSignOffFile, resolveBuildConfig } from './avaiReviewGate.mjs'

const DOC_PATH = fileURLToPath(new URL('../../docs/avai/TAMIL_REVIEW.md', import.meta.url))
const BUILD_WEB = fileURLToPath(new URL('./build-web.mjs', import.meta.url))

/** A worksheet body in the shape the real one uses. */
const worksheet = ({ reviewer, signed }) =>
  ['# சங்க அவை — native Tamil copy review', '', `Reviewer: ${reviewer}`, `Signed: ${signed}`, ''].join('\n')

const review = (opts) => ({ docText: worksheet(opts), env: {} })

test('an unsigned worksheet disables Avai and says why', () => {
  const config = resolveBuildConfig(review({ reviewer: '(unfilled)', signed: '(unfilled)' }))
  assert.equal(config.avaiEnabled, false)
  assert.equal(config.viteEnv.VITE_ENABLE_AVAI, 'false')
  assert.equal(config.signOff.reason, 'unsigned')
  const notes = config.notes.map((n) => n.text).join('\n')
  assert.match(notes, /TAMIL_REVIEW\.md/, 'the message must name the worksheet')
  assert.match(notes, /unsigned/i)
})

test('a placeholder reviewer does not count as a sign-off', () => {
  for (const reviewer of ['(unfilled)', '_unfilled_', 'todo', 'TBD', 'pending', '']) {
    const config = resolveBuildConfig(review({ reviewer, signed: '2026-12-20' }))
    assert.equal(config.avaiEnabled, false, `"${reviewer}" must not enable Avai`)
    assert.equal(config.viteEnv.VITE_ENABLE_AVAI, 'false')
  }
})

test('a named reviewer with no date does not count as a sign-off', () => {
  const config = resolveBuildConfig(review({ reviewer: 'Preethi', signed: '(unfilled)' }))
  assert.equal(config.avaiEnabled, false)
  assert.equal(config.signOff.reason, 'unsigned')
})

test('only a real YYYY-MM-DD calendar date signs the review', () => {
  // The same rule data/knowledge/collection_facts.json records for reviewedOn:
  // a placeholder, a locale format, a compact date, a timestamp and a
  // well-shaped day that does not exist are all not sign-offs (#230).
  for (const signed of [
    'TBD',
    '20-12-2026',
    '11/12/2026',
    '2026-1-1',
    '20261220',
    '2026-02-30',
    '2026-13-01',
    '2026-12-32',
    '2026-12-20T00:00:00',
    'soon',
  ]) {
    const config = resolveBuildConfig(review({ reviewer: 'Preethi', signed }))
    assert.equal(config.avaiEnabled, false, `"${signed}" must not sign the review`)
    assert.equal(config.viteEnv.VITE_ENABLE_AVAI, 'false')
  }
})

test('a real calendar date signs the review, leap day included', () => {
  for (const signed of ['2026-12-20', '2024-02-29']) {
    const config = resolveBuildConfig({
      docText: worksheet({ reviewer: 'Preethi', signed }),
      apiUrl: 'https://avai.example',
      env: {},
    })
    assert.equal(config.avaiEnabled, true, `"${signed}" is a real date`)
  }
})

test('a reviewer must be a person’s name, not any non-placeholder text', () => {
  // #218 accepted "x" or "n/a " alike. A name has letters in it and names
  // somebody: at least two letters, Latin or Tamil, and not a word for nobody.
  for (const reviewer of [
    'x',
    '12',
    '...',
    'anonymous',
    'unknown',
    'someone',
    'admin',
    'bot',
    'AI',
    'reviewer: TBD',
    // Trailing punctuation cannot launder a placeholder into a name, and bare
    // "unfilled" is the same admission as "(unfilled)".
    'TBD.',
    'pending.',
    'todo.',
    'unfilled',
    'anonymous.',
    // Combining marks with no letter are not a name.
    '்்',
  ]) {
    const config = resolveBuildConfig(review({ reviewer, signed: '2026-12-20' }))
    assert.equal(config.avaiEnabled, false, `"${reviewer}" is not a named reviewer`)
  }
  for (const reviewer of [
    'Preethi',
    'Preethi S.',
    'parottaaah',
    'முருகன்',
    "O'Brien-Menon",
  ]) {
    const config = resolveBuildConfig({
      docText: worksheet({ reviewer, signed: '2026-12-20' }),
      apiUrl: 'https://avai.example',
      env: {},
    })
    assert.equal(config.avaiEnabled, true, `"${reviewer}" is a named reviewer`)
  }
})

test('a disabled build says which field stopped the sign-off', () => {
  const badDate = resolveBuildConfig(review({ reviewer: 'Preethi', signed: '2026-02-30' }))
  assert.deepEqual(badDate.signOff.problems, ['reviewed_on_invalid'])
  assert.match(badDate.notes.map((n) => n.text).join('\n'), /YYYY-MM-DD/)

  const notAName = resolveBuildConfig(review({ reviewer: 'TBD', signed: '2026-12-20' }))
  assert.deepEqual(notAName.signOff.problems, ['reviewer_missing'])
})

test('a signed worksheet enables Avai', () => {
  const config = resolveBuildConfig({
    docText: worksheet({ reviewer: 'Preethi', signed: '2026-12-20' }),
    env: {},
    apiUrl: 'https://avai.example',
  })
  assert.equal(config.avaiEnabled, true)
  assert.equal(config.viteEnv.VITE_ENABLE_AVAI, 'true')
  assert.equal(config.viteEnv.VITE_AVAI_API_URL, 'https://avai.example')
  assert.equal(config.fatal, false)
})

test('no environment variable can enable Avai while the review is unsigned', () => {
  const config = resolveBuildConfig({
    docText: worksheet({ reviewer: '(unfilled)', signed: '(unfilled)' }),
    apiUrl: 'https://avai.example',
    env: {
      VITE_ENABLE_AVAI: 'true',
      AVAI_TAMIL_REVIEWED: '1',
      AVAI_FORCE_AVAI: '1',
      AVAI_SKIP_REVIEW_GATE: '1',
    },
  })
  assert.equal(config.avaiEnabled, false)
  assert.equal(config.viteEnv.VITE_ENABLE_AVAI, 'false')
})

test('a missing worksheet disables Avai instead of trusting an absent gate', () => {
  const config = resolveBuildConfig({ docPath: DOC_PATH.replace('TAMIL_REVIEW.md', 'nope.md'), env: {} })
  assert.equal(config.avaiEnabled, false)
  assert.equal(config.signOff.reason, 'document_missing')
  assert.equal(config.viteEnv.VITE_ENABLE_AVAI, 'false')
})

test('an unsigned review build does not demand an API URL it will not use', () => {
  const config = resolveBuildConfig({
    docText: worksheet({ reviewer: '(unfilled)', signed: '(unfilled)' }),
    env: {},
  })
  assert.equal(config.avaiEnabled, false)
  assert.equal(config.fatal, false, 'a disabled build must not fail for a missing API URL')
})

test('an enabled build still refuses to bake in no API URL', () => {
  const signed = worksheet({ reviewer: 'Preethi', signed: '2026-12-20' })
  const config = resolveBuildConfig({ docText: signed, env: {} })
  assert.equal(config.avaiEnabled, true)
  assert.equal(config.fatal, true)
  assert.match(config.notes.map((n) => n.text).join('\n'), /VITE_AVAI_API_URL/)

  const offline = resolveBuildConfig({ docText: signed, env: { AVAI_ALLOW_OFFLINE: '1' } })
  assert.equal(offline.fatal, false)
  assert.match(offline.viteEnv.VITE_AVAI_API_URL, /invalid$/, 'the offline fallback is a dead address')
})

test('the committed worksheet resolves to the state its sign-off fields declare', () => {
  // The reviewer signs in the doc, never in code, so this test must not assume
  // the tree is unsigned (#230): on the day a name and a date land in
  // docs/avai/TAMIL_REVIEW.md the build follows them with no test edit. What is
  // pinned is that the gate reads those two fields and nothing else.
  const signOff = readSignOffFile(DOC_PATH)
  const config = resolveBuildConfig({
    docPath: DOC_PATH,
    env: { AVAI_TAMIL_REVIEWED: '1', VITE_AVAI_API_URL: 'https://avai.example' },
  })
  assert.equal(config.avaiEnabled, signOff.signed)
  assert.equal(config.viteEnv.VITE_ENABLE_AVAI, signOff.signed ? 'true' : 'false')
  if (!signOff.signed) {
    assert.deepEqual(
      signOff.problems,
      ['reviewer_missing', 'reviewed_on_missing'],
      'an unfilled worksheet must name both empty fields',
    )
  }
})

test('build-web.mjs asks the gate instead of hardcoding the flag', () => {
  const source = readFileSync(BUILD_WEB, 'utf8')
  assert.ok(
    source.includes('./avaiReviewGate.mjs'),
    'build-web.mjs must import the review gate, not decide the flag itself',
  )
  assert.doesNotMatch(
    source,
    /VITE_ENABLE_AVAI:\s*'true'/,
    'a hardcoded enabled flag is the hole #214 closes',
  )
  // #215: the shell build mounts only the /avai entry — the reader, the 3D
  // world and every poem chunk stay out of the APK.
  assert.match(
    source,
    /AVAI_ONLY:\s*'1'/,
    'build-web.mjs must build the Avai-only entry',
  )
})

test('readSignOff reads the first top-level fields, not the checklist bullets', () => {
  const doc = [
    'Reviewer: (unfilled)',
    'Signed: (unfilled)',
    '',
    '## Sign-off',
    '',
    '- Reviewer: (unfilled)',
    '- Signed: (unfilled)',
  ].join('\n')
  const signOff = readSignOff(doc)
  assert.equal(signOff.reviewer, '(unfilled)')
  assert.equal(signOff.signed, false)

  const filled = readSignOff('Reviewer: Preethi\nSigned: 2026-12-20\n\n- Reviewer: (unfilled)')
  assert.equal(filled.reviewer, 'Preethi')
  assert.equal(filled.signed, true)
})

test('the committed worksheet carries exactly one sign-off pair', () => {
  // The worksheet repeated the fields as `- Reviewer:` bullets. On 2026-12-19
  // those bullets held a name and a date while the top-level fields stayed
  // `(unfilled)`: the doc looked signed to a reader and both builds stayed off.
  // One pair, at the top, is the rule; a bullet is never a signature.
  const doc = readFileSync(DOC_PATH, 'utf8')
  assert.deepEqual(
    doc.match(/^(Reviewer|Signed):/gm) ?? [],
    ['Reviewer:', 'Signed:'],
    'the worksheet must carry one top-level Reviewer/Signed pair, in that order',
  )
  assert.doesNotMatch(
    doc,
    /^\s*[-*]\s*(Reviewer|Signed):/m,
    'a sign-off bullet is not read by either gate; sign only the top-level fields',
  )
})

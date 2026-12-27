/**
 * No unreviewed Tamil copy in production.
 *
 * The அவை app's words are drafts until a native speaker signs them off. Three
 * things keep that honest:
 *   - every visible string in avaiCouncil.js is listed in
 *     docs/avai/TAMIL_REVIEW.md, so a new string cannot ship unlisted;
 *   - every Tamil literal in the rest of the /avai app surface (the verdict
 *     labels, the floating launcher, the fallback prose, the roster states) is
 *     listed there too — that surface was unlisted until #214;
 *   - the Cloudflare Pages flag may be 'true' while this worksheet is still
 *     unsigned only when the workflow carries the 25 Dec 2026 owner order to
 *     ship the public page. That line is not a sign-off. A missing line keeps
 *     an unsigned review at 'false'. A signed worksheet requires 'true'.
 *     The APK gate still reads only the worksheet
 *     (`mobile/scripts/avaiReviewGate.mjs`).
 * Filling in the reviewer and the date signs the worksheet. It is the only
 * thing that turns the APK on.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { COPY, COUNCIL, REJECTION_LABELS, STAGE_LABELS, TOPIC_GROUPS } from './avaiCouncil.js'
// The APK build reads the same worksheet through this module. Reusing it here
// keeps one definition of "signed": a placeholder such as "TBD" must not count
// as a sign-off in one place and not the other.
import { REVIEW_DOC, readSignOff } from '../../../mobile/scripts/avaiReviewGate.mjs'

const DOC = readFileSync(REVIEW_DOC, 'utf8')
const DEPLOY = readFileSync(new URL('../../../.github/workflows/deploy-cloudflare-pages.yml', import.meta.url), 'utf8')

/** Every visible string, with the path a reviewer and a developer both need. */
function inventory() {
  const out = []
  const walk = (value, path) => {
    if (typeof value === 'string') out.push({ path, text: value })
    else if (typeof value === 'function') out.push({ path, text: String(value(1, 3)) })
    else if (Array.isArray(value)) value.forEach((item, i) => walk(item, `${path}[${i}]`))
    else if (value && typeof value === 'object') {
      for (const [key, item] of Object.entries(value)) walk(item, path ? `${path}.${key}` : key)
    }
    return out
  }
  walk(COPY, 'COPY')
  for (const [id, member] of Object.entries(COUNCIL)) {
    walk(member.name, `COUNCIL.${id}.name`)
    walk(member.role, `COUNCIL.${id}.role`)
  }
  TOPIC_GROUPS.forEach((group, gi) => {
    walk(group.title, `TOPIC_GROUPS[${gi}].title`)
    walk(group.hint, `TOPIC_GROUPS[${gi}].hint`)
    group.topics.forEach((topic, ti) => walk(topic.text, `TOPIC_GROUPS[${gi}].topics[${ti}].text`))
  })
  walk(STAGE_LABELS, 'STAGE_LABELS')
  walk(REJECTION_LABELS, 'REJECTION_LABELS')
  return out
}

test('every visible Tamil string is listed for the native reviewer', () => {
  const missing = inventory().filter(({ text }) => !DOC.includes(text))
  assert.deepEqual(missing.map((m) => m.path), [], 'these strings are not in docs/avai/TAMIL_REVIEW.md')
})

// The dated owner line in the Pages workflow. It ships the public page.
// It does not sign docs/avai/TAMIL_REVIEW.md, and the APK gate ignores it.
const OWNER_ORDER =
  'on 25 Dec 2026 the owner ordered the public sangam page shipped while the native Tamil review is still unsigned'

test('the deploy flag follows the Tamil sign-off', () => {
  const signOff = readSignOff(DOC)
  const flag = DEPLOY.match(/VITE_ENABLE_AVAI:\s*'(\w+)'/)?.[1]
  assert.ok(flag, 'deploy-cloudflare-pages.yml no longer sets VITE_ENABLE_AVAI')
  const waiver = DEPLOY.includes(OWNER_ORDER)
  if (signOff.signed) {
    assert.equal(flag, 'true', 'the Tamil review is signed, so the deploy must publish /avai')
    return
  }
  if (!waiver) {
    assert.equal(
      flag,
      'false',
      'the Tamil review is unsigned, so the deploy must not publish /avai',
    )
    return
  }
  assert.match(
    DEPLOY,
    /This flag is that order\. It does not sign the review\. The APK gate stays on the worksheet\./,
    'the owner order must say the flag is not a sign-off and the APK gate stays on the worksheet',
  )
  assert.equal(
    flag,
    'true',
    'the owner ordered the public sangam page shipped on 25 Dec 2026 while the review stays unsigned',
  )
})

// The /avai surface outside avaiCouncil.js. These files drew Tamil copy that the
// worksheet never listed (#214): the முப்பால் verdict labels, the floating
// launcher, the offline/fallback prose, the roster states and the page title.
const APP_SURFACE = [
  'src/avai-main.jsx',
  'src/components/avai/AvaiShell.jsx',
  'src/components/avai/FloatingAvai.jsx',
  'src/components/avai/MuppalVerdict.jsx',
  'src/components/avai/muppalGates.js',
  'src/components/avai/app/AskView.jsx',
  'src/components/avai/app/AvaiIntro.jsx',
  'src/components/avai/app/HomeView.jsx',
  'src/components/avai/app/introTimeline.js',
  'src/components/avai/app/OlaiSuvadi.jsx',
  'src/components/avai/app/Onboarding.jsx',
  'src/components/avai/app/parts.jsx',
  'src/components/avai/app/Records.jsx',
  'src/components/avai/app/StoneLogo.jsx',
  'src/components/avai/app/StoneSwitch.jsx',
  'src/i18n/avaiFallbackStrings.js',
  'src/i18n/avaiRosterStrings.js',
  'src/pages/Avai.jsx',
]

const TAMIL = /[\u0B80-\u0BFF]/

/**
 * Tamil string literals in one file, as a reviewer would see them.
 *
 * Comments are dropped first: a word quoted in a docstring is not copy, and
 * listing those would train a reviewer to skip the table. Block comments are
 * removed, then full-line `//` and `*` comment lines.
 */
const squash = (text) => text.replace(/\s+/g, ' ').trim()

const INTRO = 'src/components/avai/app/AvaiIntro.jsx'

function literals(file) {
  const source = readFileSync(new URL(`../../${file}`, import.meta.url), 'utf8')
  const code = source
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .split('\n')
    .filter((line) => !/^\s*(\/\/|\*)/.test(line))
    .join('\n')
  const out = new Set()
  for (const match of code.matchAll(/(['"`])((?:\\.|(?!\1)[\s\S])*?)\1/g)) {
    if (TAMIL.test(match[2]) && squash(match[2])) out.add(squash(match[2]))
  }
  return [...out]
}

test('every Tamil literal on the /avai surface is listed for the native reviewer', () => {
  const doc = squash(DOC)
  const missing = []
  const strayGlyph = []
  for (const file of APP_SURFACE) {
    for (const text of literals(file)) {
      // The intro draws the vowels அ…ஔ as glyphs; they are pinned as a set
      // below. Everywhere else, a one-character string is copy and must be
      // listed, or the gate would skip it for looking like a glyph.
      if (text.length === 1) {
        if (file !== INTRO) strayGlyph.push(`${file}: ${text}`)
        continue
      }
      if (!doc.includes(text)) missing.push(`${file}: ${text}`)
    }
  }
  assert.deepEqual(missing, [], 'these strings are not in docs/avai/TAMIL_REVIEW.md')
  assert.deepEqual(
    strayGlyph,
    [],
    'a one-character string outside the intro animation is copy, not a glyph: list it',
  )
})

// The floating stone slab (PR 2 of the mobile redesign, #334) is a new
// user-visible surface, and it renders two rows that already exist above — so
// the listing tests cannot notice it. This one requires the surface itself to
// be recorded, and the copy rule for the assistant shell it opens.
const INDEX = readFileSync(new URL('../../../docs/avai/native-review.md', import.meta.url), 'utf8')

test('the floating stone surface is recorded for the native reviewer', () => {
  const doc = squash(DOC)
  assert.ok(
    doc.includes('StoneLogo.jsx'),
    'the worksheet must name the stone slab, so a reviewer knows the surface exists',
  )
  for (const key of ['COPY.tabs.ask', 'COPY.mandapam.controls.close']) {
    assert.ok(doc.includes(key), `the worksheet must record that the slab renders ${key}`)
  }
  assert.ok(
    doc.includes('needs its own row in this file before it ships'),
    'the worksheet must say that copy added to the assistant shell needs its own row first',
  )
  assert.ok(
    squash(INDEX).includes('floating stone slab'),
    'docs/avai/native-review.md must index the surface with its file and sign-off fields',
  )
})

// 1a2b2818 shipped the public page on the owner order and left both worksheets
// saying the deploy "keeps 'false'" — so a reviewer read "the site is off"
// while production published the copy. The docs must describe the gate that
// exists, not the one that existed before the order.
test('the gate docs describe the deploy the workflow actually has', () => {
  const flag = DEPLOY.match(/VITE_ENABLE_AVAI:\s*'(\w+)'/)?.[1]
  if (readSignOff(DOC).signed || flag !== 'true') return
  const docs = [
    ['docs/avai/TAMIL_REVIEW.md', squash(DOC)],
    ['docs/avai/native-review.md', squash(INDEX)],
  ]
  for (const [name, text] of docs) {
    assert.ok(
      !/keeps .VITE_ENABLE_AVAI: 'false'/.test(text),
      `${name} says the site keeps the deploy flag at 'false', but the workflow sets 'true'`,
    )
    assert.ok(
      text.includes('25 Dec owner order'),
      `${name} must name the owner order that ships /avai while the worksheet is unsigned`,
    )
  }
})

test("the intro's decorative Tamil glyphs are named in the worksheet", () => {
  assert.ok(
    literals(INTRO).every((text) => text.length === 1),
    'the intro now carries copy, which must be listed like any other string',
  )
  const source = readFileSync(new URL(`../../${INTRO}`, import.meta.url), 'utf8')
  const drawn = new Set(source.match(/[\u0B80-\u0BFF]/g) ?? [])
  assert.ok(drawn.size > 0, 'AvaiIntro.jsx no longer draws Tamil glyphs')
  assert.ok(
    squash(DOC).includes('அ ஔ'),
    'the worksheet must name the decorative glyph range (அ … ஔ) so a reviewer knows it was seen',
  )
})

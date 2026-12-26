/**
 * avaiBrand.test.js — one logo, one reference.
 *
 * The logo used to be a string copied into five files (the mark component, the
 * onboarding seal, the floating launcher, the 3D Bubble texture and the pulavar
 * roster). That is how a logo drifts, and it is what made the official stone
 * artwork a five-file change instead of a one-line one.
 *
 * These assertions pin the single source of truth. They deliberately do **not**
 * pin which artwork is official — that is the owner's call, and when it changes,
 * `data/avaiBrand.js` (and `AvaiMark`) are the only places that move.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { AVAI_MARK, AVAI_MARK_BRONZE, MARK_ASPECT, avaiMarkFor } from './avaiBrand.js'

/** Source without comments: a comment may name a path that the code must not. */
const code = (path) =>
  readFileSync(new URL(path, import.meta.url), 'utf8')
    .replace(/\{?\/\*[\s\S]*?\*\/\}?/g, '')
    .replace(/^\s*\/\/.*$/gm, '')

test('the brand pairing is Bronze on Ink, Deep Bronze on Cream', () => {
  assert.equal(avaiMarkFor(true), AVAI_MARK_BRONZE, 'dark surface takes the bronze mark')
  assert.equal(avaiMarkFor(false), AVAI_MARK, 'light surface takes the ink mark')
  assert.equal(MARK_ASPECT, 88 / 100, 'the 88:100 aspect ratio is preserved, not stretched')
})

test('every referenced mark file actually exists in the brand kit', () => {
  for (const src of [AVAI_MARK, AVAI_MARK_BRONZE]) {
    const file = new URL(`../../public${src}`, import.meta.url)
    assert.doesNotThrow(() => readFileSync(file), `${src} must exist`)
  }
})

test('no app file hardcodes a logo path — they all read from avaiBrand', () => {
  const FILES = [
    'components/avai/app/parts.jsx',
    'components/avai/app/Onboarding.jsx',
    'components/avai/FloatingAvai.jsx',
    'components/avai/app/mandapam/MandapamScene.jsx',
    'data/pulavars.js',
  ]
  for (const file of FILES) {
    const source = code(`../${file}`)
    assert.ok(
      !/['"`]\/brand\/avai\/avai-mark/.test(source),
      `${file} must not hardcode a mark path — import it from data/avaiBrand`,
    )
  }
})

test('the mark component derives one source and one aspect ratio', () => {
  const parts = code('../components/avai/app/parts.jsx')
  assert.match(parts, /import \{ avaiMarkFor, MARK_ASPECT \} from '\.\.\/\.\.\/\.\.\/data\/avaiBrand'/)
  assert.match(
    parts,
    /const src = avaiMarkFor\(isDark \|\| onInk\)/,
    'the theme picks the variant, not a literal; `onInk` overrides for surfaces that are dark in both rooms',
  )
  assert.match(parts, /height=\{Math\.round\(width \/ MARK_ASPECT\)\}/, 'height comes from the aspect ratio')
  assert.ok(!/avai-mark/.test(parts), 'no path left in the component')
})

test('the stone logo button reuses that same component', () => {
  const stone = code('../components/avai/app/StoneLogo.jsx')
  assert.match(stone, /import \{ AvaiMark \} from '\.\/parts'/, 'the slab paints the official mark')
  assert.ok(!/\.svg/.test(stone), 'and carries no path of its own')
})

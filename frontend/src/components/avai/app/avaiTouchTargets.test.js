/**
 * avaiTouchTargets — a phone tap needs 44 px in BOTH directions.
 *
 * `index.css` carries the global 44 px rule, but it lives in `@layer base` and
 * sets `min-height` only. Two things follow, and both are pinned here:
 *
 *   1. an unlayered rule beats a layer, so avai.css's own `.av-chip`
 *      (`min-height: 2.2rem`) and `.av-icon-btn` (`width/height: 2.2rem`, which
 *      at the 18 px phone root is 39.6 px) were winning on a phone;
 *   2. an `<a class="av-icon-btn">` is not a `button` and not `a.btn`, so the
 *      base rule never matched it at all — no height, no width.
 *
 * avai.css therefore pins both axes for the three controls that were under the
 * target. These assertions read the stylesheet, as every other layout test in
 * this folder does: there is no DOM runner in this project.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const strip = (text) => text.replace(/\/\*[\s\S]*?\*\//g, '')
const css = strip(readFileSync(new URL('./avai.css', import.meta.url), 'utf8'))
const index = strip(readFileSync(new URL('../../../index.css', import.meta.url), 'utf8'))

const TARGET_PX = '44px'
const TOUCH_QUERY = /@media\s*\(max-width:\s*767px\)\s*,\s*\(pointer:\s*coarse\)\s*\{/

/** `{ start, end, body }` for every block opened by `re` in `text`, where
    `end` is the index of the matching closing brace. */
function blocks(text, re) {
  const out = []
  for (const match of text.matchAll(new RegExp(re.source, 'g'))) {
    let depth = 0
    const open = match.index + match[0].length - 1
    for (let i = open; i < text.length; i++) {
      if (text[i] === '{') depth++
      else if (text[i] === '}') {
        depth--
        if (depth === 0) {
          out.push({ start: match.index, end: i, body: text.slice(open + 1, i) })
          break
        }
      }
    }
  }
  return out
}

/** The body of every phone/coarse-pointer media block in `text`. */
const touchBlocks = (text) => blocks(text, TOUCH_QUERY).map((b) => b.body)

/** `{ selector, decls }` for every rule inside a media body (no nesting there). */
function rules(body) {
  const out = []
  for (const match of body.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    const decls = {}
    for (const part of match[2].split(';')) {
      const at = part.indexOf(':')
      if (at > 0) decls[part.slice(0, at).trim()] = part.slice(at + 1).trim()
    }
    for (const selector of match[1].split(',')) {
      const name = selector.trim()
      if (name) out.push({ selector: name, decls })
    }
  }
  return out
}

const AVAI_TOUCH = ['.av-icon-btn', '.av-space-btn', '.av-chip', ".av-chip[data-kind='verse']"]
const avaiRules = touchBlocks(css).flatMap(rules)

test('the three avai controls clear 44px in width and height on a phone', () => {
  for (const selector of AVAI_TOUCH) {
    // The last declaration wins at equal specificity, so take the last rule
    // when the same selector is listed twice in the block.
    const rule = avaiRules.filter((r) => r.selector === selector).at(-1)
    assert.ok(rule, `${selector} has no rule in the avai phone/coarse-pointer block`)
    assert.equal(rule.decls['min-width'], TARGET_PX, `${selector} must set min-width: ${TARGET_PX}`)
    assert.equal(rule.decls['min-height'], TARGET_PX, `${selector} must set min-height: ${TARGET_PX}`)
  }
})

test('the touch block is the same phone/coarse-pointer query the base rule uses', () => {
  assert.ok(
    TOUCH_QUERY.test(css),
    'avai.css must carry a @media (max-width: 767px), (pointer: coarse) block',
  )
})

test('the global min-height rule in index.css is still there', () => {
  const base = blocks(index, /@layer\s+base\s*\{/).map((b) => b.body)
  assert.ok(base.length > 0, 'index.css keeps its @layer base blocks')
  // The 44px rule has to be *inside* a base layer block: checked in the same
  // slice, so a rule moved out of the layer fails rather than matching the two
  // patterns in different parts of the file.
  const inLayer = base.filter((body) => /min-height:\s*44px/.test(body))
  assert.ok(
    inLayer.length > 0,
    'index.css must keep its 44px min-height rule inside @layer base, or an unlayered avai rule would beat it',
  )
  assert.match(
    inLayer.join('\n'),
    /button:not\(/,
    'the 44px rule inside @layer base still names the button controls',
  )
})

test('the touch block comes last, so it wins over the smaller base sizes', () => {
  // `.av-chip { min-height: 2.2rem }`, `.av-space-tab { min-height: 1.9rem }` and
  // `.av-icon-btn { width/height: 2.2rem }` sit at the same specificity as the
  // touch rule, so file order decides the cascade. Searching *before* the block
  // (the old `lastIndexOf(s, touchAt)`) could never fail; what matters is that
  // no target selector gets a rule *after* the block's closing brace.
  const spans = blocks(css, TOUCH_QUERY)
  assert.ok(spans.length > 0, 'avai.css has a phone/coarse-pointer touch block')
  const after = css.slice(spans[spans.length - 1].end)
  assert.ok(after.trim().length >= 0)
  for (const selector of AVAI_TOUCH) {
    const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    // A rule whose selector is exactly this one: not `.av-chip:hover`, not
    // `.av-chip[data-kind='verse']` when we matched `.av-chip`.
    const rule = new RegExp(`(^|[},])\\s*${escaped}\\s*(,|\\{)`, 'm')
    assert.ok(
      !rule.test(after),
      `${selector} has a rule after the 44px touch block; at equal specificity it would win`,
    )
  }
})

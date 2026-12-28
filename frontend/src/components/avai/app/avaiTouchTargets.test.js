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

/** The body of every phone/coarse-pointer media block in `text`. */
function touchBlocks(text) {
  const out = []
  const re = new RegExp(TOUCH_QUERY.source, 'g')
  for (const match of text.matchAll(re)) {
    let depth = 0
    const open = match.index + match[0].length - 1
    for (let i = open; i < text.length; i++) {
      if (text[i] === '{') depth++
      else if (text[i] === '}') {
        depth--
        if (depth === 0) {
          out.push(text.slice(open + 1, i))
          break
        }
      }
    }
  }
  return out
}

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

const AVAI_TOUCH = ['.av-icon-btn', '.av-space-btn', '.av-chip']
const avaiRules = touchBlocks(css).flatMap(rules)

test('the three avai controls clear 44px in width and height on a phone', () => {
  for (const selector of AVAI_TOUCH) {
    const rule = avaiRules.find((r) => r.selector === selector)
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
  assert.match(
    index,
    /min-height:\s*44px/,
    'index.css must keep its 44px min-height rule for buttons and inputs',
  )
  assert.match(
    index,
    /@layer base\s*\{/,
    'index.css keeps the rule in @layer base so a utility can still override it',
  )
})

test('the touch block comes last, so it wins over the smaller base sizes', () => {
  // `.av-chip { min-height: 2.2rem }`, `.av-space-tab { min-height: 1.9rem }` and
  // `.av-icon-btn { width/height: 2.2rem }` are all the same specificity as the
  // touch rule, so file order is what decides the cascade. The 44px block must
  // sit after every one of them.
  const touchAt = css.search(TOUCH_QUERY)
  const lastTargetRule = Math.max(...AVAI_TOUCH.map((s) => css.lastIndexOf(s, touchAt - 1)))
  assert.ok(touchAt > lastTargetRule, 'the 44px touch block must come after the base sizes')
})

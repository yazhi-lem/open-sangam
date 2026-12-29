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

/** `{ prop: value }` for one declaration block. */
function decls(body) {
  const out = {}
  for (const part of body.split(';')) {
    const at = part.indexOf(':')
    if (at > 0) out[part.slice(0, at).trim()] = part.slice(at + 1).trim()
  }
  return out
}

/** `{ selector, decls }` for every rule inside a media body (no nesting there). */
function rules(body) {
  const out = []
  for (const match of body.matchAll(/([^{}]+)\{([^{}]*)\}/g)) {
    const parsed = decls(match[2])
    for (const selector of match[1].split(',')) {
      const name = selector.trim()
      if (name) out.push({ selector: name, decls: parsed })
    }
  }
  return out
}

/** `decls` of the first rule in `text` whose selector is exactly `selector`. */
function firstRule(text, selector) {
  const escaped = selector.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const match = text.match(new RegExp(`(?:^|[}\\n])\\s*${escaped}\\s*\\{([^{}]*)\\}`, 'm'))
  return match ? decls(match[1]) : null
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

/* ---- dock / stone switch: they must not share the bottom strip ---------- *
 *
 * The 44px target widened `.av-space-dock` to 7 x 44px + gaps + padding, while
 * the stone switch stays pinned bottom-left at z-index 45 over the dock's 3.
 * Past ~411px the right-anchored dock starts left of the stone's right edge and
 * the stone swallows the dock's first button, so avai.css lifts the stone above
 * the dock on the mandapam surface. These assertions recompute that from the
 * stylesheet: the numbers below are derived, never restated.
 */

// `index.css` sets `html { font-size: 1.125rem }` at max-width 639px, so the
// phone root is 18px and every rem in the dock/stone rules is 18 x n.
const PHONE_REM = 18
const DOCK_QUERY = /@media\s*\(max-width:\s*700px\)\s*\{/
const LIFT_SELECTOR = '.avai-app:has(.av-mandapam) .av-stone-switch'

const dockRules = blocks(css, DOCK_QUERY).flatMap((b) => rules(b.body))
const liftRule = dockRules.filter((r) => r.selector === LIFT_SELECTOR).at(-1)

/** `0.6rem` -> 10.8 at the phone root. */
const remToPx = (value) => {
  const match = /^(-?[\d.]+)rem$/.exec(String(value).trim())
  assert.ok(match, `expected a plain rem value, got ${JSON.stringify(value)}`)
  return Number(match[1]) * PHONE_REM
}

/** Class/attribute-level count: enough to compare two class-only selectors. */
const classCount = (selector) => (selector.match(/\.[A-Za-z][\w-]*|\[[^\]]*\]/g) || []).length

test('the stone switch lifts above the dock on the mandapam surface', () => {
  assert.ok(liftRule, `avai.css must lift ${LIFT_SELECTOR} while the dock is on screen`)
  assert.equal(
    liftRule.decls.bottom,
    'calc(var(--av-tabbar) + env(safe-area-inset-bottom) + 4.2rem)',
    'the lift must stay relative to the tab bar, so safe-area insets cancel out',
  )
})

test('the lift cannot fire where there is no dock', () => {
  const stoneSelectors = dockRules.map((r) => r.selector).filter((s) => s.includes('.av-stone-switch'))
  assert.ok(stoneSelectors.includes(LIFT_SELECTOR), `the dock block must name ${LIFT_SELECTOR}`)
  for (const selector of stoneSelectors) {
    assert.ok(
      !selector.includes('data-in-mandapam'),
      `${selector} keys off data-in-mandapam, which is also true on /avai/home and /avai/read — neither mounts the dock`,
    )
  }
})

test('the lift clears the dock box it would otherwise sit on', () => {
  assert.ok(liftRule, `avai.css must lift ${LIFT_SELECTOR}`)

  // Everything below is read back out of the stylesheet, so a later change to
  // the dock's padding, border or target size re-derives the requirement.
  const dockBase = firstRule(css, '.av-space-dock')
  assert.ok(dockBase, '.av-space-dock has a base rule')
  const dockMobile = dockRules.filter((r) => r.selector === '.av-space-dock').at(-1)
  assert.ok(dockMobile, '.av-space-dock has a phone rule that right-anchors it')

  const buttonPx = Number.parseInt(TARGET_PX, 10)
  const dockTarget = avaiRules.filter((r) => r.selector === '.av-space-btn').at(-1)
  assert.equal(dockTarget?.decls['min-height'], TARGET_PX, 'the dock button still pins 44px')

  const dockHeight =
    buttonPx + 2 * remToPx(dockBase.padding) + 2 * Number.parseInt(dockBase.border, 10)
  const dockTop = remToPx(dockMobile.decls.bottom) + dockHeight

  const liftRem = /\+ ([\d.]+)rem\)$/.exec(liftRule.decls.bottom)
  assert.ok(liftRem, 'the lift ends in a rem offset that can be measured')
  const liftPx = remToPx(`${liftRem[1]}rem`)

  assert.ok(
    liftPx - dockTop >= 2,
    `the stone bottom (${liftPx}px) must sit at least 2px above the dock top (${dockTop}px), else it covers the first button again`,
  )
})

test('the lift outranks the composer and base stone rules on its own', () => {
  assert.ok(liftRule, `avai.css must lift ${LIFT_SELECTOR}`)
  // The composer lift is (0,2,0) and the bare `.av-stone-switch` is (0,1,0);
  // at anything but (0,3,0) the lift would depend on file order instead.
  const composer = ".av-stone-switch[data-has-composer='true']"
  assert.ok(
    classCount(LIFT_SELECTOR) > classCount(composer),
    `${LIFT_SELECTOR} must be more specific than ${composer} without !important`,
  )
})

test('the lift moves the stone and nothing else', () => {
  assert.ok(liftRule, `avai.css must lift ${LIFT_SELECTOR}`)
  assert.deepEqual(
    Object.keys(liftRule.decls),
    ['bottom'],
    'the overlap fix may only move the stone; the 44px widths and heights stay put',
  )
})

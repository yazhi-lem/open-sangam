/**
 * avaiDockLayout — the mandapam dock must not collide with the stone switch,
 * and the focus card must not sit on the dock.
 *
 * Both are layout facts that only show up at a phone width once the touch
 * targets are 44px: the dock grows from ~274px to ~330px, which used to reach
 * 49.8px into the switch box at 360px and 19.9px at 390px (measured in the
 * rendered page), and left the focus card 7.64px above the dock. There is no
 * DOM runner in this project, so the test reads the stylesheet (as
 * MandapamView.layout.test.js does) and does the arithmetic itself, at 360 and
 * 390 px, and at the 420px breakpoint.
 *
 * The button size is taken as the worst case (44px) whether or not the touch
 * block is on this commit yet, so the assertion holds before and after #346.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const strip = (text) => text.replace(/\/\*[\s\S]*?\*\//g, '')
const appCss = strip(readFileSync(new URL('./avai.css', import.meta.url), 'utf8'))
const indexCss = strip(readFileSync(new URL('../../../index.css', import.meta.url), 'utf8'))
const view = readFileSync(new URL('./MandapamView.jsx', import.meta.url), 'utf8')

const BUTTONS = (view.match(/className="av-space-btn"/g) ?? []).length
const MENU_GAP = 8 // px of air the dock keeps from the stone switch and the card from the dock
// The "கேள்" label under the stone switch is wider (~50px measured in the
// rendered page) than the 46px svg, and the switch box adds 0.2rem padding
// either side. The dock has to clear that box, not the svg alone.
const SWITCH_TAG_PX = 50

/** Flat rules: { selector, decls, media } in source order. */
function parseCss(text, media = null) {
  const out = []
  let i = 0
  while (i < text.length) {
    const open = text.indexOf('{', i)
    if (open === -1) break
    const prelude = text.slice(i, open).trim()
    let depth = 0
    let close = open
    for (let j = open; j < text.length; j++) {
      if (text[j] === '{') depth++
      else if (text[j] === '}') {
        depth--
        if (depth === 0) {
          close = j
          break
        }
      }
    }
    const body = text.slice(open + 1, close)
    if (prelude.startsWith('@media')) {
      const min = prelude.match(/min-width:\s*([\d.]+)(px|rem)/)
      const max = prelude.match(/max-width:\s*([\d.]+)(px|rem)/)
      const px = (m) => (m ? Number(m[1]) * (m[2] === 'rem' ? 16 : 1) : null)
      out.push(...parseCss(body, { minPx: px(min), maxPx: px(max), coarse: /pointer:\s*coarse/.test(prelude) }))
    } else if (!prelude.startsWith('@')) {
      const decls = {}
      for (const part of body.split(';')) {
        const at = part.indexOf(':')
        if (at > 0) decls[part.slice(0, at).trim()] = part.slice(at + 1).trim()
      }
      for (const sel of prelude.split(',')) {
        const selector = sel.trim()
        if (selector) out.push({ selector, decls, media })
      }
    }
    i = close + 1
  }
  return out
}

const appRules = parseCss(appCss)
const indexRules = parseCss(indexCss)

function mediaApplies(media, vw, coarse) {
  if (!media) return true
  const widthOk =
    (media.minPx === null || vw >= media.minPx) && (media.maxPx === null || vw <= media.maxPx)
  // `@media (max-width: 767px), (pointer: coarse)` is an OR: either matches.
  return media.coarse ? widthOk || coarse : widthOk
}

/** Merged declarations for `selector` at viewport `vw`. */
function declsFor(rules, vw, selector, coarse = false) {
  const out = {}
  for (const rule of rules) {
    if (rule.selector !== selector) continue
    if (!mediaApplies(rule.media, vw, coarse)) continue
    Object.assign(out, rule.decls)
  }
  return out
}

/** `2rem` / `44px` / `calc(0.65rem + 46px + 8px)` -> px. */
function toPx(raw, rootPx) {
  if (raw == null) return null
  const v = raw.trim()
  const calc = v.match(/^calc\((.*)\)$/)
  if (calc) {
    return calc[1]
      .split('+')
      .map((t) => toPx(t.trim(), rootPx))
      .reduce((a, b) => a + b, 0)
  }
  const m = v.match(/^(-?[\d.]+)(px|rem)$/)
  if (!m) return null
  return m[2] === 'px' ? Number(m[1]) : Number(m[1]) * rootPx
}

const leadingPx = (raw) => (raw ? Number.parseFloat(raw) : 0)

/** The root font-size at `vw`: index.css steps html to 1.125rem below 640px. */
function rootAt(vw) {
  const html = declsFor(indexRules, vw, 'html')
  const fs = toPx(html['font-size'], 16)
  assert.ok(fs && fs > 0, `index.css html font-size not parsed at ${vw}px`)
  return fs
}

/**
 * Geometry at `vw`, with `buttonPx` the worst-case touch target. `coarse`
 * turns on the pointer:coarse half of the touch query.
 */
function geometryAt(vw, { coarse = false, buttonPx = 44 } = {}) {
  const root = rootAt(vw)
  const dock = declsFor(appRules, vw, '.av-space-dock', coarse)
  const card = declsFor(appRules, vw, '.av-focus-card', coarse)
  const sw = declsFor(appRules, vw, '.av-stone-switch', coarse)
  const svg = declsFor(appRules, vw, '.av-stone-svg', coarse)
  const child = declsFor(appRules, vw, '.av-space-dock > .av-space-btn', coarse)

  assert.equal(BUTTONS, 7, 'MandapamView renders seven av-space-btn controls')
  assert.ok(dock.gap && dock.padding, `dock geometry not parsed at ${vw}px`)

  const gap = toPx(dock.gap, root)
  const padX = toPx(dock['padding-inline'] ?? dock.padding, root)
  const padY = toPx(dock['padding-block'] ?? dock.padding, root)
  const border = leadingPx(dock.border)
  const right = dock.right ? toPx(dock.right, root) : null
  const spacer = declsFor(appRules, vw, '.av-space-dock::after', coarse)

  const dockWidth = BUTTONS * buttonPx + (BUTTONS - 1) * gap + 2 * padX + 2 * border
  const leftInset = dock.left && dock.left !== 'auto' ? toPx(dock.left, root) : null
  const left =
    leftInset !== null
      ? leftInset
      : right !== null
        ? vw - right - dockWidth
        : null
  // The space the dock is allowed between a fixed left inset and its right inset.
  // A right-anchored dock with left:auto has no left constraint (available is the
  // viewport up to its right edge), which is why the 360px collision is a
  // separate assertion (gapToSwitch), not this one.
  const available =
    leftInset !== null && right !== null ? vw - leftInset - right : vw - (right ?? 0)
  const dockBottom = toPx(dock.bottom, root)
  const dockTop = dockBottom + 2 * border + 2 * padY + buttonPx

  const switchLeft = toPx(sw.left, root)
  const swPad = toPx(sw.padding, root) ?? 0
  const svgWidth = toPx(svg.width, root)
  const switchWidth =
    svgWidth !== null ? 2 * swPad + Math.max(svgWidth, SWITCH_TAG_PX) : null
  const switchRight = switchLeft !== null && switchWidth !== null ? switchLeft + switchWidth : null

  const cardBottom = toPx(card.bottom, root)
  const clearance = cardBottom - dockTop

  return {
    vw,
    root,
    dockWidth,
    dockLeft: left,
    dockTop,
    padY,
    spacerContent: spacer.content ?? null,
    leftInset,
    available,
    switchRight,
    gapToSwitch: left !== null && switchRight !== null ? left - switchRight : null,
    cardBottom,
    clearance,
    overflowX: dock['overflow-x'],
    childFlex: child.flex,
  }
}

test('the geometry parses the stylesheet numbers, not defaults', () => {
  const g = geometryAt(360, { buttonPx: 44 })
  assert.equal(g.root, 18, 'phone root is 18px (1.125rem) at 360px')
  assert.ok(g.dockWidth > 300, `dock width ${g.dockWidth} should reflect 7 x 44px buttons`)
  assert.equal(g.switchRight, 68.9, 'switch box right edge includes the 50px tag and its padding')
})

test('the dock clears the stone switch at 360, 390, 420 and 421 px with 44px targets', () => {
  for (const vw of [360, 390, 420, 421]) {
    const g = geometryAt(vw)
    assert.ok(
      g.gapToSwitch >= MENU_GAP - 1e-9,
      `at ${vw}px the dock starts at ${g.dockLeft.toFixed(1)}px, ${(-g.gapToSwitch).toFixed(1)}px inside the switch (needs >= ${MENU_GAP}px clear)`,
    )
  }
})

test('a dock too wide for the gap scrolls; it never clips or hides a control', () => {
  for (const vw of [360, 390]) {
    const g = geometryAt(vw)
    assert.ok(g.leftInset !== null, `at ${vw}px the narrow rule must give the dock a left inset so it clears the switch`)
    assert.ok(
      g.dockWidth > g.available,
      `at ${vw}px the 44px dock should need to scroll (width ${g.dockWidth.toFixed(1)} vs ${g.available.toFixed(1)} available)`,
    )
    assert.equal(g.overflowX, 'auto', `at ${vw}px the dock must scroll, not clip`)
    assert.equal(g.childFlex, '0 0 auto', 'dock buttons keep their width; none is squeezed below 44px')
    // overflow-x: auto also clips vertically, so the padding has to leave room
    // for the 2px focus outline + 2px offset (4px) with margin to spare.
    assert.ok(
      g.padY - 4 >= 2,
      `at ${vw}px dock padding-block is ${g.padY.toFixed(1)}px — only ${(g.padY - 4).toFixed(1)}px left for the focus ring`,
    )
    // A spacer keeps the last button off the pill edge when the browser drops
    // padding-right at the scroll end.
    assert.equal(g.spacerContent, "''", 'the dock keeps a trailing scroll spacer')
  }
})

test('with the pre-#346 36px buttons the dock clears the switch and fits at 390px', () => {
  for (const vw of [360, 390]) {
    const g = geometryAt(vw, { buttonPx: 36 })
    assert.ok(
      g.gapToSwitch >= MENU_GAP - 1e-9,
      `at ${vw}px the 36px dock also clears the switch (${g.gapToSwitch.toFixed(1)}px)`,
    )
  }
  const g390 = geometryAt(390, { buttonPx: 36 })
  assert.ok(
    g390.dockWidth <= g390.available,
    `at 390px the 36px dock fits without scrolling (${g390.dockWidth.toFixed(1)} <= ${g390.available.toFixed(1)})`,
  )
})

test('the focus card keeps at least 8px above the dock at 360 and 390px', () => {
  for (const vw of [360, 390]) {
    const g = geometryAt(vw)
    assert.ok(
      g.clearance >= MENU_GAP - 1e-9,
      `at ${vw}px the card bottom is ${g.cardBottom.toFixed(1)}px and the dock top ${g.dockTop.toFixed(1)}px — ${g.clearance.toFixed(2)}px clear`,
    )
  }
})

test('the coarse-pointer desktop layout keeps the same 8px clearance', () => {
  const g = geometryAt(1000, { coarse: true, buttonPx: 44 })
  assert.equal(g.root, 20, 'desktop root is 20px (1.25rem) at 1000px')
  assert.ok(
    g.clearance >= MENU_GAP - 1e-9,
    `coarse-pointer desktop: card ${g.cardBottom.toFixed(1)}px vs dock top ${g.dockTop.toFixed(1)}px — ${g.clearance.toFixed(2)}px clear`,
  )
})

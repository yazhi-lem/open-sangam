/**
 * MandapamView.layout.test.js — layout contract for the full-bleed மண்டப நிலை.
 *
 * The mandapam is the app's main experience: the 3D scene owns the whole surface,
 * with no permanent side panel and no height cap that would push part of the hall
 * below a scroll. That layout is already the shipped behaviour; nothing here
 * changes it. This file only makes it **asserted**, because a contract that is
 * true by accident is one refactor away from being false again.
 *
 * Read from source rather than rendered: this project runs plain `node:test` with
 * no DOM runner, and adding one would be a dependency for a four-line guarantee.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const view = readFileSync(new URL('./MandapamView.jsx', import.meta.url), 'utf8')
const css = readFileSync(new URL('./avai.css', import.meta.url), 'utf8')

/** The sidebar and its cards were deleted; nothing should re-introduce them. */
const REMOVED_CLASSES = [
  'av-mandapam-panel',
  'av-mandapam-courtyard',
  'av-mandapam-lead',
  'av-mandapam-hint',
  'av-room-cards',
  'av-room-card',
  'av-zones',
  'av-zone-btn',
  'av-zone-name',
  'av-zone-theme',
]

test('the view has no permanent side panel', () => {
  for (const cls of REMOVED_CLASSES) {
    assert.ok(!view.includes(cls), `MandapamView.jsx must not use ${cls}`)
  }
  // The deleted sidebar was the only `<section>` in this file; a new one would
  // be a new panel by construction.
  assert.ok(!/<section[\s>]/.test(view), 'no <section> panel in the view')
})

// The class-name scan above only knows the panels that were deleted. A side
// panel rebuilt under a new class name would slip past it, so the element that
// carried the old one is pinned too: `<aside>` is the panel element, and the
// only one this file may hold is the transient focus card.
test('only the transient focus card may be an <aside>', () => {
  const asides = [...view.matchAll(/<aside\b[^>]*>/g)].map((m) => m[0])
  assert.equal(asides.length, 1, 'exactly one <aside> — a second one is a new panel')
  assert.ok(asides[0].includes('av-focus-card'), 'the single <aside> must be the focus card')
})

test('the scene owns one full-bleed viewport and nothing sits beside it', () => {
  assert.equal((view.match(/<MandapamStage/g) ?? []).length, 1, 'exactly one MandapamStage')

  const root = view.indexOf('className="av-mandapam"')
  const viewport = view.indexOf('className="av-mandapam-viewport"')
  const stage = view.indexOf('<MandapamStage')
  assert.ok(root !== -1 && viewport !== -1 && stage !== -1, 'root, viewport and stage all present')
  assert.ok(root < viewport && viewport < stage, 'stage renders inside the viewport wrapper')

  // The viewport is the last child: after its closing tag only the root closes.
  const tail = view.slice(view.lastIndexOf('</aside>') === -1 ? stage : view.lastIndexOf('</aside>'))
  for (const cls of REMOVED_CLASSES) {
    assert.ok(!tail.includes(cls), `nothing permanent after the scene (${cls})`)
  }
})

test('the transient focus card and the 3D controls survive', () => {
  assert.ok(view.includes('av-focus-card'), 'focus card kept — it closes back to the scene')
  assert.ok(view.includes('av-space-dock'), 'on-canvas navigation dock kept')
  assert.ok(view.includes('av-space-views'), 'camera view chips kept')
})

test('the stylesheet carries no sidebar, card or zone-list rules', () => {
  for (const cls of REMOVED_CLASSES) {
    const re = new RegExp(`\\.${cls}[\\s,{:]`, 'm')
    assert.ok(!re.test(css), `avai.css must not style .${cls}`)
  }
  // The 3D zone labels are a different feature and must survive the cleanup.
  assert.ok(css.includes('.av-zone-label'), '3D zone labels must stay styled')
})

test('the viewport is full-bleed and never capped', () => {
  assert.ok(!/70svh/.test(css), 'no 70svh viewport cap')
  assert.ok(!/min-height:\s*29rem/.test(css), 'no fixed 29rem floor on the viewport')

  const viewport = css.match(/\.av-mandapam-viewport\s*{([^}]*)}/)
  assert.ok(viewport, '.av-mandapam-viewport rule exists')
  assert.match(viewport[1], /flex:\s*1(\s+1\s+auto)?;/, 'viewport grows to fill the surface')
  assert.match(viewport[1], /overflow:\s*hidden/, 'the viewport clips the scene — it never scrolls')
  assert.ok(!/height:\s*\d/.test(viewport[1]), 'no fixed viewport height')

  const pageRules = [...css.matchAll(/\.av-mandapam\s*{([^}]*)}/g)].map((m) => m[1])
  assert.ok(pageRules.length > 0, '.av-mandapam rule exists')
  for (const body of pageRules) {
    assert.ok(!/flex-direction:\s*row/.test(body), 'no two-column desktop layout (scene + sidebar)')
    assert.ok(!/overflow-y:\s*auto/.test(body), 'the page does not scroll a panel below the scene')
  }
})

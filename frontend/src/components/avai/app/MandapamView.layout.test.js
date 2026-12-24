/**
 * MandapamView.layout.test.js — layout contract for the full-bleed மண்டப நிலை.
 *
 * The mandapam page is the app's main experience and must stay immersive: the 3D
 * scene owns the whole surface, with no permanent side panel. These assertions
 * read the source and stylesheet (there is no DOM test runner in this project)
 * so that a panel, a height-capped viewport, or a two-column desktop layout
 * cannot creep back in unnoticed.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const view = readFileSync(new URL('./MandapamView.jsx', import.meta.url), 'utf8')
const css = readFileSync(new URL('./avai.css', import.meta.url), 'utf8')

/** The sidebar and its cards were deleted; nothing should re-introduce them. */
const SIDEBAR_CLASSES = [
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

test('the mandapam view has no permanent side panel', () => {
  for (const cls of SIDEBAR_CLASSES) {
    assert.ok(!view.includes(cls), `MandapamView.jsx must not use ${cls}`)
  }
  assert.ok(!/<section[^>]*className="av-mandapam-panel"/.test(view), 'no panel section')
})

test('the scene owns exactly one full-bleed viewport', () => {
  const stages = view.match(/<MandapamStage/g) ?? []
  assert.equal(stages.length, 1, 'exactly one MandapamStage')

  const viewport = view.indexOf('av-mandapam-viewport')
  const stage = view.indexOf('<MandapamStage')
  assert.ok(viewport !== -1 && stage !== -1, 'viewport wrapper and stage both present')
  assert.ok(stage > viewport, 'the stage renders inside the viewport wrapper')

  // The scene keeps the whole surface: no sibling content column beside it.
  const closing = view.lastIndexOf('</div>', view.lastIndexOf('</aside>'))
  const afterViewport = view.slice(view.lastIndexOf('</aside>') === -1 ? stage : view.lastIndexOf('</aside>'), closing + 6)
  assert.ok(!/av-room-card|av-mandapam-panel/.test(afterViewport), 'nothing permanent after the scene')
})

test('the transient focus card and the 3D controls survive', () => {
  assert.ok(view.includes('av-focus-card'), 'focus card kept (transient, closes back to the scene)')
  assert.ok(view.includes('av-space-dock'), 'on-canvas dock kept')
  assert.ok(view.includes('av-space-views'), 'camera view chips kept')
})

test('the stylesheet carries no sidebar, card or zone-list rules', () => {
  for (const cls of SIDEBAR_CLASSES) {
    // `.av-zone` list rules are gone; `.av-zone-label` (3D labels) must stay.
    const re = new RegExp(`\\.${cls}[\\s,{:]`, 'm')
    assert.ok(!re.test(css), `avai.css must not style .${cls}`)
  }
  assert.ok(css.includes('.av-zone-label'), 'the 3D zone labels must survive')
})

test('the viewport is full-bleed on every breakpoint', () => {
  assert.ok(!/70svh/.test(css), 'no viewport height cap (70svh)')
  assert.ok(!/min-height:\s*29rem/.test(css), 'no fixed 29rem floor on the viewport')

  const rule = css.match(/\.av-mandapam-viewport\s*{([^}]*)}/)
  assert.ok(rule, '.av-mandapam-viewport rule exists')
  assert.match(rule[1], /flex:\s*1 1 auto/, 'viewport grows to fill')
  assert.match(rule[1], /min-height:\s*0/, 'viewport can shrink (no overflow)')

  const mandapamRules = [...css.matchAll(/\.av-mandapam\s*{([^}]*)}/g)].map((m) => m[1])
  assert.ok(mandapamRules.length > 0, '.av-mandapam rule exists')
  for (const body of mandapamRules) {
    assert.ok(!/flex-direction:\s*row/.test(body), 'no two-column desktop layout')
    assert.ok(!/overflow-y:\s*auto/.test(body), 'the scene page does not scroll a panel below it')
  }
})

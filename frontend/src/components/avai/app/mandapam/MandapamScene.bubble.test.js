/**
 * MandapamScene.bubble.test.js — the two Bubble replacements in the mandapam,
 * pinned so a later edit cannot quietly bring the statue or the குத்துவிளக்கு
 * back.
 *
 * Read from source for the same reason as MandapamView.layout.test.js: the
 * suite is plain `node:test` with no WebGL/DOM runner.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const scene = readFileSync(new URL('./MandapamScene.jsx', import.meta.url), 'utf8')
// The mandapam only: World() keeps its own grounded heritage monolith on the island.
const mandapam = scene.slice(scene.indexOf('function Mandapam({'), scene.indexOf('function applyCameraGoal('))
const bubble = scene.slice(scene.indexOf('function GlowBubble('), scene.indexOf('function Mandapam({'))

test('the one Bubble component keeps its original glass, glow and size', () => {
  assert.ok(bubble.length > 0, 'GlowBubble exists')
  assert.match(bubble, /sphereGeometry args=\{\[radius, 56, 36\]\}/, 'same sphere segments')
  assert.match(bubble, /opacity=\{0\.24\}/, 'same transparency')
  assert.match(bubble, /clearcoatRoughness=\{0\.03\}/, 'same clearcoat gloss')
  assert.match(bubble, /planeGeometry args=\{\[glowSize, glowSize\]\}/, 'same golden halo plane')
})

test('the Bubble above the lotus no longer carries the AVAI statue or its mark', () => {
  assert.ok(!mandapam.includes('AvaiMonolith'), 'the standing stone is gone from the mandapam')
  assert.ok(!scene.includes('useMarkTexture'), 'the mark texture plane is gone')
  assert.ok(!scene.includes("mark: '/brand/avai/"), 'the mark asset paths are gone')
})

test('the central குத்துவிளக்கு is gone and its place is taken by the same Bubble', () => {
  assert.ok(!mandapam.includes('KutthuVilakku'), 'the bronze lamp mesh is no longer rendered')
  assert.ok(!mandapam.includes('wickPositions'), 'the five wicks are gone')
  assert.equal((mandapam.match(/<GlowBubble\b/g) ?? []).length, 2, 'GlowBubble is used twice')
  assert.equal((mandapam.match(/radius=\{BUBBLE\.radius\}/g) ?? []).length, 1, 'the lotus Bubble keeps its original radius')
  assert.match(mandapam, /radius=\{lampBubbleRadius\}/, 'the dais Bubble uses the dais-sized radius')
  assert.match(
    mandapam,
    /glowSize=\{\(BUBBLE\.monolithHeight \* 1\.65 \* lampBubbleRadius\) \/ BUBBLE\.radius\}/,
    'the dais halo keeps the lotus Bubble\'s own glow proportion',
  )
})

test('the dais Bubble is small enough to be seen as a Bubble from the interior camera', () => {
  // The interior camera stands 14 m from the centre (mandapamCamera VIEWS.interior):
  // at the lotus Bubble's 15.5 m radius the eye is inside the shell and only the
  // halo shows, which is the glare the centre Bubble was scaled down to fix.
  const radius = Number(mandapam.match(/const lampBubbleRadius = ([\d.]+)/)?.[1])
  assert.ok(radius > 0 && radius < 14, `lampBubbleRadius ${radius} must sit inside the 14 m interior camera`)
  const gap = Number(mandapam.match(/lampBubbleY = lampBaseY \+ lampBubbleRadius \+ ([\d.]+)/)?.[1])
  assert.ok(gap > 0.65, `float gap ${gap} clears the bubble's own 0.65 m bob`)
})

test('the lamp lighting and the click targets survive', () => {
  assert.ok(mandapam.includes('pedestalPetals'), 'the rooftop pedestal replaces the pink lotus in place')
  assert.ok(mandapam.includes('lampLight'), 'the lamp point lights are untouched')
  assert.ok(mandapam.includes('handleLampClick'), 'the lamp click target survives on the new Bubble')
  assert.ok(mandapam.includes('handleBubbleClick'), 'the lotus Bubble click target survives')
})

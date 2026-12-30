/**
 * mandapamStone.steps.test.js — the staircase on all four sides: one wide
 * central flight of twelve evenly spaced steps with its rails, and nothing
 * else. The ramps and the extra side steps round the plinth are gone.
 *
 * Read from source for the same reason as the other mandapam source-scan tests:
 * plain `node:test` has no WebGL runner here.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { PODIUM_HALF, PODIUM_TOP, STAIRS, STAIR_EDGE } from './mandapamPlan.js'

const stone = readFileSync(new URL('./mandapamStone.js', import.meta.url), 'utf8')
const scene = readFileSync(new URL('./MandapamScene.jsx', import.meta.url), 'utf8')
const approaches = stone.slice(stone.indexOf('export function buildApproaches'))

test('the central flight has twelve clean, evenly spaced steps over the full rise', () => {
  const inner = PODIUM_HALF - 0.4
  const tread = (STAIR_EDGE - inner) / STAIRS.count
  const rise = PODIUM_TOP / STAIRS.count
  assert.equal(STAIRS.count, 12)
  assert.equal(STAIRS.width, 12, 'a wide central flight')
  assert.ok(Math.abs(inner + tread * STAIRS.count - STAIR_EDGE) < 1e-9, 'the treads fill the run')
  assert.ok(Math.abs(rise * STAIRS.count - PODIUM_TOP) < 1e-9, 'the rises fill the height')
  assert.ok(STAIRS.width / 2 < 6.3, 'the balustrade rails still stand just outside the flight')
})

test('there are no extra steps beside the flights', () => {
  assert.ok(!('flank' in STAIRS), 'STAIRS carries no flanking tier spec')
  assert.ok(!/flankTiers|flankInner|capH/.test(approaches), 'no tiered platform geometry is built')
  // The Deepa Sthambam lamp row stays where it was, clear of the stair flights
  assert.ok(scene.includes('row(PODIUM_BASE + 2.4, 0, 8.6, 1.25)'), 'the lamp row has not moved')
  assert.ok(STAIRS.width / 2 < 8.6 - 1.25, 'the flight (6 m half-width) stays clear of the lamp row at 8.6 m')
})

test('the central flight and its rails stand on all four sides', () => {
  assert.ok(!/i % 2 === 0/.test(approaches), 'no front/back-only axis filter')
  const loop = approaches.indexOf('ENTRY_AXES.forEach(')
  const flight = approaches.indexOf('for (let k = 0; k < count; k++)')
  const rails = approaches.indexOf('rails.push(')
  assert.ok(loop !== -1 && flight > loop && rails > loop, 'flight and rails are built inside the per-axis loop')
  assert.equal((approaches.match(/rails\.push\(/g) ?? []).length, 1, 'one rail pair per axis, mirrored on both sides')
})

test('the two long side ramps are gone, the rails and materials stay', () => {
  assert.ok(!/const run = 43\b/.test(approaches), 'the 43 m ramp run is gone')
  assert.ok(!/ramps\.push\(/.test(approaches), 'no ramp geometry is built')
  assert.ok(!/ramps/.test(approaches), 'buildApproaches no longer returns ramps')
  assert.match(approaches, /rails\.push\(/, 'rails still placed')
  assert.match(scene, /approaches\.steps.*material=\{mats\.stepStone\}/, 'the steps use the light-grey stone')
  assert.ok(!/approaches\.ramps/.test(scene), 'the scene renders no ramp mesh')
})

import test from 'node:test'
import assert from 'node:assert/strict'
import { BUBBLE, PETALS, PILLAR_RINGS, PODIUM, PODIUM_TOP, lotusOutline, lotusRadius, pillarPlacements } from './mandapamPlan.js'

test('the lotus outline stays between the notch and the petal tip', () => {
  const pts = lotusOutline(3, 200)
  for (const [x, z] of pts) {
    const r = Math.hypot(x, z)
    assert.ok(r <= 3 + 1e-9 && r >= 3 * 0.88 - 1e-9, `radius ${r}`)
  }
  assert.ok(Math.abs(lotusRadius(0, 3) - 3) < 1e-9, 'a petal tip sits on the circle')
  assert.ok(Math.abs(lotusRadius(Math.PI / PETALS, 3) - 3 * 0.88) < 1e-9, 'a notch cuts in by the depth')
})

test('the podium steps inwards as it rises', () => {
  for (let i = 1; i < PODIUM.length; i++) assert.ok(PODIUM[i].radius < PODIUM[i - 1].radius)
  assert.ok(Math.abs(PODIUM_TOP - PODIUM.reduce((s, t) => s + t.height, 0)) < 1e-9)
})

test('every pillar stands on the top tier and inside its notches', () => {
  const top = PODIUM[PODIUM.length - 1].radius * 0.88
  const placements = pillarPlacements()
  assert.equal(placements.length, PILLAR_RINGS.reduce((n, r) => n + r.count, 0))
  for (const p of placements) assert.ok(Math.hypot(p.x, p.z) < top, `pillar at ${Math.hypot(p.x, p.z)}`)
})

test('the bubble floats clear above the tallest pillar', () => {
  const tallest = Math.max(...PILLAR_RINGS.map((r) => r.height))
  assert.ok(BUBBLE.y - BUBBLE.radius - BUBBLE.bob > PODIUM_TOP + tallest * 0.5)
})

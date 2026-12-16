import test from 'node:test'
import assert from 'node:assert/strict'
import {
  BUBBLE, BUBBLE_TOP, CANOPY, DEBATE_CIRCLE, ENTRY_AXES, PETALS, PILLAR, PILLAR_RING_RADII, PILLAR_TARGET, PODIUM,
  PODIUM_TOP, ROOF_TOP, lotusOutline, lotusRadius, pillarPlacements, pillarProfile, pillarRings,
} from './mandapamPlan.js'

test('the lotus outline stays between the notch and the petal tip', () => {
  for (const [x, z] of lotusOutline(3, 200)) {
    const r = Math.hypot(x, z)
    assert.ok(r <= 3 + 1e-9 && r >= 3 * 0.88 - 1e-9, `radius ${r}`)
  }
  assert.ok(Math.abs(lotusRadius(0, 3) - 3) < 1e-9)
  assert.ok(Math.abs(lotusRadius(Math.PI / PETALS, 3) - 3 * 0.88) < 1e-9)
})

test('the base steps inwards as it rises', () => {
  for (let i = 1; i < PODIUM.length; i++) assert.ok(PODIUM[i].radius < PODIUM[i - 1].radius)
})

test('the hall has exactly three hundred pillars', () => {
  assert.equal(pillarRings().reduce((s, r) => s + r.count, 0), PILLAR_TARGET)
  assert.equal(pillarPlacements().length, 300)
  assert.equal(pillarPlacements(1000).length, 1000, 'the count is a parameter, not baked in')
})

test('pillars stand on the top step, outside the debate circle, clear of the entry aisles', () => {
  const top = PODIUM[PODIUM.length - 1].radius
  for (const p of pillarPlacements()) {
    const r = Math.hypot(p.x, p.z)
    assert.ok(r > DEBATE_CIRCLE.radius + PILLAR.radius && r + PILLAR.radius < top, `r ${r}`)
    for (const axis of ENTRY_AXES) {
      const d = Math.abs(Math.atan2(Math.sin(p.angle - axis), Math.cos(p.angle - axis)))
      assert.ok(d * r >= 1.6 - 1e-9, `pillar in the aisle at r ${r}`)
    }
  }
  assert.ok(Math.max(...PILLAR_RING_RADII) < CANOPY.outer)
})

test('the turned profile rises and stays within its radius', () => {
  const pts = pillarProfile()
  for (let i = 1; i < pts.length; i++) assert.ok(pts[i][1] >= pts[i - 1][1])
  assert.ok(pts.every(([r]) => r <= PILLAR.radius + 1e-9))
})

test('the massing sits in the brief’s ranges', () => {
  const across = PODIUM[0].radius * 2
  assert.ok(across >= 45 && across <= 70, `diameter ${across}`)
  assert.ok(ROOF_TOP >= 10 && ROOF_TOP <= 14, `roof ${ROOF_TOP}`)
  assert.ok(BUBBLE_TOP >= 16 && BUBBLE_TOP <= 22, `crown ${BUBBLE_TOP}`)
  assert.ok(DEBATE_CIRCLE.radius * 2 >= 12 && DEBATE_CIRCLE.radius * 2 <= 18)
  assert.ok(BUBBLE.y - BUBBLE.radius < ROOF_TOP + 0.5, 'the Bubble sits in its crown, it does not float off')
  assert.ok(PODIUM_TOP > 2)
})

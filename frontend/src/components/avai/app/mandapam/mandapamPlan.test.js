import test from 'node:test'
import assert from 'node:assert/strict'
import {
  AGAMA_AXIS,
  AGAMA_KONAS,
  BUBBLE,
  BUBBLE_TOP,
  COUNCIL_SEAT_COUNT,
  COUNCIL_SEAT_RADIUS,
  DEBATE_CIRCLE,
  ENTRY_AXES,
  GOPURAM,
  GOPURAM_TOP,
  PEAK_LAYER,
  PETALS,
  PILLAR,
  PILLAR_LAYERS,
  PODIUM,
  PODIUM_TOP,
  ROOF_TOP,
  STELLATE_POINTS,
  TORANA_DISTANCE,
  TOTAL_PILLARS,
  allLayerPillarPlacements,
  councilSeatPlacements,
  haraKutaPlacements,
  lotusOutline,
  lotusRadius,
  pancharathaOutline,
  pillarPlacements,
  pillarProfile,
  pillarRings,
  stellateOutline,
} from './mandapamPlan.js'

test('the lotus outline stays between the notch and the petal tip', () => {
  for (const [x, z] of lotusOutline(3, 200)) {
    const r = Math.hypot(x, z)
    assert.ok(r <= 3 + 1e-9 && r >= 3 * 0.88 - 1e-9, `radius ${r}`)
  }
  assert.ok(Math.abs(lotusRadius(0, 3) - 3) < 1e-9)
  assert.ok(Math.abs(lotusRadius(Math.PI / PETALS, 3) - 3 * 0.88) < 1e-9)
})

test('the Kakatiya stellate outline alternates 16 sharp peaks and 16 re-entrant notches', () => {
  const pts = stellateOutline(50, STELLATE_POINTS, 0.88)
  assert.equal(pts.length, STELLATE_POINTS * 2)
  pts.forEach(([x, z], i) => {
    const r = Math.hypot(x, z)
    const expected = i % 2 === 0 ? 50 : 50 * 0.88
    assert.ok(Math.abs(r - expected) < 1e-9, `vertex ${i} radius ${r} != ${expected}`)
  })
})

test('the REF-01 pancharatha stepped courtyard outline has 20 symmetrical corner points', () => {
  const pts = pancharathaOutline()
  assert.equal(pts.length, 20)
  for (const [x, z] of pts) {
    assert.ok(Math.hypot(x, z) >= PODIUM[0].radius, 'courtyard apron frames the outer stellate plinth')
  }
})

test('the 5-course stellate Adhishthana base steps inwards as it rises', () => {
  assert.equal(PODIUM.length, 5)
  for (let i = 1; i < PODIUM.length; i++) assert.ok(PODIUM[i].radius < PODIUM[i - 1].radius)
})

test('all 300 heavy full-height thoons stand directly on PODIUM_TOP and hold 3 hollow stellate ring roofs', () => {
  assert.equal(PILLAR_LAYERS.length, 3)
  assert.deepEqual(
    PILLAR_LAYERS.map((l) => l.pillarCount),
    [140, 100, 60],
  )
  assert.equal(TOTAL_PILLARS, 300)
  assert.equal(PEAK_LAYER.strong, true)
  const { regular, strong } = allLayerPillarPlacements()
  assert.equal(regular.length, 240)
  assert.equal(strong.length, 60)
  for (const p of [...regular, ...strong]) {
    assert.equal(p.y, PODIUM_TOP, 'every full-height thoon stands on the continuous hollow floor')
  }
  assert.equal(pillarRings().reduce((s, r) => s + r.count, 0), 300)
})

test('Karṇāṭa Drāviḍa progressive multiplication places 48 Hāra Kūṭa shrines on all 3 stellate roof rims', () => {
  const kutas = haraKutaPlacements()
  assert.equal(kutas.length, STELLATE_POINTS * PILLAR_LAYERS.length)
})

test('Āgama breathability: open-sky Pradakṣiṇa rings, wide Mahā-mārga aisles, and generous intercolumniation', () => {
  for (let i = 0; i < PILLAR_LAYERS.length; i++) {
    const layer = PILLAR_LAYERS[i]
    assert.equal(layer.hollow, true)
    assert.ok(layer.canopyInner >= 17, `${layer.id} roof opens a broad hollow ring`)
    assert.ok(layer.aisleMetres >= 4.4, `${layer.id} maintains a wide cardinal Mahā-mārga avenue`)

    if (i > 0) {
      const prev = PILLAR_LAYERS[i - 1]
      assert.ok(layer.pillarHeight > prev.pillarHeight + 5, `${layer.id} thoons rise taller than ${prev.id}`)
      assert.ok(layer.canopyY > prev.roofTop + 4, `${layer.id} opens a tall sunlit clerestory above ${prev.id}`)
      assert.ok(
        prev.canopyInner - layer.canopyOuter >= 4.5,
        `${prev.id} -> ${layer.id} preserves >= 4.5 m open-to-sky Pradakṣiṇa breathing ring`,
      )
      assert.ok(Math.max(...layer.ringRadii) < Math.min(...prev.ringRadii), `${layer.id} rings sit inside ${prev.id}`)
    }

    const pts = pillarPlacements(layer.pillarCount, layer.ringRadii, layer.aisleMetres, layer.ringCounts)
    assert.equal(pts.length, layer.pillarCount)
    for (const p of pts) {
      const r = Math.hypot(p.x, p.z)
      assert.ok(r + 1.0 < layer.deckRadius, `${layer.id} pillar within podium (${r} < ${layer.deckRadius})`)
      for (const axis of ENTRY_AXES) {
        const d = Math.abs(Math.atan2(Math.sin(p.angle - axis), Math.cos(p.angle - axis)))
        assert.ok(d * r >= layer.aisleMetres - 1e-9, `${layer.id} pillar clear of Mahā-mārga at r ${r}`)
      }
    }

    for (let a = 0; a < pts.length; a++) {
      for (let b = a + 1; b < pts.length; b++) {
        const dist = Math.hypot(pts[a].x - pts[b].x, pts[a].z - pts[b].z)
        assert.ok(dist >= 4.2, `${layer.id} pillars ${a},${b} too close: ${dist.toFixed(2)} m`)
      }
    }
  }
})

test('Āgama sacred axial Sūtra and four directional Vāstu Koṇas stay ordered and clear of the plinth', () => {
  assert.ok(AGAMA_AXIS.torana > AGAMA_AXIS.dhvajastambha)
  assert.ok(AGAMA_AXIS.dhvajastambha > AGAMA_AXIS.balipitha)
  assert.ok(AGAMA_AXIS.balipitha > PODIUM[0].radius + 6, 'Balipīṭha stands clear outside the grand stairs')
  assert.equal(AGAMA_KONAS.length, 4)
  for (const k of AGAMA_KONAS) {
    assert.ok(k.radius > PODIUM[0].radius + 10, `${k.id} koṇa stands clear of the outer stellate plinth`)
  }
})

test('the turned profile rises and stays within its radius', () => {
  const pts = pillarProfile()
  for (let i = 1; i < pts.length; i++) assert.ok(pts[i][1] >= pts[i - 1][1])
  assert.ok(pts.every(([r]) => r <= PILLAR.radius + 1e-9))
})

test('the hollow flat stellate building stays wide and low, with BIG Bubble and Center AVAI Monolith above', () => {
  const width = PODIUM[0].radius * 2
  assert.ok(width / ROOF_TOP > 6, 'broad breathable horizontal Kakatiya mandapam ratio')
  assert.equal(GOPURAM.y, ROOF_TOP)
  assert.ok(GOPURAM.height <= 4, 'low Padmapitha crown ring, not a tall spire')
  assert.ok(BUBBLE.radius >= 15, 'big centerpiece Floating AVAI Bubble')
  assert.ok(BUBBLE.monolithHeight >= 22, 'big centerpiece 3D Megalithic AVAI Monolith')
  assert.ok(BUBBLE.y - BUBBLE.radius > GOPURAM_TOP + 2, 'the Bubble visibly floats above the lotus crown')
  assert.ok(BUBBLE_TOP > GOPURAM_TOP + 30)
  assert.ok(PODIUM_TOP >= 3)
})

test('the five council seats sit on the spacious hollow Brahmasthāna dais, clear of the lamp and inner thoons', () => {
  const seats = councilSeatPlacements()
  assert.equal(seats.length, COUNCIL_SEAT_COUNT)
  assert.equal(DEBATE_CIRCLE.y, PODIUM_TOP, 'Debate Circle stands on the hollow main floor')
  for (const s of seats) {
    const r = Math.hypot(s.x, s.z)
    assert.ok(Math.abs(r - COUNCIL_SEAT_RADIUS) < 1e-9)
    assert.ok(r > 3.5 && r + 2.0 < DEBATE_CIRCLE.radius, `seat radius ${r}`)
  }
  assert.ok(DEBATE_CIRCLE.radius < Math.min(...PEAK_LAYER.ringRadii) - 5.0, 'wide inner pradakṣiṇa walkway')
  assert.ok(TORANA_DISTANCE > PODIUM[0].radius + 22)
})

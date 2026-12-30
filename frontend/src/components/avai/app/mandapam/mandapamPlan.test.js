import test from 'node:test'
import assert from 'node:assert/strict'
import {
  AGAMA_AXIS,
  AGAMA_KONAS,
  BAY,
  BUBBLE,
  BUBBLE_TOP,
  COUNCIL_SEAT_COUNT,
  COUNCIL_SEAT_RADIUS,
  COURT_WALL,
  CROWN_COURSES,
  PEDESTAL,
  DEBATE_CIRCLE,
  GOPURAM,
  GOPURAM_TOP,
  LOW_LAYER,
  PEAK_LAYER,
  PETALS,
  PILLAR,
  PILLAR_LAYERS,
  PLINTH_BRICKS,
  PLINTH_PROFILE,
  PODIUM_BASE,
  PODIUM_HALF,
  PODIUM_TOP,
  ROOF_TOP,
  TORANA_DISTANCE,
  TOTAL_PILLARS,
  archPlacements,
  arithmeticOutline,
  brickPlacements,
  cofferPlacements,
  cornerHalf,
  courtWallRuns,
  councilSeatPlacements,
  gridPoints,
  haraKutaPlacements,
  lotusOutline,
  lotusRadius,
  offsetOutline,
  outlinePanels,
  pancharathaOutline,
  pillarPlacements,
  pillarProfile,
  squareOutline,
} from './mandapamPlan.js'

const near = (a, b, msg) => assert.ok(Math.abs(a - b) < 1e-9, `${msg ?? ''} ${a} vs ${b}`)

test('the lotus outline stays between the notch and the petal tip', () => {
  for (const [x, z] of lotusOutline(3, 200)) {
    const r = Math.hypot(x, z)
    assert.ok(r <= 3 + 1e-9 && r >= 3 * 0.88 - 1e-9, `radius ${r}`)
  }
  assert.ok(Math.abs(lotusRadius(0, 3) - 3) < 1e-9)
  assert.ok(Math.abs(lotusRadius(Math.PI / PETALS, 3) - 3 * 0.88) < 1e-9)
})

test('every edge of the stepped outline is straight and square to the axes', () => {
  const pts = arithmeticOutline(50)
  assert.equal(pts.length, 36)
  pts.forEach(([x0, z0], i) => {
    const [x1, z1] = pts[(i + 1) % pts.length]
    assert.equal([x1 - x0, z1 - z0].filter((d) => Math.abs(d) > 1e-9).length, 1, `edge ${i}`)
  })
  assert.equal(squareOutline(10).length, 4)
})

test('each side divides exactly 2 : 4 : 8 : 4 : 2, twenty units corner to corner', () => {
  const half = 42
  const unit = cornerHalf(half) / 10
  const pts = arithmeticOutline(half)
  const side = pts.slice(0, 10)
  const runs = []
  for (let i = 1; i < side.length; i++) {
    const run = side[i][0] - side[i - 1][0]
    if (Math.abs(run) > 1e-9) runs.push(run / unit)
  }
  assert.deepEqual(runs.map((r) => Number(r.toFixed(9))), [2, 4, 8, 4, 2])
  near(Math.max(...pts.map(([x]) => x)), half)
})

test('offsetting the outline moves every edge by the same distance and keeps it square', () => {
  const pts = arithmeticOutline(30)
  for (const d of [1.5, -0.7]) {
    offsetOutline(pts, d).forEach(([x, z], i) => {
      near(Math.abs(x - pts[i][0]), Math.abs(d))
      near(Math.abs(z - pts[i][1]), Math.abs(d))
    })
    near(Math.max(...offsetOutline(pts, d).map(([x]) => x)), 30 + d)
  }
})

test('lattice panels run forty to a side, equal, facing outwards', () => {
  for (const { canopyOuter } of PILLAR_LAYERS) {
    const pitch = cornerHalf(canopyOuter) / 20
    const panels = outlinePanels(canopyOuter)
    const full = panels.filter((p) => Math.abs(p.length - pitch) < 1e-9)
    assert.equal(full.length, 160)
    assert.equal(panels.length, 160 + 16, 'one half panel on each of the 16 steps')
    assert.equal(outlinePanels(canopyOuter, 0.7).length, panels.length)
    for (const p of full) assert.ok(Math.sin(p.angle) * p.x + Math.cos(p.angle) * p.z > 0)
  }
})

test('the REF-01 pancharatha stepped courtyard outline has 20 symmetrical straight corner points', () => {
  const pts = pancharathaOutline()
  assert.equal(pts.length, 20)
  for (const [x, z] of pts) {
    assert.ok(Math.max(Math.abs(x), Math.abs(z)) >= PODIUM_BASE, 'courtyard apron frames the outer arithmetic plinth')
  }
})

test('the plinth moulding climbs from the ground to the floor without folding back', () => {
  assert.deepEqual(PLINTH_PROFILE[0], [PODIUM_BASE - PODIUM_HALF, 0])
  assert.equal(PLINTH_PROFILE.at(-1)[1], PODIUM_TOP)
  for (let i = 1; i < PLINTH_PROFILE.length; i++) assert.ok(PLINTH_PROFILE[i][1] >= PLINTH_PROFILE[i - 1][1])
})

test('30 pillars: a 6 × 6 grid, less 4 for the court and 2 for the doorway', () => {
  assert.equal(TOTAL_PILLARS, 30)
  assert.deepEqual(PILLAR_LAYERS.map((l) => l.pillarCount), [20, 10])
  const seen = new Set()
  for (const layer of PILLAR_LAYERS) {
    const pts = pillarPlacements(layer)
    assert.equal(pts.length, layer.pillarCount)
    for (const { x, z } of pts) {
      for (const v of [x, z]) assert.equal(Math.abs(v % BAY), BAY / 2, `(${x}, ${z}) is off the grid`)
      const reach = Math.max(Math.abs(x), Math.abs(z)) + layer.shaft
      assert.ok(reach < cornerHalf(layer.canopyOuter) && reach < PODIUM_HALF, 'under its roof, on the floor')
      seen.add(`${x},${z}`)
    }
  }
  assert.equal(seen.size, 30, 'no two pillars share a grid point')
  const open = PILLAR_LAYERS.flatMap(gridPoints).filter((p) => p.open)
  assert.deepEqual(open.map(({ x, z }) => [x, z]), [[15, -5], [15, 5]], 'the doorway faces the entry axis')
})

test('one arch per bay, each landing on two grid points', () => {
  assert.deepEqual(PILLAR_LAYERS.map((l) => archPlacements(l).length), [20, 12])
  for (const layer of PILLAR_LAYERS) {
    const at = new Set(gridPoints(layer).map((p) => `${p.x},${p.z}`))
    for (const a of archPlacements(layer)) {
      const [dx, dz] = a.angle ? [0, BAY / 2] : [BAY / 2, 0]
      assert.ok(at.has(`${a.x - dx},${a.z - dz}`) && at.has(`${a.x + dx},${a.z + dz}`), JSON.stringify(a))
    }
  }
})

test('16 lattice ceilings fill the grid squares between the low and the tall pillars', () => {
  const squares = cofferPlacements()
  assert.equal(squares.length, 16)
  for (const { x, z } of squares) assert.equal(Math.max(Math.abs(x), Math.abs(z)), (LOW_LAYER.line + PEAK_LAYER.line) / 2)
})

test('the tall pillars rise clear through the low roof', () => {
  assert.ok(PEAK_LAYER.canopyY > LOW_LAYER.roofTop + 4)
  assert.ok(LOW_LAYER.canopyInner < PEAK_LAYER.line - PEAK_LAYER.shaft, 'the low roof wraps right round them')
  assert.ok(LOW_LAYER.canopyInner > DEBATE_CIRCLE.radius, 'and stays off the debate circle')
})

test('plinth bricks fill every course end to end, in running bond', () => {
  const face = offsetOutline(arithmeticOutline(PODIUM_HALF), PLINTH_BRICKS.face)
  const bricks = brickPlacements(face, PLINTH_BRICKS)
  const joints = (course) => {
    const y = PLINTH_BRICKS.y + (course + 0.5) * PLINTH_BRICKS.height
    // The middle bay of the side facing -z: one straight, uninterrupted run
    const d = Math.max(...face.map(([, z]) => z))
    return bricks
      .filter((b) => Math.abs(b.y - y) < 1e-9 && Math.abs(b.z + d - PLINTH_BRICKS.depth / 2) < 1e-6)
      .map((b) => [b.x - b.length / 2, b.x + b.length / 2])
      .sort((a, b) => a[0] - b[0])
  }
  for (let c = 0; c < PLINTH_BRICKS.courses; c++) {
    const run = joints(c)
    assert.ok(run.length > 10)
    for (let i = 1; i < run.length; i++) near(run[i][0], run[i - 1][1], 'no gap and no overlap')
  }
  const below = joints(0).slice(1).map(([x]) => x)
  for (const [x] of joints(1).slice(2, -2)) {
    assert.ok(Math.min(...below.map((b) => Math.abs(b - x))) > PLINTH_BRICKS.length * 0.4, 'joints never line up')
  }
  for (const b of bricks) assert.ok(b.length > 0.2 && b.length < PLINTH_BRICKS.length * 1.3, `length ${b.length}`)
})

test('the courtyard wall leaves all four axes open and its runs never overlap', () => {
  const runs = courtWallRuns()
  assert.equal(runs.length, 8)
  for (const r of runs) {
    assert.ok(r.x1 > r.x0 && r.z1 > r.z0)
    const crosses = (lo, hi) => lo < COURT_WALL.gate - 1e-9 && hi > -COURT_WALL.gate + 1e-9
    assert.ok(!(crosses(r.x0, r.x1) && Math.abs(r.z0) > 20) && !(crosses(r.z0, r.z1) && Math.abs(r.x0) > 20))
  }
  runs.forEach((a, i) => runs.slice(i + 1).forEach((b) => {
    const w = Math.min(a.x1, b.x1) - Math.max(a.x0, b.x0)
    const d = Math.min(a.z1, b.z1) - Math.max(a.z0, b.z0)
    assert.ok(w <= 1e-9 || d <= 1e-9)
  }))
})

// The kit's LotusCrownPetal local box: X ±0.499 (width), Y 0..1 (foot to tip),
// Z −0.103..0.323 (cupped depth). Every placement scales it to
// [width, length, length * 0.62] and leans it by `tilt` off vertical.
const PETAL_BOX = { x: [-0.499, 0.499], y: [0, 1], z: [-0.103, 0.323] }

/** Every corner of one tier's petals in the roof's own frame (radius, height). */
function petalExtent(tier) {
  const sin = Math.sin(tier.tilt)
  const cos = Math.cos(tier.tilt)
  const points = []
  for (const x of PETAL_BOX.x) {
    for (const y of PETAL_BOX.y) {
      for (const z of PETAL_BOX.z) {
        void x
        points.push({
          r: tier.radius + y * tier.length * sin + z * 0.62 * tier.length * cos,
          y: tier.footY + y * tier.length * cos - z * 0.62 * tier.length * sin,
        })
      }
    }
  }
  return {
    rMin: Math.min(...points.map((p) => p.r)),
    rMax: Math.max(...points.map((p) => p.r)),
    yMin: Math.min(...points.map((p) => p.y)),
    yMax: Math.max(...points.map((p) => p.y)),
  }
}

test('the rooftop pedestal is a flat rectangular base with two distinct tiers of lotus petals', () => {
  assert.equal(PEDESTAL.tiers.length, 2, 'two distinct tiers')
  const [lower, upper] = PEDESTAL.tiers
  assert.ok(lower.tilt > Math.PI / 2, 'the lower tier opens down and out')
  assert.ok(upper.tilt < Math.PI / 2, 'the upper tier stands up')
  assert.ok(lower.radius > upper.radius, 'the lower tier is the wider outer ring')
  near(Math.abs(upper.offset - lower.offset), Math.PI / upper.count, 'the tiers turn half a petal apart')
  for (const tier of PEDESTAL.tiers) assert.ok(tier.count >= 24, `${tier.id} ring is dense enough to read as one band`)
})

test('the pedestal base is a square that bears on the roof course and closes the sky shaft', () => {
  const top = CROWN_COURSES.at(-1)
  assert.ok(PEDESTAL.base.half >= PEDESTAL.tiers[0].radius, 'the base slab bears the whole petal ring')
  assert.ok(PEDESTAL.base.height > 0.3, 'a readable flat base, not a sheet')
  assert.ok(PEDESTAL.base.half <= top.outer, `base half ${PEDESTAL.base.half} stays on the ${top.outer} roof course`)
  assert.ok(PEDESTAL.base.half > top.inner, 'its inscribed circle covers the round sky shaft')
})

test('the pedestal petals clear the base, the roof edge, the halo ring and the Bubble', () => {
  const [lower, upper] = PEDESTAL.tiers
  const slabTop = PEDESTAL.base.height
  const roofEdge = CROWN_COURSES.at(-1).outer
  const haloRingY = GOPURAM_TOP + 1.6 - GOPURAM.y
  for (const tier of PEDESTAL.tiers) {
    const e = petalExtent(tier)
    assert.ok(e.yMin > slabTop, `${tier.id} petals clear the base slab (${e.yMin.toFixed(2)} > ${slabTop})`)
    assert.ok(e.yMax < haloRingY, `${tier.id} petals stay under the halo ring (${e.yMax.toFixed(2)} < ${haloRingY})`)
    assert.ok(e.rMax <= roofEdge, `${tier.id} petals stay over the roof course (${e.rMax.toFixed(2)} <= ${roofEdge})`)
    // The Bubble bobs by 0.65 m; a petal bows up to 1 m off its own line
    for (let t = 0; t <= 1; t += 0.05) {
      const r = tier.radius + Math.sin(tier.tilt) * tier.length * t
      const y = GOPURAM_TOP + Math.cos(tier.tilt) * tier.length * t
      assert.ok(Math.hypot(r, y - BUBBLE.y) > BUBBLE.radius + 0.65 + 1, `row at ${tier.radius}`)
    }
  }
  // The two tiers do not cut through each other: the upper ring sits inside the lower one
  assert.ok(petalExtent(upper).rMax < petalExtent(lower).rMin, 'the upper tier stays inside the lower ring')
})

test('the stepped courses close in under the lotus and leave the sky shaft open', () => {
  for (let i = 1; i < CROWN_COURSES.length; i++) {
    assert.ok(CROWN_COURSES[i].inner < CROWN_COURSES[i - 1].inner)
    assert.ok(CROWN_COURSES[i].outer > CROWN_COURSES[i - 1].inner, 'each course bears on the one below')
  }
  const top = CROWN_COURSES.at(-1)
  assert.ok(CROWN_COURSES[0].outer > PEAK_LAYER.canopyInner, 'the first course bears on the roof')
  assert.ok(GOPURAM.baseRadius <= top.outer && top.inner >= GOPURAM.topRadius)
})

test('24 miniature shrines stand on the roof corners', () => {
  assert.equal(haraKutaPlacements().length, 24)
  for (const layer of PILLAR_LAYERS) {
    const parapet = offsetOutline(arithmeticOutline(layer.canopyOuter), -0.7)
    for (const { x, y, z } of haraKutaPlacements().filter((k) => k.layerId === layer.id)) {
      assert.ok(parapet.some(([px, pz]) => Math.hypot(px - x, pz - z) < 1e-9), `(${x}, ${z}) is off the parapet's corners`)
      assert.equal(y, layer.roofTop)
    }
  }
})

test('Āgama sacred axial Sūtra and four directional Vāstu Koṇas stay ordered and clear of the plinth', () => {
  assert.ok(AGAMA_AXIS.torana > AGAMA_AXIS.dhvajastambha)
  assert.ok(AGAMA_AXIS.dhvajastambha > AGAMA_AXIS.balipitha)
  assert.ok(AGAMA_AXIS.balipitha > PODIUM_BASE + 6, 'Balipīṭha stands clear outside the grand stairs')
  assert.equal(AGAMA_KONAS.length, 4)
  for (const k of AGAMA_KONAS) {
    assert.ok(k.radius > PODIUM_BASE + 14, `${k.id} koṇa stands clear of the outer straight plinth`)
  }
})

test('the turned profile rises and stays within its radius', () => {
  const pts = pillarProfile()
  for (let i = 1; i < pts.length; i++) assert.ok(pts[i][1] >= pts[i - 1][1])
  assert.ok(pts.every(([r]) => r <= PILLAR.radius + 1e-9))
})

test('the Bubble stays big and floating, the standing stone inside it small', () => {
  assert.equal(GOPURAM.y, ROOF_TOP)
  assert.ok(GOPURAM.height <= 4, 'a low pedestal, not a spire')
  assert.ok((BUBBLE.radius * 2) / (PODIUM_HALF * 2) > 0.45, 'about half as wide as the hall')
  assert.ok(BUBBLE.monolithHeight / (BUBBLE.radius * 2) < 0.3)
  assert.ok(BUBBLE.y - BUBBLE.radius > GOPURAM_TOP + 2.5, 'it visibly floats above the lotus')
  near(BUBBLE_TOP, BUBBLE.y + BUBBLE.radius)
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
  assert.ok(DEBATE_CIRCLE.radius < PEAK_LAYER.line - PEAK_LAYER.shaft, 'clear of the tall pillars')
  assert.ok(TORANA_DISTANCE > PODIUM_BASE + 22)
})

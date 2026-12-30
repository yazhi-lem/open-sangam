/**
 * mandapamPlan.js — the அவை மண்டபம் as plain numbers, in metres (y is up).
 *
 * One rule sets the whole plan: a 6 × 6 grid of points, `BAY` = 10 m apart,
 * centred on the lamp. It holds 36 points. The middle 4 stay open for the debate
 * court and its sky shaft, and 2 more on the entry side stay open as the doorway:
 * 36 − 4 − 2 = 30 pillars. Where those two would stand, a lotus bud hangs instead.
 *
 * Every roof and plinth edge is straight, and each side divides 2 : 4 : 8 : 4 : 2.
 */

/** The pillar grid: centre to centre, on both axes. */
export const BAY = 10

/** Petals on the lotus outline (used by flat mark & lotus helpers). */
export const PETALS = 8

/**
 * A point on the lotus outline at angle `theta`: a circle of radius `radius`
 * with `petals` rounded lobes; `depth` is how far the notches cut in.
 */
export function lotusRadius(theta, radius, { petals = PETALS, depth = 0.12 } = {}) {
  const lobe = Math.pow(Math.abs(Math.cos((petals / 2) * theta)), 0.6)
  return radius * (1 - depth + depth * lobe)
}

/** The closed lotus outline as [x, z] pairs, `segments` points long. */
export function lotusOutline(radius, segments = 96, options) {
  const points = []
  for (let i = 0; i < segments; i++) {
    const theta = (i / segments) * Math.PI * 2
    const r = lotusRadius(theta, radius, options)
    points.push([Math.cos(theta) * r, Math.sin(theta) * r])
  }
  return points
}

/** How far the middle bay of a side stands out past its corners, as a share of the corner half-width. */
const BHADRA = 1.05

/** Half-width at the corners (the 20-unit side) for an outline whose middle bay reaches `halfSize`. */
export const cornerHalf = (halfSize) => halfSize / BHADRA

/**
 * The stepped straight outline. Each side is 20 units long and divides
 * 2 : 4 : 8 : 4 : 2, with every step standing a quarter unit further out.
 * `halfSize` is the half-width at the middle bay. 36 corners, all right angles.
 */
export function arithmeticOutline(halfSize) {
  const k = cornerHalf(halfSize)
  const u = k / 10
  const b = 4 * u
  const p = 8 * u
  const mid = k + u / 4
  const h = k + u / 2
  // One side, walked along +x with z = -distance; the other three are quarter turns of it.
  const side = [[-k, k], [-p, k], [-p, mid], [-b, mid], [-b, h], [b, h], [b, mid], [p, mid], [p, k]]
  const out = []
  for (let q = 0; q < 4; q++) {
    for (const [t, d] of side) {
      if (q === 0) out.push([t, -d])
      else if (q === 1) out.push([d, t])
      else if (q === 2) out.push([-t, d])
      else out.push([-d, -t])
    }
  }
  return out
}

/**
 * Moves every edge of a right-angled outline outwards by `d` (inwards when
 * negative) and keeps the corners square. This is what lets one moulding
 * profile run round the whole plan with true mitres.
 */
export function offsetOutline(pts, d) {
  const n = pts.length
  let area = 0
  for (let i = 0; i < n; i++) {
    const [x0, z0] = pts[i]
    const [x1, z1] = pts[(i + 1) % n]
    area += x0 * z1 - x1 * z0
  }
  const turn = Math.sign(area)
  const normal = (i) => {
    const [x0, z0] = pts[(i + n) % n]
    const [x1, z1] = pts[(i + 1 + n) % n]
    const len = Math.hypot(x1 - x0, z1 - z0)
    return [(turn * (z1 - z0)) / len, (-turn * (x1 - x0)) / len]
  }
  return pts.map(([x, z], i) => {
    const [ax, az] = normal(i - 1)
    const [bx, bz] = normal(i)
    return [x + (ax + bx) * d, z + (az + bz) * d]
  })
}

/**
 * Splits the outline into equal panels for the stone lattice: 40 to a side, two
 * to each unit, plus one half panel on every step. `inset` draws the run in from
 * the edge. Returns { x, z, angle, length }; a panel turned by `angle` faces out.
 */
export function outlinePanels(halfSize, inset = 0) {
  const edge = arithmeticOutline(halfSize)
  const line = offsetOutline(edge, -inset)
  const pitch = cornerHalf(halfSize) / 20
  const length = (pts, i) => {
    const [x1, z1] = pts[(i + 1) % pts.length]
    return Math.hypot(x1 - pts[i][0], z1 - pts[i][1])
  }
  return line.flatMap(([x0, z0], i) => {
    const [x1, z1] = line[(i + 1) % line.length]
    const count = Math.max(1, Math.round(length(edge, i) / pitch))
    return Array.from({ length: count }, (_, k) => {
      const t = (k + 0.5) / count
      return {
        x: x0 + (x1 - x0) * t,
        z: z0 + (z1 - z0) * t,
        angle: Math.atan2(z1 - z0, x0 - x1),
        length: length(line, i) / count,
      }
    })
  })
}

/** Clean straight-edged square outline of half-width `halfSize` (4 orthogonal corners). */
export function squareOutline(halfSize) {
  const h = halfSize
  return [
    [-h, -h],
    [h, -h],
    [h, h],
    [-h, h],
  ]
}

/**
 * The courtyard paving after REF-01: a square whose middle third stands out on
 * every side, as 20 [x, z] corner points in metres.
 */
export const PANCHARATHA_OUTER_HALF = 57
export const PANCHARATHA_PROJECTION = 7

export function pancharathaOutline(outerHalf = PANCHARATHA_OUTER_HALF, projection = PANCHARATHA_PROJECTION) {
  const o = outerHalf
  const b = outerHalf * 0.34
  const p = o + projection
  return [
    [-b, -p], [b, -p],
    [b, -o], [o, -o],
    [o, -b], [p, -b],
    [p, b], [o, b],
    [o, o], [b, o],
    [b, p], [-b, p],
    [-b, o], [-o, o],
    [-o, b], [-p, b],
    [-p, -b], [-o, -b],
    [-o, -o], [-b, -o],
  ]
}

/**
 * The moulded plinth (அதிட்டானம்): one profile of [outset, height] points, run
 * round the stepped outline. From the ground up: footing, lotus curve, a wall of
 * stone bricks, rounded roll, recessed neck with its carved band, floor edge.
 */
export const PODIUM_TOP = 3.6
export const PODIUM_HALF = 3 * BAY * BHADRA
export const PLINTH_BRICKS = { face: 1.86, y: 0.82, courses: 4, height: 0.35, length: 1.15, depth: 0.42 }
export const FRIEZE = { out: 1.34, y: 2.66, height: 0.42 }
const wallTop = PLINTH_BRICKS.y + PLINTH_BRICKS.courses * PLINTH_BRICKS.height
export const PLINTH_PROFILE = [
  [3.0, 0], [3.0, 0.34],
  [2.74, 0.34], [2.7, 0.5], [2.46, 0.7], [2.06, 0.82],
  [1.7, 0.82], [1.7, wallTop],
  [2.1, wallTop + 0.04], [2.32, wallTop + 0.2], [2.1, wallTop + 0.36],
  [1.3, 2.62], [1.3, 3.08],
  [1.74, 3.12], [1.9, 3.24], [2.04, 3.24], [2.04, 3.48], [1.9, PODIUM_TOP],
  [0, PODIUM_TOP],
]
/** Half-width of the plinth where it meets the ground, at the middle of a side. */
export const PODIUM_BASE = PODIUM_HALF + PLINTH_PROFILE[0][0]

/** Radial entry axes (cardinal Mahā-mārga avenues). Stairs and ramps sit on them. */
export const ENTRY_AXES = [0, Math.PI / 2, Math.PI, (3 * Math.PI) / 2]

/** Outer foot of the entry staircases, 4.4 m out from the plinth base. */
export const STAIR_EDGE = PODIUM_BASE + 4.4

/**
 * The entry staircase, on all four axes: one wide central flight of twelve
 * evenly spaced steps between its balustrade rails, and no other steps round
 * the plinth. The flight keeps its 12 m width between the rails at 6.3 m.
 */
export const STAIRS = {
  count: 12,
  width: 12,
}

/**
 * The two tiers. `ring` counts half bays from the centre, so ring 5 stands 25 m
 * out and ring 3 stands 15 m out. The low roof runs in to the tall pillars, which
 * rise through it to carry the high roof and the lotus.
 */
const tier = ({ id, asset, ring, open = 0, pillarHeight, shaft, reach }) => {
  const canopyY = PODIUM_TOP + pillarHeight
  const line = (ring * BAY) / 2
  return Object.freeze({
    id,
    asset,
    ring,
    line,
    open,
    shaft,
    pillarHeight,
    pillarCount: 4 * ring - open,
    canopyY,
    roofTop: canopyY + 1.7,
    canopyOuter: (line + 0.25 * BAY) * BHADRA,
    canopyInner: reach,
  })
}

export const PILLAR_LAYERS = [
  tier({ id: 'tier1', asset: 'SangamPillar', ring: 5, pillarHeight: 10, shaft: 0.85, reach: 13.6 }),
  tier({ id: 'tier2', asset: 'StrongPeakPillar', ring: 3, open: 2, pillarHeight: 18, shaft: 1, reach: 11.4 }),
]

export const [LOW_LAYER, PEAK_LAYER] = PILLAR_LAYERS
export const TOTAL_PILLARS = PILLAR_LAYERS.reduce((sum, l) => sum + l.pillarCount, 0)

/** The outer pillar, also used at small scale around the world. */
export const PILLAR = { height: LOW_LAYER.pillarHeight, radius: LOW_LAYER.shaft }

/** Every grid point on one tier's square, `open` where the doorway leaves the pillar out. */
export function gridPoints(layer) {
  const out = []
  for (let i = -layer.ring; i <= layer.ring; i += 2) {
    for (let j = -layer.ring; j <= layer.ring; j += 2) {
      if (Math.max(Math.abs(i), Math.abs(j)) !== layer.ring) continue
      const open = layer.open > 0 && i === layer.ring && Math.abs(j) === 1
      out.push({ x: (i * BAY) / 2, z: (j * BAY) / 2, open })
    }
  }
  return out
}

export const pillarPlacements = (layer) => gridPoints(layer).filter((p) => !p.open)

/** One scalloped arch per bay, grid point to grid point, right round one tier's square. */
export function archPlacements(layer) {
  const out = []
  for (let n = -layer.ring + 1; n < layer.ring; n += 2) {
    for (const side of [-1, 1]) {
      out.push({ x: (n * BAY) / 2, z: side * layer.line, angle: 0 })
      out.push({ x: side * layer.line, z: (n * BAY) / 2, angle: Math.PI / 2 })
    }
  }
  return out
}

/** The open lattice ceilings: the 16 grid squares between the low and the tall pillars. */
export function cofferPlacements() {
  const out = []
  for (let i = -2; i <= 2; i++) {
    for (let j = -2; j <= 2; j++) {
      if (Math.max(Math.abs(i), Math.abs(j)) === 2) out.push({ x: i * BAY, z: j * BAY })
    }
  }
  return out
}

/**
 * Stepped courses of stone brick on the high roof, closing in towards the lotus,
 * each `inner` → `outer` half-width. The last has a round opening for the sky shaft.
 */
export const CROWN_COURSES = [
  { inner: 11, outer: 14.6, height: 0.8 },
  { inner: 10, outer: 13.4, height: 0.8 },
  { inner: 8.8, outer: 12.2, height: 0.8, round: true },
]

/** The low brick wall round the courtyard, open at the four axes. */
export const COURT_WALL = { half: 54, gate: 7, height: 0.42, courses: 4, length: 1.5, depth: 0.8 }

/**
 * Lays stone bricks in running bond along a right-angled outline: joints fall
 * mid-brick from one course to the next, and at each outside corner the two runs
 * take turns to reach the edge, as a mason would tooth them. `pts` is the wall's
 * outer face. Returns { x, y, z, angle, length }, one per brick.
 */
export function brickPlacements(pts, { y, courses, height, length, depth }) {
  const n = pts.length
  const inside = offsetOutline(pts, -depth / 2)
  const dir = pts.map(([x, z], i) => {
    const [x1, z1] = pts[(i + 1) % n]
    const len = Math.hypot(x1 - x, z1 - z)
    return [(x1 - x) / len, (z1 - z) / len, len]
  })
  const cross = (a, b) => a[0] * b[1] - a[1] * b[0]
  const turn = Math.sign(pts.reduce((sum, [x, z], i) => sum + x * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * z, 0))
  const convex = pts.map((_, i) => cross(dir[(i - 1 + n) % n], dir[i]) * turn > 0)
  const out = []
  for (let c = 0; c < courses; c++) {
    for (let i = 0; i < n; i++) {
      const [dx, dz, len] = dir[i]
      const j = (i + 1) % n
      // On alternate courses this run gives way at its corners and starts with a whole
      // brick; on the others it runs through and starts with a half
      const through = (c + i) % 2 === 1
      const start = !through && convex[i] ? depth : 0
      const end = len - (!through && convex[j] ? depth : 0)
      const count = Math.max(1, Math.round(len / length))
      const step = len / count
      const joints = Array.from({ length: count }, (_, k) => (k + (through ? 0.5 : 1)) * step).filter((t) => t > start && t < end - 0.01)
      const cuts = count > 1 ? [start, ...joints, end] : [start, end]
      // The run's own line, half a brick in from the face
      const back = (inside[i][0] - pts[i][0]) * -dz + (inside[i][1] - pts[i][1]) * dx
      for (let k = 0; k < cuts.length - 1; k++) {
        const t = (cuts[k] + cuts[k + 1]) / 2
        out.push({
          x: pts[i][0] + dx * t - dz * back,
          y: y + (c + 0.5) * height,
          z: pts[i][1] + dz * t + dx * back,
          angle: Math.atan2(-dz, dx),
          length: cuts[k + 1] - cuts[k],
        })
      }
    }
  }
  return out
}

/** The courtyard wall as eight straight runs, two to a side, each a closed thin rectangle. */
export function courtWallRuns({ half, gate, depth } = COURT_WALL) {
  const runs = []
  for (const side of [-1, 1]) {
    for (const end of [-1, 1]) {
      const [a, b] = end > 0 ? [gate, half] : [-half, -gate]
      runs.push({ x0: a, z0: side * half - depth / 2, x1: b, z1: side * half + depth / 2 })
      // The other pair stops short of the corner, which the first pair fills
      const [c, d] = end > 0 ? [gate, half - depth / 2] : [-half + depth / 2, -gate]
      runs.push({ x0: side * half - depth / 2, z0: c, x1: side * half + depth / 2, z1: d })
    }
  }
  return runs
}

/**
 * Central Brahmasthāna Debate Circle directly on the hollow main floor
 * (`y = PODIUM_TOP`), beneath the open sky shaft.
 */
export const DEBATE_CIRCLE = { radius: 12.2, height: 0.56, y: PODIUM_TOP }

/**
 * Five radial scholar seats (புலவர் இருக்கைகள்) around the central குத்துவிளக்கு
 * on the spacious Brahmasthāna Debate Circle dais — one for each council voice.
 */
export const COUNCIL_SEAT_COUNT = 5
export const COUNCIL_SEAT_RADIUS = 8.8

export function councilSeatPlacements(count = COUNCIL_SEAT_COUNT, radius = COUNCIL_SEAT_RADIUS) {
  const out = []
  for (let i = 0; i < count; i++) {
    const angle = Math.PI + (i / count) * Math.PI * 2
    out.push({ index: i, x: Math.cos(angle) * radius, z: Math.sin(angle) * radius, angle })
  }
  return out
}

/** Miniature shrines on the parapet: the 4 corners and 8 middle-bay corners of each tier, 24 in all. */
export function haraKutaPlacements() {
  const out = []
  for (const layer of PILLAR_LAYERS) {
    const h = layer.canopyOuter - 0.7
    const k = layer.canopyOuter / BHADRA - 0.7
    const b = (4 * layer.canopyOuter) / BHADRA / 10 - 0.7
    const scale = { tier1: 1.2, tier2: 0.9 }[layer.id]
    for (const sx of [-1, 1]) {
      for (const sz of [-1, 1]) {
        for (const [x, z] of [[k, k], [b, h], [h, b]]) {
          out.push({ layerId: layer.id, x: sx * x, y: layer.roofTop, z: sz * z, scale })
        }
      }
    }
  }
  return out
}

/**
 * Sacred Āgama Axial Sūtra landmarks along the primary Welcome entry axis:
 *   Makara-Torana (72 m) -> Dhvajastambha (61 m) -> Balipīṭha (43.5 m) -> Sopāna stairs.
 */
export const TORANA_DISTANCE = 72
export const AGAMA_AXIS = Object.freeze({
  torana: TORANA_DISTANCE,
  dhvajastambha: 61,
  balipitha: 43.5,
})

/**
 * Four Āgama Vāstu Koṇa diagonal corner plazas outside the arithmetic Karṇa corners
 * (radius 62 m — between the plinth and the corners of the courtyard wall):
 *   - Īśānya (+π/4): stepped stone Teppakulam temple water tank
 *   - Āgneya (-π/4): Agni Dīpa-stambha fire hearth shrine
 *   - Nairṛtya (-3π/4): Megalithic AVAI Monolith heritage stone plinth
 *   - Vāyavya (+3π/4): open four-pillared Vāyu breeze pavilion
 */
export const AGAMA_KONAS = Object.freeze([
  { id: 'ishanya', element: 'water', angleOffset: Math.PI / 4, radius: 62 },
  { id: 'agneya', element: 'fire', angleOffset: -Math.PI / 4, radius: 62 },
  { id: 'nairrtya', element: 'earth', angleOffset: (-3 * Math.PI) / 4, radius: 62 },
  { id: 'vayavya', element: 'air', angleOffset: (3 * Math.PI) / 4, radius: 62 },
])

/**
 * The turned shaft as a lathe profile, [radius, y] from bottom to top, in metres.
 */
export function pillarProfile({ height, radius } = PILLAR) {
  const shape = [
    [0, 0.17], [0.7, 0.17], [0.7, 0.2], [0.56, 0.22], [0.64, 0.25], [0.42, 0.28], [0.38, 0.33],
    [0.62, 0.4], [0.72, 0.45], [0.62, 0.5], [0.36, 0.55], [0.34, 0.6], [0.52, 0.63], [0.34, 0.66],
    [0.31, 0.72], [0.48, 0.77], [0.62, 0.8], [0.86, 0.84], [0.95, 0.86], [0.95, 0.88], [0.7, 0.89],
    [0.48, 0.9], [0, 0.9],
  ]
  return shape.map(([r, y]) => [r * radius, y * height])
}

/** Top of the stepped courses, where the lotus sits. */
export const ROOF_TOP = Number(CROWN_COURSES.reduce((y, c) => y + c.height, PEAK_LAYER.roofTop).toFixed(4))

/** The lotus pedestal ring around the sky opening. */
export const GOPURAM = {
  y: ROOF_TOP,
  height: 1.8,
  baseRadius: 11.8,
  topRadius: 8.7,
}

export const GOPURAM_TOP = Number((GOPURAM.y + GOPURAM.height).toFixed(4))

/** The floating Bubble, half as wide as the hall, with the small AVAI standing stone at its centre. */
export const BUBBLE = {
  radius: 15.5,
  y: Number((GOPURAM_TOP + 20).toFixed(4)),
  monolithHeight: 8,
}

export const BUBBLE_TOP = Number((BUBBLE.y + BUBBLE.radius).toFixed(4))

/**
 * The rooftop pedestal that stands in place of the old pink lotus bloom: a flat
 * rectangular (square) base slab carrying two distinct tiers of sculpted lotus
 * petals — a lower tier opening down and out, and an upper tier standing up and
 * opening out. Heights are measured from the top of the roof (`ROOF_TOP`).
 *
 * Every petal is the kit's `LotusCrownPetal` (local box X ±0.499, Y 0..1,
 * Z −0.103..0.323), scaled to `[width, length, length * 0.62]`; the numbers
 * below keep the petals clear of the slab, of each other, of the roof course
 * edge (12.2) and of the floating halo ring (GOPURAM_TOP + 1.6).
 */
export const PEDESTAL = {
  base: { half: 10.4, height: 0.55 },
  tiers: [
    // Lower tier (maha-padma): overhangs the base, tips hovering above the slab
    { id: 'lower', count: 32, radius: 9.6, footY: 2.45, tilt: 2.05, length: 2.3, width: 2.2, offset: 0 },
    // Upper tier (adhishthana): turned half a petal, standing up inside the lower ring
    { id: 'upper', count: 32, radius: 7.5, footY: 1.05, tilt: 0.62, length: 2.5, width: 2.1, offset: Math.PI / 32 },
  ],
}

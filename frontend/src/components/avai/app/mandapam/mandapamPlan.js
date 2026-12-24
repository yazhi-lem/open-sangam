/**
 * mandapamPlan.js — the breathable, straight-edged arithmetic Āgama Mandapam
 * (2 : 4 : 8 : 4 : 2 = 20 orthogonal Saptaratha / Pancharatha Kakatiya canon,
 * hollow 300-thoon rectilinear colonnades, carved ornamental Jali mesh parapets,
 * Karṇāṭa Drāviḍa Hāra Kūṭa shrines, and refined Megalithic AVAI Monolith
 * suspended inside a grand Floating Bubble), as plain numbers in metres (y is up).
 */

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

/**
 * Straight-edged 90° orthogonal Saptaratha arithmetic perimeter (2 : 4 : 8 : 4 : 2 = 20
 * module on every face): crisp straight cardinal Bhadra bay (1.00×), Pratiratha step
 * (0.96×), and Karṇa corner bay (0.92×). Every single edge is strictly axis-aligned
 * (horizontal or vertical — zero diagonal zigzags or rounded arcs).
 */
export function arithmeticOutline(halfSize, { pratiratha = 0.96, karna = 0.92 } = {}) {
  const h = halfSize
  const b = h * 0.4 // central 8/20 Bhadra cardinal bay
  const p = h * 0.72 // intermediate 4/20 Pratiratha step
  const rP = h * pratiratha
  const rK = h * karna

  // 28 strictly orthogonal 90° corner vertices ordered counter-clockwise around origin
  return [
    // North face (-z)
    [-b, -h], [b, -h],
    [b, -rP], [p, -rP],
    [p, -rK], [rK, -rK],
    // East face (+x)
    [rK, -p], [rP, -p],
    [rP, -b], [h, -b],
    [h, b], [rP, b],
    [rP, p], [rK, p],
    // South face (+z)
    [rK, rK], [p, rK],
    [p, rP], [b, rP],
    [b, h], [-b, h],
    [-b, rP], [-p, rP],
    [-p, rK], [-rK, rK],
    // West face (-x)
    [-rK, p], [-rP, p],
    [-rP, b], [-h, b],
    [-h, -b], [-rP, -b],
    [-rP, -p], [-rK, -p],
    [-rK, -rK], [-p, -rK],
    [-p, -rP], [-b, -rP],
  ]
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
 * REF-01 / Āgama Vāstu-Maṇḍala: Stepped Pancharatha (2 : 6 : 6 : 6 : 2 = 20
 * module) straight orthogonal courtyard perimeter as [x, z] points in metres.
 */
export const PANCHARATHA_OUTER_HALF = 80
export const PANCHARATHA_PROJECTION = 10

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
 * Five-course interlocking straight-edged arithmetic Adhiṣṭhāna granite platform
 * (157 m across, 3.0 m high — crisp 90° orthogonal masonry step-backs matching
 * the Hanamakonda construction reference). Every one of the 300 full-height
 * thoons stands directly on `PODIUM_TOP`.
 */
export const PODIUM = [
  { shape: 'arithmetic', radius: 78.5, height: 0.65 },
  { shape: 'arithmetic', radius: 77.2, height: 0.55 },
  { shape: 'arithmetic', radius: 76.0, height: 0.6 },
  { shape: 'arithmetic', radius: 74.8, height: 0.55 },
  { shape: 'arithmetic', radius: 73.5, height: 0.65 },
]

export const PODIUM_TOP = Number(PODIUM.reduce((y, tier) => y + tier.height, 0).toFixed(4))

/** Radial entry axes (cardinal Mahā-mārga avenues). Stairs and ramps sit on them. */
export const ENTRY_AXES = [0, Math.PI / 2, Math.PI, (3 * Math.PI) / 2]

/** Canonical Blender pillar dimensions (SangamPillar = 7.2 m, StrongPeakPillar = 6.4 m). */
export const PILLAR = { height: 7.2, radius: 0.56 }
export const STRONG_PILLAR = { height: 6.4, radius: 0.78 }

/**
 * Three breathable hollow straight-edged arithmetic Prākāra roof rings supported by
 * 300 HEAVY FULL-HEIGHT THOONS standing in razor-straight orthogonal colonnade rows
 * directly on `PODIUM_TOP` (`140 + 100 + 60 = 300`).
 *
 * Arithmetic invariants:
 *   - Straight 90° Saptaratha outer roof edges + straight square inner sky openings;
 *   - Open-to-sky sunlit square Pradakṣiṇa corridors (`5.0 m` and `4.5 m` wide);
 *   - Every colonnade row sits on an exact straight square perimeter (`ringRadii` = half-width),
 *     keeping `>= 4.4 m` Mānasāra spacing and wide `8.8–10.0 m` cardinal Mahā-mārga aisles.
 */
export const PILLAR_LAYERS = [
  Object.freeze({
    id: 'tier1',
    agamaName: 'bahya-prakara',
    pillarCount: 140,
    strong: false,
    hollow: true,
    floorY: PODIUM_TOP,
    pillarHeight: 8.2,
    pillarScaleXZ: 1.12,
    canopyY: Number((PODIUM_TOP + 8.2).toFixed(4)),
    canopyThickness: 0.85,
    roofTop: Number((PODIUM_TOP + 9.05).toFixed(4)),
    deckRadius: 73.5,
    canopyOuter: 74.0,
    canopyInner: 49.5,
    aisleMetres: 5.0,
    ringRadii: [52.5, 58.8, 65.0],
    ringCounts: [44, 44, 52],
  }),
  Object.freeze({
    id: 'tier2',
    agamaName: 'madhya-prakara',
    pillarCount: 100,
    strong: false,
    hollow: true,
    floorY: PODIUM_TOP,
    pillarHeight: 14.6,
    pillarScaleXZ: 1.24,
    canopyY: Number((PODIUM_TOP + 14.6).toFixed(4)),
    canopyThickness: 0.9,
    roofTop: Number((PODIUM_TOP + 15.5).toFixed(4)),
    deckRadius: 73.5,
    canopyOuter: 44.5,
    canopyInner: 32.0,
    aisleMetres: 4.6,
    ringRadii: [34.5, 39.2],
    ringCounts: [48, 52],
  }),
  Object.freeze({
    id: 'tier3',
    agamaName: 'maha-sabha',
    pillarCount: 60,
    strong: true,
    hollow: true,
    floorY: PODIUM_TOP,
    pillarHeight: 21.0,
    pillarScaleXZ: 1.28,
    canopyY: Number((PODIUM_TOP + 21.0).toFixed(4)),
    canopyThickness: 1.0,
    roofTop: Number((PODIUM_TOP + 22.0).toFixed(4)),
    deckRadius: 73.5,
    canopyOuter: 27.5,
    canopyInner: 16.5,
    aisleMetres: 4.4,
    ringRadii: [18.8, 23.6],
    ringCounts: [24, 36],
  }),
]

export const PEAK_LAYER = PILLAR_LAYERS[PILLAR_LAYERS.length - 1]
export const TOTAL_PILLARS = PILLAR_LAYERS.reduce((sum, l) => sum + l.pillarCount, 0)

/** Back-compatible aliases (total 300 heavy full-height thoons across the 3 Prākāras). */
export const PILLAR_TARGET = TOTAL_PILLARS
export const PILLAR_RING_RADII = PILLAR_LAYERS.flatMap((l) => l.ringRadii)

/**
 * Central Brahmasthāna Debate Circle directly on the hollow main floor
 * (`y = PODIUM_TOP = 3.0 m`), beneath the straight 33 m × 33 m open skylight shaft.
 */
export const DEBATE_CIRCLE = { radius: 14.2, height: 0.56, y: PODIUM_TOP }

/**
 * Five radial scholar seats (புலவர் இருக்கைகள்) around the central குத்துவிளக்கு
 * on the spacious Brahmasthāna Debate Circle dais — one for each council voice.
 */
export const COUNCIL_SEAT_COUNT = 5
export const COUNCIL_SEAT_RADIUS = 9.8

export function councilSeatPlacements(count = COUNCIL_SEAT_COUNT, radius = COUNCIL_SEAT_RADIUS) {
  const out = []
  for (let i = 0; i < count; i++) {
    const angle = Math.PI + (i / count) * Math.PI * 2
    out.push({ index: i, x: Math.cos(angle) * radius, z: Math.sin(angle) * radius, angle })
  }
  return out
}

/**
 * Karṇāṭa Drāviḍa Hāra parapet Kūṭa shrine placements: placed at the arithmetic
 * corner and Bhadra-step vertices along all 4 straight faces of all 3 tiers
 * (16 × 3 = 48 sculpted Kūṭas total).
 */
export function haraKutaPlacements() {
  const out = []
  for (const layer of PILLAR_LAYERS) {
    const h = layer.canopyOuter - 1.05
    const rK = h * 0.92
    const rP = h * 0.96
    const b = h * 0.4
    const p = h * 0.72
    const scale = layer.strong ? 1.12 : layer.id === 'tier2' ? 1.02 : 0.92
    // 16 exact arithmetic vertices: 4 Karṇa corners + 8 Bhadra front corners + 4 Pratiratha steps
    const pts = [
      // 4 Karṇa outer corners
      [rK, rK], [-rK, rK], [-rK, -rK], [rK, -rK],
      // 8 Bhadra cardinal bay corners
      [b, h], [-b, h], [b, -h], [-b, -h],
      [h, b], [h, -b], [-h, b], [-h, -b],
      // 4 Pratiratha shoulder accents
      [p, rP], [-p, rP], [-p, -rP], [p, -rP],
    ]
    for (const [x, z] of pts) {
      out.push({
        layerId: layer.id,
        x,
        y: layer.roofTop + 1.12,
        z,
        angle: Math.atan2(z, x),
        scale,
      })
    }
  }
  return out
}

/**
 * Sacred Āgama Axial Sūtra landmarks along the primary Welcome entry axis:
 *   Makara-Torana (104 m) -> Dhvajastambha (93 m) -> Balipīṭha (86.5 m) -> Sopāna stairs.
 */
export const TORANA_DISTANCE = 104
export const AGAMA_AXIS = Object.freeze({
  torana: TORANA_DISTANCE,
  dhvajastambha: 93,
  balipitha: 86.5,
})

/**
 * Four Āgama Vāstu Koṇa diagonal corner plazas outside the arithmetic Karṇa corners
 * (radius 96 m — clear of the straight plinth and inside the 107 m hub plateau):
 *   - Īśānya (+π/4): stepped stone Teppakulam temple water tank
 *   - Āgneya (-π/4): Agni Dīpa-stambha fire hearth shrine
 *   - Nairṛtya (-3π/4): Megalithic AVAI Monolith heritage stone plinth
 *   - Vāyavya (+3π/4): open four-pillared Vāyu breeze pavilion
 */
export const AGAMA_KONAS = Object.freeze([
  { id: 'ishanya', element: 'water', angleOffset: Math.PI / 4, radius: 96 },
  { id: 'agneya', element: 'fire', angleOffset: -Math.PI / 4, radius: 96 },
  { id: 'nairrtya', element: 'earth', angleOffset: (-3 * Math.PI) / 4, radius: 96 },
  { id: 'vayavya', element: 'air', angleOffset: (3 * Math.PI) / 4, radius: 96 },
])

/**
 * How many pillars stand on each square colonnade ring.
 */
export function pillarRings(target = PILLAR_TARGET, radii = PILLAR_RING_RADII, explicitCounts = null) {
  if (explicitCounts && explicitCounts.length === radii.length) {
    return radii.map((radius, i) => ({ radius, count: explicitCounts[i] }))
  }
  const total = radii.reduce((s, r) => s + r, 0)
  const counts = radii.map((r) => Math.floor((target * r) / total))
  let short = target - counts.reduce((s, n) => s + n, 0)
  for (let i = counts.length - 1; short > 0; i = (i - 1 + counts.length) % counts.length, short--) counts[i]++
  return radii.map((radius, i) => ({ radius, count: counts[i] }))
}

/**
 * Straight-edged arithmetic rectilinear colonnade placements:
 * places pillars cleanly along the 4 straight sides of each concentric square
 * (`±h`) split symmetrically by the cardinal Mahā-mārga aisles (`[-h..-a]` and `[+a..+h]`),
 * so every single column lines up along straight orthogonal X/Z colonnade axes
 * with S-curved Torana arches aligned cleanly parallel to each wall!
 */
export function pillarPlacements(
  target = PILLAR_TARGET,
  radii = PILLAR_RING_RADII,
  aisleMetres = 4.4,
  explicitCounts = null,
) {
  const out = []
  const a = aisleMetres * 1.04

  pillarRings(target, radii, explicitCounts).forEach((ring, ringIndex) => {
    const h = ring.radius
    const count = ring.count
    // When count ≡ 4 (mod 8), place 4 exact corner pillars + m pillars on each of the 8 half-sides.
    // When count ≡ 0 (mod 8), place m pillars cleanly inset from corners on each of the 8 half-sides.
    const hasCorners = count % 8 === 4
    const m = hasCorners ? (count - 4) / 8 : Math.floor(count / 8)
    let rem = count - (hasCorners ? 4 + 8 * m : 8 * m)

    if (hasCorners) {
      const corners = [
        [h, h, Math.PI / 4],
        [-h, h, (3 * Math.PI) / 4],
        [-h, -h, (-3 * Math.PI) / 4],
        [h, -h, -Math.PI / 4],
      ]
      for (const [x, z, angle] of corners) {
        out.push({ ring: ringIndex, x, z, angle })
      }
    }

    // 8 half-sides: [fixedAxis ('x'|'z'), fixedVal, signAlong (+1|-1), faceNormalAngle]
    const halfSides = [
      ['z', -h, -1, -Math.PI / 2],
      ['z', -h, 1, -Math.PI / 2],
      ['x', h, -1, 0],
      ['x', h, 1, 0],
      ['z', h, 1, Math.PI / 2],
      ['z', h, -1, Math.PI / 2],
      ['x', -h, 1, Math.PI],
      ['x', -h, -1, Math.PI],
    ]

    for (const [axis, fixedVal, dir, faceAngle] of halfSides) {
      const segCount = m + (rem > 0 ? 1 : 0)
      if (rem > 0) rem--
      const start = a
      const end = hasCorners ? h - (h - a) / segCount : h - (h - a) / (segCount + 0.5)
      for (let i = 0; i < segCount; i++) {
        const t = segCount > 1 ? i / (segCount - 1) : 0.5
        const coord = dir * (start + t * (end - start))
        const x = axis === 'x' ? fixedVal : coord
        const z = axis === 'z' ? fixedVal : coord
        out.push({ ring: ringIndex, x, z, angle: faceAngle })
      }
    }
  })

  return out
}

/** All 300 full-height thoon placements grouped into outer/mid heavy (240) and inner monumental strong (60). */
export function allLayerPillarPlacements() {
  const regular = []
  const strong = []
  for (const layer of PILLAR_LAYERS) {
    const pts = pillarPlacements(layer.pillarCount, layer.ringRadii, layer.aisleMetres, layer.ringCounts)
    const scaleY = layer.strong ? layer.pillarHeight / STRONG_PILLAR.height : layer.pillarHeight / PILLAR.height
    for (const p of pts) {
      const entry = {
        layerId: layer.id,
        x: p.x,
        y: layer.floorY,
        z: p.z,
        angle: p.angle,
        scaleXZ: layer.pillarScaleXZ,
        scaleY,
      }
      if (layer.strong) strong.push(entry)
      else regular.push(entry)
    }
  }
  return { regular, strong }
}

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

/** Top flat roof summary (Tier 3 open Brahmasthāna skylight roof ring). */
export const CANOPY = {
  y: PEAK_LAYER.canopyY,
  thickness: PEAK_LAYER.canopyThickness,
  outer: PEAK_LAYER.canopyOuter,
  inner: PEAK_LAYER.canopyInner,
}

export const ROOF_TOP = PEAK_LAYER.roofTop

/**
 * REF-04: Broad sculpted double-tier Padmapītha lotus pedestal ring
 * (`5:1:3:2` opposing lotus petals) crowning Tier 3's 33 m skylight oculus.
 */
export const GOPURAM = {
  y: ROOF_TOP,
  height: 2.8,
  baseRadius: 20.8,
  topRadius: 17.2,
}

export const GOPURAM_TOP = Number((GOPURAM.y + GOPURAM.height).toFixed(4))

/**
 * BIG Floating AVAI Bubble (`39 m` diameter) floating gracefully above the lotus crown,
 * enshrining a refined, small sculpted 3D Megalithic AVAI Monolith (`10.5 m`) dead center!
 */
export const BUBBLE = {
  radius: 19.5,
  y: Number((GOPURAM_TOP + 22.7).toFixed(4)),
  floatGap: 3.2,
  monolithHeight: 10.5,
}

export const BUBBLE_TOP = Number((BUBBLE.y + BUBBLE.radius).toFixed(4))

/** Blooming lotus crown petals opening around the Padmapītha crown ring. */
export const CROWN = [
  { count: 16, radius: 17.0, tilt: 1.05, length: 6.8, width: 4.0, offset: 0 },
  { count: 16, radius: 15.2, tilt: 0.58, length: 7.4, width: 3.6, offset: Math.PI / 16 },
]

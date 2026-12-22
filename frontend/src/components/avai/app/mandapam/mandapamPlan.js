/**
 * mandapamPlan.js — the breathable, Āgama-canonical Kakatiya Stellate
 * (16-point star-shaped) hollow 300-thoon flat three-layered அவை மண்டபம்
 * (inspired by Telangana Hanamakonda Thousand-Pillar Stellate Mandapam,
 * Karṇāṭa Drāviḍa progressive Hāra multiplication, S-curved Torana colonnades,
 * and ancient Tamil Mottur Megalithic Anthropomorphic AVAI Monolith),
 * expressed as plain numbers in metres (y is up).
 *
 * Kept free of three.js so node can test it, and the 3D scene and flat mark
 * share it:
 *   - Stellate Kakatiya Construction Plan:
 *     16-point rotated-square star (`Aṣṭa-Bhadra`) interlocking 5-course
 *     granite Adhiṣṭhāna platform (`156 m` across, `PODIUM_TOP = 3.0 m`) framed
 *     by the 20-point stepped Pancharatha (`2-6-6-6-2`) courtyard & 4 Vāstu Koṇas.
 *   - Three Breathable Stellate Hollow Concentric Prākāras + Open-Sky Pradakṣiṇa:
 *     ONE continuous hollow Mandapam floor (`y = 3.0 m`) — all 300 HEAVY
 *     full-height Saduram-Kattu stone thoons with S-curved Torana arch brackets
 *     stand on `PODIUM_TOP` in exact 4-quadrant Pāda-Vinyāsa symmetry:
 *       * Tier 1 (Bāhya Prākāra): 140 heavy thoons (`8.2 m`) -> stellate flat ring `11.2–12.0 m`
 *         [5.0 m open-to-sky sunlit Pradakṣiṇa ring: r = 48.2–53.2 m]
 *       * Tier 2 (Madhya Prākāra): 100 heavy thoons (`14.6 m`) -> stellate flat ring `17.6–18.5 m`
 *         [5.0 m open-to-sky sunlit Pradakṣiṇa ring: r = 30.5–35.5 m]
 *       * Tier 3 (Mahā-Sabhā): 60 monumental strong Yāli thoons (`21.0 m`) ->
 *         stellate crowning ring `24.0–25.0 m` around a 35 m octagonal/open Brahmasthāna oculus,
 *         with 48 Karṇāṭa Drāviḍa Kūṭa shrines crowning every star peak across all 3 tiers.
 *   - Monumental Centerpiece:
 *     Double-tier Padmapītha (`5:1:3:2`) + 32 blooming lotus petals + BIG Floating
 *     AVAI Bubble (`31 m` diameter) enshrining the monumental 3D carved Megalithic
 *     Anthropomorphic AVAI Monolith (`23.5 m` tall) dead center!
 */

/** Petals on the lotus outline. */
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
 * Kakatiya Stellate (16-point rotated-square star / Aṣṭa-Bhadra) outline as
 * `points * 2` sharp alternating peak/notch [x, z] vertices in metres — matching
 * the Hanamakonda Thousand-Pillar Mandapam stepped star plinth & roof construction.
 */
export const STELLATE_POINTS = 16

export function stellateOutline(radius, points = STELLATE_POINTS, notchRatio = 0.875) {
  const out = []
  const total = points * 2
  for (let i = 0; i < total; i++) {
    const theta = (i / total) * Math.PI * 2
    const r = i % 2 === 0 ? radius : radius * notchRatio
    out.push([Math.cos(theta) * r, Math.sin(theta) * r])
  }
  return out
}

/**
 * REF-01 / Āgama Vāstu-Maṇḍala: Stepped Pancharatha (2 : 6 : 6 : 6 : 2 = 20
 * module) sacred courtyard perimeter as [x, z] points in metres.
 */
export const PANCHARATHA_OUTER_HALF = 76
export const PANCHARATHA_PROJECTION = 12

export function pancharathaOutline(outerHalf = PANCHARATHA_OUTER_HALF, projection = PANCHARATHA_PROJECTION) {
  const o = outerHalf
  const b = outerHalf * 0.34 // central 6/20 cardinal bhadra bay width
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
 * Five-course interlocking Kakatiya Stellate Adhiṣṭhāna stone platform (156 m across,
 * 3.0 m high — matching the Hanamakonda masonry construction reference):
 * Upapītha star base -> Upāna -> Kumuda -> recessed Kaṇṭha -> Paṭṭikā continuous floor.
 * Every one of the 300 full-height thoons stands directly on `PODIUM_TOP`.
 */
export const PODIUM = [
  { shape: 'stellate', radius: 78.0, height: 0.65, notchRatio: 0.89 },
  { shape: 'stellate', radius: 76.2, height: 0.55, notchRatio: 0.895 },
  { shape: 'stellate', radius: 74.5, height: 0.6, notchRatio: 0.9 },
  { shape: 'stellate', radius: 72.8, height: 0.55, notchRatio: 0.905 },
  { shape: 'stellate', radius: 71.2, height: 0.65, notchRatio: 0.91 },
]

export const PODIUM_TOP = Number(PODIUM.reduce((y, tier) => y + tier.height, 0).toFixed(4))

/** Radial entry axes (cardinal Mahā-mārga avenues). Stairs and ramps sit on them. */
export const ENTRY_AXES = [0, Math.PI / 2, Math.PI, (3 * Math.PI) / 2]

/** Canonical Blender pillar dimensions (SangamPillar = 7.2 m, StrongPeakPillar = 6.4 m). */
export const PILLAR = { height: 7.2, radius: 0.56 }
export const STRONG_PILLAR = { height: 6.4, radius: 0.78 }

/**
 * Three breathable hollow stellate concentric Prākāra roof rings supported by
 * 300 HEAVY FULL-HEIGHT THOONS rising continuously from `PODIUM_TOP` (140 + 100 + 60 = 300).
 *
 * Āgama breathability invariants:
 *   - 5.0 m open-to-sky sunlit Pradakṣiṇa sky-corridors separate Tier 1/2 and Tier 2/3;
 *   - Explicit quadrant-symmetric ring counts (every count divisible by 4) yield
 *     Mānasāra intercolumniation (`>= 4.2 m` center-to-center, zero touching capitals);
 *   - Wide unobstructed cardinal Mahā-mārga avenues (`4.4–5.0 m` half-width = `8.8–10.0 m`).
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
    deckRadius: 71.2,
    canopyOuter: 72.5,
    canopyInner: 53.2,
    starPoints: 16,
    notchRatio: 0.9,
    petals: 36,
    aisleMetres: 5.0,
    ringRadii: [56.0, 62.5, 68.2],
    ringCounts: [44, 48, 48],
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
    deckRadius: 71.2,
    canopyOuter: 48.2,
    canopyInner: 35.5,
    starPoints: 16,
    notchRatio: 0.89,
    petals: 32,
    aisleMetres: 4.6,
    ringRadii: [38.5, 45.5],
    ringCounts: [44, 56],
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
    deckRadius: 71.2,
    canopyOuter: 30.5,
    canopyInner: 17.5,
    starPoints: 16,
    notchRatio: 0.88,
    petals: 28,
    aisleMetres: 4.4,
    ringRadii: [21.8, 28.2],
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
 * (`y = PODIUM_TOP = 3.0 m`), framed by a 35 m open-to-sky octagonal/stellate skylight oculus.
 */
export const DEBATE_CIRCLE = { radius: 15.0, height: 0.56, y: PODIUM_TOP }

/**
 * Five radial scholar seats (புலவர் இருக்கைகள்) around the central குத்துவிளக்கு
 * on the spacious Brahmasthāna Debate Circle dais — one for each council voice.
 */
export const COUNCIL_SEAT_COUNT = 5
export const COUNCIL_SEAT_RADIUS = 10.2

export function councilSeatPlacements(count = COUNCIL_SEAT_COUNT, radius = COUNCIL_SEAT_RADIUS) {
  const out = []
  for (let i = 0; i < count; i++) {
    const angle = Math.PI + (i / count) * Math.PI * 2
    out.push({ index: i, x: Math.cos(angle) * radius, z: Math.sin(angle) * radius, angle })
  }
  return out
}

/**
 * Karṇāṭa Drāviḍa Hāra parapet Kūṭa shrine placements: one miniature carved Kūṭa
 * crowning every outer star peak of all 3 stellate roofs (16 × 3 = 48 Kūṭas).
 */
export function haraKutaPlacements() {
  const out = []
  for (const layer of PILLAR_LAYERS) {
    const pts = layer.starPoints || STELLATE_POINTS
    const r = layer.canopyOuter - 1.25
    const scale = layer.strong ? 1.18 : layer.id === 'tier2' ? 1.05 : 0.94
    for (let i = 0; i < pts; i++) {
      const angle = (i / pts) * Math.PI * 2
      out.push({
        layerId: layer.id,
        x: Math.cos(angle) * r,
        y: layer.roofTop + 0.68,
        z: Math.sin(angle) * r,
        angle,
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
 * Four Āgama Vāstu Koṇa diagonal corner plazas inside the Pancharatha courtyard:
 *   - Īśānya (+π/4): stepped stone Teppakulam temple water tank
 *   - Āgneya (-π/4): Agni Dīpa-stambha fire hearth shrine
 *   - Nairṛtya (-3π/4): Megalithic AVAI Monolith heritage stone plinth
 *   - Vāyavya (+3π/4): open four-pillared Vāyu breeze pavilion
 */
export const AGAMA_KONAS = Object.freeze([
  { id: 'ishanya', element: 'water', angleOffset: Math.PI / 4, radius: 90 },
  { id: 'agneya', element: 'fire', angleOffset: -Math.PI / 4, radius: 90 },
  { id: 'nairrtya', element: 'earth', angleOffset: (-3 * Math.PI) / 4, radius: 90 },
  { id: 'vayavya', element: 'air', angleOffset: (3 * Math.PI) / 4, radius: 90 },
])

/**
 * How many pillars stand on each ring: uses explicit quadrant-symmetric counts
 * when provided, or distributes in proportion to ring circumference.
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
 * Āgama Pāda-Vinyāsa quadrant-symmetric pillar placements for one layer:
 * each ring places pillars evenly across the 4 quadrants between the cardinal
 * Mahā-mārga avenues (`axis + halfAisle .. nextAxis - halfAisle`), so paired
 * gateway pillars frame every avenue cleanly with zero clumping or blockage.
 */
export function pillarPlacements(
  target = PILLAR_TARGET,
  radii = PILLAR_RING_RADII,
  aisleMetres = 4.4,
  explicitCounts = null,
) {
  const out = []
  pillarRings(target, radii, explicitCounts).forEach((ring, ringIndex) => {
    const half = Math.min(Math.PI / 5, (aisleMetres * 1.04) / ring.radius)
    const perQuad = Math.floor(ring.count / 4)
    const rem = ring.count - perQuad * 4

    for (let q = 0; q < 4; q++) {
      const qCount = perQuad + (q < rem ? 1 : 0)
      const a0 = ENTRY_AXES[q] + half
      const a1 = ENTRY_AXES[q] + Math.PI / 2 - half
      for (let i = 0; i < qCount; i++) {
        const t = qCount > 1 ? i / (qCount - 1) : 0.5
        const angle = a0 + t * (a1 - a0)
        out.push({ ring: ringIndex, x: Math.cos(angle) * ring.radius, z: Math.sin(angle) * ring.radius, angle })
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
  petals: PEAK_LAYER.petals,
}

export const ROOF_TOP = PEAK_LAYER.roofTop

/**
 * REF-04: Broad sculpted double-tier Padmapītha lotus pedestal ring
 * (`5:1:3:2` opposing lotus petals) crowning Tier 3's 35 m skylight oculus.
 */
export const GOPURAM = {
  y: ROOF_TOP,
  height: 2.8,
  baseRadius: 21.5,
  topRadius: 17.8,
}

export const GOPURAM_TOP = Number((GOPURAM.y + GOPURAM.height).toFixed(4))

/**
 * BIG Floating AVAI Bubble (`31 m` diameter) enshrining the monumental 23.5 m
 * 3D Megalithic Anthropomorphic AVAI Monolith right at the center above the lotus crown!
 */
export const BUBBLE = {
  radius: 15.5,
  y: Number((GOPURAM_TOP + 18.2).toFixed(4)),
  floatGap: 2.7,
  monolithHeight: 23.5,
}

export const BUBBLE_TOP = Number((BUBBLE.y + BUBBLE.radius).toFixed(4))

/** Blooming lotus crown petals opening wide around the 35 m Brahmasthāna oculus rim. */
export const CROWN = [
  { count: 16, radius: 17.6, tilt: 1.05, length: 7.4, width: 4.4, offset: 0 },
  { count: 16, radius: 15.8, tilt: 0.58, length: 8.0, width: 3.9, offset: Math.PI / 16 },
]

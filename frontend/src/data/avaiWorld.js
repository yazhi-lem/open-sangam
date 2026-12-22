/**
 * avaiWorld.js — ஔவை உலகம், the 30-hectare virtual world around the அவை மண்டபம்.
 *
 * From the "World of Avvai" design brief (Valav, 2026-12-16), § 5: thirty
 * virtual hectares, a central Sangam hub with the மண்டபம், the five tiṇai
 * worlds, அகம் and புறம் galleries, a learning commons and a welcome garden.
 * The hectares are a navigable canvas, not a site plan: nothing here claims a
 * real land area.
 *
 * The plan is radial, like the lotus: the hub is a circle, every other zone a
 * petal-shaped sector of the ring around it, sized so its area is its share.
 * Entry is from the welcome garden, on the axis the camera looks along.
 */

export const WORLD_HECTARES = 30
const M2_PER_HECTARE = 10000

/**
 * Zones in ring order (from the entry, counter-clockwise seen from above),
 * hub first. `share` is the brief's percentage; `kind` picks the planting.
 */
export const WORLD_ZONES = [
  { id: 'centre', share: 12, kind: 'hub' },
  { id: 'welcome', share: 5, kind: 'garden' },
  { id: 'marutham', share: 12, kind: 'fields' },
  { id: 'neithal', share: 12, kind: 'shore' },
  { id: 'puram', share: 8, kind: 'gallery' },
  { id: 'palai', share: 12, kind: 'scrub' },
  { id: 'commons', share: 7, kind: 'amphitheatre' },
  { id: 'kurinji', share: 12, kind: 'hills' },
  { id: 'agam', share: 8, kind: 'gallery' },
  { id: 'mullai', share: 12, kind: 'woodland' },
]

/** Hectares for a zone, from its share of the whole. */
export const zoneHectares = (zone) => (WORLD_HECTARES * zone.share) / 100

/**
 * The layout in metres: the hub's radius, the world's outer radius, and each
 * ring zone's sector (start and end angle, atan2(z, x) in the x–z plane).
 * `entryAngle` is where the welcome garden is centred.
 */
export function worldLayout(entryAngle = Math.PI / 4, zones = WORLD_ZONES) {
  const [hub, ...ring] = zones
  const totalArea = WORLD_HECTARES * M2_PER_HECTARE
  const hubRadius = Math.sqrt((zoneHectares(hub) * M2_PER_HECTARE) / Math.PI)
  const outerRadius = Math.sqrt(totalArea / Math.PI)
  const ringSpan = outerRadius ** 2 - hubRadius ** 2
  const sweeps = ring.map((z) => (2 * zoneHectares(z) * M2_PER_HECTARE) / ringSpan)
  let start = entryAngle - sweeps[0] / 2
  const sectors = ring.map((zone, i) => {
    const sector = { ...zone, start, end: start + sweeps[i], mid: start + sweeps[i] / 2 }
    start += sweeps[i]
    return sector
  })
  return { hub: { ...hub, radius: hubRadius }, outerRadius, sectors }
}

/** Area of a ring sector in square metres, for checking the layout. */
export function sectorArea(sector, inner, outer) {
  return ((sector.end - sector.start) / 2) * (outer ** 2 - inner ** 2)
}

/** A small seeded random, so the same world grows the same way every visit. */
export function seeded(seed) {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) >>> 0
    let t = a
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

/**
 * Points scattered inside a sector, kept off its edges by `margin` metres so
 * planting never spills into the next zone or onto a path.
 */
export function scatterInSector(sector, inner, outer, count, rand, margin = 12) {
  const points = []
  for (let i = 0; i < count; i++) {
    // Uniform over area: sample r² linearly.
    const r = Math.sqrt((inner + margin) ** 2 + rand() * ((outer - margin) ** 2 - (inner + margin) ** 2))
    const pad = margin / r
    const theta = sector.start + pad + rand() * Math.max(0, sector.end - sector.start - 2 * pad)
    points.push({ x: Math.cos(theta) * r, z: Math.sin(theta) * r, r, theta, s: rand() })
  }
  return points
}

/* ---- organic island geometry & smudged biome blending ------------------ */

function smoothstep(edge0, edge1, x) {
  const t = Math.max(0, Math.min(1, (x - edge0) / (edge1 - edge0)))
  return t * t * (3 - 2 * t)
}

/** Shortest signed angular distance from `b` to `a` in [-π, π]. */
export function angleDiff(a, b) {
  return Math.atan2(Math.sin(a - b), Math.cos(a - b))
}

/**
 * Deterministic 2D organic wave-noise in [-1, 1] used to smudge zone borders,
 * sculpt the island coastline, and gently undulate the hills and dunes.
 */
export function islandNoise(x, z) {
  return (
    Math.sin(x * 0.017 + z * 0.013) * 0.42 +
    Math.cos(x * 0.029 - z * 0.023 + 1.1) * 0.31 +
    Math.sin(x * 0.053 + z * 0.041 - 0.7) * 0.17 +
    Math.cos(x * 0.089 - z * 0.071 + 2.3) * 0.1
  )
}

/**
 * Organic island coastline radius at angle `theta`: an irregular natural island
 * with a sweeping sandy bay in Neithal, rocky headlands in Kurinji, and coves
 * around the perimeter — never a hard geometric circle.
 */
export function islandCoastRadius(theta, layout) {
  const R = layout.outerRadius
  const wave =
    Math.sin(theta * 3 + 0.5) * 14 +
    Math.cos(theta * 5 - 1.2) * 10 +
    Math.sin(theta * 7 + 2.1) * 6 +
    Math.cos(theta * 11 - 0.4) * 3.5

  // Natural sweeping bay indentation in Neithal, gentle headland swell in Kurinji
  let feature = 0
  for (const s of layout.sectors) {
    const d = Math.abs(angleDiff(theta, s.mid))
    const span = (s.end - s.start) * 0.58
    if (d < span) {
      const w = 1 - smoothstep(0, span, d)
      if (s.kind === 'shore') feature -= 34 * w
      if (s.kind === 'hills') feature += 24 * w
      if (s.kind === 'garden') feature += 10 * w
    }
  }
  return R + wave + feature
}

/**
 * Soft, smudged sector weights at world point (x, z): domain-warped by organic
 * noise and blended smoothly across neighbours so there are ZERO hard pie-slice
 * splits anywhere on the island.
 */
export function biomeWeights(x, z, layout) {
  const r = Math.hypot(x, z)
  const rawTheta = Math.atan2(z, x)
  // Organic angular smudge that grows stronger away from the central hub
  const warpAmt = smoothstep(layout.hub.radius * 0.75, layout.outerRadius * 0.9, r) * 0.24
  const theta = rawTheta + islandNoise(x * 0.85, z * 0.85) * warpAmt

  const weights = {}
  let total = 0
  for (const s of layout.sectors) {
    const half = (s.end - s.start) * 0.5
    const dist = Math.abs(angleDiff(theta, s.mid))
    // Overlap well past each sector boundary for wide painterly transitions
    const soft = half * 0.65
    const w = 1 - smoothstep(Math.max(0, half - soft * 0.5), half + soft, dist)
    weights[s.id] = w
    total += w
  }
  if (total > 1e-6) {
    for (const id of Object.keys(weights)) weights[id] /= total
  }
  return weights
}

/**
 * Natural island ground elevation y(x, z) in metres:
 *   - 0.0 m flat sanctuary plateau across the central Sangam Hub (r <= 104 m)
 *     and gently levelled pads beneath the galleries and amphitheatre;
 *   - organic rolling hills in Kurinji, soft meadows in Mullai, dunes in Palai,
 *     fertile river valley in Marutham;
 *   - smooth slope down to golden beaches and beneath the sea at the coastline.
 */
export function islandElevation(x, z, layout) {
  const r = Math.hypot(x, z)
  const r0 = layout.hub.radius
  const theta = Math.atan2(z, x)
  const coastR = islandCoastRadius(theta, layout)

  // Gentle island shelf tapering cleanly into the ocean past the shoreline
  const shoreMask = 1 - smoothstep(coastR - 36, coastR + 16, r)
  const seaDepth = smoothstep(coastR - 14, coastR + 46, r)

  // Flat central Mandapam sanctuary plateau (r <= r0 - 3)
  const outerBlend = smoothstep(r0 - 2, r0 + 28, r)

  const w = biomeWeights(x, z, layout)
  const n1 = islandNoise(x, z)
  const n2 = islandNoise(x * 1.9 + 40, z * 1.9 - 30)

  // Soft inland terrain relief per tiṇai
  let relief = 0
  relief += (w.kurinji || 0) * (10.5 + n1 * 4.5 + n2 * 2.2)
  relief += (w.mullai || 0) * (2.8 + n1 * 1.8)
  relief += (w.palai || 0) * (2.6 + n1 * 2.2 + n2 * 0.9)
  relief += (w.marutham || 0) * (0.4 + n1 * 0.45)
  relief += (w.neithal || 0) * (-0.3 + n1 * 0.4)
  relief += (w.welcome || 0) * (0.8 + n1 * 0.5)
  relief += ((w.agam || 0) + (w.puram || 0) + (w.commons || 0)) * (1.2 + n1 * 0.6)

  // Flatten smoothly beneath the galleries and amphitheatre so structures never float
  const mid = (r0 + layout.outerRadius) / 2
  let padFlatten = 1
  for (const s of layout.sectors) {
    if (s.kind !== 'gallery' && s.kind !== 'amphitheatre') continue
    const sx = Math.cos(s.mid) * mid
    const sz = Math.sin(s.mid) * mid
    const d = Math.hypot(x - sx, z - sz)
    padFlatten = Math.min(padFlatten, smoothstep(26, 48, d))
  }

  // Gentle central elevation (sits cleanly above sea level at y=0, sloping to sea at -0.55)
  const baseLand = 0.08 * shoreMask
  const inland = outerBlend * shoreMask * relief * padFlatten
  const seabed = -6.5 * seaDepth
  return baseLand + inland + seabed
}

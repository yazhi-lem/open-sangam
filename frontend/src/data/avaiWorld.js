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

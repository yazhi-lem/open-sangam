/**
 * mandapamPlan.js — the அவை மண்டபம், as plain numbers in metres (y is up).
 *
 * Kept free of three.js so node can test it, and the 3D scene and the flat
 * mark share it. It follows Valav's refined sketch sheet and the "World of
 * Avvai" brief (2026-12-16):
 *   - top view: a lotus pattern around a circular gathering space;
 *   - a circular stone base of concentric steps, entered on radial axes;
 *   - an open hall of about 300 turned stone pillars in concentric rings
 *     (after the lathe-turned Kakatiya pillars of the Thousand Pillar temple,
 *     as inspiration, not a copy);
 *   - a circular canopy with petal eaves, a lotus crown, and the transparent
 *     Bubble dome above the central debate circle.
 * Sizes sit inside the brief's massing ranges: 45–60 m across, roof 10–14 m,
 * Bubble crown 16–22 m, debate circle 12–18 m. Concept sizes only.
 */

/** Petals on the lotus outline of the outermost plinth. */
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
 * The base, bottom first: a lotus plinth (the processional outer ring), then
 * concentric circular steps. The hall stands on the last one.
 */
export const PODIUM = [
  { shape: 'lotus', radius: 33, height: 0.45 },
  { shape: 'circle', radius: 29.5, height: 0.6 },
  { shape: 'circle', radius: 28, height: 0.6 },
  { shape: 'circle', radius: 26.5, height: 0.6 },
]

export const PODIUM_TOP = PODIUM.reduce((y, tier) => y + tier.height, 0)

/** Radial entry axes, as angles from the first axis. Stairs and ramps sit on them. */
export const ENTRY_AXES = [0, Math.PI / 2, Math.PI, (3 * Math.PI) / 2]

/** The open circle in the middle where the அவை speaks, under the Bubble. */
export const DEBATE_CIRCLE = { radius: 7.5, height: 0.35 }

/** How tall a pillar is, base block to bracket, and its widest turned radius. */
export const PILLAR = { height: 7.2, radius: 0.42 }

/** The hall's pillars: concentric rings between the debate circle and the edge. */
export const PILLAR_TARGET = 300
export const PILLAR_RING_RADII = [9.5, 11.9, 14.3, 16.7, 19.1, 21.5, 23.9]

/**
 * How many pillars stand on each ring: in proportion to its length, so the
 * spacing is even, adding up to exactly `target`. An entry axis keeps a gap
 * open through every ring so the approach reaches the debate circle.
 */
export function pillarRings(target = PILLAR_TARGET, radii = PILLAR_RING_RADII) {
  const total = radii.reduce((s, r) => s + r, 0)
  const counts = radii.map((r) => Math.floor((target * r) / total))
  let short = target - counts.reduce((s, n) => s + n, 0)
  for (let i = counts.length - 1; short > 0; i = (i - 1 + counts.length) % counts.length, short--) counts[i]++
  return radii.map((radius, i) => ({ radius, count: counts[i] }))
}

/** Half-width, in radians at each ring, of the aisle kept clear on every entry axis. */
const AISLE_METRES = 1.6

function inAisle(angle, radius) {
  const half = AISLE_METRES / radius
  return ENTRY_AXES.some((axis) => {
    const d = Math.atan2(Math.sin(angle - axis), Math.cos(angle - axis))
    return Math.abs(d) < half
  })
}

/**
 * Every pillar: position and the angle it faces. Pillars that would block an
 * aisle are moved along their ring, not dropped, so the count stays exact.
 */
export function pillarPlacements(target = PILLAR_TARGET, radii = PILLAR_RING_RADII) {
  const out = []
  pillarRings(target, radii).forEach((ring, ringIndex) => {
    const step = (Math.PI * 2) / ring.count
    const offset = ringIndex % 2 ? step / 2 : 0
    for (let i = 0; i < ring.count; i++) {
      let angle = offset + i * step
      if (inAisle(angle, ring.radius)) {
        // Nudge out of the aisle, to whichever side is nearer.
        const half = AISLE_METRES / ring.radius
        const axis = ENTRY_AXES.find((a) => Math.abs(Math.atan2(Math.sin(angle - a), Math.cos(angle - a))) < half)
        const d = Math.atan2(Math.sin(angle - axis), Math.cos(angle - axis))
        angle = axis + Math.sign(d || 1) * half * 1.05
      }
      out.push({ ring: ringIndex, x: Math.cos(angle) * ring.radius, z: Math.sin(angle) * ring.radius, angle })
    }
  })
  return out
}

/**
 * The turned shaft as a lathe profile, [radius, y] from bottom to top, in
 * metres: base mouldings, a bulbous kalasa, a waist, a second ring, the bell
 * and the wide disc capital. A square block sits under it and a bracket over it.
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

/** The canopy: a ring roof with petal eaves, over the hall, open over the debate circle. */
export const CANOPY = {
  y: PODIUM_TOP + PILLAR.height,
  thickness: 0.7,
  outer: 26,
  inner: DEBATE_CIRCLE.radius + 0.6,
  petals: 32,
}

export const ROOF_TOP = CANOPY.y + CANOPY.thickness

/** The Bubble: a transparent sphere seated in the lotus crown over the debate circle. */
export const BUBBLE = { radius: 8.4, y: ROOF_TOP + 3.4 }

export const BUBBLE_TOP = BUBBLE.y + BUBBLE.radius

/** Lotus crown petals around the Bubble's seat: two rows, the outer one opening wider. */
export const CROWN = [
  { count: 16, radius: BUBBLE.radius * 0.92, tilt: 0.95, length: 4.2, width: 2.6, offset: 0 },
  { count: 16, radius: BUBBLE.radius * 0.8, tilt: 0.55, length: 4.6, width: 2.4, offset: Math.PI / 16 },
]

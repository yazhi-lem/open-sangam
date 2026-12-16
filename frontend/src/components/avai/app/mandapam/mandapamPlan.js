/**
 * mandapamPlan.js — the floor plan of the அவை மண்டபம், as plain numbers.
 *
 * Kept free of three.js so it can be tested in node and shared by the 3D scene
 * and the flat drawing. Units are scene metres; y is up.
 *
 * The plan follows Valav's sketch (2026-12-16): seen from above, the podium is
 * a lotus — a scalloped outline around a central circle; seen from the side, a
 * bubble floats over a stepped, pillared base. The stepped base and the rings
 * of pillars on a raised star-like platform take after the Thousand Pillar
 * temple at Hanamkonda.
 */

/** Petals on the lotus outline. */
export const PETALS = 8

/**
 * A point on the lotus outline at angle `theta`: a circle of radius `radius`
 * with `petals` rounded lobes. `depth` is how far the notches between petals
 * cut in, as a share of the radius.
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
 * The stepped podium (அதிட்டானம்), bottom tier first. Each tier is a lotus
 * slab turned half a petal from the one below, so the steps read as layered
 * stone in the side view.
 */
export const PODIUM = [
  { radius: 3.3, height: 0.26, twist: 0 },
  { radius: 3.0, height: 0.22, twist: Math.PI / PETALS },
  { radius: 2.72, height: 0.18, twist: 0 },
]

export const PODIUM_TOP = PODIUM.reduce((y, tier) => y + tier.height, 0)

/** Two rings of pillars around the open centre: a breathable court, no roof. */
export const PILLAR_RINGS = [
  { count: 16, radius: 2.35, height: 1.55 },
  { count: 8, radius: 1.35, height: 1.2 },
]

/** Pillar positions and the angle each one faces (towards the centre). */
export function pillarPlacements(rings = PILLAR_RINGS) {
  const out = []
  rings.forEach((ring, ringIndex) => {
    const offset = ringIndex % 2 ? Math.PI / ring.count : 0
    for (let i = 0; i < ring.count; i++) {
      const angle = offset + (i / ring.count) * Math.PI * 2
      out.push({
        ring: ringIndex,
        x: Math.cos(angle) * ring.radius,
        z: Math.sin(angle) * ring.radius,
        angle,
        height: ring.height,
      })
    }
  })
  return out
}

/** Where the bubble floats, and how far it bobs. */
export const BUBBLE = { radius: 0.92, y: PODIUM_TOP + 2.35, bob: 0.08 }

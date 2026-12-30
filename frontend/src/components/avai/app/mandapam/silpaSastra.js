/**
 * silpaSastra.js — the Dravidian Śilpa Śāstra rules that Avai Island is built
 * from, as plain numbers in metres (y is up), free of three.js so node can
 * test them.
 *
 * Sources and how far they go:
 *   - The order of the base mouldings (upāna, jagatī, kumuda, kampa, kaṇṭha,
 *     paṭṭikā) and of the entablature (uttira, vājana, kapota) follows the
 *     Mayamata's pādabandha base and prastara.
 *   - The five gateway types and their storey ranges, inner enclosure to outer
 *     (dvāraśobhā 1–3 … dvāragopura 5–7), follow the Kāśyapa Śilpaśāstra; the
 *     Mānasāra calls the outermost one the mahāgopura.
 *   - The plan of a gateway, breadth along the wall by depth through it, follows
 *     the Mayamata's parts: 14 for five storeys, 16 × 18 for seven.
 *   - The part counts inside each base and entablature, the taper of the
 *     storeys and the kalaśa count are this project's working ratios, not text
 *     from a treatise. A sthapati should check them before anyone calls them
 *     canonical.
 */

/** Freezes a table and every object and array inside it. */
function deepFreeze(value) {
  if (value && typeof value === 'object' && !Object.isFrozen(value)) {
    Object.values(value).forEach(deepFreeze)
    Object.freeze(value)
  }
  return value
}

/** Pādabandha base, bottom to top. `parts` is height, `reach` how far it juts. */
export const ADHISHTHANA = deepFreeze([
  { id: 'upana', parts: 2, reach: 1 },
  { id: 'jagati', parts: 5, reach: 0.75 },
  { id: 'kumuda', parts: 4, reach: 0.6, round: true },
  { id: 'kampa', parts: 0.5, reach: 0.35 },
  { id: 'kantha', parts: 2, reach: 0 },
  { id: 'kampa', parts: 0.5, reach: 0.35 },
  { id: 'pattika', parts: 2, reach: 0.5 },
])

/** Prastara (entablature), bottom to top: beam, fillet, curved cornice, frieze. */
export const PRASTARA = deepFreeze([
  { id: 'uttira', parts: 2, reach: 0.2 },
  { id: 'vajana', parts: 0.5, reach: 0.45 },
  { id: 'kapota', parts: 2.5, reach: 1.2, round: true },
  { id: 'vyalavari', parts: 1, reach: 0.15 },
])

/**
 * Pillar (pāda) of the citrakhaṇḍa kind, bottom to top: square blocks and
 * octagonal bands alternate up the shaft, then the capital (kalaśa, kumbha,
 * padma, phalaka) and the corbel (potikā) that carries the beam.
 */
export const PADA = deepFreeze([
  { id: 'sadura', parts: 3, plan: 'square', width: 1 },
  { id: 'kattu', parts: 3, plan: 'octagon', width: 0.8 },
  { id: 'sadura', parts: 3, plan: 'square', width: 1 },
  { id: 'kattu', parts: 3, plan: 'octagon', width: 0.8 },
  { id: 'sadura', parts: 2, plan: 'square', width: 1 },
  { id: 'kalasa', parts: 1, plan: 'round', width: 0.85 },
  { id: 'kumbha', parts: 1, plan: 'round', width: 1.05 },
  { id: 'padma', parts: 0.6, plan: 'round', width: 1.2 },
  { id: 'phalaka', parts: 0.4, plan: 'square', width: 1.35 },
  { id: 'potika', parts: 1, plan: 'corbel', width: 2.4 },
])

/** Kāśyapa's five gateways, from the innermost enclosure out. */
export const GOPURA_TYPES = deepFreeze([
  { id: 'dvarasobha', prakara: 1, storeys: [1, 3] },
  { id: 'dvarasala', prakara: 2, storeys: [2, 4] },
  { id: 'dvaraprasada', prakara: 3, storeys: [3, 5] },
  { id: 'dvaraharmya', prakara: 4, storeys: [4, 6] },
  { id: 'dvaragopura', prakara: 5, storeys: [5, 7] },
])

/** Throws unless `value` is a finite number above zero. */
function assertPositive(name, value) {
  if (!Number.isFinite(value) || value <= 0) throw new RangeError(`${name} must be a number above 0: ${value}`)
}

/**
 * Stacks a moulding order into courses `height` metres tall: each course gets
 * its share of the parts, and `y0`/`y1` run from 0 at the bottom. Names repeat
 * in an order (two kampa fillets, three sadura blocks), so each course also
 * gets a `key`, its name plus its place in the order, unique within the stack.
 */
export function courses(order, height) {
  assertPositive('height', height)
  if (!order.length) throw new RangeError('a moulding order needs at least one course')
  // A course with no share of the parts divides by zero, and the stack turns
  // into NaN heights that render as a moulding lying flat at y 0.
  order.forEach((c) => assertPositive(`the parts of ${c.id}`, c.parts))
  const total = order.reduce((sum, c) => sum + c.parts, 0)
  let y = 0
  return order.map((c, index) => {
    const h = (c.parts / total) * height
    const course = { ...c, key: `${c.id}-${index}`, y0: y, y1: y + h }
    y += h
    return course
  })
}

/** A gopura has a whole number of storeys, 1 or more. */
function assertStoreys(storeys) {
  if (!Number.isInteger(storeys) || storeys < 1) {
    throw new RangeError(`a gopura needs a whole number of storeys, 1 or more: ${storeys}`)
  }
}

/** Breadth along the wall and depth through it, in parts (Mayamata). */
export function gopuraPlanParts(storeys) {
  assertStoreys(storeys)
  const breadth = 2 * storeys + 4
  return { breadth, depth: breadth - 2 }
}

/** Kalaśas on the crowning vault: as many as storeys, made odd. */
export const kalasaCount = (storeys) => (storeys % 2 ? storeys : storeys + 1)

/**
 * Not the GOPURAM in mandapamPlan.js, which is the hall's lotus pedestal ring
 * round the sky opening: this is a gateway tower in the enclosure wall.
 *
 * The massing of a gopura with `storeys` tiers on a part of `part` metres:
 * a stone base (adhiṣṭhāna, wall with the doorway, prastara), then brick and
 * stucco storeys (talas) that narrow evenly to half the base, each with its
 * own cornice, then the barrel-vaulted śālā with its kalaśas.
 */
export function gopuraMassing(storeys, part = 1.6) {
  assertPositive('part', part)
  const plan = gopuraPlanParts(storeys)
  const breadth = plan.breadth * part
  const depth = plan.depth * part
  const base = {
    breadth,
    depth,
    height: breadth * 0.5,
    plinth: breadth * 0.08,
    door: { width: breadth * 0.18, height: breadth * 0.3 },
  }
  const tiers = []
  let y = base.height
  for (let i = 0; i < storeys; i++) {
    const t = storeys > 1 ? i / (storeys - 1) : 0
    const height = base.height * 0.3 * Math.pow(0.94, i)
    tiers.push({
      index: i,
      y,
      height,
      breadth: breadth * (0.92 - 0.42 * t),
      depth: depth * (0.86 - 0.41 * t),
    })
    y += height
  }
  const top = tiers[tiers.length - 1]
  const vault = { y, length: top.breadth * 0.96, radius: top.depth * 0.42 }
  return {
    storeys,
    base,
    tiers,
    vault,
    kalasas: kalasaCount(storeys),
    height: y + vault.radius * 1.9,
  }
}

/** Pick the storey count for an enclosure: the top of its type's range, or lower. */
export function gopuraStoreys(prakara, prefer = 'max') {
  if (prefer !== 'min' && prefer !== 'max') throw new RangeError(`prefer must be 'min' or 'max': ${prefer}`)
  const type = GOPURA_TYPES.find((g) => g.prakara === prakara)
  if (!type) throw new Error(`no gopura type for prakara ${prakara}`)
  return prefer === 'min' ? type.storeys[0] : type.storeys[1]
}

/**
 * The four avenues, by index, as angles in the enclosure's frame: 0 is the
 * entry axis (+x), then a quarter-turn each. Gates name an avenue by index
 * (read its angle as `AVENUES[gate.avenue]`), so matching a gate to its side
 * of the wall never compares floats.
 */
export const AVENUES = deepFreeze([0, Math.PI / 2, Math.PI, (3 * Math.PI) / 2])

/**
 * Avai Island's outer enclosure: a square wall round the courtyard, centred on
 * the hall, with a gateway on each of the four avenues. The main gate on the
 * entry axis is the tallest (dvāragopura, seven storeys); the other three are
 * dvāraharmya. Corner shrines stand inside the four corners.
 */
export const PRAKARA = deepFreeze({
  half: 118,
  wall: { height: 6.4, thickness: 1.8, segment: 6 },
  part: 1.6,
  gates: [
    { avenue: 0, prakara: 5 },
    { avenue: 1, prakara: 4 },
    { avenue: 2, prakara: 4 },
    { avenue: 3, prakara: 4 },
  ],
  shrine: { side: 7.2, inset: 12 },
})

/** One gate per avenue, each on an avenue the wall has: a gate the loop never
    matches leaves a solid wall where the drawing expects a doorway, and two on
    one avenue would cut one opening for both. Both throw instead. */
function assertAvenues(gates) {
  const seen = new Set()
  for (const { avenue } of gates) {
    if (!Number.isInteger(avenue) || avenue < 0 || avenue >= AVENUES.length) {
      throw new RangeError(`a gate names an avenue 0-${AVENUES.length - 1}: ${avenue}`)
    }
    if (seen.has(avenue)) throw new RangeError(`two gates name avenue ${avenue}`)
    seen.add(avenue)
  }
}

/**
 * The wall as segments [{ x, z, length, rotation }] in the enclosure's own
 * frame (entry axis +x), leaving a gap for each gateway's breadth. A segment
 * runs along its local z once turned by `rotation` about y.
 */
export function prakaraSegments(prakara = PRAKARA) {
  const { half, wall, gates, part } = prakara
  assertPositive('half', half)
  assertPositive('wall.segment', wall.segment)
  assertPositive('part', part)
  assertAvenues(gates)
  const out = []
  const sides = AVENUES.map((axis, avenue) => ({
    avenue,
    axis,
    nx: Math.round(Math.cos(axis)),
    nz: Math.round(Math.sin(axis)),
  }))
  for (const side of sides) {
    const gate = gates.find((g) => g.avenue === side.avenue)
    const gap = gate ? gopuraPlanParts(gopuraStoreys(gate.prakara)).breadth * part * 0.5 : 0
    const tx = -side.nz
    const tz = side.nx
    for (let s = -half; s < half - 1e-6; s += wall.segment) {
      const end = Math.min(half, s + wall.segment)
      // The segment minus the opening (-gap, gap): what lies left of it and
      // what lies right of it, each clipped, so any gap width works.
      const pieces = gap > 0 ? [[s, Math.min(end, -gap)], [Math.max(s, gap), end]] : [[s, end]]
      for (const [a, b] of pieces) {
        if (b - a < 1e-6) continue
        const mid = (a + b) / 2
        out.push(
          Object.freeze({ x: side.nx * half + tx * mid, z: side.nz * half + tz * mid, length: b - a, rotation: -side.axis }),
        )
      }
    }
  }
  return Object.freeze(out)
}

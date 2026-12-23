/**
 * mandapamStone.js — the hall's straight stonework, built from the plan:
 * mouldings swept round the stepped outline, roof slabs, beams and stairs.
 * Everything that repeats per bay is authored in Blender and instanced instead.
 */
import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import {
  BAY,
  COURT_WALL,
  CROWN_COURSES,
  ENTRY_AXES,
  FRIEZE,
  LOW_LAYER,
  PEAK_LAYER,
  PILLAR_LAYERS,
  PLINTH_BRICKS,
  PLINTH_PROFILE,
  PODIUM_BASE,
  PODIUM_HALF,
  PODIUM_TOP,
  arithmeticOutline,
  brickPlacements,
  courtWallRuns,
  offsetOutline,
  squareOutline,
} from './mandapamPlan'
import { seeded } from '../../../../data/avaiWorld'

const merge = (geos) => mergeGeometries(geos.map((g) => (g.index ? g.toNonIndexed() : g)))

/** A closed [x, z] outline as a shape, with an optional outline or circle cut out. */
function outlineShape(pts, hole) {
  const trace = (path, list) => {
    list.forEach(([x, z], i) => (i ? path.lineTo(x, -z) : path.moveTo(x, -z)))
    path.closePath()
    return path
  }
  const shape = trace(new THREE.Shape(), pts)
  if (Array.isArray(hole)) shape.holes.push(trace(new THREE.Path(), [...hole].reverse()))
  else if (hole) shape.holes.push(new THREE.Path().absarc(0, 0, hole, 0, Math.PI * 2, true))
  return shape
}

/** Lays UVs in metres on box geometry, face by face, so stone bricks keep their size. */
function metreUV(geo) {
  const p = geo.attributes.position
  const n = geo.attributes.normal
  const uv = new Float32Array(p.count * 2)
  for (let i = 0; i < p.count; i++) {
    const [ax, ay, az] = [Math.abs(n.getX(i)), Math.abs(n.getY(i)), Math.abs(n.getZ(i))]
    if (ay >= ax && ay >= az) uv.set([p.getX(i), p.getZ(i)], i * 2)
    else uv.set([ax > az ? p.getZ(i) : p.getX(i), p.getY(i)], i * 2)
  }
  geo.setAttribute('uv', new THREE.BufferAttribute(uv, 2))
  return geo
}

/** A unit stone brick, one metre each way and centred, with every arris worn down. */
export function brickGeometry() {
  const h = 0.5
  const wear = { x: 0.03, y: 0.075, z: 0.075 }
  const corner = (sx, sy, sz, axis) => [
    sx * (h - (axis === 'x' ? 0 : wear.x)),
    sy * (h - (axis === 'y' ? 0 : wear.y)),
    sz * (h - (axis === 'z' ? 0 : wear.z)),
  ]
  const position = []
  const quad = (a, b, c, d) => {
    // Wind every face to look away from the centre
    const [e, f] = [b.map((v, i) => v - a[i]), c.map((v, i) => v - a[i])]
    const out = [e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0]]
    const mid = a.map((v, i) => v + b[i] + c[i] + d[i])
    const facing = out[0] * mid[0] + out[1] * mid[1] + out[2] * mid[2] > 0
    for (const v of facing ? [a, b, c, a, c, d] : [a, c, b, a, d, c]) position.push(...v)
  }
  const at = (axis, s, u, v) => (axis === 'x' ? [s, u, v] : axis === 'y' ? [u, s, v] : [u, v, s])
  for (const axis of ['x', 'y', 'z']) {
    for (const s of [-1, 1]) quad(...[[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([u, v]) => corner(...at(axis, s, u, v), axis)))
  }
  // The worn arris between each pair of faces
  for (const [a, b, free] of [['x', 'y', 'z'], ['y', 'z', 'x'], ['x', 'z', 'y']]) {
    for (const sa of [-1, 1]) {
      for (const sb of [-1, 1]) {
        const point = (t, axis) => {
          const sign = { [a]: sa, [b]: sb, [free]: t }
          return corner(sign.x, sign.y, sign.z, axis)
        }
        quad(point(-1, a), point(1, a), point(1, b), point(-1, b))
      }
    }
  }
  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.Float32BufferAttribute(position, 3))
  geo.computeVertexNormals()
  return metreUV(geo)
}

/** Quarry tones, light to dark; each brick takes one, and sits slightly proud or shy of the wall. */
const BRICK_TONES = ['#ffffff', '#efe8dc', '#dcd2c3', '#c9bdab', '#d8c5aa', '#e8dfd2']
const JOINT = 0.035

/** Every loose stone brick: plinth wall, courses under the lotus, courtyard wall. */
export function buildBricks() {
  const rand = seeded(5171)
  const out = []
  const lay = (pts, spec, shift = 0.035) => {
    for (const b of brickPlacements(pts, spec)) {
      const proud = (rand() - 0.5) * 2 * shift
      out.push({
        position: new THREE.Vector3(b.x + Math.sin(b.angle) * proud, b.y, b.z + Math.cos(b.angle) * proud),
        rotationY: b.angle,
        scale: new THREE.Vector3(b.length - JOINT, spec.height - JOINT, spec.depth),
        color: BRICK_TONES[Math.floor(rand() * BRICK_TONES.length)],
      })
    }
  }
  lay(offsetOutline(arithmeticOutline(PODIUM_HALF), PLINTH_BRICKS.face), PLINTH_BRICKS)
  let y = PEAK_LAYER.roofTop
  for (const c of CROWN_COURSES) {
    lay(squareOutline(c.outer), { y, courses: 2, height: (c.height - 0.18) / 2, length: 1.05, depth: 0.5 }, 0.025)
    y += c.height
  }
  // The courtyard wall is one brick thick, so it is laid as single straight runs
  for (const { x0, z0, x1, z1 } of courtWallRuns()) {
    const along = x1 - x0 > z1 - z0
    const length = along ? x1 - x0 : z1 - z0
    const count = Math.round(length / COURT_WALL.length)
    const step = length / count
    for (let c = 0; c < COURT_WALL.courses; c++) {
      const cuts = Array.from({ length: count + 1 }, (_, k) => k)
      const line = c % 2 ? [0, ...cuts.slice(0, -1).map((k) => k + 0.5), count] : cuts
      for (let k = 0; k < line.length - 1; k++) {
        const t = ((line[k] + line[k + 1]) / 2) * step
        out.push({
          position: new THREE.Vector3(along ? x0 + t : (x0 + x1) / 2, (c + 0.5) * COURT_WALL.height, along ? (z0 + z1) / 2 : z0 + t),
          rotationY: along ? 0 : Math.PI / 2,
          scale: new THREE.Vector3((line[k + 1] - line[k]) * step - JOINT, COURT_WALL.height - JOINT, COURT_WALL.depth * (0.94 + rand() * 0.1)),
          color: BRICK_TONES[Math.floor(rand() * BRICK_TONES.length)],
        })
      }
    }
  }
  return out
}

function slab(pts, hole, y, height) {
  const geo = new THREE.ExtrudeGeometry(outlineShape(pts, hole), { depth: height, bevelEnabled: false, curveSegments: 48 })
  geo.rotateX(-Math.PI / 2)
  geo.translate(0, y, 0)
  return geo
}

/**
 * Runs a moulding profile of [outset, y] points round a right-angled outline.
 * Corners are true mitres. Bends under 40° shade as curves; sharper ones as
 * arrises. `sign` −1 turns the moulding to face an opening.
 */
export function sweep(pts, profile, sign = 1) {
  const rings = profile.map(([out, y]) => offsetOutline(pts, out * sign).map(([x, z]) => [x, y, z]))
  const slope = profile.slice(1).map(([o, y], i) => {
    const [o0, y0] = profile[i]
    const len = Math.hypot(o - o0, y - y0) || 1
    return [(y - y0) / len, -(o - o0) / len]
  })
  const blend = (a, b) => {
    if (!a || !b || a[0] * b[0] + a[1] * b[1] < 0.766) return null
    const x = a[0] + b[0]
    const y = a[1] + b[1]
    const len = Math.hypot(x, y)
    return [x / len, y / len]
  }
  const position = []
  const normal = []
  const uv = []
  const n = pts.length
  const unit = offsetOutline(pts, 1)
  let along = 0
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n
    const dx = pts[j][0] - pts[i][0]
    const dz = pts[j][1] - pts[i][1]
    const len = Math.hypot(dx, dz)
    // The outward direction of this edge is the part of the mitre square to it
    const mx = unit[i][0] - pts[i][0]
    const mz = unit[i][1] - pts[i][1]
    const [nx, nz] = Math.abs(dx) > Math.abs(dz) ? [0, mz] : [mx, 0]
    // Keep every face counter-clockwise seen from outside
    const forward = (dz * nx - dx * nz) * sign > 0
    let up = 0
    for (let s = 0; s < slope.length; s++) {
      const rise = Math.hypot(profile[s + 1][0] - profile[s][0], profile[s + 1][1] - profile[s][1])
      const low = blend(slope[s - 1], slope[s]) || slope[s]
      const high = blend(slope[s], slope[s + 1]) || slope[s]
      const a = [rings[s][i], low, along, up]
      const b = [rings[s][j], low, along + len, up]
      const c = [rings[s + 1][j], high, along + len, up + rise]
      const d = [rings[s + 1][i], high, along, up + rise]
      for (const [p, m, u, v] of forward ? [a, c, b, a, d, c] : [a, b, c, a, c, d]) {
        position.push(...p)
        normal.push(nx * m[0] * sign, m[1], nz * m[0] * sign)
        uv.push(u, v)
      }
      up += rise
    }
    along += len
  }
  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.Float32BufferAttribute(position, 3))
  geo.setAttribute('normal', new THREE.Float32BufferAttribute(normal, 3))
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2))
  return geo
}

/** The curved, drooping eave: a rounded drip lip, then up over the back to the parapet. */
const EAVE = [
  [0, 0.72], [1.02, 0.1], [1.16, 0.1], [1.22, 0.2], [1.17, 0.42], [1.02, 0.72],
  [0.76, 1.02], [0.4, 1.24], [0, 1.34], [0, 1.5], [0.14, 1.5], [0.14, 1.7], [-0.9, 1.7],
]

/** Builds the hall's merged stone. Each value is one geometry, one material, one draw. */
export function buildHall() {
  const plinthTop = arithmeticOutline(PODIUM_HALF)
  const beams = []
  const eaves = []
  const decks = []
  const inlay = []

  const beam = (w, d, x, y, z) => {
    const geo = new THREE.BoxGeometry(w, 0.86, d)
    geo.translate(x, y + 0.43, z)
    beams.push(geo)
  }
  for (const layer of PILLAR_LAYERS) {
    const { line, canopyY, roofTop, canopyOuter } = layer
    const outer = arithmeticOutline(canopyOuter)
    beams.push(slab(squareOutline(line + 0.6), squareOutline(line - 0.6), canopyY, 0.86))
    const lift = (profile) => profile.map(([o, y]) => [o, y + canopyY])
    eaves.push(sweep(outer, lift(EAVE)))
    // Thin pale line where the parapet stands
    inlay.push(sweep(offsetOutline(outer, -0.7), [[0.34, roofTop - 0.02], [0.34, roofTop + 0.1], [-0.34, roofTop + 0.1], [-0.34, roofTop - 0.02]]))
  }

  // The low roof: beams from the outer pillars to the tall ones, open lattice
  // between them, a solid margin outside and a walk round the tall pillars inside
  const { line: a, canopyY: low } = LOW_LAYER
  const b = PEAK_LAYER.line
  beams.push(slab(squareOutline(b + 0.6), squareOutline(b - 0.6), low, 0.86))
  for (let i = -3; i <= 3; i += 2) {
    for (const side of [-1, 1]) {
      beam(1, a - b - 1.2, (i * BAY) / 2, low, (side * (a + b)) / 2)
      beam(a - b - 1.2, 1, (side * (a + b)) / 2, low, (i * BAY) / 2)
    }
  }
  decks.push(slab(offsetOutline(arithmeticOutline(LOW_LAYER.canopyOuter), -0.15), squareOutline(a - 0.5), low + 0.76, 0.94))
  decks.push(slab(squareOutline(b + 0.5), squareOutline(LOW_LAYER.canopyInner + 0.15), low + 0.76, 0.94))
  eaves.push(sweep(squareOutline(LOW_LAYER.canopyInner), EAVE.map(([o, y]) => [o * 0.5, y + low]), -1))

  // The high roof, then courses of stone brick closing in under the lotus
  const peak = PEAK_LAYER
  decks.push(slab(offsetOutline(arithmeticOutline(peak.canopyOuter), -0.15), squareOutline(peak.canopyInner + 0.15), peak.canopyY + 0.76, 0.94))
  eaves.push(sweep(squareOutline(peak.canopyInner), EAVE.map(([o, y]) => [o * 0.5, y + peak.canopyY]), -1))
  let y = peak.roofTop
  for (const c of CROWN_COURSES) {
    const top = y + c.height
    // Core set back behind the loose bricks, then a coping that oversails them
    beams.push(slab(squareOutline(c.outer - 0.12), c.round ? c.inner : squareOutline(c.inner), y - 0.02, c.height - 0.16))
    decks.push(slab(squareOutline(c.outer - 0.1), c.round ? c.inner : squareOutline(c.inner), top - 0.18, 0.17))
    eaves.push(sweep(squareOutline(c.outer), [[-0.2, top - 0.18], [0.1, top - 0.18], [0.16, top - 0.11], [0.1, top], [-0.5, top]]))
    y = top
  }

  // Floor lines on the hall floor: the walk between the pillars, and the edge
  for (const h of [20, 28.4]) inlay.push(slab(squareOutline(h + 0.24), squareOutline(h - 0.24), PODIUM_TOP, 0.03))

  // Coping of the courtyard wall
  const wallTop = COURT_WALL.courses * COURT_WALL.height
  for (const { x0, z0, x1, z1 } of courtWallRuns()) {
    eaves.push(metreUV(new THREE.BoxGeometry(x1 - x0 + 0.24, 0.26, z1 - z0 + 0.24).translate((x0 + x1) / 2, wallTop + 0.13, (z0 + z1) / 2)))
  }

  // Carved band set in the plinth's recessed neck; one repeat every 4 m
  const frieze = sweep(plinthTop, [[FRIEZE.out, FRIEZE.y], [FRIEZE.out, FRIEZE.y + FRIEZE.height]])
  const uv = frieze.attributes.uv
  for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) / (6.4 * FRIEZE.height), uv.getY(i) / FRIEZE.height)

  return {
    frieze,
    plinth: sweep(plinthTop, PLINTH_PROFILE),
    floor: slab(plinthTop, null, PODIUM_TOP - 0.3, 0.3),
    beams: metreUV(merge(beams)),
    eaves: merge(eaves),
    decks: merge(decks),
    inlay: merge(inlay),
  }
}

/** Stairs on the entry axis and its opposite; step-free ramps on the other two sides. */
export function buildApproaches() {
  const parts = []
  const rails = []
  const inner = PODIUM_HALF - 0.4
  const edge = PODIUM_BASE + 4.4
  ENTRY_AXES.forEach((axis, i) => {
    if (i % 2 === 0) {
      const count = 18
      const tread = (edge - inner) / count
      for (let k = 0; k < count; k++) {
        const h = (PODIUM_TOP * (count - k)) / count
        const g = new THREE.BoxGeometry(tread, h, 12)
        g.translate(inner + (k + 0.5) * tread, h / 2, 0)
        g.rotateY(-axis)
        parts.push(g)
      }
      const [cos, sin] = [Math.cos(axis), Math.sin(axis)]
      for (const side of [-1, 1]) {
        rails.push({
          position: new THREE.Vector3(cos * inner - sin * side * 6.3, 0, sin * inner + cos * side * 6.3),
          rotationY: -axis,
          scale: new THREE.Vector3((edge - inner) / 10.5, PODIUM_TOP / 2.25, 1.15),
        })
      }
    } else {
      const run = 43
      const slope = Math.atan2(PODIUM_TOP, run)
      const length = Math.hypot(run, PODIUM_TOP)
      for (const [w, h, lift, z] of [[5.2, 0.45, -0.22, 0], [0.4, 0.9, 0.2, 2.7], [0.4, 0.9, 0.2, -2.7]]) {
        const g = new THREE.BoxGeometry(length, h, w)
        g.rotateZ(-slope)
        g.translate(inner + run / 2, PODIUM_TOP / 2 + lift, z)
        g.rotateY(-axis)
        parts.push(g)
      }
    }
  })
  return { steps: metreUV(merge(parts)), rails }
}

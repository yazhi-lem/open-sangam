/**
 * SilpaPrakara — Avai Island's outer enclosure, built from the Śilpa Śāstra
 * rules in silpaSastra.js: the prākāra wall with its kapota coping, four
 * gopurams on the avenues (the seven-storey dvāragopura on the entry axis,
 * dvāraharmya on the other three) and a small vimāna in each inner corner.
 *
 * Everything is merged into three meshes, one per material (granite for the
 * stone, plaster for the stucco storeys and towers, bronze for the kalaśas), so
 * the whole enclosure costs three draw calls.
 */
import { useEffect, useMemo } from 'react'
import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { islandElevation } from '../../../../data/avaiWorld'
import {
  ADHISHTHANA,
  AVENUES,
  PADA,
  PRAKARA,
  PRASTARA,
  courses,
  gopuraMassing,
  gopuraStoreys,
  prakaraSegments,
} from './silpaSastra'

/** How deep every footing sinks, so nothing floats on the island's slopes. */
const BURY = 4

const UP = new THREE.Vector3(0, 1, 0)

/** Collects transformed pieces per material and merges them at the end. */
function makeBuilder() {
  const parts = { stone: [], stucco: [], bronze: [] }
  const add = (kind, geo, x, y, z, rotation = 0) => {
    const m = new THREE.Matrix4().compose(
      new THREE.Vector3(x, y, z),
      new THREE.Quaternion().setFromAxisAngle(UP, rotation),
      new THREE.Vector3(1, 1, 1),
    )
    geo.applyMatrix4(m)
    parts[kind].push(geo.index ? geo.toNonIndexed() : geo)
  }
  const done = () =>
    Object.fromEntries(Object.entries(parts).map(([k, list]) => [k, list.length ? mergeGeometries(list) : null]))
  return { add, done }
}

/** A box `w` (x) by `h` (y) by `d` (z) whose bottom sits at `y`. */
function box(w, h, d, x = 0, y = 0, z = 0) {
  const g = new THREE.BoxGeometry(w, h, d)
  g.translate(x, y + h / 2, z)
  return g
}

/** A moulded course stack (base or entablature) round a `w` × `d` core. */
function mouldings(order, w, d, height, y, reachUnit) {
  return courses(order, height).map((c) => {
    const r = c.reach * reachUnit * 2
    return box(w + r, c.y1 - c.y0, d + r, 0, y + c.y0)
  })
}

/** A citrakhaṇḍa pillar of `height`, square blocks `width` across. */
function pillar(height, width) {
  return courses(PADA, height).map((c) => {
    const h = c.y1 - c.y0
    const w = width * c.width
    if (c.plan === 'square') return box(w, h, w, 0, c.y0)
    if (c.plan === 'corbel') return box(width, h, w, 0, c.y0)
    const g = new THREE.CylinderGeometry(w / 2, w / 2, h, c.plan === 'octagon' ? 8 : 12)
    g.translate(0, c.y0 + h / 2, 0)
    return g
  })
}

/** A gopuram in its own frame: depth along x (through the wall), breadth along z. */
function gopuram(storeys, part) {
  const g = gopuraMassing(storeys, part)
  const { base, tiers, vault } = g
  const out = { stone: [], stucco: [], bronze: [] }
  const unit = base.breadth * 0.02
  const prastaraH = base.height * 0.12
  const bodyTop = base.height - prastaraH
  out.stone.push(box(base.depth + unit * 2, BURY, base.breadth + unit * 2, 0, -BURY))
  out.stone.push(...mouldings(ADHISHTHANA, base.depth, base.breadth, base.plinth, 0, unit))
  // The wall either side of the doorway, and the lintel over it.
  const side = (base.breadth - base.door.width) / 2
  for (const s of [-1, 1]) {
    out.stone.push(box(base.depth, bodyTop - base.plinth, side, 0, base.plinth, s * (base.door.width + side) / 2))
  }
  out.stone.push(box(base.depth, bodyTop - base.door.height, base.door.width, 0, base.door.height))
  out.stone.push(...mouldings(PRASTARA, base.depth, base.breadth, prastaraH, bodyTop, unit))
  // Pillars flank the doorway on both faces.
  for (const fx of [-1, 1]) {
    for (const fz of [-1, 1]) {
      for (const p of pillar(base.door.height, base.door.width * 0.16)) {
        p.translate(fx * (base.depth / 2 + unit * 3), 0, fz * (base.door.width / 2 + unit * 2))
        out.stone.push(p)
      }
    }
  }
  // Stucco storeys: a recessed body, a jutting cornice, kūṭas at the corners
  // and a śālā in the middle of each long face.
  for (const t of tiers) {
    out.stucco.push(box(t.depth * 0.9, t.height * 0.78, t.breadth * 0.9, 0, t.y))
    out.stucco.push(box(t.depth, t.height * 0.12, t.breadth, 0, t.y + t.height * 0.7))
    const k = t.height * 0.3
    for (const sx of [-1, 1]) {
      for (const sz of [-1, 1]) out.stucco.push(box(k, k, k, sx * (t.depth / 2 - k / 2), t.y + t.height * 0.82, sz * (t.breadth / 2 - k / 2)))
      out.stucco.push(box(k, k * 0.9, t.breadth * 0.32, sx * (t.depth / 2 - k / 2), t.y + t.height * 0.82))
    }
  }
  const barrel = new THREE.CylinderGeometry(vault.radius, vault.radius, vault.length, 20, 1, false, 0, Math.PI)
  barrel.rotateZ(Math.PI / 2)
  barrel.rotateY(Math.PI / 2)
  barrel.translate(0, vault.y, 0)
  out.stucco.push(barrel)
  const pot = vault.radius * 0.32
  for (let i = 0; i < g.kalasas; i++) {
    const z = g.kalasas > 1 ? (i / (g.kalasas - 1) - 0.5) * vault.length * 0.84 : 0
    const bowl = new THREE.SphereGeometry(pot * 0.5, 10, 8)
    bowl.translate(0, vault.y + vault.radius + pot * 0.4, z)
    const tip = new THREE.ConeGeometry(pot * 0.22, pot * 1.1, 8)
    tip.translate(0, vault.y + vault.radius + pot * 1.25, z)
    out.bronze.push(bowl, tip)
  }
  return out
}

/** A one-storey Dravida vimāna with an octagonal śikhara, `s` metres square. */
function vimana(s) {
  const out = { stone: [], stucco: [], bronze: [] }
  const unit = s * 0.03
  out.stone.push(box(s, BURY, s, 0, -BURY))
  out.stone.push(...mouldings(ADHISHTHANA, s * 0.86, s * 0.86, s * 0.2, 0, unit))
  out.stone.push(box(s * 0.74, s * 0.42, s * 0.74, 0, s * 0.2))
  out.stone.push(...mouldings(PRASTARA, s * 0.74, s * 0.74, s * 0.14, s * 0.62, unit))
  const neck = new THREE.CylinderGeometry(s * 0.2, s * 0.22, s * 0.14, 8)
  neck.translate(0, s * 0.83, 0)
  const sikhara = new THREE.SphereGeometry(s * 0.32, 8, 6, 0, Math.PI * 2, 0, Math.PI * 0.62)
  sikhara.translate(0, s * 0.88, 0)
  out.stucco.push(neck, sikhara)
  const stupi = new THREE.ConeGeometry(s * 0.06, s * 0.24, 8)
  stupi.translate(0, s * 1.27, 0)
  out.bronze.push(stupi)
  return out
}

/**
 * @param {{ mats: Record<string, THREE.Material>, layout: object, entryAngle: number, shadow: boolean }} props
 */
export default function SilpaPrakara({ mats, layout, entryAngle, shadow }) {
  const geos = useMemo(() => {
    const { add, done } = makeBuilder()
    const cos = Math.cos(entryAngle)
    const sin = Math.sin(entryAngle)
    // Ground height under a point in the enclosure's frame (turned by -entryAngle).
    const ground = (x, z) => islandElevation(x * cos - z * sin, x * sin + z * cos, layout)
    const place = (pieces, x, z, rotation) => {
      const y = ground(x, z)
      for (const [kind, list] of Object.entries(pieces)) list.forEach((geo) => add(kind, geo, x, y, z, rotation))
    }

    const { wall, half, part, gates, shrine } = PRAKARA
    for (const seg of prakaraSegments()) {
      const coping = mouldings(PRASTARA, wall.thickness, seg.length, wall.height * 0.22, wall.height * 0.78, 0.18)
      place({ stone: [box(wall.thickness, wall.height * 0.78 + BURY, seg.length, 0, -BURY), ...coping] }, seg.x, seg.z, seg.rotation)
    }
    for (const gate of gates) {
      const angle = AVENUES[gate.avenue]
      place(gopuram(gopuraStoreys(gate.prakara), part), Math.cos(angle) * half, Math.sin(angle) * half, -angle)
    }
    const c = half - shrine.inset
    for (const [sx, sz] of [[1, 1], [1, -1], [-1, 1], [-1, -1]]) place(vimana(shrine.side), sx * c, sz * c, 0)
    return done()
  }, [layout, entryAngle])

  useEffect(() => () => Object.values(geos).forEach((g) => g?.dispose()), [geos])

  return (
    <group rotation-y={-entryAngle}>
      {geos.stone && <mesh geometry={geos.stone} material={mats.granite} castShadow={shadow} receiveShadow={shadow} />}
      {geos.stucco && <mesh geometry={geos.stucco} material={mats.plaster} castShadow={shadow} receiveShadow={shadow} />}
      {geos.bronze && <mesh geometry={geos.bronze} material={mats.bronze} castShadow={shadow} />}
    </group>
  )
}

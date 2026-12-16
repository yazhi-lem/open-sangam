/**
 * MandapamScene — the அவை மண்டபம் and the 30-hectare ஔவை உலகம் around it, in
 * WebGL. Units are metres.
 *
 * Loaded lazily by MandapamStage, so three.js stays out of the app's first
 * paint. The numbers live in mandapamPlan.js (the building) and
 * data/avaiWorld.js (the zones); this file only turns them into meshes.
 *
 * Built to stay quick on a phone: every repeated thing — the 300 pillars,
 * the crown petals, the trees, rocks and field plots — is one instanced mesh
 * per shape, one shared material per surface, and shadows only on the high
 * tier and only around the மண்டபம்.
 *
 * `flat` (no tone mapping) keeps the sky and fog exactly the brand's Ink and
 * Cream, so the canvas has no visible edge against the page.
 *
 * அகம் and புறம் are two lightings of one world: அகம் is night, the stone lit
 * by a lamp on the debate circle and small lamps at the approaches; புறம் is
 * daylight on warm granite. Switching eases between them instead of cutting.
 */
import { useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Billboard, Html, OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { COPY } from '../../../../data/avaiCouncil'
import { scatterInSector, seeded, worldLayout } from '../../../../data/avaiWorld'
import {
  BUBBLE,
  CANOPY,
  CROWN,
  DEBATE_CIRCLE,
  ENTRY_AXES,
  PILLAR,
  PODIUM,
  PODIUM_TOP,
  ROOF_TOP,
  lotusOutline,
  pillarPlacements,
  pillarProfile,
} from './mandapamPlan'

/** The camera looks in along the entry axis, from the welcome garden. */
const ENTRY_ANGLE = Math.PI / 4
const TARGET = new THREE.Vector3(0, 6, 0)

/**
 * The two lightings. Sky, fog and far ground follow the AVAI brand kit (Ink
 * for அகம், Cream for புறம்); `tint` darkens every surface for the night.
 */
const LOOKS = {
  agam: {
    sky: '#0a0a0a',
    far: '#0c0a08',
    bubble: '#c49a38',
    ambient: 0.16,
    sun: 0.32,
    sunColor: '#9fb0d6',
    lamp: 1,
    tint: 0.55,
    mark: '/brand/avai/avai-mark-bronze.svg',
  },
  puram: {
    sky: '#f8f5ef',
    far: '#ece3d2',
    bubble: '#ffffff',
    ambient: 0.7,
    sun: 2.3,
    sunColor: '#fff1d6',
    lamp: 0,
    tint: 1,
    mark: '/brand/avai/avai-mark.svg',
  },
}

/** Surfaces, by day. Warm granite, terracotta, bronze, pale plaster (brief § 10). */
const SURFACES = {
  granite: '#cbb592',
  graniteDark: '#a88d6a',
  plaster: '#e8dcc4',
  paving: '#e2d5bb',
  lawn: '#b7bd86',
  garden: '#b4c287',
  fields: '#a6b46a',
  sand: '#e2d2a6',
  water: '#86a9a6',
  scrub: '#d5b88a',
  hills: '#8f9a68',
  woodland: '#9aad70',
  galleryAgam: '#7a6450',
  galleryPuram: '#e6d8bb',
  commons: '#d2c4a6',
}

const PLANT = {
  leaf: '#7f9654',
  conifer: '#5f7a4a',
  bloom: '#d98b6a',
  rock: '#a59a8a',
  bark: '#6b5040',
  dry: '#a8915e',
  plotA: '#c9c27a',
  plotB: '#93a95f',
  hill: '#8f9a68',
}

/** Ground surface for each zone kind. */
const KIND_SURFACE = {
  garden: 'garden',
  fields: 'fields',
  shore: 'sand',
  gallery: 'lawn',
  scrub: 'scrub',
  amphitheatre: 'commons',
  hills: 'hills',
  woodland: 'woodland',
}

const DETAIL = {
  high: { dpr: [1, 2], shadows: true, lathe: 16, curve: 96, planting: 1 },
  low: { dpr: [1, 1.5], shadows: false, lathe: 9, curve: 48, planting: 0.5 },
}

/** Camera positions: near the மண்டபம், or high over the whole world. */
const VIEWS = {
  compact: { distance: 78, rise: 0.2 },
  mandapam: { distance: 90, rise: 0.24 },
  world: { distance: 660, rise: 1.15 },
}

const FOG = { mandapam: [260, 1000], world: [900, 2800] }

function viewPosition(view) {
  const v = VIEWS[view] || VIEWS.mandapam
  const dir = new THREE.Vector3(Math.cos(ENTRY_ANGLE), v.rise, Math.sin(ENTRY_ANGLE)).normalize()
  return dir.multiplyScalar(v.distance).add(TARGET)
}

/* ---- geometry builders ------------------------------------------------- */

/**
 * A flat shape extruded upwards. Shapes are drawn in (x, -z): rotating the
 * extrusion to lie flat turns shape y into world -z.
 */
function flatExtrude(shape, depth, curveSegments = 48) {
  const geo = new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: false, curveSegments })
  geo.rotateX(-Math.PI / 2)
  return geo
}

function lotusShape(radius, segments, options) {
  const shape = new THREE.Shape()
  lotusOutline(radius, segments, options).forEach(([x, z], i) => (i ? shape.lineTo(x, -z) : shape.moveTo(x, -z)))
  shape.closePath()
  return shape
}

function circleShape(radius) {
  const shape = new THREE.Shape()
  shape.absarc(0, 0, radius, 0, Math.PI * 2, false)
  return shape
}

function annulusShape(outer, inner, outerShape) {
  const shape = outerShape || circleShape(outer)
  const hole = new THREE.Path()
  hole.absarc(0, 0, inner, 0, Math.PI * 2, true)
  shape.holes.push(hole)
  return shape
}

/** A ring sector between two radii; angles are atan2(z, x) in the world. */
function sectorShape(inner, outer, start, end) {
  const shape = new THREE.Shape()
  shape.absarc(0, 0, outer, -start, -end, true)
  shape.absarc(0, 0, inner, -end, -start, false)
  shape.closePath()
  return shape
}

const merge = (geos) => mergeGeometries(geos.map((g) => (g.index ? g.toNonIndexed() : g)))

/** One pillar, built once and instanced: square block, turned shaft, capital, bracket. */
function pillarGeometry(segments) {
  const H = PILLAR.height
  const lathe = new THREE.LatheGeometry(
    pillarProfile().map(([r, y]) => new THREE.Vector2(r, y)),
    segments,
  )
  const box = (w, h, d, y) => {
    const g = new THREE.BoxGeometry(w, h, d)
    g.translate(0, y, 0)
    return g
  }
  return merge([
    lathe,
    box(1.35, 0.25, 1.35, 0.125),
    box(1.15, 0.17 * H, 1.15, 0.085 * H),
    box(1.0, 0.04 * H, 1.0, 0.92 * H),
    box(1.9, 0.05 * H, 0.55, 0.965 * H),
    box(0.55, 0.05 * H, 1.9, 0.965 * H),
  ])
}

/** A tree as one geometry: trunk and crown, coloured by vertex; instances tint it. */
function treeGeometry(kind) {
  const paint = (geo, hex) => {
    const flat = geo.index ? geo.toNonIndexed() : geo
    const c = new THREE.Color(hex)
    const n = flat.attributes.position.count
    const colors = new Float32Array(n * 3)
    for (let i = 0; i < n; i++) colors.set([c.r, c.g, c.b], i * 3)
    flat.setAttribute('color', new THREE.BufferAttribute(colors, 3))
    return flat
  }
  const tall = kind === 'palm'
  const trunk = new THREE.CylinderGeometry(0.25, 0.4, tall ? 9 : 4, 5)
  trunk.translate(0, tall ? 4.5 : 2, 0)
  let crown
  if (kind === 'conifer') {
    crown = new THREE.ConeGeometry(2.6, 8, 6)
    crown.translate(0, 7, 0)
  } else if (kind === 'palm') {
    crown = new THREE.SphereGeometry(2.6, 6, 3)
    crown.scale(1, 0.35, 1)
    crown.translate(0, 9.2, 0)
  } else if (kind === 'scrub') {
    trunk.scale(0.6, 0.3, 0.6)
    crown = new THREE.DodecahedronGeometry(1.4, 0)
    crown.translate(0, 1.4, 0)
  } else {
    crown = new THREE.IcosahedronGeometry(3.4, 0)
    crown.translate(0, 6, 0)
  }
  // Light bark so the instance tint reads mostly on the crown.
  return mergeGeometries([paint(trunk, '#b9a58f'), paint(crown, '#ffffff')])
}

/** A crown petal: a pointed leaf, one unit wide and tall, base at the origin, tip up +y. */
function petalGeometry() {
  const shape = new THREE.Shape()
  shape.moveTo(0, 0)
  shape.bezierCurveTo(0.55, 0.12, 0.62, 0.55, 0, 1)
  shape.bezierCurveTo(-0.62, 0.55, -0.55, 0.12, 0, 0)
  const geo = new THREE.ExtrudeGeometry(shape, { depth: 0.08, bevelEnabled: false, curveSegments: 8 })
  geo.translate(0, 0, -0.04)
  return geo
}

/* ---- the look, eased --------------------------------------------------- */

const COLOR_KEYS = ['sky', 'far', 'bubble', 'sunColor']
const LEVEL_KEYS = ['ambient', 'sun', 'lamp', 'tint']

function makeLook(target) {
  const look = {}
  for (const key of COLOR_KEYS) look[key] = new THREE.Color(target[key])
  for (const key of LEVEL_KEYS) look[key] = target[key]
  return look
}

/** The live look sits in a ref that only frame and effect callbacks write. */
function useLook(mode, reducedMotion) {
  const target = LOOKS[mode] || LOOKS.puram
  const lookRef = useRef(null)
  const { invalidate } = useThree()
  useEffect(() => {
    if (!lookRef.current || reducedMotion) lookRef.current = makeLook(target)
    invalidate()
  }, [target, reducedMotion, invalidate])
  useFrame((_, delta) => {
    const look = lookRef.current
    if (!look || reducedMotion) return
    const k = 1 - Math.exp(-delta * 3)
    for (const key of COLOR_KEYS) look[key].lerp(new THREE.Color(target[key]), k)
    for (const key of LEVEL_KEYS) look[key] += (target[key] - look[key]) * k
  })
  return lookRef
}

/** The AVAI mark as a crisp texture: the SVG drawn at 440 px, not its 88 px size. */
function useMarkTexture(src) {
  const [texture, setTexture] = useState(null)
  const { invalidate } = useThree()
  useEffect(() => {
    let live = true
    const img = new Image()
    img.onload = () => {
      if (!live) return
      const canvas = document.createElement('canvas')
      canvas.width = 440
      canvas.height = 500
      canvas.getContext('2d').drawImage(img, 0, 0, canvas.width, canvas.height)
      const tex = new THREE.CanvasTexture(canvas)
      tex.colorSpace = THREE.SRGBColorSpace
      tex.anisotropy = 4
      setTexture((old) => {
        old?.dispose()
        return tex
      })
      invalidate()
    }
    img.src = src
    return () => {
      live = false
    }
  }, [src, invalidate])
  return texture
}

/** Fills an instanced mesh from { position, rotationY | quaternion, scale, color } items. */
function useInstances(ref, items) {
  const { invalidate } = useThree()
  useEffect(() => {
    const mesh = ref.current
    if (!mesh) return
    const m = new THREE.Matrix4()
    const q = new THREE.Quaternion()
    const up = new THREE.Vector3(0, 1, 0)
    const color = new THREE.Color()
    const unit = new THREE.Vector3()
    items.forEach((item, i) => {
      if (item.quaternion) q.copy(item.quaternion)
      else q.setFromAxisAngle(up, item.rotationY || 0)
      const s = item.scale ?? 1
      m.compose(item.position, q, s instanceof THREE.Vector3 ? s : unit.set(s, s, s))
      mesh.setMatrixAt(i, m)
      if (item.color) mesh.setColorAt(i, color.set(item.color))
    })
    mesh.count = items.length
    mesh.instanceMatrix.needsUpdate = true
    if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true
    mesh.computeBoundingSphere()
    invalidate()
  }, [ref, items, invalidate])
}

/* ---- the world --------------------------------------------------------- */

function usePlanting(layout, density) {
  return useMemo(() => {
    const { hub, outerRadius: R, sectors } = layout
    const r0 = hub.radius
    const rand = seeded(1001)
    const n = (count) => Math.max(1, Math.round(count * density))
    const out = { round: [], conifer: [], palm: [], scrub: [], rocks: [], hills: [], plots: [] }
    const shade = (hex, p, amount = 0.12) => new THREE.Color(hex).offsetHSL(0, 0, (p.s - 0.5) * amount)
    const tree = (p, color, size = 1) => ({
      position: new THREE.Vector3(p.x, 0, p.z),
      rotationY: p.s * 6.28,
      scale: size * (0.75 + p.s * 0.6),
      color,
    })
    for (const s of sectors) {
      const scatter = (count, margin, inner = r0, outer = R) => scatterInSector(s, inner, outer, n(count), rand, margin)
      if (s.kind === 'woodland') scatter(150).forEach((p) => out.round.push(tree(p, shade(PLANT.leaf, p))))
      if (s.kind === 'garden') {
        scatter(46, 16).forEach((p) => out.round.push(tree(p, p.s > 0.45 ? shade(PLANT.bloom, p) : shade(PLANT.leaf, p), 0.8)))
      }
      if (s.kind === 'hills') {
        scatter(9, 34, r0 + 30).forEach((p) =>
          out.hills.push({
            position: new THREE.Vector3(p.x, 0, p.z),
            rotationY: p.s * 6.28,
            scale: new THREE.Vector3(26 + p.s * 18, 22 + p.s * 30, 26 + p.s * 18),
            color: shade(PLANT.hill, p, 0.1),
          }),
        )
        scatter(110).forEach((p) => out.conifer.push(tree(p, shade(PLANT.conifer, p, 0.1))))
        scatter(12).forEach((p) => out.rocks.push({ ...tree(p, PLANT.rock), scale: 1.6 + p.s * 2 }))
      }
      if (s.kind === 'shore') scatter(40, 12, r0, R * 0.78).forEach((p) => out.palm.push(tree(p, shade(PLANT.leaf, p))))
      if (s.kind === 'scrub') {
        scatter(70).forEach((p) => out.scrub.push(tree(p, shade(PLANT.dry, p, 0.1))))
        scatter(22).forEach((p) => out.rocks.push({ ...tree(p, PLANT.rock), scale: 1 + p.s * 2.5 }))
      }
      if (s.kind === 'fields') {
        // A grid of plots inside the sector, either side of the channel.
        const mid = (r0 + R) / 2
        for (let r = r0 + 22, row = 0; r < R - 14; r += 15, row++) {
          if (Math.abs(r - mid) < 9) continue
          const step = 21 / r
          for (let a = s.start + 14 / r, col = 0; a < s.end - 14 / r; a += step, col++) {
            out.plots.push({
              position: new THREE.Vector3(Math.cos(a) * r, 0.1, Math.sin(a) * r),
              rotationY: -a,
              scale: new THREE.Vector3(12, 1, 18),
              color: (row + col) % 2 ? PLANT.plotA : PLANT.plotB,
            })
          }
        }
        scatter(16).forEach((p) => out.round.push(tree(p, shade(PLANT.leaf, p), 0.9)))
      }
      if (s.kind === 'gallery' || s.kind === 'amphitheatre') {
        scatter(14, 34).forEach((p) => out.round.push(tree(p, shade(PLANT.leaf, p), 0.85)))
      }
    }
    return out
  }, [layout, density])
}

function Instanced({ geometry, material, items, cast = false }) {
  const ref = useRef(null)
  useInstances(ref, items)
  return <instancedMesh ref={ref} args={[geometry, material, Math.max(1, items.length)]} castShadow={cast} />
}

function World({ detail, mats, layout }) {
  const { hub, outerRadius: R, sectors } = layout
  const r0 = hub.radius
  const curve = detail.curve

  const ground = useMemo(
    () => sectors.map((s) => ({ id: s.id, geo: flatExtrude(sectorShape(r0, R, s.start, s.end), 0.05, 24), surface: KIND_SURFACE[s.kind] || 'lawn' })),
    [sectors, r0, R],
  )
  const hubGround = useMemo(() => flatExtrude(circleShape(r0), 0.06, curve), [r0, curve])
  const promenade = useMemo(() => flatExtrude(annulusShape(r0 - 2, r0 - 9), 0.1, curve), [r0, curve])
  const courtyard = useMemo(() => flatExtrude(annulusShape(48, PODIUM[0].radius - 0.5), 0.08, curve), [curve])
  const wall = useMemo(() => flatExtrude(annulusShape(R + 1, R - 0.2), 1.1, curve), [R, curve])

  // Radial paths from the promenade into each zone, and the avenue on the entry axis.
  const paths = useMemo(() => {
    const strip = (angle, from, to, width) => ({
      position: new THREE.Vector3(Math.cos(angle) * ((from + to) / 2), 0.08, Math.sin(angle) * ((from + to) / 2)),
      rotationY: -angle,
      scale: new THREE.Vector3(to - from, 1, width),
    })
    return [
      ...sectors.map((s) => strip(s.mid, r0 - 6, r0 + (R - r0) * (s.id === 'welcome' ? 0.98 : 0.62), s.id === 'welcome' ? 9 : 5)),
      strip(ENTRY_ANGLE, 46, r0 - 6, 9),
    ]
  }, [sectors, r0, R])

  // Water: the sea along neithal's outer edge, a channel through marutham.
  const water = useMemo(() => {
    const parts = []
    const mid = (r0 + R) / 2
    for (const s of sectors) {
      if (s.kind === 'shore') parts.push(flatExtrude(sectorShape(R * 0.8, R - 2, s.start + 0.01, s.end - 0.01), 0.12, 24))
      if (s.kind === 'fields') parts.push(flatExtrude(sectorShape(mid - 2.5, mid + 2.5, s.start + 0.02, s.end - 0.02), 0.12, 24))
    }
    return parts.length ? merge(parts) : null
  }, [sectors, r0, R])

  const planting = usePlanting(layout, detail.planting)

  const geos = useMemo(() => {
    const hill = new THREE.ConeGeometry(1, 1, 7, 1)
    hill.translate(0, 0.5, 0)
    return {
      round: treeGeometry('round'),
      conifer: treeGeometry('conifer'),
      palm: treeGeometry('palm'),
      scrub: treeGeometry('scrub'),
      rock: new THREE.DodecahedronGeometry(1, 0),
      hill,
      plot: new THREE.BoxGeometry(1, 0.12, 1),
      path: new THREE.BoxGeometry(1, 0.1, 1),
    }
  }, [])

  // The two galleries (small open pavilions) and the commons' amphitheatre.
  const structures = useMemo(() => {
    const mid = (r0 + R) / 2
    return sectors
      .filter((s) => s.kind === 'gallery' || s.kind === 'amphitheatre')
      .map((s) => ({ id: s.id, kind: s.kind, at: new THREE.Vector3(Math.cos(s.mid) * mid, 0, Math.sin(s.mid) * mid) }))
  }, [sectors, r0, R])

  const amphitheatre = useMemo(
    () => merge([0, 1, 2, 3, 4].map((i) => flatExtrude(annulusShape(30 - i * 4, 26 - i * 4), 2 - i * 0.4, 32)).concat(flatExtrude(circleShape(10), 0.3, 32))),
    [],
  )
  const gallery = useMemo(() => {
    const base = flatExtrude(circleShape(20), 0.8, 48)
    const roof = flatExtrude(annulusShape(19, 8, lotusShape(19.5, 64, { petals: 16, depth: 0.06 })), 0.6, 48)
    roof.translate(0, 0.8 + PILLAR.height * 0.62, 0)
    return merge([base, roof])
  }, [])
  const galleryPillars = useMemo(() => {
    const out = []
    for (const st of structures) {
      if (st.kind !== 'gallery') continue
      for (let i = 0; i < 16; i++) {
        const a = (i / 16) * Math.PI * 2
        out.push({
          position: new THREE.Vector3(st.at.x + Math.cos(a) * 15, 0.8, st.at.z + Math.sin(a) * 15),
          rotationY: -a,
          scale: new THREE.Vector3(0.7, 0.62, 0.7),
          color: st.id === 'agam' ? SURFACES.galleryAgam : SURFACES.galleryPuram,
        })
      }
    }
    return out
  }, [structures])
  const pillar = useMemo(() => pillarGeometry(8), [])

  const shadow = detail.shadows
  return (
    <>
      {/* Beyond the wall: plain ground in the sky's own tone, so the world has a clean edge. */}
      <mesh rotation-x={-Math.PI / 2} position-y={-0.3} material={mats.far}>
        <circleGeometry args={[4000, 48]} />
      </mesh>
      {ground.map(({ id, geo, surface }) => (
        <mesh key={id} geometry={geo} material={mats[surface]} receiveShadow={shadow} />
      ))}
      <mesh geometry={hubGround} material={mats.lawn} receiveShadow={shadow} />
      <mesh geometry={promenade} material={mats.paving} receiveShadow={shadow} />
      <mesh geometry={courtyard} material={mats.paving} receiveShadow={shadow} />
      <mesh geometry={wall} material={mats.graniteDark} />
      <Instanced geometry={geos.path} material={mats.paving} items={paths} />
      {water && <mesh geometry={water} material={mats.water} />}

      <Instanced geometry={geos.hill} material={mats.tinted} items={planting.hills} />
      <Instanced geometry={geos.round} material={mats.foliage} items={planting.round} cast={shadow} />
      <Instanced geometry={geos.conifer} material={mats.foliage} items={planting.conifer} />
      <Instanced geometry={geos.palm} material={mats.foliage} items={planting.palm} />
      <Instanced geometry={geos.scrub} material={mats.foliage} items={planting.scrub} />
      <Instanced geometry={geos.rock} material={mats.tinted} items={planting.rocks} />
      <Instanced geometry={geos.plot} material={mats.tinted} items={planting.plots} />

      {structures.map((st) => (
        <mesh
          key={st.id}
          geometry={st.kind === 'gallery' ? gallery : amphitheatre}
          position={st.at}
          material={st.kind === 'amphitheatre' ? mats.commons : st.id === 'agam' ? mats.galleryAgam : mats.galleryPuram}
        />
      ))}
      <Instanced geometry={pillar} material={mats.tinted} items={galleryPillars} />
    </>
  )
}

/* ---- the மண்டபம் -------------------------------------------------------- */

function Mandapam({ detail, mats, lookRef, mode, reducedMotion }) {
  const curve = detail.curve
  const podium = useMemo(
    () =>
      PODIUM.map((tier, i) => {
        const base = PODIUM.slice(0, i).reduce((y, t) => y + t.height, 0)
        const shape = tier.shape === 'lotus' ? lotusShape(tier.radius, curve) : circleShape(tier.radius)
        const geo = flatExtrude(shape, tier.height, curve)
        geo.translate(0, base, 0)
        return geo
      }),
    [curve],
  )

  // Stairs on two axes and step-free ramps on the other two (brief § 3.1).
  const approaches = useMemo(() => {
    const parts = []
    const top = PODIUM_TOP
    const inner = PODIUM[PODIUM.length - 1].radius - 1
    ENTRY_AXES.forEach((axis, i) => {
      if (i % 2 === 0) {
        const steps = 6
        const run = PODIUM[0].radius + 3 - inner
        for (let k = 0; k < steps; k++) {
          const h = (top * (steps - k)) / steps
          const len = (run * (k + 1)) / steps
          const g = new THREE.BoxGeometry(len, h, 9)
          g.translate(inner + len / 2, h / 2, 0)
          g.rotateY(-axis)
          parts.push(g)
        }
      } else {
        const run = 28
        const slope = Math.atan2(top, run)
        const g = new THREE.BoxGeometry(Math.hypot(run, top), 0.4, 4.5)
        g.rotateZ(-slope)
        g.translate(inner + run / 2, top / 2, 0)
        g.rotateY(-axis)
        parts.push(g)
      }
    })
    return merge(parts)
  }, [])

  const debate = useMemo(() => {
    const g = flatExtrude(circleShape(DEBATE_CIRCLE.radius), DEBATE_CIRCLE.height, curve)
    g.translate(0, PODIUM_TOP, 0)
    return g
  }, [curve])

  const pillar = useMemo(() => pillarGeometry(detail.lathe), [detail.lathe])
  const pillarItems = useMemo(
    () => pillarPlacements().map((p) => ({ position: new THREE.Vector3(p.x, PODIUM_TOP, p.z), rotationY: -p.angle })),
    [],
  )

  const canopy = useMemo(() => {
    const eaveRadius = CANOPY.outer + 1.2
    const eave = flatExtrude(
      annulusShape(eaveRadius, CANOPY.inner, lotusShape(eaveRadius, curve * 2, { petals: CANOPY.petals, depth: 0.05 })),
      0.3,
      curve,
    )
    eave.translate(0, CANOPY.y, 0)
    const slab = flatExtrude(annulusShape(CANOPY.outer, CANOPY.inner), CANOPY.thickness - 0.3, curve)
    slab.translate(0, CANOPY.y + 0.3, 0)
    return merge([eave, slab])
  }, [curve])

  const petal = useMemo(() => petalGeometry(), [])
  const petalItems = useMemo(() => {
    const out = []
    const xAxis = new THREE.Vector3(1, 0, 0)
    const yAxis = new THREE.Vector3(0, 1, 0)
    for (const row of CROWN) {
      for (let i = 0; i < row.count; i++) {
        const theta = row.offset + (i / row.count) * Math.PI * 2
        // Tilt the petal's tip outwards, then turn its face to the ring's radius.
        const tilt = new THREE.Quaternion().setFromAxisAngle(xAxis, row.tilt)
        const yaw = new THREE.Quaternion().setFromAxisAngle(yAxis, Math.PI / 2 - theta)
        out.push({
          position: new THREE.Vector3(Math.cos(theta) * row.radius, ROOF_TOP - 0.2, Math.sin(theta) * row.radius),
          quaternion: yaw.multiply(tilt),
          scale: new THREE.Vector3(row.width, row.length, row.width),
        })
      }
    }
    return out
  }, [])

  // Lotus lamp posts either side of every approach.
  const postItems = useMemo(
    () =>
      ENTRY_AXES.flatMap((axis) =>
        [-1, 1].map((side) => {
          const a = axis + side * 0.19
          const r = PODIUM[0].radius + 1.5
          return { position: new THREE.Vector3(Math.cos(a) * r, 0, Math.sin(a) * r) }
        }),
      ),
    [],
  )
  const post = useMemo(
    () =>
      new THREE.LatheGeometry(
        [[0, 0], [0.9, 0], [0.9, 0.5], [0.5, 0.7], [0.4, 2.6], [0.8, 2.9], [0, 3.0]].map(([r, h]) => new THREE.Vector2(r, h)),
        8,
      ),
    [],
  )
  const flame = useMemo(() => {
    const g = new THREE.SphereGeometry(0.45, 8, 6)
    g.translate(0, 3.35, 0)
    return g
  }, [])

  const bubbleMat = useRef(null)
  const bubble = useRef(null)
  const lamp = useRef(null)
  const lampFlame = useRef(null)
  const flames = useRef(null)
  useFrame(({ clock }) => {
    const look = lookRef.current
    if (!look) return
    if (bubbleMat.current) {
      bubbleMat.current.color.copy(look.bubble)
      bubbleMat.current.emissive.copy(look.bubble).multiplyScalar(look.lamp * 0.12)
    }
    if (lamp.current) lamp.current.intensity = look.lamp * 900
    const lit = look.lamp > 0.5
    if (lampFlame.current) lampFlame.current.visible = lit
    if (flames.current) flames.current.visible = lit
    if (bubble.current && !reducedMotion) bubble.current.rotation.y = clock.getElapsedTime() * 0.05
  })

  const mark = useMarkTexture((LOOKS[mode] || LOOKS.puram).mark)
  const cast = detail.shadows

  return (
    <group rotation-y={-ENTRY_ANGLE}>
      {podium.map((geo, i) => (
        <mesh key={i} geometry={geo} material={i % 2 ? mats.granite : mats.graniteDark} castShadow={cast} receiveShadow={cast} />
      ))}
      <mesh geometry={approaches} material={mats.granite} castShadow={cast} receiveShadow={cast} />
      <mesh geometry={debate} material={mats.plaster} receiveShadow={cast} />

      <Instanced geometry={pillar} material={mats.granite} items={pillarItems} cast={cast} />
      <mesh geometry={canopy} material={mats.graniteDark} castShadow={cast} receiveShadow={cast} />
      <Instanced geometry={petal} material={mats.plaster} items={petalItems} cast={cast} />

      <Instanced geometry={post} material={mats.graniteDark} items={postItems} cast={cast} />
      <group ref={flames}>
        <Instanced geometry={flame} material={mats.flame} items={postItems} />
      </group>

      {/* The lamp on the debate circle: அகம்'s warm light. */}
      <pointLight ref={lamp} position={[0, PODIUM_TOP + 4.5, 0]} color="#ffb35c" intensity={0} distance={70} decay={1.4} />
      <mesh position-y={PODIUM_TOP + 1.6} material={mats.bronze}>
        <cylinderGeometry args={[0.18, 0.6, 2.6, 10]} />
      </mesh>
      <mesh ref={lampFlame} position-y={PODIUM_TOP + 3.1} material={mats.flame}>
        <sphereGeometry args={[0.35, 10, 8]} />
      </mesh>

      <group ref={bubble} position-y={BUBBLE.y}>
        <mesh renderOrder={2}>
          <sphereGeometry args={[BUBBLE.radius, 48, 32]} />
          <meshPhysicalMaterial
            ref={bubbleMat}
            color={(LOOKS[mode] || LOOKS.puram).bubble}
            transparent
            opacity={0.22}
            roughness={0.06}
            metalness={0.1}
            clearcoat={1}
            clearcoatRoughness={0.05}
            depthWrite={false}
          />
        </mesh>
        {mark && (
          <Billboard>
            <mesh renderOrder={1}>
              <planeGeometry args={[5.6, 6.4]} />
              <meshBasicMaterial map={mark} transparent depthWrite={false} toneMapped={false} />
            </mesh>
          </Billboard>
        )}
      </group>
    </group>
  )
}

/* ---- camera, fog, labels ---------------------------------------------- */

/** Eases the camera and fog to a view when the view changes; the reader drives it otherwise. */
function CameraRig({ view, controls, reducedMotion, fogRef }) {
  const { camera, invalidate } = useThree()
  const goal = useRef(null)
  useEffect(() => {
    const to = viewPosition(view)
    if (reducedMotion) {
      camera.position.copy(to)
      controls.current?.update()
      goal.current = null
    } else {
      goal.current = to
    }
    invalidate()
  }, [view, camera, controls, reducedMotion, invalidate])
  useFrame((_, delta) => {
    const [near, far] = FOG[view === 'world' ? 'world' : 'mandapam']
    const fog = fogRef.current
    if (fog) {
      const k = reducedMotion ? 1 : 1 - Math.exp(-delta * 2.5)
      fog.near += (near - fog.near) * k
      fog.far += (far - fog.far) * k
    }
    if (!goal.current) return
    camera.position.lerp(goal.current, 1 - Math.exp(-delta * 2.2))
    controls.current?.update()
    if (camera.position.distanceTo(goal.current) < 0.5) goal.current = null
  })
  return null
}

/** Zone names over the world, in the page's own Tamil type rather than drawn into the canvas. */
function ZoneLabels({ layout }) {
  const mid = (layout.hub.radius + layout.outerRadius) / 2
  const label = (id, position) => (
    <Html key={id} position={position} center zIndexRange={[5, 0]}>
      <span className="av-zone-label" data-zone={id} lang="ta" aria-hidden="true">
        {COPY.world.zones[id].name}
      </span>
    </Html>
  )
  return (
    <>
      {label('centre', [0, 40, 0])}
      {layout.sectors.map((s) => label(s.id, [Math.cos(s.mid) * mid, 30, Math.sin(s.mid) * mid]))}
    </>
  )
}

function Scene({ mode, detail, reducedMotion, view, controls }) {
  const lookRef = useLook(mode, reducedMotion)
  const layout = useMemo(() => worldLayout(ENTRY_ANGLE), [])

  // One material per surface, shared by every mesh, so easing a colour is one write.
  const mats = useMemo(() => {
    const std = (hex, extra = {}) => new THREE.MeshStandardMaterial({ color: hex, roughness: 0.92, flatShading: true, ...extra })
    const out = {}
    for (const [key, hex] of Object.entries(SURFACES)) out[key] = std(hex)
    out.water = std(SURFACES.water, { roughness: 0.25, metalness: 0.1, flatShading: false })
    out.far = new THREE.MeshBasicMaterial({ color: LOOKS.puram.far })
    out.foliage = std('#ffffff', { vertexColors: true })
    out.tinted = std('#ffffff')
    out.bronze = std('#8b6844', { metalness: 0.6, roughness: 0.4 })
    out.flame = new THREE.MeshBasicMaterial({ color: '#ffcf7a' })
    return out
  }, [])
  useEffect(() => () => Object.values(mats).forEach((m) => m.dispose()), [mats])

  const background = useRef(null)
  const fogRef = useRef(null)
  const ambient = useRef(null)
  const sun = useRef(null)
  const hemi = useRef(null)
  useFrame(() => {
    const look = lookRef.current
    if (!look) return
    background.current?.copy(look.sky)
    fogRef.current?.color.copy(look.sky)
    mats.far.color.copy(look.far)
    for (const [key, hex] of Object.entries(SURFACES)) mats[key].color.set(hex).multiplyScalar(look.tint)
    mats.foliage.color.setScalar(look.tint)
    mats.tinted.color.setScalar(look.tint)
    if (ambient.current) ambient.current.intensity = look.ambient
    if (hemi.current) hemi.current.intensity = look.ambient * 0.5
    if (sun.current) {
      sun.current.intensity = look.sun
      sun.current.color.copy(look.sunColor)
    }
  })

  const initial = LOOKS[mode] || LOOKS.puram
  const [near, far] = FOG[view === 'world' ? 'world' : 'mandapam']
  return (
    <>
      <color ref={background} attach="background" args={[initial.sky]} />
      <fog ref={fogRef} attach="fog" args={[initial.sky, near, far]} />
      <ambientLight ref={ambient} intensity={initial.ambient} />
      <hemisphereLight ref={hemi} args={['#ffffff', '#6b5a44', initial.ambient * 0.5]} />
      <directionalLight
        ref={sun}
        position={[90, 140, 40]}
        intensity={initial.sun}
        castShadow={detail.shadows}
        shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-45}
        shadow-camera-right={45}
        shadow-camera-top={45}
        shadow-camera-bottom={-45}
        shadow-camera-near={10}
        shadow-camera-far={400}
        shadow-bias={-0.0004}
      />
      <World detail={detail} mats={mats} layout={layout} />
      <Mandapam detail={detail} mats={mats} lookRef={lookRef} mode={mode} reducedMotion={reducedMotion} />
      {view === 'world' && <ZoneLabels layout={layout} />}
      <CameraRig view={view} controls={controls} reducedMotion={reducedMotion} fogRef={fogRef} />
    </>
  )
}

/**
 * @param {{
 *   mode: 'agam' | 'puram',
 *   tier?: 'high' | 'low',
 *   reducedMotion?: boolean,
 *   framing?: 'compact' | 'full',
 *   view?: 'mandapam' | 'world',
 * }} props
 */
export default function MandapamScene({ mode, tier = 'high', reducedMotion = false, framing = 'compact', view = 'mandapam' }) {
  const detail = DETAIL[tier] || DETAIL.low
  const controls = useRef(null)
  const compact = framing === 'compact'
  const activeView = compact ? 'mandapam' : view
  const [start] = useState(() => viewPosition(compact ? 'compact' : view).toArray())
  return (
    <Canvas
      flat
      dpr={detail.dpr}
      shadows={detail.shadows}
      frameloop={reducedMotion ? 'demand' : 'always'}
      camera={{ position: start, fov: compact ? 34 : 40, near: 1, far: 5000 }}
      gl={{ antialias: true }}
    >
      <Scene mode={mode} detail={detail} reducedMotion={reducedMotion} view={activeView} controls={controls} />
      <OrbitControls
        ref={controls}
        target={TARGET.toArray()}
        enablePan={false}
        enableZoom={!compact}
        minDistance={40}
        maxDistance={900}
        minPolarAngle={Math.PI * 0.12}
        maxPolarAngle={Math.PI * 0.48}
        autoRotate={!reducedMotion && activeView !== 'world'}
        autoRotateSpeed={0.35}
        enableDamping={!reducedMotion}
      />
    </Canvas>
  )
}

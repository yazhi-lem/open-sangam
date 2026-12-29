/**
 * MandapamScene — the அவை மண்டபம் (30 carved pillars on one 10 m grid, two
 * roofs), its lotus of 144 petals and floating Bubble, and the ஔவை உலகம் island around it,
 * in WebGL. Units are metres.
 *
 * Loaded lazily by MandapamStage, so three.js stays out of the app's first
 * paint. Sculpted Sangam-era meshes are authored in Blender via
 * `scripts/blender/build_sangam_mandapam.py` and loaded from
 * `/brand/avai/models/sangam-mandapam-kit.glb` with procedural fallbacks.
 *
 * Interactive 3D elements:
 *   - Click the Floating Bubble above the Lotus Gopuram for a resonance pulse;
 *   - Click the Peak bronze குத்துவிளக்கு (or the lamp toggle) to ignite/dim all lamps;
 *   - Click any of the 5 carved Pulavar seats on the Peak dais to inspect & ask that poet;
 *   - Click any zone label or panel card to glide smoothly over that tiṇai landmark;
 *   - Navigate freely with orbit, pan, zoom, keyboard (WASD / Arrows / Q-E), or HUD controls.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Billboard, Html, OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { COPY, COUNCIL_IDS } from '../../../../data/avaiCouncil'
import {
  biomeWeights,
  islandCoastRadius,
  islandElevation,
  islandNoise,
  seeded,
  worldLayout,
} from '../../../../data/avaiWorld'
import { ENTRY_ANGLE, FOV, NARROW, VIEWS, viewFraming } from './mandapamCamera'
import { createMandapamTextures } from './mandapamMaterials'
import { brickGeometry, buildApproaches, buildBricks, buildHall } from './mandapamStone'
import {
  AGAMA_AXIS,
  AGAMA_KONAS,
  BUBBLE,
  CROWN,
  DEBATE_CIRCLE,
  ENTRY_AXES,
  GOPURAM,
  GOPURAM_TOP,
  LOW_LAYER,
  PANCHARATHA_OUTER_HALF,
  PANCHARATHA_PROJECTION,
  PEAK_LAYER,
  PILLAR,
  PILLAR_LAYERS,
  PODIUM_BASE,
  PODIUM_TOP,
  STAMENS,
  TORANA_DISTANCE,
  archPlacements,
  cofferPlacements,
  councilSeatPlacements,
  gridPoints,
  haraKutaPlacements,
  lotusOutline,
  outlinePanels,
  pancharathaOutline,
  pillarPlacements,
  pillarProfile,
} from './mandapamPlan'

const DECOR_URLS = {
  frieze: '/brand/avai/textures/decor-frieze.webp',
  medallion: '/brand/avai/textures/decor-medallion.webp',
  scrollL: '/brand/avai/textures/decor-scroll-l.webp',
  scrollR: '/brand/avai/textures/decor-scroll-r.webp',
  lotusDrop: '/brand/avai/textures/decor-lotus-drop.webp',
}

const DEFAULT_TARGET = new THREE.Vector3(0, 14, 0)
const KIT_URL = '/brand/avai/models/sangam-mandapam-kit.glb'

/**
 * The two lightings. Sky, fog and far ground follow the AVAI brand kit (Ink
 * for அகம், Cream for புறம்); `tint` darkens every surface for the night.
 */
const LOOKS = {
  agam: {
    sky: '#0a0a0a',
    horizon: '#1c2230',
    far: '#0c0a08',
    bubble: '#c49a38',
    ambient: 0.22,
    sun: 0.38,
    sunColor: '#9fb4dc',
    fill: 0.16,
    fillColor: '#4c5c7a',
    lamp: 1,
    tint: 0.56,
    mark: '/brand/avai/avai-mark-bronze.svg',
  },
  puram: {
    sky: '#f8f5ef',
    horizon: '#ece4d4',
    far: '#ece3d2',
    bubble: '#ffffff',
    ambient: 0.6,
    sun: 2.7,
    sunColor: '#ffefd2',
    fill: 0.56,
    fillColor: '#e8d8be',
    lamp: 0,
    tint: 1,
    mark: '/brand/avai/avai-mark.svg',
  },
}

/**
 * Lighting is chosen by the day/night switch, not by the room: அகம் and புறம்
 * own the camera, the hour owns the look. The two records keep their room names
 * because that is what the brand kit calls them — its night Inks and day Creams.
 */
const lookFor = (lighting) => (lighting === 'day' ? LOOKS.puram : LOOKS.agam)

/**
 * Inside the hall the roof blocks the shadow-mapped sun, so the day look lifts
 * the two lights that never fall out of the sky (ambient and unshadowed fill).
 * Nothing else about daylight changes; the colours are the புறம் ones.
 */
const INTERIOR_DAY = { ambient: 0.9, fill: 1.1 }

/** Surfaces, by day. Warm granite, terracotta, bronze, pale plaster (brief § 10). */
const SURFACES = {
  granite: '#c3b59d',
  brick: '#c8bda9',
  masonry: '#cabfab',
  graniteDark: '#a3937c',
  graniteTrim: '#ddd1bb',
  deck: '#a9745c',
  plaster: '#ece3d0',
  paving: '#dccfb6',
  lawn: '#b5bc84',
  garden: '#b1c084',
  fields: '#a2b267',
  sand: '#e2d1a4',
  water: '#7ea5a4',
  scrub: '#d5b788',
  hills: '#899664',
  woodland: '#95aa6c',
  galleryAgam: '#7d6651',
  galleryPuram: '#e6d8bb',
  commons: '#d1c2a4',
  wood: '#8c6244',
}

/** Palette per world zone id used for seamless vertex-color smudging on the island. */
const ZONE_BIOME_HEX = {
  welcome: '#b2c184',
  marutham: '#9fb468',
  neithal: '#e3d2a4',
  puram: '#c2be88',
  palai: '#d8b786',
  commons: '#cdc19e',
  kurinji: '#7f935d',
  agam: '#9fb078',
  mullai: '#8ea567',
}

const SEA_LEVEL = -0.35

const PLANT = {
  leaf: '#7c9551',
  conifer: '#5a7646',
  bloom: '#d98a68',
  konrai: '#d4b358',
  rock: '#9e9383',
  dry: '#a78f5c',
  plotA: '#c6be74',
  plotB: '#8fa65a',
  hill: '#7f8d5d',
}

const DETAIL = {
  high: { dpr: [1, 2], shadows: true, ornament: true, lathe: 16, curve: 96, planting: 1 },
  low: { dpr: [1, 1.5], shadows: false, ornament: false, lathe: 9, curve: 48, planting: 0.5 },
}

/** Crest of the kit's ToranaArch above its springing. */
const ARCH_HEIGHT = 4

/** Height of the kit's HangingLotus, which hangs from the beam. */
const BUD_HEIGHT = 4.4

/** Open-sky bounce against plain ambient: it keeps form in the shade under the roofs. */
const SKYLIGHT = 1.5

/** How much of a petal's own colour shows through on its shaded side, by day. */
const PETAL_GLOW = 0.24

const FOG = { mandapam: [440, 1500], world: [950, 2900] }

/** A view's framing as vectors. */
function viewCameraGoal(view, aspect) {
  const { position, target } = viewFraming(view, aspect)
  return { position: new THREE.Vector3(...position), target: new THREE.Vector3(...target) }
}

/** Compute a smooth fly-to camera position + target for any ஔவை உலகம் zone id. */
function zoneCameraGoal(zoneId, layout, aspect) {
  if (!zoneId || zoneId === 'centre') return viewCameraGoal('mandapam', aspect)
  const sector = layout.sectors.find((s) => s.id === zoneId)
  if (!sector) return viewCameraGoal('world', aspect)
  const mid = (layout.hub.radius + layout.outerRadius) * 0.52
  const tx = Math.cos(sector.mid) * mid
  const tz = Math.sin(sector.mid) * mid
  const target = new THREE.Vector3(tx, 6, tz)
  // Position slightly inward toward the Mandapam so the landmark frames against the horizon
  const inward = sector.mid + Math.PI
  const position = new THREE.Vector3(
    tx + Math.cos(inward) * 95,
    46,
    tz + Math.sin(inward) * 95,
  )
  return { position, target }
}

/* ---- Blender-authored GLB asset kit loader ----------------------------- */

let kitPromise = null

function loadSangamKit() {
  if (!kitPromise) {
    const loader = new GLTFLoader()
    kitPromise = new Promise((resolve) => {
      loader.load(
        KIT_URL,
        (gltf) => {
          const map = {}
          gltf.scene.traverse((node) => {
            if (node.isMesh && node.geometry) {
              const name = node.name || node.parent?.name
              if (name) map[name] = node.geometry
            }
          })
          resolve(map)
        },
        undefined,
        () => resolve(null),
      )
    })
  }
  return kitPromise
}

function useSangamKit() {
  const [kit, setKit] = useState(null)
  const { invalidate } = useThree()
  useEffect(() => {
    let live = true
    loadSangamKit().then((loaded) => {
      if (!live || !loaded) return
      setKit(loaded)
      invalidate()
    })
    return () => {
      live = false
    }
  }, [invalidate])
  return kit
}

/** Load the chunked Image #2 WebP decor relief textures cleanly with caching. */
function useDecorTextures() {
  const [decor, setDecor] = useState(null)
  const { invalidate } = useThree()
  useEffect(() => {
    let live = true
    const loader = new THREE.TextureLoader()
    const entries = Object.entries(DECOR_URLS)
    const loaded = {}
    let remaining = entries.length
    const finish = () => {
      if (!live) return
      setDecor({ ...loaded })
      invalidate()
    }
    for (const [key, url] of entries) {
      loader.load(
        url,
        (tex) => {
          tex.colorSpace = THREE.SRGBColorSpace
          tex.anisotropy = 4
          if (key === 'frieze') {
            tex.wrapS = THREE.RepeatWrapping
            tex.wrapT = THREE.ClampToEdgeWrapping
          }
          loaded[key] = tex
          if (--remaining === 0) finish()
        },
        undefined,
        () => {
          if (--remaining === 0) finish()
        },
      )
    }
    return () => {
      live = false
      for (const tex of Object.values(loaded)) tex.dispose()
    }
  }, [invalidate])
  return decor
}

function pancharathaShape(outerHalf, projection) {
  const shape = new THREE.Shape()
  pancharathaOutline(outerHalf, projection).forEach(([x, z], i) => (i ? shape.lineTo(x, -z) : shape.moveTo(x, -z)))
  shape.closePath()
  return shape
}

/* ---- procedural geometry builders & fallbacks -------------------------- */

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

function sectorShape(inner, outer, start, end) {
  const shape = new THREE.Shape()
  shape.absarc(0, 0, outer, -start, -end, true)
  shape.absarc(0, 0, inner, -end, -start, false)
  shape.closePath()
  return shape
}

const merge = (geos) => mergeGeometries(geos.map((g) => (g.index ? g.toNonIndexed() : g)))

function fallbackPillarGeometry(segments, height = PILLAR.height, radius = PILLAR.radius) {
  const lathe = new THREE.LatheGeometry(
    pillarProfile({ height, radius }).map(([r, y]) => new THREE.Vector2(r, y)),
    segments,
  )
  const s = radius / PILLAR.radius
  const box = (w, h, d, y) => {
    const g = new THREE.BoxGeometry(w * s, h, d * s)
    g.translate(0, y, 0)
    return g
  }
  return merge([
    lathe,
    box(1.35, 0.25, 1.35, 0.125),
    box(1.15, 0.17 * height, 1.15, 0.085 * height),
    box(1.0, 0.04 * height, 1.0, 0.92 * height),
    box(1.9, 0.05 * height, 0.55, 0.965 * height),
    box(0.55, 0.05 * height, 1.9, 0.965 * height),
  ])
}

function fallbackTreeGeometry(kind) {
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
  return mergeGeometries([paint(trunk, '#c4ae96'), paint(crown, '#ffffff')])
}

/** One stamen, a metre tall: a pale filament under a gold anther. */
function stamenGeometry() {
  const paint = (geo, hex) => {
    const flat = geo.toNonIndexed()
    const c = new THREE.Color(hex)
    const colors = new Float32Array(flat.attributes.position.count * 3)
    for (let i = 0; i < colors.length; i += 3) colors.set([c.r, c.g, c.b], i)
    flat.setAttribute('color', new THREE.BufferAttribute(colors, 3))
    return flat
  }
  const filament = new THREE.CylinderGeometry(0.045, 0.06, 0.8, 5, 1, true).translate(0, 0.4, 0)
  const anther = new THREE.SphereGeometry(0.1, 6, 5).scale(1, 1.3, 1).translate(0, 0.88, 0)
  return mergeGeometries([paint(filament, '#f4e2a0'), paint(anther, '#e2a126')])
}

function fallbackPetalGeometry() {
  const shape = new THREE.Shape()
  shape.moveTo(0, 0)
  shape.bezierCurveTo(0.55, 0.12, 0.62, 0.55, 0, 1)
  shape.bezierCurveTo(-0.62, 0.55, -0.55, 0.12, 0, 0)
  const geo = new THREE.ExtrudeGeometry(shape, { depth: 0.08, bevelEnabled: false, curveSegments: 8 })
  geo.translate(0, 0, -0.04)
  return geo
}

/* ---- the sky ----------------------------------------------------------- */

/** A dome that runs from the horizon haze up to the page colour, so the view meets the page. */
function Sky({ lookRef }) {
  const material = useMemo(
    () =>
      new THREE.ShaderMaterial({
        side: THREE.BackSide,
        depthWrite: false,
        fog: false,
        toneMapped: false,
        uniforms: { top: { value: new THREE.Color() }, low: { value: new THREE.Color() } },
        vertexShader: `varying vec3 vDir;
          void main() {
            vDir = normalize(position);
            gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
          }`,
        fragmentShader: `uniform vec3 top; uniform vec3 low; varying vec3 vDir;
          void main() {
            gl_FragColor = vec4(mix(low, top, smoothstep(0.0, 0.2, normalize(vDir).y)), 1.0);
            #include <colorspace_fragment>
          }`,
      }),
    [],
  )
  useEffect(() => () => material.dispose(), [material])
  const ref = useRef(null)
  useFrame(({ camera }) => {
    const look = lookRef.current
    if (!look || !ref.current) return
    ref.current.position.copy(camera.position)
    const { top, low } = ref.current.material.uniforms
    top.value.copy(look.sky)
    low.value.copy(look.horizon)
  })
  return (
    <mesh ref={ref} material={material} renderOrder={-1} frustumCulled={false}>
      <sphereGeometry args={[4000, 32, 16]} />
    </mesh>
  )
}

/* ---- the look, eased --------------------------------------------------- */

const COLOR_KEYS = ['sky', 'horizon', 'far', 'bubble', 'sunColor', 'fillColor']
const LEVEL_KEYS = ['ambient', 'sun', 'fill', 'lamp', 'tint']

function makeLook(target) {
  const look = {}
  for (const key of COLOR_KEYS) look[key] = new THREE.Color(target[key])
  for (const key of LEVEL_KEYS) look[key] = target[key]
  return look
}

/** The live look sits in a ref that only frame and effect callbacks write. */
function useLook(lighting, view, reducedMotion, lampOverride) {
  const target = useMemo(() => {
    // Inside by day, the roofed hall gets the bounce light it cannot get from the sun
    const indoorsByDay = view === 'interior' && lighting === 'day'
    const base = indoorsByDay ? { ...lookFor(lighting), ...INTERIOR_DAY } : lookFor(lighting)
    if (lampOverride === null || lampOverride === undefined) return base
    return { ...base, lamp: lampOverride ? 1 : 0 }
  }, [lighting, view, lampOverride])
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
function useInstances(ref, items, geometry) {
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
  }, [ref, items, geometry, invalidate])
}

function Instanced({ geometry, material, items, cast = false, receive = false }) {
  const ref = useRef(null)
  useInstances(ref, items, geometry)
  return (
    <instancedMesh
      ref={ref}
      args={[geometry, material, Math.max(1, items.length)]}
      castShadow={cast}
      receiveShadow={receive}
    />
  )
}

/* ---- the seamless 30-hectare ஔவை island ------------------------------- */

function clamp01(t) {
  return t < 0 ? 0 : t > 1 ? 1 : t
}

function smooth01(a, b, x) {
  const t = clamp01((x - a) / (b - a))
  return t * t * (3 - 2 * t)
}

/**
 * One continuous sculpted polar terrain mesh for the entire island:
 *   - zero hard radial pie-slice splits (domain-warped smudged biome vertex colors);
 *   - organic coastline tapering down into golden sandy beaches & rocky coves;
 *   - level sanctuary plateau at the center for the 3-layered Mandapam.
 */
function buildIslandGeometry(layout, highDetail) {
  const angSegs = highDetail ? 144 : 96
  const radSegs = highDetail ? 44 : 28
  const r0 = layout.hub.radius
  const maxExtend = 68

  const biomeCols = {}
  for (const [id, hex] of Object.entries(ZONE_BIOME_HEX)) biomeCols[id] = new THREE.Color(hex)
  const hubCol = new THREE.Color(SURFACES.lawn)
  const beachCol = new THREE.Color('#e6d4a6')
  const wetSandCol = new THREE.Color('#c8ae7d')
  const shelfCol = new THREE.Color('#5a989c')
  const cliffRockCol = new THREE.Color('#978c78')
  const c = new THREE.Color()

  const vertCount = 1 + radSegs * angSegs
  const positions = new Float32Array(vertCount * 3)
  const colors = new Float32Array(vertCount * 3)
  const uvs = new Float32Array(vertCount * 2)

  // Center vertex (0, y, 0)
  positions[0] = 0
  positions[1] = islandElevation(0, 0, layout)
  positions[2] = 0
  colors[0] = hubCol.r
  colors[1] = hubCol.g
  colors[2] = hubCol.b
  uvs[0] = 0
  uvs[1] = 0

  let vIdx = 1
  for (let ri = 1; ri <= radSegs; ri++) {
    // Non-linear radial distribution: denser near the undulating coastline & foothills
    const u = ri / radSegs
    for (let ai = 0; ai < angSegs; ai++) {
      const theta = (ai / angSegs) * Math.PI * 2
      const coastR = islandCoastRadius(theta, layout)
      const r = u * (coastR + maxExtend)
      const x = Math.cos(theta) * r
      const z = Math.sin(theta) * r
      const y = islandElevation(x, z, layout)

      positions[vIdx * 3] = x
      positions[vIdx * 3 + 1] = y
      positions[vIdx * 3 + 2] = z
      uvs[vIdx * 2] = x * 0.02
      uvs[vIdx * 2 + 1] = z * 0.02

      // Smudged biome color (no hard radial lines!)
      const w = biomeWeights(x, z, layout)
      c.setRGB(0, 0, 0)
      for (const [id, weight] of Object.entries(w)) {
        const bc = biomeCols[id]
        if (bc && weight > 0) {
          c.r += bc.r * weight
          c.g += bc.g * weight
          c.b += bc.b * weight
        }
      }

      // Soft radial blend from central Sangam Hub lawn outward into smudged tiṇai biomes
      const hubBlend = smooth01(r0 - 14, r0 + 34, r)
      c.lerpColors(hubCol, c, hubBlend)

      // Subtle organic terrain mottling
      const n = islandNoise(x * 1.4, z * 1.4)
      c.offsetHSL(0, 0, n * 0.032)

      // Rocky granite exposure on high Kurinji cliffs
      const rockMix = (w.kurinji || 0) * smooth01(7.5, 14.5, y) * 0.45
      if (rockMix > 0.01) c.lerp(cliffRockCol, rockMix)

      // Smooth natural beach & shallow coastal shelf transition along the organic coastline
      const beachMix = smooth01(coastR - 30, coastR - 6, r)
      c.lerp(beachCol, beachMix * (1 - (w.kurinji || 0) * 0.45))
      const wetMix = smooth01(coastR - 8, coastR + 6, r)
      c.lerp(wetSandCol, wetMix * 0.72)
      const seaMix = smooth01(coastR + 4, coastR + 36, r)
      c.lerp(shelfCol, seaMix)

      colors[vIdx * 3] = c.r
      colors[vIdx * 3 + 1] = c.g
      colors[vIdx * 3 + 2] = c.b
      vIdx++
    }
  }

  const indices = []
  // Inner fan around center
  for (let ai = 0; ai < angSegs; ai++) {
    const next = (ai + 1) % angSegs
    indices.push(0, 1 + next, 1 + ai)
  }
  // Concentric quad rings
  for (let ri = 1; ri < radSegs; ri++) {
    const rowA = 1 + (ri - 1) * angSegs
    const rowB = 1 + ri * angSegs
    for (let ai = 0; ai < angSegs; ai++) {
      const next = (ai + 1) % angSegs
      const a0 = rowA + ai
      const a1 = rowA + next
      const b0 = rowB + ai
      const b1 = rowB + next
      indices.push(a0, a1, b1, a0, b1, b0)
    }
  }

  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
  geo.setAttribute('uv', new THREE.BufferAttribute(uvs, 2))
  geo.setIndex(indices)
  geo.computeVertexNormals()
  return geo
}

/**
 * Continuous surrounding ocean plane with radial turquoise-lagoon-to-deep-sea
 * vertex gradient so the island sits naturally in a living sea.
 */
function buildOceanGeometry(layout) {
  const angSegs = 96
  const rings = [0, 0.72, 0.96, 1.08, 1.24, 1.55, 2.2, 4.0, 8.5, 13.5]
  const shallowCol = new THREE.Color('#86c1bc')
  const midCol = new THREE.Color('#5f99a1')
  const deepCol = new THREE.Color('#427182')
  const c = new THREE.Color()

  const vertCount = 1 + (rings.length - 1) * angSegs
  const positions = new Float32Array(vertCount * 3)
  const colors = new Float32Array(vertCount * 3)
  const uvs = new Float32Array(vertCount * 2)

  positions[0] = 0
  positions[1] = SEA_LEVEL
  positions[2] = 0
  colors[0] = shallowCol.r
  colors[1] = shallowCol.g
  colors[2] = shallowCol.b

  let vIdx = 1
  for (let ri = 1; ri < rings.length; ri++) {
    const mult = rings[ri]
    for (let ai = 0; ai < angSegs; ai++) {
      const theta = (ai / angSegs) * Math.PI * 2
      const coastR = islandCoastRadius(theta, layout)
      const r = coastR * mult
      const x = Math.cos(theta) * r
      const z = Math.sin(theta) * r

      positions[vIdx * 3] = x
      positions[vIdx * 3 + 1] = SEA_LEVEL
      positions[vIdx * 3 + 2] = z
      uvs[vIdx * 2] = x * 0.015
      uvs[vIdx * 2 + 1] = z * 0.015

      if (mult <= 1.15) c.copy(shallowCol)
      else if (mult <= 1.7) c.lerpColors(shallowCol, midCol, smooth01(1.1, 1.7, mult))
      else c.lerpColors(midCol, deepCol, smooth01(1.7, 4.2, mult))

      colors[vIdx * 3] = c.r
      colors[vIdx * 3 + 1] = c.g
      colors[vIdx * 3 + 2] = c.b
      vIdx++
    }
  }

  const indices = []
  for (let ai = 0; ai < angSegs; ai++) {
    const next = (ai + 1) % angSegs
    indices.push(0, 1 + next, 1 + ai)
  }
  for (let ri = 1; ri < rings.length - 1; ri++) {
    const rowA = 1 + (ri - 1) * angSegs
    const rowB = 1 + ri * angSegs
    for (let ai = 0; ai < angSegs; ai++) {
      const next = (ai + 1) % angSegs
      indices.push(rowA + ai, rowA + next, rowB + next, rowA + ai, rowB + next, rowB + ai)
    }
  }

  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
  geo.setAttribute('uv', new THREE.BufferAttribute(uvs, 2))
  geo.setIndex(indices)
  geo.computeVertexNormals()
  return geo
}

/** Delicate pale sea-foam / surf ribbon hugging the organic island coastline. */
function buildSurfRibbonGeometry(layout) {
  const segs = 144
  const positions = new Float32Array(segs * 2 * 3)
  const indices = []
  for (let i = 0; i < segs; i++) {
    const theta = (i / segs) * Math.PI * 2
    const coastR = islandCoastRadius(theta, layout)
    const rIn = coastR - 3.5
    const rOut = coastR + 6.5
    const ca = Math.cos(theta)
    const sa = Math.sin(theta)
    positions[i * 6] = ca * rIn
    positions[i * 6 + 1] = SEA_LEVEL + 0.05
    positions[i * 6 + 2] = sa * rIn
    positions[i * 6 + 3] = ca * rOut
    positions[i * 6 + 4] = SEA_LEVEL + 0.04
    positions[i * 6 + 5] = sa * rOut

    const j = (i + 1) % segs
    const a0 = i * 2
    const a1 = i * 2 + 1
    const b0 = j * 2
    const b1 = j * 2 + 1
    indices.push(a0, b0, b1, a0, b1, a1)
  }
  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
  geo.setIndex(indices)
  geo.computeVertexNormals()
  return geo
}

/** Scatter organic flora with soft feathered edges across neighboring biomes, strictly on dry island land. */
function scatterSmudged(sector, layout, count, rand, { innerPad = 14, coastPad = 18, feather = 0.14 } = {}) {
  const r0 = layout.hub.radius
  const points = []
  const span = sector.end - sector.start
  let tries = 0
  while (points.length < count && tries < count * 4) {
    tries++
    // Feather angular spread gently past sector boundaries so zone vegetation merges organically
    const jitter = (rand() - 0.5) * 2 * feather
    const theta = sector.start + rand() * span + jitter
    const coastR = islandCoastRadius(theta, layout)
    const rMin = r0 + innerPad
    const rMax = Math.max(rMin + 10, coastR - coastPad)
    const r = Math.sqrt(rMin * rMin + rand() * (rMax * rMax - rMin * rMin))
    const x = Math.cos(theta) * r
    const z = Math.sin(theta) * r
    const y = islandElevation(x, z, layout)
    if (y < 0.02) continue
    points.push({ x, y, z, r, theta, s: rand() })
  }
  return points
}

function usePlanting(layout, density) {
  return useMemo(() => {
    const { hub, outerRadius: R, sectors } = layout
    const r0 = hub.radius
    const rand = seeded(1001)
    const n = (count) => Math.max(1, Math.round(count * density))
    const out = {
      round: [],
      conifer: [],
      palm: [],
      palmyra: [],
      scrub: [],
      rocks: [],
      hills: [],
      plots: [],
      boats: [],
      nadukals: [],
    }
    const shade = (hex, p, amount = 0.12) => new THREE.Color(hex).offsetHSL(0, 0, (p.s - 0.5) * amount)
    const tree = (p, color, size = 1) => ({
      position: new THREE.Vector3(p.x, p.y - 0.2, p.z),
      rotationY: p.s * 6.28,
      scale: size * (0.75 + p.s * 0.55),
      color,
    })

    for (const s of sectors) {
      if (s.kind === 'woodland') {
        scatterSmudged(s, layout, n(150), rand, { feather: 0.22 }).forEach((p) => {
          const hue = p.s > 0.84 ? shade(PLANT.konrai, p, 0.08) : shade(PLANT.leaf, p)
          out.round.push(tree(p, hue, 1.05))
        })
      }
      if (s.kind === 'garden') {
        scatterSmudged(s, layout, n(44), rand, { innerPad: 56, coastPad: 22, feather: 0.14 }).forEach((p) =>
          out.round.push(tree(p, p.s > 0.45 ? shade(PLANT.bloom, p) : shade(PLANT.leaf, p), 0.8)),
        )
      }
      if (s.kind === 'hills') {
        scatterSmudged(s, layout, n(8), rand, { innerPad: 44, coastPad: 38, feather: 0.08 }).forEach((p) =>
          out.hills.push({
            position: new THREE.Vector3(p.x, p.y - 2.2, p.z),
            rotationY: p.s * 6.28,
            scale: new THREE.Vector3(26 + p.s * 18, 22 + p.s * 28, 26 + p.s * 18),
            color: shade(PLANT.hill, p, 0.12),
          }),
        )
        scatterSmudged(s, layout, n(115), rand, { feather: 0.2 }).forEach((p) =>
          out.conifer.push(tree(p, shade(PLANT.conifer, p, 0.1))),
        )
        scatterSmudged(s, layout, n(18), rand, { feather: 0.16 }).forEach((p) =>
          out.rocks.push({ ...tree(p, PLANT.rock), scale: 1.6 + p.s * 2.4 }),
        )
      }
      if (s.kind === 'shore') {
        scatterSmudged(s, layout, n(48), rand, { innerPad: 12, coastPad: 12, feather: 0.18 }).forEach((p) =>
          out.palm.push(tree(p, shade(PLANT.leaf, p), 1.05)),
        )
        // Moored Sangam wooden boats (தோணி) bobbing gently in the curving Neithal bay
        const boatCount = 6
        for (let i = 0; i < boatCount; i++) {
          const frac = (i + 0.6) / (boatCount + 0.4)
          const a = s.start + 0.05 + frac * (s.end - s.start - 0.1)
          const shoreR = islandCoastRadius(a, layout) + 14 + (i % 2) * 8
          out.boats.push({
            position: new THREE.Vector3(Math.cos(a) * shoreR, SEA_LEVEL + 0.02, Math.sin(a) * shoreR),
            rotationY: -a + 0.4 * (i % 2 ? 1 : -1),
            scale: 1.2 + (i % 3) * 0.12,
          })
        }
      }
      if (s.kind === 'scrub') {
        scatterSmudged(s, layout, n(56), rand, { feather: 0.18 }).forEach((p) =>
          out.scrub.push(tree(p, shade(PLANT.dry, p, 0.1))),
        )
        scatterSmudged(s, layout, n(26), rand, { innerPad: 18, coastPad: 20, feather: 0.16 }).forEach((p) =>
          out.palmyra.push(tree(p, shade(PLANT.dry, p, 0.08), 0.96)),
        )
        scatterSmudged(s, layout, n(26), rand, { feather: 0.18 }).forEach((p) =>
          out.rocks.push({ ...tree(p, PLANT.rock), scale: 1.1 + p.s * 2.6 }),
        )
        for (let k = 0; k < 3; k++) {
          const r = r0 + 48 + k * 50
          const a = s.mid + (k % 2 ? 0.06 : -0.06)
          const x = Math.cos(a) * r
          const z = Math.sin(a) * r
          out.nadukals.push({
            position: new THREE.Vector3(x, islandElevation(x, z, layout) - 0.1, z),
            rotationY: Math.PI / 2 - a,
            scale: 1.35,
          })
        }
      }
      if (s.kind === 'fields') {
        const mid = (r0 + R) / 2
        for (let r = r0 + 24, row = 0; r < R - 34; r += 16, row++) {
          if (Math.abs(r - mid) < 10) continue
          const step = 22 / r
          for (let a = s.start + 16 / r, col = 0; a < s.end - 16 / r; a += step, col++) {
            const x = Math.cos(a) * r
            const z = Math.sin(a) * r
            const y = islandElevation(x, z, layout)
            if (y < 0.05 || r > islandCoastRadius(a, layout) - 24) continue
            out.plots.push({
              position: new THREE.Vector3(x, y + 0.08, z),
              rotationY: -a,
              scale: new THREE.Vector3(12, 1, 18),
              color: (row + col) % 2 ? PLANT.plotA : PLANT.plotB,
            })
          }
        }
        for (let k = 0; k < 10; k++) {
          const a = s.start + 0.04 + ((k + 0.5) / 10) * (s.end - s.start - 0.08)
          const bankR = mid + (k % 2 ? 6.2 : -6.2)
          const x = Math.cos(a) * bankR
          const z = Math.sin(a) * bankR
          const y = islandElevation(x, z, layout)
          if (y > 0.02) {
            out.palm.push({
              position: new THREE.Vector3(x, y - 0.15, z),
              rotationY: k * 1.4,
              scale: 0.92 + (k % 3) * 0.08,
              color: new THREE.Color(PLANT.leaf),
            })
          }
        }
        scatterSmudged(s, layout, n(18), rand, { feather: 0.18 }).forEach((p) =>
          out.round.push(tree(p, shade(PLANT.leaf, p), 0.9)),
        )
      }
      if (s.kind === 'gallery' || s.kind === 'amphitheatre') {
        scatterSmudged(s, layout, n(18), rand, { innerPad: 32, coastPad: 22, feather: 0.18 }).forEach((p) =>
          out.round.push(tree(p, shade(PLANT.leaf, p), 0.85)),
        )
      }
    }

    // Coastal boulders dotted naturally around the island's organic rocky shoreline & coves
    for (let i = 0; i < n(34); i++) {
      const a = (i / n(34)) * Math.PI * 2 + rand() * 0.15
      const cr = islandCoastRadius(a, layout) - 4 + (rand() - 0.5) * 14
      const x = Math.cos(a) * cr
      const z = Math.sin(a) * cr
      out.rocks.push({
        position: new THREE.Vector3(x, Math.max(SEA_LEVEL - 0.2, islandElevation(x, z, layout) - 0.4), z),
        rotationY: rand() * 6.28,
        scale: 1.8 + rand() * 3.6,
        color: new THREE.Color(PLANT.rock).offsetHSL(0, 0, (rand() - 0.5) * 0.12),
      })
    }

    // Companion offshore rocky islets with leaning coconut palms (completes the island archipelago feel)
    const isletAngles = [ENTRY_ANGLE + 1.15, ENTRY_ANGLE + 2.35, ENTRY_ANGLE - 1.35, ENTRY_ANGLE + 3.65]
    for (const a of isletAngles) {
      const ir = islandCoastRadius(a, layout) + 64 + rand() * 36
      const ix = Math.cos(a) * ir
      const iz = Math.sin(a) * ir
      out.hills.push({
        position: new THREE.Vector3(ix, SEA_LEVEL - 1.8, iz),
        rotationY: a * 2.1,
        scale: new THREE.Vector3(18 + rand() * 12, 7 + rand() * 8, 16 + rand() * 10),
        color: new THREE.Color('#979476'),
      })
      out.palm.push({
        position: new THREE.Vector3(ix + 2, SEA_LEVEL + 3.6, iz - 1),
        rotationY: a,
        scale: 0.9,
        color: new THREE.Color(PLANT.leaf),
      })
    }

    return out
  }, [layout, density])
}

function World({ detail, mats, layout, kit, decor, lookRef }) {
  const { hub, outerRadius: R, sectors } = layout
  const r0 = hub.radius
  const curve = detail.curve

  const islandGeo = useMemo(() => buildIslandGeometry(layout, detail.planting > 0.6), [layout, detail.planting])
  const oceanGeo = useMemo(() => buildOceanGeometry(layout), [layout])
  const surfGeo = useMemo(() => buildSurfRibbonGeometry(layout), [layout])
  useEffect(
    () => () => {
      islandGeo.dispose()
      oceanGeo.dispose()
      surfGeo.dispose()
    },
    [islandGeo, oceanGeo, surfGeo],
  )

  const promenade = useMemo(() => flatExtrude(annulusShape(r0 - 2, r0 - 10), 0.12, curve), [r0, curve])
  // REF-01 / Āgama Vāstu-Maṇḍala: stepped granite courtyard apron framing the plinth
  const { courtyard, courtyardBorder } = useMemo(() => {
    const o = PANCHARATHA_OUTER_HALF
    const p = PANCHARATHA_PROJECTION
    const apron = flatExtrude(pancharathaShape(o, p), 0.14, 8)
    apron.rotateY(-ENTRY_ANGLE)
    const rimOuter = pancharathaShape(o + 1.2, p + 0.6)
    const rimInner = pancharathaOutline(o - 1.4, p - 0.6)
    const hole = new THREE.Path()
    rimInner.forEach(([x, z], i) => (i ? hole.lineTo(x, -z) : hole.moveTo(x, -z)))
    hole.closePath()
    rimOuter.holes.push(hole)
    const border = flatExtrude(rimOuter, 0.26, 8)
    border.rotateY(-ENTRY_ANGLE)
    return { courtyard: apron, courtyardBorder: border }
  }, [])

  // Āgama Sacred Axial Sūtra (Dhvajastambha + Balipīṭha) & 4 Vāstu Koṇas (Īśānya Teppakulam, Āgneya, Nairṛtya, Vāyavya)
  const agama = useMemo(() => {
    const atAxis = (r) => new THREE.Vector3(Math.cos(ENTRY_ANGLE) * r, 0.14, Math.sin(ENTRY_ANGLE) * r)
    const atKona = (k) => {
      const a = ENTRY_ANGLE + k.angleOffset
      return {
        ...k,
        angle: a,
        pos: new THREE.Vector3(Math.cos(a) * k.radius, 0.14, Math.sin(a) * k.radius),
      }
    }
    const konas = Object.fromEntries(AGAMA_KONAS.map((k) => [k.id, atKona(k)]))

    // 1. Dhvajastambha (கொடிமரம்) stepped granite base + tall ringed bronze flagstaff + Abhaya crossbar
    const dhBase1 = new THREE.BoxGeometry(3.2, 0.55, 3.2)
    dhBase1.translate(0, 0.275, 0)
    const dhBase2 = new THREE.BoxGeometry(2.5, 0.75, 2.5)
    dhBase2.translate(0, 0.925, 0)
    const dhBase3 = new THREE.BoxGeometry(2.1, 0.35, 2.1)
    dhBase3.translate(0, 1.475, 0)
    const dhBaseGeo = merge([dhBase1, dhBase2, dhBase3])

    const dhShaft = new THREE.CylinderGeometry(0.18, 0.36, 11.4, 16)
    dhShaft.translate(0, 1.65 + 5.7, 0)
    const dhCollar1 = new THREE.TorusGeometry(0.32, 0.08, 8, 16)
    dhCollar1.rotateX(Math.PI / 2)
    dhCollar1.translate(0, 3.6, 0)
    const dhCollar2 = new THREE.TorusGeometry(0.26, 0.07, 8, 16)
    dhCollar2.rotateX(Math.PI / 2)
    dhCollar2.translate(0, 8.2, 0)
    const dhCrossTop = new THREE.BoxGeometry(2.6, 0.18, 0.18)
    dhCrossTop.translate(-1.1, 12.1, 0)
    const dhCrossMid = new THREE.BoxGeometry(2.1, 0.14, 0.14)
    dhCrossMid.translate(-0.85, 11.4, 0)
    const dhCrossBot = new THREE.BoxGeometry(1.6, 0.12, 0.12)
    dhCrossBot.translate(-0.6, 10.7, 0)
    const dhFinial = new THREE.ConeGeometry(0.24, 0.95, 12)
    dhFinial.translate(0, 13.5, 0)
    const dhBronzeGeo = merge([dhShaft, dhCollar1, dhCollar2, dhCrossTop, dhCrossMid, dhCrossBot, dhFinial])

    // 2. Balipīṭha (பலிபீடம்) stepped granite plinth + sculpted lotus crown cap
    const bp1 = new THREE.BoxGeometry(3.1, 0.45, 3.1)
    bp1.translate(0, 0.225, 0)
    const bp2 = new THREE.BoxGeometry(2.4, 0.55, 2.4)
    bp2.translate(0, 0.725, 0)
    const bpDome = new THREE.SphereGeometry(0.72, 16, 10, 0, Math.PI * 2, 0, Math.PI * 0.55)
    bpDome.translate(0, 1.9, 0)
    const balipithaGeo = merge([bp1, bp2, bpDome])

    // 3. Īśānya Stepped Stone Teppakulam (தெப்பக்குளம் — 15 m square sacred water tank + Neerazhi shrine)
    const tankParts = []
    const stepSpecs = [
      { out: 7.8, inn: 6.7, y: 0.48, h: 0.48 },
      { out: 6.7, inn: 5.7, y: 0.34, h: 0.34 },
      { out: 5.7, inn: 4.8, y: 0.2, h: 0.2 },
    ]
    for (const st of stepSpecs) {
      const sh = new THREE.Shape()
      sh.moveTo(-st.out, -st.out)
      sh.lineTo(st.out, -st.out)
      sh.lineTo(st.out, st.out)
      sh.lineTo(-st.out, st.out)
      sh.closePath()
      const hole = new THREE.Path()
      hole.moveTo(-st.inn, -st.inn)
      hole.lineTo(-st.inn, st.inn)
      hole.lineTo(st.inn, st.inn)
      hole.lineTo(st.inn, -st.inn)
      hole.closePath()
      sh.holes.push(hole)
      const g = flatExtrude(sh, st.h, 4)
      tankParts.push(g)
    }
    // Central Neerazhi water pavilion (4 corner pillars + flat stone canopy in the middle of the tank)
    const nzBase = new THREE.BoxGeometry(3.4, 0.55, 3.4)
    nzBase.translate(0, 0.275, 0)
    const nzRoof = new THREE.BoxGeometry(3.8, 0.36, 3.8)
    nzRoof.translate(0, 3.45, 0)
    tankParts.push(nzBase, nzRoof)
    for (const sx of [-1.2, 1.2]) {
      for (const sz of [-1.2, 1.2]) {
        const col = new THREE.CylinderGeometry(0.18, 0.22, 2.75, 8)
        col.translate(sx, 1.9, sz)
        tankParts.push(col)
      }
    }
    const teppakulamStone = merge(tankParts)
    const teppakulamWater = new THREE.BoxGeometry(11.2, 0.16, 11.2)
    teppakulamWater.translate(0, 0.22, 0)

    // 4. Corner Vāstu Pavilions (Āgneya hearth dais, Nairṛtya Kalvettu dais, Vāyavya open breeze pavilion)
    const konaBase = merge([
      (() => {
        const b1 = new THREE.BoxGeometry(9.6, 0.42, 9.6)
        b1.translate(0, 0.21, 0)
        return b1
      })(),
      (() => {
        const b2 = new THREE.BoxGeometry(8.2, 0.38, 8.2)
        b2.translate(0, 0.61, 0)
        return b2
      })(),
    ])
    const vayuParts = [
      (() => {
        const roof = new THREE.BoxGeometry(7.8, 0.44, 7.8)
        roof.translate(0, 5.2, 0)
        return roof
      })(),
      (() => {
        const bench = new THREE.BoxGeometry(3.6, 0.52, 1.2)
        bench.translate(0, 1.06, 0)
        return bench
      })(),
    ]
    for (const sx of [-2.9, 2.9]) {
      for (const sz of [-2.9, 2.9]) {
        const c = new THREE.CylinderGeometry(0.28, 0.34, 4.2, 10)
        c.translate(sx, 2.9, sz)
        vayuParts.push(c)
      }
    }
    const vayuPavilion = merge(vayuParts)

    return {
      dhPos: atAxis(AGAMA_AXIS.dhvajastambha),
      bpPos: atAxis(AGAMA_AXIS.balipitha),
      konas,
      dhBaseGeo,
      dhBronzeGeo,
      balipithaGeo,
      teppakulamStone,
      teppakulamWater,
      konaBase,
      vayuPavilion,
    }
  }, [])
  useEffect(
    () => () => {
      agama.dhBaseGeo.dispose()
      agama.dhBronzeGeo.dispose()
      agama.balipithaGeo.dispose()
      agama.teppakulamStone.dispose()
      agama.teppakulamWater.dispose()
      agama.konaBase.dispose()
      agama.vayuPavilion.dispose()
    },
    [agama],
  )

  // Ceremonial Welcome Avenue + short garden walks to the pavilions (no hard pie-slice spokes!)
  const paths = useMemo(() => {
    const strip = (angle, from, to, width, y = 0.12) => ({
      position: new THREE.Vector3(Math.cos(angle) * ((from + to) / 2), y, Math.sin(angle) * ((from + to) / 2)),
      rotationY: -angle,
      scale: new THREE.Vector3(to - from, 1, width),
    })
    const welcomeCoast = islandCoastRadius(ENTRY_ANGLE, layout)
    return [
      strip(ENTRY_ANGLE, PODIUM_BASE, welcomeCoast - 6, 11.5, 0.14),
      // Stone welcome landing pier extending gently into the ocean along the entry axis
      strip(ENTRY_ANGLE, welcomeCoast - 10, welcomeCoast + 28, 7.2, 0.45),
      ...sectors
        .filter((s) => s.kind === 'gallery' || s.kind === 'amphitheatre')
        .map((s) => strip(s.mid, r0 - 8, (r0 + R) / 2 - 18, 4.8, 0.18)),
    ]
  }, [sectors, r0, R, layout])

  // Twin lotus reflecting pools flanking the Welcome Garden avenue outside the Torana
  const reflectingPools = useMemo(() => {
    const poolLen = 36
    const poolW = 6.0
    const centerR = 140
    const offsetLat = 10.5
    const cosA = Math.cos(ENTRY_ANGLE)
    const sinA = Math.sin(ENTRY_ANGLE)
    const tx = -sinA
    const tz = cosA
    const rimParts = []
    const waterParts = []
    for (const side of [-1, 1]) {
      const cx = cosA * centerR + tx * side * offsetLat
      const cz = sinA * centerR + tz * side * offsetLat
      const baseY = Math.max(0.05, islandElevation(cx, cz, layout))
      const rim = new THREE.BoxGeometry(poolLen + 1.4, 0.55, poolW + 1.4)
      rim.rotateY(-ENTRY_ANGLE)
      rim.translate(cx, baseY + 0.22, cz)
      rimParts.push(rim)

      const water = new THREE.BoxGeometry(poolLen, 0.42, poolW)
      water.rotateY(-ENTRY_ANGLE)
      water.translate(cx, baseY + 0.34, cz)
      waterParts.push(water)
    }
    return { rim: merge(rimParts), water: merge(waterParts) }
  }, [layout])

  // Inland freshwater features: Welcome reflecting pools, Marutham irrigation canal, Kurinji mountain pool
  const inlandWater = useMemo(() => {
    const parts = [reflectingPools.water]
    const mid = (r0 + R) / 2
    for (const s of sectors) {
      if (s.kind === 'fields') {
        const canal = flatExtrude(sectorShape(mid - 2.6, mid + 2.6, s.start + 0.02, s.end - 0.02), 0.35, 24)
        canal.translate(0, 0.25, 0)
        parts.push(canal)
      }
      if (s.kind === 'hills') {
        const pr = r0 + 52
        const px = Math.cos(s.mid) * pr
        const pz = Math.sin(s.mid) * pr
        const py = islandElevation(px, pz, layout)
        const pool = flatExtrude(circleShape(11), 0.32, 24)
        pool.translate(px, py + 0.05, pz)
        parts.push(pool)
      }
    }
    return merge(parts)
  }, [sectors, r0, R, reflectingPools, layout])

  const maruthamBridge = useMemo(() => {
    const s = sectors.find((z) => z.kind === 'fields')
    if (!s) return null
    const mid = (r0 + R) / 2
    const bx = Math.cos(s.mid) * mid
    const bz = Math.sin(s.mid) * mid
    const by = Math.max(0.2, islandElevation(bx, bz, layout))
    const deck = new THREE.BoxGeometry(9.6, 0.6, 5.8)
    deck.translate(0, 1.05, 0)
    const p1 = new THREE.BoxGeometry(9.6, 0.65, 0.45)
    p1.translate(0, 1.55, 2.7)
    const p2 = new THREE.BoxGeometry(9.6, 0.65, 0.45)
    p2.translate(0, 1.55, -2.7)
    const ramp1 = new THREE.BoxGeometry(4.2, 0.5, 5.6)
    ramp1.rotateZ(0.24)
    ramp1.translate(-6.4, 0.55, 0)
    const ramp2 = new THREE.BoxGeometry(4.2, 0.5, 5.6)
    ramp2.rotateZ(-0.24)
    ramp2.translate(6.4, 0.55, 0)
    const geo = merge([deck, p1, p2, ramp1, ramp2])
    geo.rotateY(-s.mid)
    geo.translate(bx, by, bz)
    return geo
  }, [sectors, r0, R, layout])

  // Coastal Lighthouse (கலங்கரை விளக்கம்) standing on the rocky Neithal headland overlooking the open sea
  const lighthousePos = useMemo(() => {
    const s = sectors.find((z) => z.kind === 'shore')
    if (!s) return null
    const a = s.start + (s.end - s.start) * 0.14
    const r = islandCoastRadius(a, layout) - 10
    const x = Math.cos(a) * r
    const z = Math.sin(a) * r
    return new THREE.Vector3(x, Math.max(0.0, islandElevation(x, z, layout) - 0.15), z)
  }, [sectors, layout])

  const toranaPos = useMemo(
    () => new THREE.Vector3(Math.cos(ENTRY_ANGLE) * TORANA_DISTANCE, 0.08, Math.sin(ENTRY_ANGLE) * TORANA_DISTANCE),
    [],
  )

  const planting = usePlanting(layout, detail.planting)

  const fallbackGeos = useMemo(() => {
    const hill = new THREE.ConeGeometry(1, 1, 7, 1)
    hill.translate(0, 0.5, 0)
    return {
      round: fallbackTreeGeometry('round'),
      conifer: fallbackTreeGeometry('conifer'),
      palm: fallbackTreeGeometry('palm'),
      scrub: fallbackTreeGeometry('scrub'),
      rock: new THREE.DodecahedronGeometry(1, 0),
      hill,
      plot: new THREE.BoxGeometry(1, 0.14, 1),
      path: new THREE.BoxGeometry(1, 0.14, 1),
      pillar: fallbackPillarGeometry(8),
    }
  }, [])
  useEffect(() => () => Object.values(fallbackGeos).forEach((g) => g.dispose()), [fallbackGeos])

  const structures = useMemo(() => {
    const mid = (r0 + R) / 2
    return sectors
      .filter((s) => s.kind === 'gallery' || s.kind === 'amphitheatre')
      .map((s) => {
        const x = Math.cos(s.mid) * mid
        const z = Math.sin(s.mid) * mid
        return { id: s.id, kind: s.kind, at: new THREE.Vector3(x, islandElevation(x, z, layout), z) }
      })
  }, [sectors, r0, R, layout])

  const amphitheatre = useMemo(
    () =>
      merge(
        [0, 1, 2, 3, 4]
          .map((i) => flatExtrude(annulusShape(30 - i * 4, 26 - i * 4), 2.1 - i * 0.4, 32))
          .concat(flatExtrude(circleShape(10), 0.35, 32)),
      ),
    [],
  )
  const gallery = useMemo(() => {
    const base1 = flatExtrude(circleShape(21), 0.5, 48)
    const base2 = flatExtrude(circleShape(19.5), 0.5, 48)
    base2.translate(0, 0.5, 0)
    const roof = flatExtrude(annulusShape(19.5, 7.5, lotusShape(20.2, 64, { petals: 16, depth: 0.06 })), 0.65, 48)
    roof.translate(0, 1.0 + PILLAR.height * 0.62, 0)
    return merge([base1, base2, roof])
  }, [])
  const galleryPillars = useMemo(() => {
    const out = []
    for (const st of structures) {
      if (st.kind !== 'gallery') continue
      for (let i = 0; i < 16; i++) {
        const a = (i / 16) * Math.PI * 2
        out.push({
          position: new THREE.Vector3(st.at.x + Math.cos(a) * 15.2, st.at.y + 1.0, st.at.z + Math.sin(a) * 15.2),
          rotationY: -a,
          scale: new THREE.Vector3(0.66, 0.62, 0.66),
          color: st.id === 'agam' ? SURFACES.galleryAgam : SURFACES.galleryPuram,
        })
      }
    }
    return out
  }, [structures])

  const beaconFlame = useRef(null)
  const agniFlame = useRef(null)
  useFrame(({ clock }) => {
    const look = lookRef.current
    if (!look) return
    const lit = look.lamp > 0.35
    const pulse = 1 + 0.08 * Math.sin(clock.getElapsedTime() * 4.2)
    if (beaconFlame.current) {
      beaconFlame.current.visible = lit
      if (lit) beaconFlame.current.scale.setScalar(pulse)
    }
    if (agniFlame.current) {
      agniFlame.current.visible = lit
      if (lit) agniFlame.current.scale.setScalar(pulse)
    }
  })

  const shadow = detail.shadows
  const pillarGeo = kit?.SangamPillar || fallbackGeos.pillar
  const roundGeo = kit?.BanyanTree || fallbackGeos.round
  const palmGeo = kit?.CoconutPalm || fallbackGeos.palm
  const palmyraGeo = kit?.PalmyraTree || fallbackGeos.palm
  const hillGeo = kit?.KurinjiPeak || fallbackGeos.hill

  return (
    <>
      {/* Continuous surrounding ocean & delicate coastal surf ribbon */}
      <mesh geometry={oceanGeo} material={mats.ocean} receiveShadow={shadow} />
      <mesh geometry={surfGeo} material={mats.surf} />

      {/* Seamless sculpted 30-hectare island terrain (smudged biomes, no hard pie splits!) */}
      <mesh geometry={islandGeo} material={mats.island} receiveShadow={shadow} />

      <mesh geometry={promenade} material={mats.paving} receiveShadow={shadow} />
      <mesh geometry={courtyard} material={mats.paving} receiveShadow={shadow} />
      <mesh geometry={courtyardBorder} material={mats.graniteTrim} receiveShadow={shadow} />
      <Instanced geometry={fallbackGeos.path} material={mats.paving} items={paths} receive={shadow} />
      <mesh geometry={reflectingPools.rim} material={mats.graniteTrim} castShadow={shadow} receiveShadow={shadow} />
      {maruthamBridge && <mesh geometry={maruthamBridge} material={mats.granite} castShadow={shadow} />}
      {inlandWater && <mesh geometry={inlandWater} material={mats.water} />}

      {/* REF-08: Ceremonial Makara-Torana gateway with Chunk A keystone & Chunk B scroll flanks */}
      {kit?.SangamTorana && (
        <group position={toranaPos} rotation-y={Math.PI / 2 - ENTRY_ANGLE} scale={[1.22, 1.22, 1.22]}>
          <mesh geometry={kit.SangamTorana} material={mats.granite} castShadow={shadow} receiveShadow={shadow} />
          {decor?.medallion && (
            <>
              <mesh position={[0, 8.2, 0.52]}>
                <planeGeometry args={[2.5, 2.1]} />
                <meshStandardMaterial map={decor.medallion} transparent alphaTest={0.18} roughness={0.85} />
              </mesh>
              <mesh position={[0, 8.2, -0.52]} rotation-y={Math.PI}>
                <planeGeometry args={[2.5, 2.1]} />
                <meshStandardMaterial map={decor.medallion} transparent alphaTest={0.18} roughness={0.85} />
              </mesh>
            </>
          )}
          {decor?.scrollL && decor?.scrollR && (
            <>
              <mesh position={[-2.4, 7.65, 0.5]}>
                <planeGeometry args={[2.3, 1.85]} />
                <meshStandardMaterial map={decor.scrollL} transparent alphaTest={0.18} roughness={0.85} />
              </mesh>
              <mesh position={[2.4, 7.65, 0.5]}>
                <planeGeometry args={[2.3, 1.85]} />
                <meshStandardMaterial map={decor.scrollR} transparent alphaTest={0.18} roughness={0.85} />
              </mesh>
            </>
          )}
        </group>
      )}

      {/* Āgama Axial Sūtra: Dhvajastambha (கொடிமரம்) & Balipīṭha (பலிபீடம்) on the primary Welcome axis */}
      <group position={agama.dhPos} rotation-y={-ENTRY_ANGLE}>
        <mesh geometry={agama.dhBaseGeo} material={mats.graniteTrim} castShadow={shadow} receiveShadow={shadow} />
        <mesh geometry={agama.dhBronzeGeo} material={mats.bronze} castShadow={shadow} />
      </group>
      <group position={agama.bpPos} rotation-y={-ENTRY_ANGLE}>
        <mesh geometry={agama.balipithaGeo} material={mats.graniteTrim} castShadow={shadow} receiveShadow={shadow} />
        {kit?.PadmapithaRing && (
          <mesh
            geometry={kit.PadmapithaRing}
            material={mats.granite}
            position={[0, 1.0, 0]}
            scale={[1.15, 0.92, 1.15]}
            castShadow={shadow}
          />
        )}
      </group>

      {/* Āgama Four Directional Vāstu Koṇas inside the diagonal Pancharatha courtyard plazas */}
      {/* 1. Īśānya (Water): Stepped granite Teppakulam temple tank with central Neerazhi pavilion */}
      <group position={agama.konas.ishanya.pos} rotation-y={-ENTRY_ANGLE}>
        <mesh geometry={agama.teppakulamStone} material={mats.graniteTrim} castShadow={shadow} receiveShadow={shadow} />
        <mesh geometry={agama.teppakulamWater} material={mats.water} />
      </group>
      {/* 2. Āgneya (Fire): Agni Dīpa-Maṇḍapa oil-lamp shrine */}
      <group position={agama.konas.agneya.pos} rotation-y={-ENTRY_ANGLE}>
        <mesh geometry={agama.konaBase} material={mats.graniteDark} castShadow={shadow} receiveShadow={shadow} />
        {kit?.DeepaSthambam &&
          [
            [-2.9, -2.9],
            [2.9, -2.9],
            [-2.9, 2.9],
            [2.9, 2.9],
          ].map(([sx, sz], idx) => (
            <mesh
              key={`ag-lamp-${idx}`}
              geometry={kit.DeepaSthambam}
              material={mats.bronze}
              position={[sx, 0.8, sz]}
              scale={[1.05, 1.15, 1.05]}
              castShadow={shadow}
            />
          ))}
        <mesh ref={agniFlame} position={[0, 2.1, 0]} material={mats.flame}>
          <coneGeometry args={[0.65, 1.65, 10]} />
        </mesh>
      </group>
      {/* 3. Nairṛtya (Earth/Stability): Grounded Ancient Megalithic AVAI Monolith heritage stone */}
      <group position={agama.konas.nairrtya.pos} rotation-y={-ENTRY_ANGLE}>
        <mesh geometry={agama.konaBase} material={mats.granite} castShadow={shadow} receiveShadow={shadow} />
        {kit?.AvaiMonolith ? (
          <mesh
            geometry={kit.AvaiMonolith}
            material={mats.monolith}
            position={[0, 0.8, 0]}
            scale={[5.6, 5.6, 5.6]}
            castShadow={shadow}
          />
        ) : (
          kit?.Nadukal && (
            <mesh
              geometry={kit.Nadukal}
              material={mats.graniteTrim}
              position={[0, 0.8, 0]}
              scale={[1.55, 1.55, 1.55]}
              castShadow={shadow}
            />
          )
        )}
      </group>
      {/* 4. Vāyavya (Wind/Air): Open four-pillared Vāyu breeze pavilion */}
      <group position={agama.konas.vayavya.pos} rotation-y={-ENTRY_ANGLE}>
        <mesh geometry={agama.konaBase} material={mats.graniteTrim} castShadow={shadow} receiveShadow={shadow} />
        <mesh geometry={agama.vayuPavilion} material={mats.granite} castShadow={shadow} receiveShadow={shadow} />
      </group>

      {kit?.KalangaraiVilakkam && lighthousePos && (
        <group position={lighthousePos}>
          <mesh geometry={kit.KalangaraiVilakkam} material={mats.granite} castShadow={shadow} />
          <mesh ref={beaconFlame} position={[0, 16.0, 0]} material={mats.flame}>
            <sphereGeometry args={[1.45, 10, 8]} />
          </mesh>
        </group>
      )}

      <Instanced geometry={hillGeo} material={mats.tinted} items={planting.hills} />
      <Instanced geometry={roundGeo} material={mats.foliage} items={planting.round} cast={shadow} />
      <Instanced geometry={fallbackGeos.conifer} material={mats.foliage} items={planting.conifer} />
      <Instanced geometry={palmGeo} material={mats.foliage} items={planting.palm} />
      <Instanced geometry={palmyraGeo} material={mats.foliage} items={planting.palmyra} />
      <Instanced geometry={fallbackGeos.scrub} material={mats.foliage} items={planting.scrub} />
      <Instanced geometry={fallbackGeos.rock} material={mats.tinted} items={planting.rocks} />
      <Instanced geometry={fallbackGeos.plot} material={mats.tinted} items={planting.plots} />
      {kit?.SangamThoni && planting.boats.length > 0 && (
        <Instanced geometry={kit.SangamThoni} material={mats.wood} items={planting.boats} />
      )}
      {kit?.Nadukal && planting.nadukals.length > 0 && (
        <Instanced geometry={kit.Nadukal} material={mats.graniteDark} items={planting.nadukals} />
      )}

      {structures.map((st) => (
        <mesh
          key={st.id}
          geometry={st.kind === 'gallery' ? gallery : amphitheatre}
          position={st.at}
          material={st.kind === 'amphitheatre' ? mats.commons : st.id === 'agam' ? mats.galleryAgam : mats.galleryPuram}
        />
      ))}
      <Instanced geometry={pillarGeo} material={mats.tinted} items={galleryPillars} />
    </>
  )
}

/* ---- gentle nocturnal ember motes for அகம் ----------------------------- */

function AgamMotes({ lookRef, reducedMotion, glowTex }) {
  const ref = useRef(null)
  const count = 64
  const baseData = useMemo(() => {
    const rand = seeded(2026)
    const positions = new Float32Array(count * 3)
    const meta = []
    for (let i = 0; i < count; i++) {
      const r = 6 + rand() * 46
      const a = rand() * Math.PI * 2
      const y = PODIUM_TOP + 3 + rand() * 54
      positions[i * 3] = Math.cos(a) * r
      positions[i * 3 + 1] = y
      positions[i * 3 + 2] = Math.sin(a) * r
      meta.push({ r, a, y, speed: 0.22 + rand() * 0.42, phase: rand() * Math.PI * 2 })
    }
    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.BufferAttribute(positions, 3))
    return { geo, meta }
  }, [])
  useEffect(() => () => baseData.geo.dispose(), [baseData])

  const mat = useMemo(
    () =>
      new THREE.PointsMaterial({
        map: glowTex,
        color: '#ffd080',
        size: 2.1,
        transparent: true,
        opacity: 0,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
      }),
    [glowTex],
  )
  useEffect(() => () => mat.dispose(), [mat])

  useFrame(({ clock }) => {
    const look = lookRef.current
    const pts = ref.current
    if (!look || !pts) return
    const vis = look.lamp > 0.15
    pts.visible = vis
    pts.material.opacity = Math.max(0, (look.lamp - 0.15) * 0.78)
    if (!vis || reducedMotion) return
    const t = clock.getElapsedTime()
    const attr = pts.geometry.attributes.position
    for (let i = 0; i < count; i++) {
      const m = baseData.meta[i]
      const a = m.a + t * 0.035 * m.speed
      const y = m.y + Math.sin(t * m.speed + m.phase) * 1.4
      attr.setXYZ(i, Math.cos(a) * m.r, y, Math.sin(a) * m.r)
    }
    attr.needsUpdate = true
  })

  return <points ref={ref} geometry={baseData.geo} material={mat} />
}

/* ---- the 30-pillar அவை மண்டபம் ---------------------------------------- */

function Mandapam({
  detail,
  mats,
  textures,
  decor,
  lookRef,
  lighting,
  reducedMotion,
  kit,
  interactive,
  selected,
  onSelectElement,
  onToggleLamps,
}) {
  const curve = detail.curve
  const [hovered, setHovered] = useState(null)
  const pulseRef = useRef({ active: false, time: 0 })

  useEffect(() => {
    if (!interactive) return undefined
    document.body.style.cursor = hovered ? 'pointer' : ''
    return () => {
      document.body.style.cursor = ''
    }
  }, [hovered, interactive])

  // Straight stonework from the plan: plinth, floor, beams, eaves, roofs, stairs
  const hall = useMemo(() => buildHall(), [])
  const approaches = useMemo(() => buildApproaches(), [])
  const bricks = useMemo(() => ({ geometry: brickGeometry(), items: buildBricks() }), [])
  useEffect(
    () => () => {
      Object.values(hall).forEach((geo) => geo.dispose())
      approaches.steps.dispose()
      bricks.geometry.dispose()
    },
    [hall, approaches, bricks],
  )

  // Debate Circle dais on the hall floor
  const { debateBody, debateTop } = useMemo(() => {
    const { radius: r, height: h } = DEBATE_CIRCLE
    // Moulded edge: foot, hollow, and a rounded lip
    const edge = [[r + 0.5, 0], [r + 0.5, 0.14], [r + 0.22, 0.2], [r + 0.16, 0.34], [r + 0.34, 0.42], [r + 0.34, h - 0.06], [r + 0.26, h], [0, h]]
    const body = new THREE.LatheGeometry(edge.map(([x, y]) => new THREE.Vector2(x, y)), curve)
    body.translate(0, DEBATE_CIRCLE.y, 0)
    const disc = new THREE.CircleGeometry(DEBATE_CIRCLE.radius - 0.14, curve)
    disc.rotateX(-Math.PI / 2)
    disc.translate(0, DEBATE_CIRCLE.y + DEBATE_CIRCLE.height + 0.02, 0)
    return { debateBody: body, debateTop: disc }
  }, [curve])

  // Five interactive carved Pulavar seats mapped to the 5 council voices
  const seats = useMemo(
    () =>
      councilSeatPlacements().map((s, idx) => ({
        id: COUNCIL_IDS[idx],
        position: [s.x, DEBATE_CIRCLE.y + DEBATE_CIRCLE.height, s.z],
        rotationY: Math.PI / 2 - s.angle,
        angle: s.angle,
      })),
    [],
  )

  // Everything that repeats per bay, placed on the grid
  const bays = useMemo(() => {
    const at = (x, y, z, rotationY, sx, sy = sx, sz = sx) => ({
      position: new THREE.Vector3(x, y, z),
      rotationY,
      scale: new THREE.Vector3(sx, sy, sz),
    })
    const out = { pillars: {}, buds: [], arches: [], coffers: [], rails: [], kudus: [] }
    for (const layer of PILLAR_LAYERS) {
      const { canopyY, roofTop, canopyOuter } = layer
      out.pillars[layer.id] = pillarPlacements(layer).map((p) => at(p.x, PODIUM_TOP, p.z, 0, 1))
      // The tall pillars pass through the low roof, so their square has arches at both levels
      for (const y of layer === PEAK_LAYER ? [LOW_LAYER.canopyY, canopyY] : [canopyY]) {
        for (const a of archPlacements(layer)) out.arches.push(at(a.x, y - ARCH_HEIGHT, a.z, a.angle, 1))
        for (const p of gridPoints(layer)) if (p.open) out.buds.push(at(p.x, y - BUD_HEIGHT, p.z, 0, 1))
      }
      for (const r of outlinePanels(canopyOuter, 0.7)) {
        out.rails.push(at(r.x, roofTop + 0.08, r.z, r.angle, r.length, 1.3, 1))
      }
      if (!detail.ornament) continue
      for (const k of outlinePanels(canopyOuter, -1)) {
        if (k.length < layer.canopyOuter / 25) continue // no arch on the short step returns
        out.kudus.push(at(k.x, canopyY + 0.2, k.z, k.angle, Math.min(1.15, k.length * 0.78)))
      }
    }
    for (const c of cofferPlacements()) out.coffers.push(at(c.x, LOW_LAYER.canopyY + 0.6, c.z, 0, 1))
    const kutas = haraKutaPlacements().map((k) => at(k.x, k.y, k.z, 0, k.scale))
    return { ...out, kutas }
  }, [detail.ornament])

  const fallbackPillars = useMemo(
    () =>
      Object.fromEntries(
        PILLAR_LAYERS.map((l) => [l.id, fallbackPillarGeometry(detail.lathe, l.pillarHeight, l.shaft)]),
      ),
    [detail.lathe],
  )
  const fallbackPetal = useMemo(() => fallbackPetalGeometry(), [])
  useEffect(() => () => Object.values(fallbackPillars).forEach((g) => g.dispose()), [fallbackPillars])
  useEffect(() => () => fallbackPetal.dispose(), [fallbackPetal])

  // The lotus: six rows of petals and two rings of stamens. A small, fixed
  // variation in lean, length and tone keeps the rows from looking stamped out.
  const { petalItems, stamenItems } = useMemo(() => {
    const rand = seeded(1008)
    const lean = new THREE.Vector3(1, 0, 0)
    const turn = new THREE.Vector3(0, 1, 0)
    const place = (row, i, y, wander) => {
      const theta = row.offset + (i / row.count) * Math.PI * 2
      const tilt = new THREE.Quaternion().setFromAxisAngle(lean, row.tilt + (rand() - 0.5) * wander)
      const yaw = new THREE.Quaternion().setFromAxisAngle(turn, Math.PI / 2 - theta + (rand() - 0.5) * wander)
      return {
        position: new THREE.Vector3(Math.cos(theta) * row.radius, y, Math.sin(theta) * row.radius),
        quaternion: yaw.multiply(tilt),
      }
    }
    const petals = CROWN.flatMap((row, r) =>
      Array.from({ length: row.count }, (_, i) => {
        const size = 0.96 + rand() * 0.08
        return {
          ...place(row, i, GOPURAM_TOP - 0.1 + r * 0.05, 0.09),
          scale: new THREE.Vector3(row.width, row.length * size, row.length * 0.62),
          // Older outside petals are paler; the heart is deeper
          color: new THREE.Color().setHSL(0.965, 0.5, 0.95 - r * 0.012 - rand() * 0.05),
        }
      }),
    )
    const stamens = STAMENS.flatMap((row) =>
      Array.from({ length: row.count }, (_, i) => ({
        ...place(row, i, GOPURAM_TOP - 0.05, 0.16),
        scale: new THREE.Vector3(1, row.length * (0.88 + rand() * 0.24), 1),
      })),
    )
    return { petalItems: petals, stamenItems: stamens }
  }, [])
  const stamenGeo = useMemo(() => stamenGeometry(), [])
  useEffect(() => () => stamenGeo.dispose(), [stamenGeo])

  // Approach Deepa Sthambam oil-lamp pillars (8 at the plinth, 8 on the low roof)
  const postItems = useMemo(() => {
    const row = (r, y, side, scale) =>
      ENTRY_AXES.flatMap((axis) =>
        [-side, side].map((t) => ({
          position: new THREE.Vector3(Math.cos(axis) * r - Math.sin(axis) * t, y, Math.sin(axis) * r + Math.cos(axis) * t),
          rotationY: -axis,
          scale,
        })),
      )
    return [...row(PODIUM_BASE + 2.4, 0, 8.6, 1.25), ...row(LOW_LAYER.canopyOuter - 2, LOW_LAYER.roofTop, 7.5, 0.9)]
  }, [])

  const fallbackPost = useMemo(
    () =>
      new THREE.LatheGeometry(
        [[0, 0], [0.9, 0], [0.9, 0.5], [0.5, 0.7], [0.4, 2.6], [0.8, 2.9], [0, 3.0]].map(([r, h]) => new THREE.Vector2(r, h)),
        8,
      ),
    [],
  )
  useEffect(() => () => fallbackPost.dispose(), [fallbackPost])

  const approachFlame = useMemo(() => {
    const g = new THREE.ConeGeometry(0.32, 0.72, 8)
    g.translate(0, 3.38, 0)
    return g
  }, [])
  useEffect(() => () => approachFlame.dispose(), [approachFlame])

  const lampBaseY = DEBATE_CIRCLE.y + DEBATE_CIRCLE.height
  const lampScale = 1.45
  const wickPositions = useMemo(
    () =>
      Array.from({ length: 5 }, (_, i) => {
        const a = (i / 5) * Math.PI * 2
        return [Math.cos(a) * 0.66 * lampScale, lampBaseY + 2.74 * lampScale, Math.sin(a) * 0.66 * lampScale]
      }),
    [lampBaseY],
  )

  const bubbleMat = useRef(null)
  const bubbleGroup = useRef(null)
  const floatRing = useRef(null)
  const pulseRing = useRef(null)
  const lampLight = useRef(null)
  const tier1Light = useRef(null)
  const gopuramLight = useRef(null)
  const lampFlames = useRef(null)
  const approachFlames = useRef(null)

  useFrame(({ clock, camera }, delta) => {
    const look = lookRef.current
    if (!look) return
    const t = clock.getElapsedTime()
    // The eye adapts: lamps bright enough to carry from afar would burn out the floor beside them
    const adapt = 0.2 + 0.8 * smooth01(30, 105, camera.position.length())
    const flicker = reducedMotion ? 1 : 1 + 0.045 * Math.sin(t * 7.3) + 0.025 * Math.sin(t * 13.1)

    if (bubbleMat.current) {
      bubbleMat.current.color.copy(look.bubble)
      const boost = hovered === 'bubble' ? 0.16 : 0
      bubbleMat.current.emissive.copy(look.bubble).multiplyScalar(look.lamp * 0.18 + boost)
    }
    if (lampLight.current) lampLight.current.intensity = look.lamp * 380 * adapt * flicker
    if (tier1Light.current) tier1Light.current.intensity = look.lamp * 260 * adapt * flicker
    if (gopuramLight.current) gopuramLight.current.intensity = look.lamp * 170 * adapt * flicker
    const lit = look.lamp > 0.35
    if (lampFlames.current) {
      lampFlames.current.visible = lit
      if (lit && !reducedMotion) lampFlames.current.scale.y = 0.94 + 0.1 * Math.sin(t * 9.5)
    }
    if (approachFlames.current) approachFlames.current.visible = lit

    // Gentle levitation float & slow rotation of the Bubble above the Lotus Gopuram
    if (bubbleGroup.current) {
      const bob = reducedMotion ? 0 : Math.sin(t * 1.15) * 0.65
      bubbleGroup.current.position.y = BUBBLE.y + bob
      // Sway, never spin: turned edge-on the stone would vanish
      bubbleGroup.current.rotation.y = -VIEWS.mandapam.turn + (reducedMotion ? 0 : Math.sin(t * 0.16) * 0.4)
    }
    if (floatRing.current) {
      const s = reducedMotion ? 1 : 1 + 0.04 * Math.sin(t * 2.1)
      floatRing.current.scale.set(s, s, 1)
      floatRing.current.material.opacity = 0.06 + look.lamp * 0.6
    }
    // Interactive resonance wave when user clicks the floating Bubble
    if (pulseRing.current) {
      if (pulseRef.current.active) {
        pulseRef.current.time += delta
        const p = Math.min(1, pulseRef.current.time / 1.4)
        pulseRing.current.visible = true
        const scale = 1 + p * 3.8
        pulseRing.current.scale.set(scale, scale, 1)
        pulseRing.current.material.opacity = (1 - p) * 0.85
        if (p >= 1) {
          pulseRef.current.active = false
          pulseRing.current.visible = false
        }
      } else {
        pulseRing.current.visible = false
      }
    }
  })

  const handleBubbleClick = useCallback(
    (e) => {
      if (!interactive) return
      e.stopPropagation()
      pulseRef.current = { active: true, time: 0 }
      onSelectElement?.({ kind: 'bubble' })
    },
    [interactive, onSelectElement],
  )

  const handleLampClick = useCallback(
    (e) => {
      if (!interactive) return
      e.stopPropagation()
      onToggleLamps?.()
      onSelectElement?.({ kind: 'lamp' })
    },
    [interactive, onToggleLamps, onSelectElement],
  )

  const handleSeatClick = useCallback(
    (seat, e) => {
      if (!interactive) return
      e.stopPropagation()
      onSelectElement?.({ kind: 'poet', id: seat.id, angle: seat.angle })
    },
    [interactive, onSelectElement],
  )

  const mark = useMarkTexture(lookFor(lighting).mark)
  const cast = detail.shadows
  const petalGeo = kit?.LotusCrownPetal || fallbackPetal
  const postGeo = kit?.DeepaSthambam || fallbackPost

  return (
    <group rotation-y={-ENTRY_ANGLE}>
      {/* Plinth, floor, stairs */}
      <mesh geometry={hall.plinth} material={mats.graniteDark} castShadow={cast} receiveShadow={cast} />
      {decor?.frieze && (
        <mesh geometry={hall.frieze} receiveShadow={cast}>
          <meshStandardMaterial map={decor.frieze} roughness={0.9} color={lighting === 'night' ? '#8f8a84' : '#ffffff'} />
        </mesh>
      )}
      <mesh geometry={hall.floor} material={mats.paving} receiveShadow={cast} />
      <mesh geometry={approaches.steps} material={mats.masonry} castShadow={cast} receiveShadow={cast} />
      {kit?.BalustradeRail && (
        <Instanced geometry={kit.BalustradeRail} material={mats.graniteTrim} items={approaches.rails} cast={cast} receive={cast} />
      )}

      {/* Stone bricks laid one by one: plinth wall, courses under the lotus, courtyard wall */}
      <Instanced geometry={bricks.geometry} material={mats.brick} items={bricks.items} cast={cast} receive={cast} />

      {/* 30 pillars, one kit pillar per tier at its true height; lotus buds hang in the doorway */}
      {PILLAR_LAYERS.map((layer) => (
        <Instanced
          key={layer.id}
          geometry={kit?.[layer.asset] || fallbackPillars[layer.id]}
          material={mats.granite}
          items={bays.pillars[layer.id]}
          cast={cast}
          receive={cast}
        />
      ))}
      {kit?.HangingLotus && (
        <Instanced geometry={kit.HangingLotus} material={mats.granite} items={bays.buds} cast={cast} receive={cast} />
      )}
      {kit?.ToranaArch && (
        <Instanced geometry={kit.ToranaArch} material={mats.graniteTrim} items={bays.arches} cast={cast} receive={cast} />
      )}

      {/* Beams, roof margins and curved eaves; open lattice between them */}
      <mesh geometry={hall.beams} material={mats.masonry} castShadow={cast} receiveShadow={cast} />
      <mesh geometry={hall.decks} material={mats.deck} castShadow={cast} receiveShadow={cast} />
      <mesh geometry={hall.eaves} material={mats.graniteTrim} castShadow={cast} receiveShadow={cast} />
      <mesh geometry={hall.inlay} material={mats.plaster} receiveShadow={cast} />
      {kit?.JaliCoffer && (
        <Instanced geometry={kit.JaliCoffer} material={mats.graniteTrim} items={bays.coffers} cast={cast} receive={cast} />
      )}
      {kit?.JaliRail && (
        <Instanced geometry={kit.JaliRail} material={mats.plaster} items={bays.rails} cast={cast} receive={cast} />
      )}
      {kit?.KuduArch && bays.kudus.length > 0 && (
        <Instanced geometry={kit.KuduArch} material={mats.plaster} items={bays.kudus} receive={cast} />
      )}
      {kit?.DravidaKuta && (
        <Instanced geometry={kit.DravidaKuta} material={mats.graniteTrim} items={bays.kutas} cast={cast} receive={cast} />
      )}

      {/* The debate circle, under the open sky shaft */}
      <mesh geometry={debateBody} material={mats.graniteTrim} receiveShadow={cast} />
      <mesh geometry={debateTop} material={mats.debateMedallion} receiveShadow={cast} />

      {/* Five interactive carved granite Pulavar seats + Olai-Suvadi lecterns + DECOR-C plinth reliefs */}
      {kit?.PulavarSeat &&
        seats.map((seat) => {
          const active = hovered === seat.id || (selected?.kind === 'poet' && selected.id === seat.id)
          return (
            <group
              key={seat.id}
              position={seat.position}
              rotation-y={seat.rotationY}
              scale={[1.25, 1.25, 1.25]}
              onClick={(e) => handleSeatClick(seat, e)}
              onPointerOver={(e) => {
                if (!interactive) return
                e.stopPropagation()
                setHovered(seat.id)
              }}
              onPointerOut={() => interactive && setHovered((h) => (h === seat.id ? null : h))}
            >
              <mesh geometry={kit.PulavarSeat} material={active ? mats.graniteTrim : mats.granite} castShadow={cast} receiveShadow={cast} />
              {decor?.lotusDrop && (
                <mesh position={[0, 0.34, -0.58]} rotation-y={Math.PI}>
                  <planeGeometry args={[0.52, 0.56]} />
                  <meshStandardMaterial map={decor.lotusDrop} transparent alphaTest={0.18} roughness={0.85} />
                </mesh>
              )}
              {active && (
                <mesh rotation-x={-Math.PI / 2} position={[0, 0.04, 0]}>
                  <ringGeometry args={[1.15, 1.48, 24]} />
                  <meshBasicMaterial color="#e6b655" transparent opacity={0.82} side={THREE.DoubleSide} />
                </mesh>
              )}
            </group>
          )
        })}

      {/* REF-04: Sculpted double-tier opposing lotus Padmapitha ring round the open sky shaft */}
      {kit?.PadmapithaRing ? (
        <mesh
          geometry={kit.PadmapithaRing}
          material={mats.graniteTrim}
          position={[0, GOPURAM.y, 0]}
          scale={[GOPURAM.baseRadius, GOPURAM.height, GOPURAM.baseRadius]}
          castShadow={cast}
          receiveShadow={cast}
        />
      ) : (
        <mesh position={[0, GOPURAM.y + GOPURAM.height / 2, 0]} material={mats.graniteTrim}>
          <cylinderGeometry args={[GOPURAM.topRadius, GOPURAM.baseRadius, GOPURAM.height, 32, 1, true]} />
        </mesh>
      )}

      {/* The lotus: 144 petals round 144 stamens */}
      <Instanced geometry={petalGeo} material={kit?.LotusCrownPetal ? mats.petal : mats.plaster} items={petalItems} cast={cast} receive={cast} />
      <Instanced geometry={stamenGeo} material={mats.foliage} items={stamenItems} />

      {/* Outer approach & top terrace Deepa Sthambam oil-lamp pillars */}
      <Instanced geometry={postGeo} material={mats.graniteDark} items={postItems} cast={cast} receive={cast} />
      <group ref={approachFlames}>
        <Instanced geometry={approachFlame} material={mats.flame} items={postItems} />
        {postItems.map((p, idx) => (
          <Billboard key={idx} position={[p.position.x, p.position.y + 3.45 * (p.scale || 1), p.position.z]}>
            <mesh material={mats.glow}>
              <planeGeometry args={[3.8 * (p.scale || 1), 3.8 * (p.scale || 1)]} />
            </mesh>
          </Billboard>
        ))}
      </group>

      {/* The central குத்துவிளக்கு and the light it throws up through the tiers */}
      <pointLight
        ref={lampLight}
        position={[0, lampBaseY + 7.5, 0]}
        color="#ffb257"
        intensity={0}
        distance={140}
        decay={1.2}
      />
      <pointLight
        ref={tier1Light}
        position={[0, PODIUM_TOP + 12, 0]}
        color="#ffa84c"
        intensity={0}
        distance={150}
        decay={1.25}
      />
      <pointLight
        ref={gopuramLight}
        position={[0, GOPURAM_TOP + 3.0, 0]}
        color="#f0b65c"
        intensity={0}
        distance={95}
        decay={1.3}
      />

      <group
        onClick={handleLampClick}
        onPointerOver={(e) => {
          if (!interactive) return
          e.stopPropagation()
          setHovered('lamp')
        }}
        onPointerOut={() => interactive && setHovered((h) => (h === 'lamp' ? null : h))}
      >
        {kit?.KutthuVilakku ? (
          <mesh
            geometry={kit.KutthuVilakku}
            material={mats.bronze}
            position={[0, lampBaseY, 0]}
            scale={[lampScale, lampScale, lampScale]}
            castShadow={cast}
          />
        ) : (
          <mesh position-y={lampBaseY + 1.6} material={mats.bronze}>
            <cylinderGeometry args={[0.24, 0.78, 3.2, 10]} />
          </mesh>
        )}
        <group ref={lampFlames}>
          {wickPositions.map((pos, idx) => (
            <mesh key={idx} position={pos} material={mats.flame}>
              <coneGeometry args={[0.16, 0.44, 6]} />
            </mesh>
          ))}
          <Billboard position={[0, lampBaseY + 3.7, 0]}>
            <mesh material={mats.glow}>
              <planeGeometry args={[6.8, 6.8]} />
            </mesh>
          </Billboard>
        </group>
      </group>

      {/* Drifting golden nocturnal embers */}
      <AgamMotes lookRef={lookRef} reducedMotion={reducedMotion} glowTex={textures.glow} />

      {/* Halo between the lotus and the Bubble */}
      <mesh ref={floatRing} rotation-x={-Math.PI / 2} position={[0, GOPURAM_TOP + 1.6, 0]}>
        <ringGeometry args={[6.2, 8.2, 48]} />
        <meshBasicMaterial
          color="#f2c464"
          transparent
          opacity={0.45}
          side={THREE.DoubleSide}
          depthWrite={false}
          blending={THREE.AdditiveBlending}
        />
      </mesh>
      <mesh ref={pulseRing} rotation-x={-Math.PI / 2} position={[0, GOPURAM_TOP + 1.8, 0]} visible={false}>
        <ringGeometry args={[6.4, 8.2, 48]} />
        <meshBasicMaterial
          color="#ffe099"
          transparent
          opacity={0}
          side={THREE.DoubleSide}
          depthWrite={false}
          blending={THREE.AdditiveBlending}
        />
      </mesh>

      {/* The floating Bubble with the small AVAI standing stone inside; click for a pulse */}
      <group
        ref={bubbleGroup}
        position-y={BUBBLE.y}
        onClick={handleBubbleClick}
        onPointerOver={(e) => {
          if (!interactive) return
          e.stopPropagation()
          setHovered('bubble')
        }}
        onPointerOut={() => interactive && setHovered((h) => (h === 'bubble' ? null : h))}
      >
        <mesh renderOrder={2}>
          <sphereGeometry args={[BUBBLE.radius, 56, 36]} />
          <meshPhysicalMaterial
            ref={bubbleMat}
            color={lookFor(lighting).bubble}
            transparent
            opacity={0.24}
            roughness={0.04}
            metalness={0.12}
            clearcoat={1}
            clearcoatRoughness={0.03}
            depthWrite={false}
          />
        </mesh>
        {/* Subtle inner golden rim halo framing the small centered Megalithic AVAI Monolith */}
        <Billboard>
          <mesh renderOrder={0} material={mats.glow}>
            <planeGeometry args={[BUBBLE.monolithHeight * 1.65, BUBBLE.monolithHeight * 1.65]} />
          </mesh>
        </Billboard>
        {kit?.AvaiMonolith ? (
          <mesh
            geometry={kit.AvaiMonolith}
            material={mats.monolithHero}
            position={[0, -BUBBLE.monolithHeight * 0.48, 0]}
            rotation-y={Math.PI / 2}
            scale={[BUBBLE.monolithHeight, BUBBLE.monolithHeight, BUBBLE.monolithHeight]}
            castShadow={cast}
          />
        ) : (
          mark && (
            <Billboard>
              <mesh renderOrder={1}>
                <planeGeometry args={[BUBBLE.monolithHeight * 0.9, BUBBLE.monolithHeight]} />
                <meshBasicMaterial map={mark} transparent depthWrite={false} toneMapped={false} />
              </mesh>
            </Billboard>
          )
        )}
      </group>
    </group>
  )
}

/* ---- Space camera flight & WASD / Arrow / Q-E spatial navigation ------- */

function applyCameraGoal(pos, target, camera, controls, reducedMotion, goalPos, goalTarget, invalidate) {
  if (reducedMotion) {
    camera.position.copy(pos)
    if (controls.current) {
      controls.current.target.copy(target)
      controls.current.update()
    }
    goalPos.current = null
    goalTarget.current = null
  } else {
    goalPos.current = pos.clone()
    goalTarget.current = target.clone()
  }
  invalidate()
}

/** The screen's current width-to-height ratio, read when needed instead of on every resize. */
function screenAspect(get) {
  const { width, height } = get().size
  return width / Math.max(1, height)
}

function CameraRig({ view, focusGoal, spaceCommand, controls, reducedMotion, fogRef, enableKeyboard }) {
  const { camera, get, invalidate } = useThree()
  // Only a real change of shape re-frames the view; a small resize keeps the visitor's own camera
  const narrow = useThree(({ size }) => size.width / Math.max(1, size.height) < NARROW)
  const handled = useRef(null)
  const goalPos = useRef(null)
  const goalTarget = useRef(null)
  const keys = useRef(new Set())

  // Cancel scripted camera flight immediately when user manually drags or zooms
  useEffect(() => {
    const ctrl = controls.current
    if (!ctrl) return undefined
    const cancel = () => {
      goalPos.current = null
      goalTarget.current = null
    }
    ctrl.addEventListener('start', cancel)
    return () => ctrl.removeEventListener('start', cancel)
  }, [controls])

  // Preset view transitions (re-framed automatically for portrait mobile vs widescreen desktop!)
  useEffect(() => {
    const g = viewCameraGoal(view, screenAspect(get))
    applyCameraGoal(g.position, g.target, camera, controls, reducedMotion, goalPos, goalTarget, invalidate)
  }, [view, narrow, get, camera, controls, reducedMotion, invalidate])

  // Interactive focus flights (clicked poet seat, bubble, lamp)
  useEffect(() => {
    if (!focusGoal) return
    applyCameraGoal(focusGoal.position, focusGoal.target, camera, controls, reducedMotion, goalPos, goalTarget, invalidate)
  }, [focusGoal, camera, controls, reducedMotion, invalidate])

  // HUD space control commands (up, down, zoomIn, zoomOut, reset)
  useEffect(() => {
    // Each press acts once: changing the view must not repeat the last zoom
    if (!spaceCommand || !controls.current || handled.current === spaceCommand.seq) return
    handled.current = spaceCommand.seq
    const ctrl = controls.current
    const { type } = spaceCommand
    if (type === 'reset') {
      const g = viewCameraGoal(view, screenAspect(get))
      applyCameraGoal(g.position, g.target, camera, controls, reducedMotion, goalPos, goalTarget, invalidate)
      return
    }
    const curTarget = ctrl.target.clone()
    const curPos = camera.position.clone()
    const offset = curPos.clone().sub(curTarget)
    if (type === 'up') {
      const dy = 14
      curTarget.y = Math.min(72, curTarget.y + dy)
      curPos.y = Math.min(180, curPos.y + dy)
      applyCameraGoal(curPos, curTarget, camera, controls, reducedMotion, goalPos, goalTarget, invalidate)
    } else if (type === 'down') {
      const dy = -14
      curTarget.y = Math.max(4, curTarget.y + dy)
      curPos.y = Math.max(8, curPos.y + dy)
      applyCameraGoal(curPos, curTarget, camera, controls, reducedMotion, goalPos, goalTarget, invalidate)
    } else if (type === 'zoomIn') {
      // Standing inside, zooming in must not be shoved back out of the hall first
      const dist = Math.max(view === 'interior' ? 5 : 18, offset.length() * 0.76)
      offset.setLength(dist)
      applyCameraGoal(curTarget.clone().add(offset), curTarget, camera, controls, reducedMotion, goalPos, goalTarget, invalidate)
    } else if (type === 'zoomOut') {
      const dist = Math.min(920, offset.length() * 1.32)
      offset.setLength(dist)
      applyCameraGoal(curTarget.clone().add(offset), curTarget, camera, controls, reducedMotion, goalPos, goalTarget, invalidate)
    }
  }, [spaceCommand, view, get, camera, controls, reducedMotion, invalidate])

  // Keyboard spatial navigation: WASD / Arrows (glide), Q/E (ascend/descend), +/- (zoom)
  useEffect(() => {
    if (!enableKeyboard) return undefined
    const down = (e) => {
      const tag = e.target?.tagName
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || e.target?.isContentEditable) return
      const k = e.key.toLowerCase()
      if (['w', 'a', 's', 'd', 'q', 'e', 'arrowup', 'arrowdown', 'arrowleft', 'arrowright'].includes(k)) {
        goalPos.current = null
        goalTarget.current = null
        keys.current.add(k)
        invalidate()
      }
    }
    const up = (e) => keys.current.delete(e.key.toLowerCase())
    const blur = () => keys.current.clear()
    window.addEventListener('keydown', down)
    window.addEventListener('keyup', up)
    window.addEventListener('blur', blur)
    return () => {
      window.removeEventListener('keydown', down)
      window.removeEventListener('keyup', up)
      window.removeEventListener('blur', blur)
    }
  }, [enableKeyboard, invalidate])

  useFrame((_, delta) => {
    const [near, far] = FOG[view === 'world' ? 'world' : 'mandapam']
    const fog = fogRef.current
    if (fog) {
      const k = reducedMotion ? 1 : 1 - Math.exp(-delta * 2.5)
      fog.near += (near - fog.near) * k
      fog.far += (far - fog.far) * k
    }

    // Smooth keyboard glide relative to current camera heading
    const ctrl = controls.current
    if (enableKeyboard && ctrl && keys.current.size > 0) {
      const pressed = keys.current
      const dist = camera.position.distanceTo(ctrl.target)
      const speed = Math.max(22, Math.min(180, dist * 0.55)) * delta
      const fwd = new THREE.Vector3()
      camera.getWorldDirection(fwd)
      fwd.y = 0
      if (fwd.lengthSq() > 1e-6) fwd.normalize()
      const right = new THREE.Vector3(-fwd.z, 0, fwd.x)
      const move = new THREE.Vector3()
      if (pressed.has('w') || pressed.has('arrowup')) move.addScaledVector(fwd, speed)
      if (pressed.has('s') || pressed.has('arrowdown')) move.addScaledVector(fwd, -speed)
      if (pressed.has('d') || pressed.has('arrowright')) move.addScaledVector(right, speed)
      if (pressed.has('a') || pressed.has('arrowleft')) move.addScaledVector(right, -speed)
      if (pressed.has('e')) move.y += speed * 0.7
      if (pressed.has('q')) move.y -= speed * 0.7
      if (move.lengthSq() > 0) {
        const nextY = THREE.MathUtils.clamp(ctrl.target.y + move.y, 4, 78)
        move.y = nextY - ctrl.target.y
        camera.position.add(move)
        ctrl.target.add(move)
        ctrl.update()
        invalidate()
      }
    }

    if (!goalPos.current || !goalTarget.current) return
    const ease = 1 - Math.exp(-delta * 2.6)
    camera.position.lerp(goalPos.current, ease)
    ctrl?.target.lerp(goalTarget.current, ease)
    ctrl?.update()
    if (camera.position.distanceTo(goalPos.current) < 0.6 && (!ctrl || ctrl.target.distanceTo(goalTarget.current) < 0.4)) {
      goalPos.current = null
      goalTarget.current = null
    }
  })

  return null
}

/** Interactive clickable zone name buttons over the 30-hectare world. */
function ZoneLabels({ layout, onSelectZone }) {
  const mid = (layout.hub.radius + layout.outerRadius) / 2
  const label = (id, position) => (
    <Html key={id} position={position} center zIndexRange={[5, 0]}>
      <button
        type="button"
        className="av-zone-label av-zone-label-btn"
        data-zone={id}
        lang="ta"
        onClick={() => onSelectZone?.(id)}
      >
        {COPY.world.zones[id].name}
      </button>
    </Html>
  )
  return (
    <>
      {label('centre', [0, 70, 0])}
      {layout.sectors.map((s) => label(s.id, [Math.cos(s.mid) * mid, 30, Math.sin(s.mid) * mid]))}
    </>
  )
}

function Scene({
  lighting,
  detail,
  reducedMotion,
  view,
  controls,
  interactive,
  lampOverride,
  selected,
  onSelectElement,
  onToggleLamps,
  spaceCommand,
}) {
  const get = useThree((state) => state.get)
  const lookRef = useLook(lighting, view, reducedMotion, lampOverride)
  const layout = useMemo(() => worldLayout(ENTRY_ANGLE), [])
  const kit = useSangamKit()
  const decor = useDecorTextures()
  const textures = useMemo(() => createMandapamTextures(), [])
  useEffect(() => () => textures.dispose(), [textures])

  const [focusGoal, setFocusGoal] = useState(null)

  const handleSelectZone = useCallback(
    (zoneId) => {
      setFocusGoal(zoneCameraGoal(zoneId, layout, screenAspect(get)))
      onSelectElement?.({ kind: 'zone', id: zoneId })
    },
    [layout, onSelectElement, get],
  )

  const handleMandapamSelect = useCallback(
    (item) => {
      if (item.kind === 'poet') {
        // Compute world coordinates of the seat (accounting for Mandapam group rotation -ENTRY_ANGLE)
        const worldAngle = item.angle + ENTRY_ANGLE
        const target = new THREE.Vector3(
          Math.cos(worldAngle) * 5.2,
          DEBATE_CIRCLE.y + 1.8,
          Math.sin(worldAngle) * 5.2,
        )
        const inward = worldAngle + Math.PI
        const position = new THREE.Vector3(
          Math.cos(inward) * 14,
          DEBATE_CIRCLE.y + 7.5,
          Math.sin(inward) * 14,
        )
        setFocusGoal({ position, target })
      } else if (item.kind === 'bubble') {
        setFocusGoal(viewCameraGoal('gopuram', screenAspect(get)))
      } else if (item.kind === 'lamp') {
        setFocusGoal(viewCameraGoal('peak', screenAspect(get)))
      }
      onSelectElement?.(item)
    },
    [onSelectElement, get],
  )

  const mats = useMemo(() => {
    const std = (hex, extra = {}) => new THREE.MeshStandardMaterial({ color: hex, roughness: 0.9, ...extra })
    const out = {}
    for (const [key, hex] of Object.entries(SURFACES)) out[key] = std(hex)

    out.granite = std(SURFACES.granite, {
      map: textures.granite.map,
      bumpMap: textures.granite.bumpMap,
      bumpScale: 0.14,
      roughness: 0.86,
    })
    out.graniteDark = std(SURFACES.graniteDark, {
      map: textures.granite.map,
      bumpMap: textures.granite.bumpMap,
      bumpScale: 0.16,
      roughness: 0.88,
    })
    out.graniteTrim = std(SURFACES.graniteTrim, {
      map: textures.granite.map,
      bumpMap: textures.granite.bumpMap,
      bumpScale: 0.1,
      roughness: 0.82,
    })
    out.deck = std(SURFACES.deck, {
      map: textures.brick.map,
      bumpMap: textures.brick.bumpMap,
      bumpScale: 0.8,
      roughness: 0.92,
    })
    out.masonry = std(SURFACES.masonry, {
      map: textures.brick.map,
      bumpMap: textures.brick.bumpMap,
      bumpScale: 0.8,
      roughness: 0.9,
    })
    // Loose bricks take their tone per brick; the grain comes from the granite bump alone
    out.brick = std(SURFACES.brick, { bumpMap: textures.granite.bumpMap, bumpScale: 0.3, roughness: 0.92 })
    // Warm ancient Tamil megalithic laterite-sandstone for the grounded heritage AVAI Monolith
    out.monolith = std('#b87c46', {
      map: textures.granite.map,
      bumpMap: textures.granite.bumpMap,
      bumpScale: 0.22,
      roughness: 0.84,
      metalness: 0.08,
    })
    // Radiant sacred weathered-gold monolith material for the AVAI standing stone inside the Bubble
    out.monolithHero = std('#b07a4e', {
      map: textures.granite.map,
      bumpMap: textures.granite.bumpMap,
      bumpScale: 0.2,
      roughness: 0.56,
      metalness: 0.28,
      emissive: new THREE.Color('#7a4d1a'),
      emissiveIntensity: 0.22,
    })
    out.plaster = std(SURFACES.plaster, {
      bumpMap: textures.granite.bumpMap,
      bumpScale: 0.04,
      roughness: 0.78,
    })
    out.paving = std(SURFACES.paving, {
      map: textures.paving.map,
      bumpMap: textures.paving.bumpMap,
      bumpScale: 0.08,
      roughness: 0.88,
    })
    out.debateMedallion = std('#ffffff', {
      map: textures.debateMedallion,
      bumpMap: textures.paving.bumpMap,
      bumpScale: 0.04,
      roughness: 0.82,
    })
    out.water = std(SURFACES.water, {
      bumpMap: textures.waterBump,
      bumpScale: 0.12,
      roughness: 0.2,
      metalness: 0.15,
    })
    out.island = std('#ffffff', {
      vertexColors: true,
      bumpMap: textures.granite.bumpMap,
      bumpScale: 0.06,
      roughness: 0.92,
    })
    out.ocean = std('#ffffff', {
      vertexColors: true,
      bumpMap: textures.waterBump,
      bumpScale: 0.15,
      roughness: 0.48,
      metalness: 0.05,
    })
    out.surf = new THREE.MeshBasicMaterial({
      color: '#f2ece0',
      transparent: true,
      opacity: 0.32,
      depthWrite: false,
    })
    out.far = new THREE.MeshBasicMaterial({ color: LOOKS.puram.far })
    out.foliage = std('#ffffff', { vertexColors: true, roughness: 0.88, side: THREE.DoubleSide })
    out.petal = std('#ffffff', {
      map: textures.petal.map,
      bumpMap: textures.petal.bumpMap,
      bumpScale: 1.2,
      // Light passes through a petal, so its shaded side still glows a little
      emissive: new THREE.Color().setScalar(PETAL_GLOW),
      emissiveMap: textures.petal.map,
      roughness: 0.56,
      side: THREE.DoubleSide,
    })
    out.tinted = std('#ffffff', { roughness: 0.9 })
    out.bronze = std('#9a7342', {
      bumpMap: textures.granite.bumpMap,
      bumpScale: 0.03,
      metalness: 0.72,
      roughness: 0.34,
    })
    out.flame = new THREE.MeshBasicMaterial({ color: '#ffd98c', toneMapped: false })
    out.glow = new THREE.MeshBasicMaterial({
      map: textures.glow,
      transparent: true,
      opacity: 0.85,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      toneMapped: false,
    })
    return out
  }, [textures])
  useEffect(() => () => Object.values(mats).forEach((m) => m.dispose()), [mats])

  const background = useRef(null)
  const fogRef = useRef(null)
  const ambient = useRef(null)
  const sun = useRef(null)
  const fillLight = useRef(null)
  const hemi = useRef(null)
  const waterBumpRef = useRef(null)
  useEffect(() => {
    waterBumpRef.current = textures.waterBump
  }, [textures])

  useFrame((_, delta) => {
    const look = lookRef.current
    if (!look) return
    background.current?.copy(look.sky)
    fogRef.current?.color.copy(look.horizon)
    mats.far.color.copy(look.far)
    for (const [key, hex] of Object.entries(SURFACES)) mats[key].color.set(hex).multiplyScalar(look.tint)
    mats.island.color.setScalar(look.tint)
    mats.ocean.color.setScalar(look.tint)
    mats.surf.color.set('#f2ece0').multiplyScalar(look.tint)
    mats.debateMedallion.color.setScalar(look.tint)
    mats.foliage.color.setScalar(look.tint)
    mats.petal.color.setScalar(look.tint)
    mats.petal.emissive.setScalar(PETAL_GLOW * look.tint * look.tint)
    mats.tinted.color.setScalar(look.tint)
    if (ambient.current) ambient.current.intensity = look.ambient
    if (hemi.current) hemi.current.intensity = look.ambient * SKYLIGHT
    if (sun.current) {
      sun.current.intensity = look.sun
      sun.current.color.copy(look.sunColor)
    }
    if (fillLight.current) {
      fillLight.current.intensity = look.fill
      fillLight.current.color.copy(look.fillColor)
    }
    if (!reducedMotion && waterBumpRef.current) {
      waterBumpRef.current.offset.set(
        (waterBumpRef.current.offset.x + delta * 0.012) % 1,
        (waterBumpRef.current.offset.y + delta * 0.008) % 1,
      )
    }
  })

  const initial = lookFor(lighting)
  const [near, far] = FOG[view === 'world' ? 'world' : 'mandapam']
  return (
    <>
      <color ref={background} attach="background" args={[initial.sky]} />
      <fog ref={fogRef} attach="fog" args={[initial.horizon, near, far]} />
      <Sky lookRef={lookRef} />
      <ambientLight ref={ambient} intensity={initial.ambient} />
      <hemisphereLight ref={hemi} args={['#eef1f2', '#8a7354', initial.ambient * SKYLIGHT]} />
      <directionalLight
        ref={sun}
        position={[190, 165, 40]}
        intensity={initial.sun}
        castShadow={detail.shadows}
        shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-66}
        shadow-camera-right={66}
        shadow-camera-top={66}
        shadow-camera-bottom={-66}
        shadow-camera-near={15}
        shadow-camera-far={520}
        shadow-bias={-0.0004}
      />
      <directionalLight ref={fillLight} position={[-120, 75, -80]} intensity={initial.fill} color={initial.fillColor} />
      <World detail={detail} mats={mats} layout={layout} kit={kit} decor={decor} lookRef={lookRef} />
      <Mandapam
        detail={detail}
        mats={mats}
        textures={textures}
        decor={decor}
        lookRef={lookRef}
        lighting={lighting}
        reducedMotion={reducedMotion}
        kit={kit}
        interactive={interactive}
        selected={selected}
        onSelectElement={handleMandapamSelect}
        onToggleLamps={onToggleLamps}
      />
      {view === 'world' && <ZoneLabels layout={layout} onSelectZone={handleSelectZone} />}
      <CameraRig
        view={view}
        focusGoal={focusGoal}
        spaceCommand={spaceCommand}
        controls={controls}
        reducedMotion={reducedMotion}
        fogRef={fogRef}
        enableKeyboard={interactive}
      />
    </>
  )
}

/**
 * @param {{
 *   mode: 'agam' | 'puram',
 *   tier?: 'high' | 'low',
 *   reducedMotion?: boolean,
 *   still?: boolean,
 *   framing?: 'compact' | 'full' | 'closeup',
 *   view?: 'mandapam' | 'interior' | 'peak' | 'gopuram' | 'world' | 'closeup',
 *   lighting?: 'day' | 'night',
 *   autoRotate?: boolean,
 *   lampOverride?: boolean | null,
 *   selected?: object | null,
 *   spaceCommand?: { type: string, seq: number } | null,
 *   onSelectElement?: (item: object) => void,
 *   onToggleLamps?: () => void,
 * }} props
 */
export default function MandapamScene({
  mode,
  lighting = mode === 'agam' ? 'night' : 'day',
  tier = 'high',
  reducedMotion = false,
  still = false,
  framing = 'compact',
  view = 'mandapam',
  autoRotate = true,
  lampOverride = null,
  selected = null,
  spaceCommand = null,
  onSelectElement,
  onToggleLamps,
}) {
  const detail = DETAIL[tier] || DETAIL.low
  const controls = useRef(null)
  const compact = framing === 'compact'
  const interactive = !compact && !still
  const activeView = compact ? 'mandapam' : view
  const frozen = reducedMotion || still
  const [start] = useState(() => viewCameraGoal(compact ? 'compact' : view).position.toArray())
  return (
    <Canvas
      dpr={detail.dpr}
      shadows={detail.shadows}
      frameloop={frozen ? 'demand' : 'always'}
      camera={{ position: start, fov: compact ? FOV.compact : FOV.full, near: 1, far: 5500 }}
      gl={{ antialias: true, toneMapping: THREE.NeutralToneMapping }}
    >
      <Scene
        lighting={lighting}
        detail={detail}
        reducedMotion={frozen}
        view={activeView}
        controls={controls}
        interactive={interactive}
        lampOverride={lampOverride}
        selected={selected}
        onSelectElement={onSelectElement}
        onToggleLamps={onToggleLamps}
        spaceCommand={spaceCommand}
      />
      <OrbitControls
        ref={controls}
        enabled={!still}
        target={DEFAULT_TARGET.toArray()}
        enablePan={interactive}
        screenSpacePanning={false}
        enableZoom={!compact && !still}
        minDistance={activeView === 'interior' ? 6 : activeView === 'closeup' || activeView === 'peak' ? 16 : 24}
        maxDistance={960}
        minPolarAngle={Math.PI * 0.08}
        maxPolarAngle={Math.PI * 0.49}
        autoRotate={!frozen && autoRotate && activeView !== 'world'}
        autoRotateSpeed={0.32}
        enableDamping={!frozen}
      />
    </Canvas>
  )
}

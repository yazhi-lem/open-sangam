/**
 * MandapamScene — the அவை மண்டபம் in WebGL: a stepped lotus podium, two rings
 * of stone pillars around an open court, and the அவை bubble floating above.
 *
 * Loaded lazily by MandapamStage, so three.js stays out of the app's first
 * paint. The plan (sizes, rings, outline) is in mandapamPlan.js; this file
 * only turns it into meshes and lights.
 *
 * `flat` (no tone mapping) keeps the sky and fog exactly the brand's Ink and
 * Cream, so the canvas has no visible edge against the page.
 *
 * அகம் and புறம் are two lightings of one building: அகம் is night stone lit
 * by a lamp (விளக்கு) on the central dais; புறம் is sandstone in daylight.
 * Switching eases between them instead of cutting.
 */
import { useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { Billboard, OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js'
import { BUBBLE, PILLAR_RINGS, PODIUM, PODIUM_TOP, lotusOutline, pillarPlacements } from './mandapamPlan'

/**
 * The two lightings. Colours follow the AVAI brand kit: Ink and Bronze for
 * அகம், Cream and Deep Bronze for புறம்; the stone tones sit between them.
 */
const LOOKS = {
  agam: {
    sky: '#0a0a0a',
    ground: '#14110d',
    stone: '#5a4c3d',
    stoneDark: '#3d3329',
    bubble: '#c49a38',
    ambient: 0.18,
    sun: 0.35,
    sunColor: '#9fb0d6',
    lamp: 14,
    mark: '/brand/avai/avai-mark-bronze.svg',
  },
  puram: {
    sky: '#f8f5ef',
    ground: '#e9dfcd',
    stone: '#d6c3a1',
    stoneDark: '#b49a76',
    bubble: '#ffffff',
    ambient: 0.75,
    sun: 2.4,
    sunColor: '#fff1d6',
    lamp: 0,
    mark: '/brand/avai/avai-mark.svg',
  },
}

const DETAIL = {
  high: { dpr: [1, 2], shadows: true, segments: 128 },
  low: { dpr: [1, 1.5], shadows: false, segments: 64 },
}

/** A lotus slab: the outline extruded upwards by `height`. */
function lotusSlab(radius, height, twist, segments) {
  const shape = new THREE.Shape()
  lotusOutline(radius, segments).forEach(([x, z], i) => (i ? shape.lineTo(x, z) : shape.moveTo(x, z)))
  shape.closePath()
  const geo = new THREE.ExtrudeGeometry(shape, {
    depth: height,
    bevelEnabled: true,
    bevelThickness: 0.03,
    bevelSize: 0.03,
    bevelSegments: 1,
    curveSegments: 4,
  })
  // Extrude runs along +z; stand it up so the slab lies flat and rises in +y.
  geo.rotateX(-Math.PI / 2)
  geo.rotateY(twist)
  return geo
}

/**
 * One pillar, built once and instanced: a moulded base, an octagonal shaft
 * with two carved bands, a capital and the corbel bracket (போதிகை) that
 * carries the beam. Height 1 here; each instance is scaled to its ring.
 */
function pillarGeometry() {
  const parts = []
  const box = (w, h, d, y) => {
    const g = new THREE.BoxGeometry(w, h, d)
    g.translate(0, y, 0)
    parts.push(g)
  }
  const shaft = (r, h, y) => {
    const g = new THREE.CylinderGeometry(r, r, h, 8)
    g.translate(0, y, 0)
    parts.push(g)
  }
  box(0.3, 0.12, 0.3, 0.06)
  box(0.24, 0.06, 0.24, 0.15)
  shaft(0.09, 0.66, 0.51)
  box(0.2, 0.1, 0.2, 0.37) // lower carved band
  box(0.2, 0.1, 0.2, 0.68) // upper carved band
  shaft(0.13, 0.05, 0.865)
  box(0.26, 0.07, 0.26, 0.92)
  box(0.48, 0.06, 0.16, 0.985) // corbel, spans along the beam
  return mergeGeometries(parts.map((g) => g.toNonIndexed()))
}

/** A flat ring of stone laid over a ring of pillars. */
function beamGeometry(radius, width, height) {
  const shape = new THREE.Shape()
  shape.absarc(0, 0, radius + width / 2, 0, Math.PI * 2, false)
  const hole = new THREE.Path()
  hole.absarc(0, 0, radius - width / 2, 0, Math.PI * 2, true)
  shape.holes.push(hole)
  const geo = new THREE.ExtrudeGeometry(shape, { depth: height, bevelEnabled: false, curveSegments: 48 })
  geo.rotateX(-Math.PI / 2)
  return geo
}

const COLOR_KEYS = ['sky', 'ground', 'stone', 'stoneDark', 'bubble', 'sunColor']
const LEVEL_KEYS = ['ambient', 'sun', 'lamp']

function makeLook(target) {
  const look = {}
  for (const key of COLOR_KEYS) look[key] = new THREE.Color(target[key])
  for (const key of LEVEL_KEYS) look[key] = target[key]
  return look
}

/**
 * Eases every mode-dependent colour and light towards the active look. The
 * live values sit in a ref that only frame and effect callbacks write.
 */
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

/** The AVAI mark as a crisp texture: the SVG drawn at 512 px, not its 88 px size. */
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

function Mandapam({ mode, detail, reducedMotion }) {
  const lookRef = useLook(mode, reducedMotion)
  const initial = LOOKS[mode] || LOOKS.puram
  const slabs = useMemo(
    () =>
      PODIUM.map((tier, i) => {
        const base = PODIUM.slice(0, i).reduce((sum, t) => sum + t.height, 0)
        const geo = lotusSlab(tier.radius, tier.height, tier.twist, detail.segments)
        geo.translate(0, base, 0)
        return geo
      }),
    [detail.segments],
  )
  const pillar = useMemo(() => pillarGeometry(), [])
  const placements = useMemo(() => pillarPlacements(), [])
  const beams = useMemo(
    () =>
      PILLAR_RINGS.map((ring) => {
        const geo = beamGeometry(ring.radius, 0.34, 0.12)
        geo.translate(0, PODIUM_TOP + ring.height, 0)
        return geo
      }),
    [],
  )

  const pillarsRef = useRef(null)
  useEffect(() => {
    const mesh = pillarsRef.current
    if (!mesh) return
    const m = new THREE.Matrix4()
    const q = new THREE.Quaternion()
    const up = new THREE.Vector3(0, 1, 0)
    placements.forEach((p, i) => {
      // Turn the corbel to run along the beam (tangent to the ring).
      q.setFromAxisAngle(up, -p.angle)
      m.compose(new THREE.Vector3(p.x, PODIUM_TOP, p.z), q, new THREE.Vector3(1, p.height, 1))
      mesh.setMatrixAt(i, m)
    })
    mesh.instanceMatrix.needsUpdate = true
  }, [placements])

  // One material per stone, shared by every mesh, so easing a colour is one write.
  const mats = useMemo(
    () => ({
      stone: new THREE.MeshStandardMaterial({ roughness: 0.88, flatShading: true }),
      dark: new THREE.MeshStandardMaterial({ roughness: 0.94, flatShading: true }),
      ground: new THREE.MeshStandardMaterial({ roughness: 1 }),
    }),
    [],
  )
  useEffect(() => () => Object.values(mats).forEach((m) => m.dispose()), [mats])
  const bubbleMat = useRef(null)
  const background = useRef(null)
  const fog = useRef(null)
  const ambient = useRef(null)
  const sun = useRef(null)
  const lamp = useRef(null)
  const flame = useRef(null)
  const bubble = useRef(null)

  useFrame(({ clock }) => {
    const look = lookRef.current
    if (!look) return
    background.current?.copy(look.sky)
    fog.current?.color.copy(look.sky)
    mats.stone.color.copy(look.stone)
    mats.dark.color.copy(look.stoneDark)
    mats.ground.color.copy(look.ground)
    if (bubbleMat.current) {
      bubbleMat.current.color.copy(look.bubble)
      bubbleMat.current.emissive.copy(look.bubble).multiplyScalar(look.lamp > 1 ? 0.18 : 0)
    }
    if (ambient.current) ambient.current.intensity = look.ambient
    if (sun.current) {
      sun.current.intensity = look.sun
      sun.current.color.copy(look.sunColor)
    }
    if (lamp.current) lamp.current.intensity = look.lamp
    if (flame.current) flame.current.visible = look.lamp > 0.5
    if (bubble.current && !reducedMotion) {
      bubble.current.position.y = BUBBLE.y + Math.sin(clock.getElapsedTime() * 0.9) * BUBBLE.bob
    }
  })

  const markSrc = (LOOKS[mode] || LOOKS.puram).mark
  const mark = useMarkTexture(markSrc)
  const cast = detail.shadows

  return (
    <>
      <color ref={background} attach="background" args={[initial.sky]} />
      <fog ref={fog} attach="fog" args={[initial.sky, 11, 24]} />
      <ambientLight ref={ambient} intensity={initial.ambient} />
      <hemisphereLight args={['#ffffff', '#6b5a44', 0.25]} />
      <directionalLight
        ref={sun}
        position={[5, 8, 3]}
        intensity={initial.sun}
        castShadow={cast}
        shadow-mapSize={[1024, 1024]}
        shadow-camera-left={-5}
        shadow-camera-right={5}
        shadow-camera-top={5}
        shadow-camera-bottom={-5}
        shadow-bias={-0.0005}
      />
      {/* The lamp on the dais: அகம்'s only warm light. */}
      <pointLight ref={lamp} position={[0, PODIUM_TOP + 0.75, 0]} color="#ffb35c" intensity={initial.lamp} distance={7} decay={1.6} />

      <mesh rotation-x={-Math.PI / 2} position-y={-0.02} receiveShadow={cast} material={mats.ground}>
        <circleGeometry args={[60, 64]} />
      </mesh>

      {/* Alternate tiers in the two stones, so the steps read as layers. */}
      {slabs.map((geo, i) => (
        <mesh
          key={i}
          geometry={geo}
          material={i % 2 ? mats.stone : mats.dark}
          castShadow={cast}
          receiveShadow={cast}
        />
      ))}

      <instancedMesh
        ref={pillarsRef}
        args={[pillar, mats.stone, placements.length]}
        castShadow={cast}
        receiveShadow={cast}
      />

      {beams.map((geo, i) => (
        <mesh key={i} geometry={geo} material={mats.dark} castShadow={cast} receiveShadow={cast} />
      ))}

      {/* The dais at the centre of the court, and its lamp. */}
      <mesh position-y={PODIUM_TOP + 0.08} material={mats.dark} castShadow={cast} receiveShadow={cast}>
        <cylinderGeometry args={[0.62, 0.7, 0.16, 8]} />
      </mesh>
      <mesh position-y={PODIUM_TOP + 0.38}>
        <cylinderGeometry args={[0.035, 0.08, 0.44, 12]} />
        <meshStandardMaterial color="#8b6844" metalness={0.6} roughness={0.4} />
      </mesh>
      <mesh ref={flame} position-y={PODIUM_TOP + 0.66}>
        <sphereGeometry args={[0.06, 12, 12]} />
        <meshBasicMaterial color="#ffcf7a" />
      </mesh>

      <group ref={bubble} position-y={BUBBLE.y}>
        <mesh renderOrder={2}>
          <sphereGeometry args={[BUBBLE.radius, 48, 32]} />
          <meshPhysicalMaterial
            ref={bubbleMat}
            color={initial.bubble}
            transparent
            opacity={0.28}
            roughness={0.08}
            metalness={0.1}
            clearcoat={1}
            clearcoatRoughness={0.05}
            depthWrite={false}
          />
        </mesh>
        {mark && (
          <Billboard>
            <mesh renderOrder={1}>
              <planeGeometry args={[0.7, 0.8]} />
              <meshBasicMaterial map={mark} transparent depthWrite={false} toneMapped={false} />
            </mesh>
          </Billboard>
        )}
      </group>
    </>
  )
}

/**
 * @param {{ mode: 'agam' | 'puram', tier?: 'high' | 'low', reducedMotion?: boolean, interactive?: boolean, framing?: 'compact' | 'full' }} props
 */
export default function MandapamScene({ mode, tier = 'high', reducedMotion = false, interactive = true, framing = 'compact' }) {
  const detail = DETAIL[tier] || DETAIL.low
  const camera = framing === 'full' ? { position: [7.2, 4.6, 7.2], fov: 40 } : { position: [6.4, 3.4, 6.4], fov: 34 }
  return (
    <Canvas
      flat
      dpr={detail.dpr}
      shadows={detail.shadows}
      frameloop={reducedMotion ? 'demand' : 'always'}
      camera={camera}
      gl={{ antialias: true, preserveDrawingBuffer: false }}
      onCreated={({ camera: cam }) => cam.lookAt(0, 1.4, 0)}
    >
      <Mandapam mode={mode} detail={detail} reducedMotion={reducedMotion} />
      <OrbitControls
        target={[0, 1.4, 0]}
        enabled={interactive}
        enablePan={false}
        enableZoom={framing === 'full'}
        minDistance={6}
        maxDistance={14}
        minPolarAngle={Math.PI * 0.18}
        maxPolarAngle={Math.PI * 0.47}
        autoRotate={!reducedMotion}
        autoRotateSpeed={0.5}
        enableDamping={!reducedMotion}
      />
    </Canvas>
  )
}

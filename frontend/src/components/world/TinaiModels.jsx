/**
 * TinaiModels — renders a zone's authored GLB models (data/tinaiModels.js)
 * inside TinaiScene3D. Each model is normalized from its bounding box so it
 * sits on the procedural terrain at the requested height, whatever units the
 * source FBX used.
 */
import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { useGLTF } from '@react-three/drei'
import * as THREE from 'three'
import { getTinaiModels } from '../../data/tinaiModels'
import { terrainHeight } from './worldGen'

function PlacedModel({ src, position, height, rotationY = 0, idle = false, terrainType }) {
  // `false` = no Draco decoder: these GLBs are uncompressed, and skipping it
  // avoids a cross-origin decoder fetch the CSP would block.
  const { scene } = useGLTF(src, false)
  const ref = useRef(null)

  const { object, scale } = useMemo(() => {
    const obj = scene.clone(true)
    const box = new THREE.Box3().setFromObject(obj)
    const size = box.getSize(new THREE.Vector3())
    const center = box.getCenter(new THREE.Vector3())
    // Re-center on x/z and drop the base to y = 0 before scaling.
    obj.position.set(-center.x, -box.min.y, -center.z)
    const wrapper = new THREE.Group()
    wrapper.add(obj)
    return { object: wrapper, scale: size.y > 0 ? height / size.y : 1 }
  }, [scene, height])

  const [x, z] = position
  const y = terrainHeight(terrainType, x, z)

  useFrame(({ clock }) => {
    if (!idle || !ref.current) return
    // Gentle breathing bob so the pet reads as alive without a rig/animation.
    ref.current.position.y = y + Math.abs(Math.sin(clock.getElapsedTime() * 1.6)) * 0.04
  })

  return (
    <group ref={ref} position={[x, y, z]} rotation={[0, rotationY, 0]} scale={scale}>
      <primitive object={object} />
    </group>
  )
}

export default function TinaiModels({ tinaiId, terrainType }) {
  const models = getTinaiModels(tinaiId)
  return models.map(({ id, ...model }) => (
    <PlacedModel key={id} terrainType={terrainType} {...model} />
  ))
}

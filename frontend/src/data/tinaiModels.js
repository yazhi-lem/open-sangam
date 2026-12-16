/**
 * tinaiModels.js — authored 3D models placed into a Tiṇai zone's diorama.
 *
 * The GLBs are converted from the yazh-unity FBX assets
 * (Assets/Models/{Environment,Character,Props}) with headless Blender and
 * served from public/models/<zone>/. Each entry is normalized at load time:
 * centered on x/z, base set on the terrain, and scaled so its height equals
 * `height` scene units (the diorama is 6 × 6 units), so source units never
 * matter. A zone with no entry simply renders the procedural scene.
 */

const base = (zone, file) => `/models/${zone}/${file}.glb`

export const TINAI_MODELS = {
  marutam: [
    // ஆலமரம் — banyan with a thinnai platform, the village gathering place
    { id: 'alamaram', src: base('marutam', 'env_marutham_alamaram'), position: [-1.55, -1.25], height: 1.5, rotationY: 0.5 },
    { id: 'cave', src: base('marutam', 'env_marutham_cave'), position: [1.85, -1.75], height: 0.95, rotationY: -0.6 },
    { id: 'steps', src: base('marutam', 'env_marutham_steps'), position: [2.25, -0.35], height: 0.3, rotationY: 0.2 },
    { id: 'ruins', src: base('marutam', 'env_marutham_ruins'), position: [1.75, 1.15], height: 0.45, rotationY: -0.3 },
    { id: 'terraces', src: base('marutam', 'env_marutham_terraces'), position: [-1.9, 1.25], height: 0.4, rotationY: 0.9 },
    { id: 'yazh-egg', src: base('marutam', 'prop_yazh_egg'), position: [0.75, 0.45], height: 0.32, rotationY: 0 },
    // The Yazh pet stands in the cleared centre the camera orbits around.
    { id: 'yazh', src: base('marutam', 'char_yazh'), position: [0, 0.15], height: 0.7, rotationY: 0, idle: true },
  ],
}

export function getTinaiModels(tinaiId) {
  return TINAI_MODELS[tinaiId] || []
}

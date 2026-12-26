/**
 * mandapamMaterials.js — deterministic procedural PBR textures for the
 * அவை மண்டபம் and ஔவை உலகம்.
 *
 * Synthesised on small offscreen canvases so the 3D world gains authentic
 * chiselled granite grain, stone bricks, veined lotus petals, carved lotus dais inlay, rippled
 * water, and warm oil-lamp glow without adding heavy image assets to the
 * web bundle or Android APK.
 *
 * Base albedo maps stay near neutral-white (luminance ~0.86–1.0) so the
 * scene's brand surface colours and அகம் / புறம் tinting remain exact.
 */
import * as THREE from 'three'
import { seeded } from '../../../../data/avaiWorld'

function makeCanvas(size) {
  const canvas = document.createElement('canvas')
  canvas.width = size
  canvas.height = size
  return [canvas, canvas.getContext('2d')]
}

function asTexture(canvas, { repeat = 1, srgb = true, wrap = THREE.RepeatWrapping } = {}) {
  const tex = new THREE.CanvasTexture(canvas)
  tex.wrapS = wrap
  tex.wrapT = wrap
  if (repeat !== 1) tex.repeat.set(repeat, repeat)
  tex.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace
  tex.anisotropy = 4
  tex.needsUpdate = true
  return tex
}

/**
 * Tileable chiselled South Indian granite (albedo + bump).
 * Subtle mineral flecking, soft horizontal ashlar courses, and micro-chisel grain.
 */
function buildGraniteMaps(size = 256) {
  const [albedoC, aCtx] = makeCanvas(size)
  const [bumpC, bCtx] = makeCanvas(size)
  const rand = seeded(4109)

  aCtx.fillStyle = '#efefef'
  aCtx.fillRect(0, 0, size, size)
  bCtx.fillStyle = '#848484'
  bCtx.fillRect(0, 0, size, size)

  // Soft stone mineral mottling (tile-wrapped across edges)
  for (let i = 0; i < 420; i++) {
    const x = rand() * size
    const y = rand() * size
    const r = 3 + rand() * 16
    const delta = (rand() - 0.5) * 26
    const av = Math.round(236 + delta * 0.75)
    const bv = Math.round(132 + delta * 1.4)
    const aCol = `rgba(${av},${Math.round(av * 0.99)},${Math.round(av * 0.96)},0.16)`
    const bCol = `rgba(${bv},${bv},${bv},0.18)`
    for (const ox of [-size, 0, size]) {
      for (const oy of [-size, 0, size]) {
        if (x + ox + r < 0 || x + ox - r > size || y + oy + r < 0 || y + oy - r > size) continue
        aCtx.fillStyle = aCol
        aCtx.beginPath()
        aCtx.arc(x + ox, y + oy, r, 0, Math.PI * 2)
        aCtx.fill()
        bCtx.fillStyle = bCol
        bCtx.beginPath()
        bCtx.arc(x + ox, y + oy, r, 0, Math.PI * 2)
        bCtx.fill()
      }
    }
  }

  // Fine granite quartz/mica speckle
  const aImg = aCtx.getImageData(0, 0, size, size)
  const bImg = bCtx.getImageData(0, 0, size, size)
  for (let p = 0; p < aImg.data.length; p += 4) {
    const n = (rand() - 0.5) * 22
    const fleck = rand() > 0.965 ? -26 : rand() > 0.97 ? 14 : 0
    const da = n * 0.6 + fleck * 0.65
    const db = n * 1.45 + fleck
    aImg.data[p] = Math.max(170, Math.min(255, aImg.data[p] + da))
    aImg.data[p + 1] = Math.max(168, Math.min(255, aImg.data[p + 1] + da))
    aImg.data[p + 2] = Math.max(162, Math.min(255, aImg.data[p + 2] + da))
    const bv = Math.max(20, Math.min(235, bImg.data[p] + db))
    bImg.data[p] = bv
    bImg.data[p + 1] = bv
    bImg.data[p + 2] = bv
  }
  aCtx.putImageData(aImg, 0, 0)
  bCtx.putImageData(bImg, 0, 0)

  // Subtle dressed-stone ashlar coursing seams
  const courses = 4
  const rowH = size / courses
  aCtx.strokeStyle = 'rgba(135,124,108,0.22)'
  aCtx.lineWidth = 1.5
  bCtx.strokeStyle = 'rgba(38,38,38,0.45)'
  bCtx.lineWidth = 2
  for (let r = 0; r < courses; r++) {
    const y = Math.round(r * rowH) + 0.5
    for (const ctx of [aCtx, bCtx]) {
      ctx.beginPath()
      ctx.moveTo(0, y)
      ctx.lineTo(size, y)
      ctx.stroke()
    }
    const cols = 3
    const colW = size / cols
    const offset = (r % 2) * (colW * 0.5)
    for (let c = 0; c < cols; c++) {
      const x = Math.round((c * colW + offset) % size) + 0.5
      for (const ctx of [aCtx, bCtx]) {
        ctx.beginPath()
        ctx.moveTo(x, y)
        ctx.lineTo(x, y + rowH)
        ctx.stroke()
      }
    }
  }

  return {
    map: asTexture(albedoC, { repeat: 0.45, srgb: true }),
    bumpMap: asTexture(bumpC, { repeat: 0.45, srgb: false }),
  }
}

/**
 * Courtyard & terrace granite flagstone paving (albedo + bump).
 */
function buildPavingMaps(size = 256) {
  const [albedoC, aCtx] = makeCanvas(size)
  const [bumpC, bCtx] = makeCanvas(size)
  const rand = seeded(7213)
  const cells = 4
  const step = size / cells

  for (let r = 0; r < cells; r++) {
    for (let c = 0; c < cells; c++) {
      const tone = Math.round(232 + (rand() - 0.5) * 18)
      const bt = Math.round(138 + (rand() - 0.5) * 20)
      aCtx.fillStyle = `rgb(${tone},${tone - 1},${tone - 4})`
      aCtx.fillRect(c * step, r * step, step, step)
      bCtx.fillStyle = `rgb(${bt},${bt},${bt})`
      bCtx.fillRect(c * step, r * step, step, step)
    }
  }

  // Fine surface texture
  const aImg = aCtx.getImageData(0, 0, size, size)
  const bImg = bCtx.getImageData(0, 0, size, size)
  for (let p = 0; p < aImg.data.length; p += 4) {
    const g = (rand() - 0.5) * 14
    aImg.data[p] = Math.max(185, Math.min(255, aImg.data[p] + g * 0.6))
    aImg.data[p + 1] = Math.max(183, Math.min(255, aImg.data[p + 1] + g * 0.6))
    aImg.data[p + 2] = Math.max(178, Math.min(255, aImg.data[p + 2] + g * 0.6))
    const bv = Math.max(30, Math.min(225, bImg.data[p] + g * 1.2))
    bImg.data[p] = bv
    bImg.data[p + 1] = bv
    bImg.data[p + 2] = bv
  }
  aCtx.putImageData(aImg, 0, 0)
  bCtx.putImageData(bImg, 0, 0)

  // Stone joint lines
  aCtx.strokeStyle = 'rgba(130,118,100,0.34)'
  aCtx.lineWidth = 2
  bCtx.strokeStyle = 'rgba(28,28,28,0.6)'
  bCtx.lineWidth = 2.5
  for (let i = 0; i <= cells; i++) {
    const k = Math.round(i * step) + 0.5
    for (const ctx of [aCtx, bCtx]) {
      ctx.beginPath()
      ctx.moveTo(0, k)
      ctx.lineTo(size, k)
      ctx.moveTo(k, 0)
      ctx.lineTo(k, size)
      ctx.stroke()
    }
  }

  return {
    map: asTexture(albedoC, { repeat: 0.25, srgb: true }),
    bumpMap: asTexture(bumpC, { repeat: 0.25, srgb: false }),
  }
}

/**
 * Carved stone 8-petal Sangam lotus & concentric ring medallion for the central
 * Debate Circle dais floor (அவை வட்டம்).
 */
function buildDebateMedallionMap(size = 512) {
  const [canvas, ctx] = makeCanvas(size)
  const cx = size / 2
  const cy = size / 2
  const R = size * 0.48
  const rand = seeded(9031)

  // Warm pale limestone/plaster base with subtle grain
  ctx.fillStyle = '#f2eadc'
  ctx.fillRect(0, 0, size, size)
  const img = ctx.getImageData(0, 0, size, size)
  for (let p = 0; p < img.data.length; p += 4) {
    const g = (rand() - 0.5) * 12
    img.data[p] = Math.max(200, Math.min(255, img.data[p] + g))
    img.data[p + 1] = Math.max(194, Math.min(255, img.data[p + 1] + g))
    img.data[p + 2] = Math.max(182, Math.min(255, img.data[p + 2] + g))
  }
  ctx.putImageData(img, 0, 0)

  // Concentric carved stone border bands
  ctx.strokeStyle = 'rgba(138,112,78,0.42)'
  for (const [frac, lw] of [
    [0.98, 5],
    [0.92, 2.5],
    [0.74, 2.2],
    [0.44, 2.2],
    [0.24, 3],
  ]) {
    ctx.lineWidth = lw
    ctx.beginPath()
    ctx.arc(cx, cy, R * frac, 0, Math.PI * 2)
    ctx.stroke()
  }

  // Subtle radial masonry slabs in outer seating ring
  ctx.strokeStyle = 'rgba(138,112,78,0.22)'
  ctx.lineWidth = 1.6
  for (let i = 0; i < 16; i++) {
    const a = (i / 16) * Math.PI * 2
    ctx.beginPath()
    ctx.moveTo(cx + Math.cos(a) * R * 0.44, cy + Math.sin(a) * R * 0.44)
    ctx.lineTo(cx + Math.cos(a) * R * 0.92, cy + Math.sin(a) * R * 0.92)
    ctx.stroke()
  }

  // Carved 8-petal inner lotus mandala around the Kutthu Vilakku pedestal
  ctx.save()
  ctx.translate(cx, cy)
  for (let tier = 0; tier < 2; tier++) {
    const petals = tier === 0 ? 8 : 16
    const inner = R * (tier === 0 ? 0.16 : 0.25)
    const outer = R * (tier === 0 ? 0.42 : 0.72)
    const rot = tier === 0 ? 0 : Math.PI / 16
    ctx.fillStyle = tier === 0 ? 'rgba(182,148,100,0.24)' : 'rgba(165,135,92,0.12)'
    ctx.strokeStyle = tier === 0 ? 'rgba(128,98,62,0.48)' : 'rgba(135,108,74,0.3)'
    ctx.lineWidth = tier === 0 ? 2.2 : 1.5
    for (let i = 0; i < petals; i++) {
      const a = rot + (i / petals) * Math.PI * 2
      ctx.save()
      ctx.rotate(a)
      ctx.beginPath()
      ctx.moveTo(inner, 0)
      ctx.quadraticCurveTo((inner + outer) * 0.52, -outer * (tier === 0 ? 0.24 : 0.13), outer, 0)
      ctx.quadraticCurveTo((inner + outer) * 0.52, outer * (tier === 0 ? 0.24 : 0.13), inner, 0)
      ctx.closePath()
      ctx.fill()
      ctx.stroke()
      ctx.restore()
    }
  }
  ctx.restore()

  return asTexture(canvas, { repeat: 1, srgb: true, wrap: THREE.ClampToEdgeWrapping })
}

/**
 * Tileable gentle water ripple bump map for Neithal shore, Marutham channel, and reflecting pools.
 */
function buildWaterBumpMap(size = 256) {
  const [canvas, ctx] = makeCanvas(size)
  const img = ctx.createImageData(size, size)
  for (let y = 0; y < size; y++) {
    const v = (y / size) * Math.PI * 2
    for (let x = 0; x < size; x++) {
      const u = (x / size) * Math.PI * 2
      const w =
        Math.sin(u * 4 + v * 2) * 0.35 +
        Math.sin(u * 2 - v * 5) * 0.28 +
        Math.cos(u * 7 + v * 6) * 0.22 +
        Math.sin(u * 11 - v * 9) * 0.15
      const val = Math.round(128 + w * 85)
      const p = (y * size + x) * 4
      img.data[p] = val
      img.data[p + 1] = val
      img.data[p + 2] = val
      img.data[p + 3] = 255
    }
  }
  ctx.putImageData(img, 0, 0)
  return asTexture(canvas, { repeat: 0.08, srgb: false })
}

/**
 * Soft radial lamp glow halo sprite for oil lamp flames and fireflies.
 */
function buildGlowTexture(size = 128) {
  const [canvas, ctx] = makeCanvas(size)
  const c = size / 2
  const grad = ctx.createRadialGradient(c, c, 0, c, c, c)
  grad.addColorStop(0, 'rgba(255,244,210,1)')
  grad.addColorStop(0.25, 'rgba(255,196,102,0.72)')
  grad.addColorStop(0.6, 'rgba(224,132,46,0.22)')
  grad.addColorStop(1, 'rgba(180,90,20,0)')
  ctx.fillStyle = grad
  ctx.fillRect(0, 0, size, size)
  return asTexture(canvas, { repeat: 1, srgb: true, wrap: THREE.ClampToEdgeWrapping })
}

/** World size of one tile of the stone-brick texture: four 1.2 m bricks by eight 0.4 m courses. */
const BRICK_TILE = [4.8, 3.2]

/**
 * Dressed stone bricks in running bond (albedo + bump), for stairs, roofs and
 * copings. Every brick has its own tone, chipped edges and a sunk joint. UVs are
 * expected in metres.
 */
function buildBrickMaps(size = 512) {
  const [albedoC, aCtx] = makeCanvas(size)
  const [bumpC, bCtx] = makeCanvas(size)
  const rand = seeded(3301)
  const cols = 4
  const rows = 8
  const w = size / cols
  const h = size / rows
  const joint = 3.2

  aCtx.fillStyle = '#8d8172'
  aCtx.fillRect(0, 0, size, size)
  bCtx.fillStyle = '#1e1e1e'
  bCtx.fillRect(0, 0, size, size)

  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const tone = 206 + rand() * 46
      const warm = rand() * 16
      const lift = 128 + rand() * 44
      const x = c * w + (r % 2) * (w / 2)
      const chips = Array.from({ length: 5 }, () => [rand(), rand() > 0.5 ? 0 : 1, 1.5 + rand() * 3.5])
      for (const ox of [0, -size]) {
        const x0 = x + ox + joint / 2
        const y0 = r * h + joint / 2
        aCtx.fillStyle = `rgb(${tone | 0},${(tone - warm * 0.45) | 0},${(tone - warm) | 0})`
        aCtx.fillRect(x0, y0, w - joint, h - joint)
        bCtx.fillStyle = `rgb(${(lift * 0.72) | 0},${(lift * 0.72) | 0},${(lift * 0.72) | 0})`
        bCtx.fillRect(x0, y0, w - joint, h - joint)
        bCtx.fillStyle = `rgb(${lift | 0},${lift | 0},${lift | 0})`
        bCtx.fillRect(x0 + 2.5, y0 + 2.5, w - joint - 5, h - joint - 5)
        // Worn edges: light along the top arris, shade along the foot
        aCtx.fillStyle = 'rgba(255,252,244,0.5)'
        aCtx.fillRect(x0, y0, w - joint, 1.6)
        aCtx.fillStyle = 'rgba(70,56,40,0.3)'
        aCtx.fillRect(x0, y0 + h - joint - 2, w - joint, 2)
        for (const [t, side, radius] of chips) {
          for (const [ctx, colour] of [[aCtx, 'rgba(112,98,82,0.55)'], [bCtx, 'rgba(48,48,48,0.8)']]) {
            ctx.fillStyle = colour
            ctx.beginPath()
            ctx.arc(x0 + t * (w - joint), y0 + side * (h - joint), radius, 0, Math.PI * 2)
            ctx.fill()
          }
        }
      }
    }
  }

  const aImg = aCtx.getImageData(0, 0, size, size)
  const bImg = bCtx.getImageData(0, 0, size, size)
  for (let p = 0; p < aImg.data.length; p += 4) {
    const g = (rand() - 0.5) * 20 + (rand() > 0.985 ? -30 : 0)
    for (let k = 0; k < 3; k++) {
      aImg.data[p + k] += g * 0.7
      bImg.data[p + k] += g
    }
  }
  aCtx.putImageData(aImg, 0, 0)
  bCtx.putImageData(bImg, 0, 0)

  const map = asTexture(albedoC)
  const bumpMap = asTexture(bumpC, { srgb: false })
  for (const tex of [map, bumpMap]) {
    tex.repeat.set(1 / BRICK_TILE[0], 1 / BRICK_TILE[1])
    tex.anisotropy = 8
  }
  return { map, bumpMap }
}

/**
 * One lotus petal (albedo + bump), laid foot at the top of the canvas and point
 * at the bottom to match the kit's glTF UVs: pale gold foot, blush body, rose
 * point and margin, with fine veins that fork on their way up.
 */
function buildPetalMaps(size = 512) {
  const [albedoC, aCtx] = makeCanvas(size)
  const [bumpC, bCtx] = makeCanvas(size)
  const rand = seeded(1441)

  const body = aCtx.createLinearGradient(0, 0, 0, size)
  body.addColorStop(0, '#dfd48e')
  body.addColorStop(0.12, '#f3e7c4')
  body.addColorStop(0.36, '#fbe6dd')
  body.addColorStop(0.62, '#f8cdcd')
  body.addColorStop(0.84, '#ec9bab')
  body.addColorStop(1, '#cf5478')
  aCtx.fillStyle = body
  aCtx.fillRect(0, 0, size, size)
  // The margins blush first
  for (const [x0, x1] of [[0, size * 0.3], [size, size * 0.7]]) {
    const edge = aCtx.createLinearGradient(x0, 0, x1, 0)
    edge.addColorStop(0, 'rgba(222,104,136,0.42)')
    edge.addColorStop(1, 'rgba(222,104,136,0)')
    aCtx.fillStyle = edge
    aCtx.fillRect(0, size * 0.18, size, size * 0.82)
  }
  bCtx.fillStyle = '#8a8a8a'
  bCtx.fillRect(0, 0, size, size)

  const vein = (x, from, to, drift, width, alpha) => {
    const wobble = (rand() - 0.5) * 8
    for (const [ctx, colour, w] of [
      [aCtx, `rgba(190,62,104,${alpha})`, width],
      [bCtx, 'rgba(30,30,30,0.7)', width * 1.5],
    ]) {
      ctx.strokeStyle = colour
      ctx.lineWidth = w
      ctx.beginPath()
      ctx.moveTo(x, from * size)
      ctx.bezierCurveTo(x + wobble, size * (from + (to - from) * 0.35), x + drift - wobble, size * (from + (to - from) * 0.7), x + drift, to * size)
      ctx.stroke()
    }
  }
  const main = 13
  for (let i = 0; i < main; i++) {
    const t = i / (main - 1) - 0.5
    const x = size * (0.5 + t * 0.94)
    vein(x, 0.02, 1, 0, 2.6 - Math.abs(t) * 1.6, 0.34)
    for (const side of [-1, 1]) {
      const start = 0.24 + rand() * 0.3
      vein(x, start, Math.min(1, start + 0.36 + rand() * 0.22), side * size * 0.035, 1.1, 0.24)
    }
  }
  vein(size / 2, 0, 1, 0, 5, 0.26)

  return { map: asTexture(albedoC, { wrap: THREE.ClampToEdgeWrapping }), bumpMap: asTexture(bumpC, { srgb: false, wrap: THREE.ClampToEdgeWrapping }) }
}

/** Create the full procedural texture bundle and return a disposer. */
export function createMandapamTextures() {
  const granite = buildGraniteMaps(256)
  const paving = buildPavingMaps(256)
  const debateMedallion = buildDebateMedallionMap(512)
  const waterBump = buildWaterBumpMap(256)
  const glow = buildGlowTexture(128)
  const brick = buildBrickMaps(512)
  const petal = buildPetalMaps(512)

  const all = [granite.map, granite.bumpMap, paving.map, paving.bumpMap, debateMedallion, waterBump, glow, brick.map, brick.bumpMap, petal.map, petal.bumpMap]

  return {
    granite,
    paving,
    debateMedallion,
    waterBump,
    glow,
    brick,
    petal,
    dispose() {
      for (const tex of all) tex.dispose()
    },
  }
}

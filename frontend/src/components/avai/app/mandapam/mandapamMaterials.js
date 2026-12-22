/**
 * mandapamMaterials.js — deterministic procedural PBR textures for the
 * அவை மண்டபம் and ஔவை உலகம்.
 *
 * Synthesised on small offscreen canvases so the 3D world gains authentic
 * chiselled granite grain, ashlar stonework, carved lotus dais inlay, rippled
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

/**
 * Tileable South Indian carved granite ornamental Jali lattice mesh (perforated
 * arithmetic diamond + 8-petal rosette stone screen) for straight Mandapam
 * parapets and clerestory balustrades. Transparent cutouts let daylight and
 * nocturnal Kutthu Vilakku lamplight shine directly through the stonework.
 */
function buildOrnamentalJaliMesh(size = 256) {
  const [canvas, ctx] = makeCanvas(size)
  ctx.clearRect(0, 0, size, size)

  const stone = '#d8c5a4'
  const shade = '#8c7250'
  const highlight = '#efe2c8'

  // Solid top & bottom carved rail borders
  ctx.fillStyle = stone
  ctx.fillRect(0, 0, size, size * 0.11)
  ctx.fillRect(0, size * 0.89, size, size * 0.11)
  ctx.fillStyle = highlight
  ctx.fillRect(0, size * 0.02, size, size * 0.03)
  ctx.fillRect(0, size * 0.91, size, size * 0.03)
  ctx.fillStyle = shade
  ctx.fillRect(0, size * 0.1, size, size * 0.025)
  ctx.fillRect(0, size * 0.875, size, size * 0.025)

  // Arithmetic repeating diagonal diamond trellis + vertical carved mullions (2×2 cells per tile)
  const cells = 2
  const cw = size / cells
  const topY = size * 0.11
  const botY = size * 0.89
  const midY = (topY + botY) * 0.5
  const h = botY - topY

  ctx.lineCap = 'square'
  ctx.lineJoin = 'miter'

  for (let i = 0; i < cells; i++) {
    const x0 = i * cw
    const xm = x0 + cw * 0.5
    const x1 = x0 + cw

    // Outer shadow stroke for carved relief depth
    ctx.strokeStyle = shade
    ctx.lineWidth = size * 0.052
    ctx.beginPath()
    // Vertical carved mullion posts
    ctx.moveTo(x0, topY)
    ctx.lineTo(x0, botY)
    // Primary arithmetic diamond
    ctx.moveTo(xm, topY)
    ctx.lineTo(x1, midY)
    ctx.lineTo(xm, botY)
    ctx.lineTo(x0, midY)
    ctx.closePath()
    // Inner cross lattice
    ctx.moveTo(x0, topY)
    ctx.lineTo(x1, botY)
    ctx.moveTo(x1, topY)
    ctx.lineTo(x0, botY)
    ctx.stroke()

    // Main sunlit stone bevel stroke
    ctx.strokeStyle = stone
    ctx.lineWidth = size * 0.036
    ctx.stroke()

    // Crisp highlight ridge
    ctx.strokeStyle = highlight
    ctx.lineWidth = size * 0.012
    ctx.stroke()

    // Central carved lotus rosette boss at the arithmetic center of each mesh bay
    ctx.fillStyle = shade
    ctx.beginPath()
    ctx.arc(xm, midY, h * 0.15, 0, Math.PI * 2)
    ctx.fill()
    ctx.fillStyle = stone
    ctx.beginPath()
    ctx.arc(xm, midY, h * 0.125, 0, Math.PI * 2)
    ctx.fill()
    ctx.fillStyle = highlight
    ctx.beginPath()
    ctx.arc(xm, midY, h * 0.055, 0, Math.PI * 2)
    ctx.fill()
  }

  return asTexture(canvas, { repeat: 1, srgb: true })
}

/** Create the full procedural texture bundle and return a disposer. */
export function createMandapamTextures() {
  const granite = buildGraniteMaps(256)
  const paving = buildPavingMaps(256)
  const debateMedallion = buildDebateMedallionMap(512)
  const waterBump = buildWaterBumpMap(256)
  const glow = buildGlowTexture(128)
  const jaliMesh = buildOrnamentalJaliMesh(256)

  const all = [granite.map, granite.bumpMap, paving.map, paving.bumpMap, debateMedallion, waterBump, glow, jaliMesh]

  return {
    granite,
    paving,
    debateMedallion,
    waterBump,
    glow,
    jaliMesh,
    dispose() {
      for (const tex of all) tex.dispose()
    },
  }
}

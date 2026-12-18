/**
 * olaiSuvadiImage.js — draw an ஓலைச் சுவடி (olaiSuvadi.js) as one PNG.
 *
 * The leaves are stacked between two wooden boards and strung on a cord
 * through two holes, the way a bundle of palm leaves is kept. Everything is
 * drawn on a canvas in the browser: no server, no network, nothing to install,
 * so the image can be made offline from a journal entry.
 *
 * Colours are the AVAI brand kit's (components/avai/app/avai.css), in solid
 * fills only, as the kit asks: the leaf is Cream-sand, its edge Antique, the
 * ink and the boards Deep Bronze. The browser shapes the Tamil text; this file
 * only wraps it at spaces (wrapLines) and never letter-spaces it.
 */
import { wrapLines } from './olaiSuvadi.js'

const W = 1400
const SIDE = 60 // gap between the image edge and a leaf
const HOLE_IN = 120 // hole centre, from the leaf end
const TEXT_IN = 190 // text starts this far in from the leaf end, clear of the hole
const PAD_Y = 34
const GAP = 16
const BOARD_H = 70

const FONT_FAMILY = "'Noto Serif Tamil', 'Noto Sans Tamil', serif"
const STYLE = {
  title: { size: 44, weight: 700 },
  topic: { size: 34, weight: 600, line: 52 },
  meta: { size: 24, weight: 400, line: 38 },
  heading: { size: 30, weight: 700, line: 48 },
  body: { size: 28, weight: 400, line: 46 },
  small: { size: 22, weight: 400, line: 36 },
}

// The same values as the --av-olai-* tokens in avai.css.
const COLOUR = {
  ground: '#0a0a0a',
  board: '#5c422d',
  boardLine: '#3d2c1e',
  leaf: '#eadfcb',
  edge: '#8b6844',
  ink: '#3d2c1e',
  inkSoft: '#5c422d',
  muted: '#5b4e40',
  cord: '#8f2a1d',
}

const font = ({ size, weight }) => `${weight} ${size}px ${FONT_FAMILY}`

/** Wait for the Tamil faces the canvas needs; a missing font falls back, it never blocks. */
export async function loadSuvadiFonts(doc = globalThis.document) {
  if (!doc?.fonts?.load) return
  const faces = new Set(Object.values(STYLE).map(font))
  await Promise.all([...faces].map((f) => doc.fonts.load(f, 'அவை').catch(() => null)))
}

/** Lines for one leaf, each `{ text, style, align }`, measured with `ctx`. */
function leafLines(ctx, leaf, width) {
  const lines = []
  const add = (text, style, align = 'left') => {
    ctx.font = font(style)
    for (const t of wrapLines(text, width, (s) => ctx.measureText(s).width)) lines.push({ text: t, style, align })
  }
  if (leaf.kind === 'title') {
    if (leaf.heading) lines.push({ text: leaf.heading, style: { ...STYLE.title, line: 62 }, align: 'center' })
    add(leaf.text, STYLE.topic, 'center')
    const meta = [leaf.date, (leaf.council || []).join(' · ')].filter(Boolean).join('  ·  ')
    if (meta) add(meta, STYLE.meta, 'center')
    return lines
  }
  if (leaf.kind === 'colophon') {
    if (leaf.heading) add(leaf.heading, { ...STYLE.heading, size: 26, line: 42 }, 'center')
    add(leaf.text, STYLE.small, 'center')
    return lines
  }
  if (leaf.heading) add(leaf.heading, STYLE.heading)
  if (leaf.kind === 'verses') add((leaf.verses || []).join('  ·  '), STYLE.body)
  else add(leaf.text, leaf.muted ? { ...STYLE.body, muted: true } : STYLE.body)
  return lines
}

function roundedLeaf(ctx, x, y, w, h) {
  const r = Math.min(h / 2, 46)
  ctx.beginPath()
  ctx.moveTo(x + r, y)
  ctx.lineTo(x + w - r, y)
  ctx.quadraticCurveTo(x + w, y, x + w, y + h / 2)
  ctx.quadraticCurveTo(x + w, y + h, x + w - r, y + h)
  ctx.lineTo(x + r, y + h)
  ctx.quadraticCurveTo(x, y + h, x, y + h / 2)
  ctx.quadraticCurveTo(x, y, x + r, y)
  ctx.closePath()
}

function board(ctx, y) {
  roundedLeaf(ctx, SIDE - 14, y, W - 2 * (SIDE - 14), BOARD_H)
  ctx.fillStyle = COLOUR.board
  ctx.fill()
  ctx.strokeStyle = COLOUR.boardLine
  ctx.lineWidth = 3
  ctx.stroke()
}

function drawLeaf(ctx, leaf, y, h, lines) {
  const x = SIDE
  const w = W - 2 * SIDE
  roundedLeaf(ctx, x, y, w, h)
  ctx.fillStyle = COLOUR.leaf
  ctx.fill()
  ctx.strokeStyle = COLOUR.edge
  ctx.lineWidth = 2
  ctx.stroke()

  // Two holes, with the cord showing through.
  for (const hx of [x + HOLE_IN, x + w - HOLE_IN]) {
    ctx.beginPath()
    ctx.arc(hx, y + h / 2, 11, 0, Math.PI * 2)
    ctx.fillStyle = COLOUR.cord
    ctx.fill()
    ctx.strokeStyle = COLOUR.edge
    ctx.lineWidth = 2
    ctx.stroke()
  }

  // The leaf number, in the left margin.
  ctx.fillStyle = COLOUR.inkSoft
  ctx.font = font({ size: 24, weight: 600 })
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  ctx.fillText(leaf.numeral, x + HOLE_IN / 2 - 6, y + h / 2)

  // The text, in the ink a stylus leaves once the groove is blackened.
  const left = x + TEXT_IN
  const right = x + w - TEXT_IN
  const total = lines.reduce((sum, l) => sum + l.style.line, 0)
  let ly = y + (h - total) / 2
  ctx.textBaseline = 'middle'
  for (const line of lines) {
    const cy = ly + line.style.line / 2
    const tx = line.align === 'center' ? (left + right) / 2 : left
    ctx.textAlign = line.align === 'center' ? 'center' : 'left'
    ctx.font = font(line.style)
    ctx.fillStyle = line.style.muted ? COLOUR.muted : COLOUR.ink
    ctx.fillText(line.text, tx, cy)
    ly += line.style.line
  }
}

/** Draw the whole சுவடி on a new canvas and return it. */
export function drawSuvadi(suvadi, doc = globalThis.document) {
  const canvas = doc.createElement('canvas')
  const ctx = canvas.getContext('2d')
  const textWidth = W - 2 * SIDE - 2 * TEXT_IN
  const laid = suvadi.leaves.map((leaf) => {
    const lines = leafLines(ctx, leaf, textWidth)
    const body = lines.reduce((sum, l) => sum + l.style.line, 0)
    return { leaf, lines, h: Math.max(140, body + 2 * PAD_Y) }
  })
  const H = 2 * (40 + BOARD_H + GAP) + laid.reduce((sum, l) => sum + l.h + GAP, 0) - GAP
  canvas.width = W
  canvas.height = Math.ceil(H)

  ctx.fillStyle = COLOUR.ground
  ctx.fillRect(0, 0, W, H)
  // The cord runs behind the leaves, through both holes, board to board.
  ctx.strokeStyle = COLOUR.cord
  ctx.lineWidth = 6
  for (const cx of [SIDE + HOLE_IN, W - SIDE - HOLE_IN]) {
    ctx.beginPath()
    ctx.moveTo(cx, 40 + BOARD_H / 2)
    ctx.lineTo(cx, H - 40 - BOARD_H / 2)
    ctx.stroke()
  }

  board(ctx, 40)
  let y = 40 + BOARD_H + GAP
  for (const { leaf, lines, h } of laid) {
    drawLeaf(ctx, leaf, y, h, lines)
    y += h + GAP
  }
  board(ctx, y)
  return canvas
}

/** The சுவடி as a PNG blob, fonts loaded first. */
export async function suvadiBlob(suvadi, doc = globalThis.document) {
  await loadSuvadiFonts(doc)
  const canvas = drawSuvadi(suvadi, doc)
  return new Promise((resolve) => canvas.toBlob((blob) => resolve(blob), 'image/png'))
}

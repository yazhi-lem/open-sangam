/**
 * olaiSuvadi.js — the ஓலைச் சுவடி a reader takes away when an அவை closes.
 *
 * A finished discussion (or an ask session) from the journal becomes a bundle
 * of palm leaves: a title leaf, each pulavar's last accepted word, நக்கீரர்'s
 * summing-up, the verses cited, and a closing leaf that says how the text was
 * made. Long text runs on over several leaves, as it would on a real சுவடி,
 * and every leaf carries its number in Tamil numerals.
 *
 * Pure functions with no DOM, so they run under `node --test`. The words come
 * in through `labels`, so the copy stays in avaiCouncil.js; the HTML view
 * (components/avai/app/OlaiSuvadi.jsx) and the image (olaiSuvadiImage.js)
 * both draw the same leaves.
 */

/** About four lines of a leaf. A longer passage runs on to the next leaf. */
export const LEAF_BUDGET = 260

const TAMIL_DIGITS = ['௦', '௧', '௨', '௩', '௪', '௫', '௬', '௭', '௮', '௯']
const TAMIL_TEN = '௰'
const TAMIL_HUNDRED = '௱'

/**
 * A leaf number in Tamil numerals, the way a சுவடி counts its ஏடுகள்:
 * 1 → ௧, 10 → ௰, 12 → ௰௨, 20 → ௨௰, 100 → ௱. Up to 999.
 */
export function tamilNumeral(n) {
  const value = Math.trunc(Number(n))
  if (!Number.isFinite(value) || value < 1 || value > 999) return String(n)
  const hundreds = Math.floor(value / 100)
  const tens = Math.floor((value % 100) / 10)
  const ones = value % 10
  let out = ''
  if (hundreds) out += (hundreds > 1 ? TAMIL_DIGITS[hundreds] : '') + TAMIL_HUNDRED
  if (tens) out += (tens > 1 ? TAMIL_DIGITS[tens] : '') + TAMIL_TEN
  if (ones) out += TAMIL_DIGITS[ones]
  return out
}

/** Markdown from a model answer, as plain text a leaf can carry. */
export function plainText(markdown) {
  return String(markdown || '')
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/!\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/\[([^\]]+)\]\([^)]*\)/g, '$1')
    .replace(/\[\^?\d+\]/g, '')
    .replace(/^\s{0,3}(#{1,6}|>|[-*+]|\d+[.)])\s+/gm, '')
    .replace(/(\*\*|__|\*|_|`|~~)/g, '')
    .replace(/\s+/g, ' ')
    .trim()
}

/**
 * Split text into pieces of at most `budget` characters, at a sentence end
 * where one fits, else at a space. A single word longer than the budget is
 * cut, so no piece ever overflows.
 */
export function splitIntoLeaves(text, budget = LEAF_BUDGET) {
  const clean = String(text || '').replace(/\s+/g, ' ').trim()
  if (!clean) return []
  const out = []
  let rest = clean
  while (rest.length > budget) {
    const window = rest.slice(0, budget + 1)
    let cut = -1
    for (const m of window.matchAll(/[.?!।;](?=\s)/g)) cut = m.index + 1
    if (cut < budget * 0.4) cut = window.lastIndexOf(' ')
    if (cut <= 0) cut = budget
    out.push(rest.slice(0, cut).trim())
    rest = rest.slice(cut).trim()
  }
  if (rest) out.push(rest)
  return out
}

/** dd.mm.yyyy, the date form the app already uses. */
export function leafDate(iso) {
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return ''
  const pad = (n) => String(n).padStart(2, '0')
  return `${pad(d.getDate())}.${pad(d.getMonth() + 1)}.${d.getFullYear()}`
}

function turnText(turn) {
  return turn?.answer?.answer_text_ta || turn?.answer?.answer_text || ''
}

/** Each discussant's last accepted turn, in the order they sat. */
function lastWords(discussion) {
  const order = [...(discussion.participants || [])]
  for (const t of discussion.turns || []) if (!order.includes(t.pulavar)) order.push(t.pulavar)
  return order.map((pulavar) => {
    const spoken = (discussion.turns || []).filter((t) => t.pulavar === pulavar && t.accepted && turnText(t))
    const last = spoken[spoken.length - 1]
    const cited = new Set()
    for (const t of spoken) for (const v of t.cited_verse_ids || []) cited.add(v)
    return { pulavar, text: last ? plainText(turnText(last)) : '', cited: [...cited] }
  })
}

/**
 * The leaves of one journal entry, numbered from 1.
 *
 * `names` maps a pulavar id to the name to print, `verseLabel` turns a verse id
 * into its Tamil name, and `labels` carries the words (COPY.suvadi plus the
 * stage labels). Each leaf is `{ n, numeral, kind, heading, text, verses }`;
 * `heading` is set on the first leaf of a passage only, `verses` on the leaf
 * that lists citations.
 */
export function buildSuvadi(entry, { names = {}, verseLabel = (id) => id, labels = {} } = {}) {
  if (!entry) return null
  const name = (id) => names[id] || id
  const raw = []
  const passage = (kind, heading, text, extra = {}) => {
    const pieces = splitIntoLeaves(text)
    pieces.forEach((piece, i) => raw.push({ kind, heading: i === 0 ? heading : '', text: piece, ...extra }))
  }

  const date = leafDate(entry.createdAt)
  const council = []
  let verseIds

  if (entry.kind === 'discuss') {
    const d = entry.discussion || {}
    council.push(d.convener || 'nakkirar', ...(d.participants || []))
    verseIds = d.cited_verse_ids || []
    for (const word of lastWords(d)) {
      passage('poet', name(word.pulavar), word.text || labels.silent || '—', {
        pulavar: word.pulavar,
        muted: !word.text,
      })
    }
    const summary = d.summary && d.summary.accepted !== false ? plainText(turnText(d.summary)) : ''
    if (summary) passage('summary', labels.summary || '', summary, { pulavar: d.summary.pulavar || 'nakkirar' })
  } else {
    const seen = new Set()
    for (const turn of entry.turns || []) {
      if (turn.pulavar && !council.includes(turn.pulavar)) council.push(turn.pulavar)
      for (const c of turn.citations || []) seen.add(c.verse_id)
      passage('question', labels.question || '', plainText(turn.question))
      passage('poet', name(turn.pulavar), plainText(turn.answer) || labels.silent || '—', {
        pulavar: turn.pulavar,
        muted: turn.abstained || !turn.answer,
      })
    }
    verseIds = [...seen]
  }

  const title = {
    kind: 'title',
    heading: labels.title || '',
    text: entry.topic || '',
    date,
    council: council.map(name),
  }
  const leaves = [title, ...raw]
  if (verseIds.length) {
    const verseNames = verseIds.map((id) => verseLabel(id))
    // Verse names are short; one leaf holds about a dozen.
    for (let i = 0; i < verseNames.length; i += 12) {
      leaves.push({ kind: 'verses', heading: i === 0 ? labels.verses || '' : '', text: '', verses: verseNames.slice(i, i + 12) })
    }
  }
  leaves.push({ kind: 'colophon', heading: labels.maker || '', text: labels.colophon || '' })

  return {
    topic: entry.topic || '',
    date,
    id: entry.id,
    leaves: leaves.map((leaf, i) => ({ ...leaf, n: i + 1, numeral: tamilNumeral(i + 1) })),
  }
}

/**
 * Greedy word wrap for a canvas: `measure(text)` returns the drawn width.
 * Tamil breaks at spaces only, never inside a word's letters.
 */
export function wrapLines(text, maxWidth, measure) {
  const words = String(text || '').split(/\s+/).filter(Boolean)
  const lines = []
  let line = ''
  for (const word of words) {
    const next = line ? `${line} ${word}` : word
    if (!line || measure(next) <= maxWidth) line = next
    else {
      lines.push(line)
      line = word
    }
  }
  if (line) lines.push(line)
  return lines
}

/** A file name for the saved image: ascii only, so every phone keeps it. */
export function suvadiFileName(suvadi) {
  const stamp = String(suvadi?.id || '').replace(/[^a-z0-9-]/gi, '').slice(0, 40)
  return `olai-suvadi${stamp ? `-${stamp}` : ''}.png`
}

/**
 * avaiJournal.js — the reader's own list of அவை sessions, kept on this device.
 *
 * The backend keeps the durable research record for an /avai/ask session
 * (GET /avai/records/{session_id}, open-sangam#180). A discussion from
 * POST /avai/discuss has no record on the server yet, and a reader needs a
 * list of what they did either way, so every ask session and every discussion
 * is written here too. The server record, when it exists, wins for an ask
 * session; this copy is the fallback and the index.
 *
 * Pure functions over a Storage-like object (getItem/setItem), so they run
 * under `node --test` with a fake store.
 */

export const JOURNAL_KEY = 'open_sangam_avai_journal_v1'
export const JOURNAL_LIMIT = 60

function read(storage) {
  try {
    const raw = storage?.getItem(JOURNAL_KEY)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed.filter((e) => e && e.id && e.kind) : []
  } catch {
    return []
  }
}

function write(storage, entries) {
  try {
    storage?.setItem(JOURNAL_KEY, JSON.stringify(entries.slice(0, JOURNAL_LIMIT)))
  } catch {
    // A full or blocked store must never break the conversation.
  }
}

/** Newest first. */
export function listEntries(storage) {
  return read(storage).sort((a, b) => String(b.updatedAt).localeCompare(String(a.updatedAt)))
}

export function getEntry(storage, id) {
  return read(storage).find((e) => e.id === id) || null
}

export function removeEntry(storage, id) {
  write(
    storage,
    read(storage).filter((e) => e.id !== id),
  )
}

function citationsOf(response) {
  return (response?.citations || [])
    .map((c) => ({ verse_id: c.verse_id || c.source_id || '', quote: c.quote || '' }))
    .filter((c) => c.verse_id)
}

/**
 * Append one answered /avai/ask turn to its session's entry (creating it on
 * the first turn). Offline and error replies are not research and are skipped.
 */
export function recordAskTurn(storage, { sessionId, poet, question, response, now = new Date() }) {
  if (!sessionId || !question || !response || response.isFallback) return null
  const entries = read(storage)
  const stamp = now.toISOString()
  const turn = {
    question,
    answer: response.response_text || '',
    pulavar: response.pulavar || poet || '',
    abstained: Boolean(response.is_abstained),
    citations: citationsOf(response),
  }
  let entry = entries.find((e) => e.id === sessionId)
  if (entry) {
    entry.turns = [...(entry.turns || []), turn]
    entry.updatedAt = stamp
  } else {
    entry = { kind: 'ask', id: sessionId, poet, topic: question, createdAt: stamp, updatedAt: stamp, turns: [turn] }
    entries.unshift(entry)
  }
  write(storage, entries)
  return entry
}

/** Save a finished discussion (the DiscussResponse body) and return its entry. */
export function recordDiscussion(storage, { topic, result, now = new Date() }) {
  if (!result?.discussion) return null
  const stamp = now.toISOString()
  const id = `avai-${stamp.replace(/[^0-9]/g, '').slice(0, 14)}-${Math.random().toString(36).slice(2, 6)}`
  const entry = {
    kind: 'discuss',
    id,
    topic: result.discussion.topic || topic,
    createdAt: stamp,
    updatedAt: stamp,
    discussion: result.discussion,
    metadata: result.metadata || null,
  }
  write(storage, [entry, ...read(storage)])
  return entry
}

/** Every verse id an entry cites, first-cited order, no repeats. */
export function entryVerseIds(entry) {
  if (!entry) return []
  if (entry.kind === 'discuss') return entry.discussion?.cited_verse_ids || []
  const seen = new Set()
  for (const turn of entry.turns || []) {
    for (const c of turn.citations || []) seen.add(c.verse_id)
  }
  return [...seen]
}

/** Number of spoken turns (a discussion's summary counts as one). */
export function entryTurnCount(entry) {
  if (!entry) return 0
  if (entry.kind === 'discuss') return (entry.discussion?.turns || []).length + (entry.discussion?.summary ? 1 : 0)
  return (entry.turns || []).length
}

function turnText(turn) {
  return turn?.answer?.answer_text_ta || turn?.answer?.answer_text || ''
}

/**
 * Markdown for a journal entry. `names` maps a pulavar id to the name to print
 * and `labels` gives the stage and section headings, so the words stay in
 * avaiCouncil.js.
 */
export function entryToMarkdown(entry, { names = {}, stages = {}, labels = {} } = {}) {
  if (!entry) return ''
  const name = (id) => names[id] || id
  const lines = [`# ${entry.topic}`, '', `_${entry.createdAt}_`, '']
  if (entry.kind === 'discuss') {
    const d = entry.discussion || {}
    for (const turn of [...(d.turns || []), ...(d.summary ? [d.summary] : [])]) {
      lines.push(`## ${name(turn.pulavar)} · ${stages[turn.stage] || turn.stage}`, '')
      lines.push(turnText(turn) || '—', '')
      if (turn.cited_verse_ids?.length) lines.push(`${labels.cited || 'சான்றுகள்'}: ${turn.cited_verse_ids.join(', ')}`, '')
    }
  } else {
    for (const turn of entry.turns || []) {
      lines.push(`## ${labels.question || 'வினா'}`, '', turn.question, '')
      lines.push(`## ${name(turn.pulavar)}`, '', turn.answer || '—', '')
      if (turn.citations?.length) {
        lines.push(`${labels.cited || 'சான்றுகள்'}: ${turn.citations.map((c) => c.verse_id).join(', ')}`, '')
      }
    }
  }
  return `${lines.join('\n').trim()}\n`
}

import test from 'node:test'
import assert from 'node:assert/strict'
import { COPY, COUNCIL, REJECTION_LABELS, STAGE_LABELS, TOPIC_GROUPS, verseLabel, verseLink } from './avaiCouncil.js'

function strings(value, out = []) {
  if (typeof value === 'string') out.push(value)
  else if (typeof value === 'function') out.push(String(value(1, 3)))
  else if (Array.isArray(value)) value.forEach((v) => strings(v, out))
  else if (value && typeof value === 'object') Object.values(value).forEach((v) => strings(v, out))
  return out
}

test('the app speaks Tamil only: no Latin letters in visible text', () => {
  const visible = [
    ...strings(COPY),
    ...Object.values(COUNCIL).flatMap((m) => [m.name, m.role, m.letter]),
    ...TOPIC_GROUPS.flatMap((g) => [g.title, g.hint, ...g.topics.map((t) => t.text)]),
    ...strings(STAGE_LABELS),
    ...strings(REJECTION_LABELS),
  ]
  // File-format extensions in brackets, such as (.md), are the one exception.
  const offenders = visible.filter((s) => /[A-Za-z]/.test(s.replace(/\(\.[a-z]+\)/g, '')))
  assert.deepEqual(offenders, [])
})

test('every topic names a poet of the council', () => {
  for (const g of TOPIC_GROUPS) for (const t of g.topics) assert.ok(COUNCIL[t.poet], t.text)
})

test('verse ids read as Tamil work names and link to the reader', () => {
  // Real corpus ids are zero-padded; the reader matches the unpadded number.
  assert.equal(verseLabel('kurunthokai_040'), 'குறுந்தொகை 40')
  assert.equal(verseLink('kurunthokai_040'), '/book/kurunthokai/40')
  assert.equal(verseLink('natrinai_001'), '/book/natrinai/1')
  assert.equal(verseLink('mullaippattu_01'), '/book/mullaippattu/1')
  assert.equal(verseLink('purananooru_100'), '/book/purananooru/100')
  assert.equal(verseLabel('natrinai:1'), 'நற்றிணை 1')
  // An unknown work keeps its id rather than a guessed name.
  assert.equal(verseLabel('unknown_work_3'), 'unknown_work_3')
})

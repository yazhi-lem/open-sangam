import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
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

/** The reader's own section matcher, copied verbatim from components/reader/Reader.jsx. */
function indexOfSection(list, sectionId) {
  if (!sectionId) return -1
  return list.findIndex((s) => String(s.number || s.sectionNumber || s.id) === String(sectionId))
}

function corpus(work) {
  return JSON.parse(readFileSync(new URL(`../../../data/texts/${work}/${work}.json`, import.meta.url), 'utf8'))
}

/** Verse ids exactly as the backend cites them: zero-padded, from real corpus files. */
const REAL_IDS = ['natrinai_001', 'kurunthokai_040', 'purananooru_001', 'mullaippattu_01']

test('a cited verse id links to a section the reader actually finds', () => {
  for (const id of REAL_IDS) {
    const link = verseLink(id)
    const [work, sectionId] = link.split('/').slice(2)
    assert.ok(work && sectionId, `${id} produced no section link: ${link}`)
    // The corpus pads its ids (natrinai_001) while the reader matches the
    // unpadded section number (1), so a padded link opens verse 1 instead.
    assert.match(sectionId, /^[1-9]\d*$/, `${id} -> ${link}: keep the section number unpadded`)
    assert.ok(indexOfSection(corpus(work), sectionId) >= 0, `${id} -> ${link}: the reader finds no such section`)
  }
})

test('verse ids read as Tamil work names and link to the reader', () => {
  assert.equal(verseLabel('kurunthokai_040'), 'குறுந்தொகை 40')
  assert.equal(verseLabel('natrinai_001'), 'நற்றிணை 1')
  assert.equal(verseLabel('mullaippattu_01'), 'முல்லைப்பாட்டு 1')
  assert.equal(verseLink('kurunthokai_040'), '/book/kurunthokai/40')
  assert.equal(verseLink('natrinai_001'), '/book/natrinai/1')
  assert.equal(verseLink('mullaippattu_01'), '/book/mullaippattu/1')
  assert.equal(verseLink('purananooru_001'), '/book/purananooru/1')
  // A colon-separated id from an older turn still resolves.
  assert.equal(verseLink('natrinai:1'), '/book/natrinai/1')
  // An unknown work keeps its id rather than a guessed name.
  assert.equal(verseLabel('unknown_work_3'), 'unknown_work_3')
})

test('one verse-link builder: the floating council reuses verseLink', () => {
  const source = readFileSync(new URL('../components/avai/FloatingAvai.jsx', import.meta.url), 'utf8')
  assert.ok(source.includes("from '../../data/avaiCouncil'"), 'FloatingAvai should import its labels from avaiCouncil')
  assert.ok(!/function\s+getVerseLink/.test(source), 'FloatingAvai keeps a second verse-link builder')
})

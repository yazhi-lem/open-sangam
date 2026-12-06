import test from 'node:test'
import assert from 'node:assert/strict'
import {
  JOURNAL_KEY,
  entryToMarkdown,
  entryTurnCount,
  entryVerseIds,
  getEntry,
  listEntries,
  recordAskTurn,
  recordDiscussion,
  removeEntry,
} from './avaiJournal.js'

function fakeStorage(initial = {}) {
  const data = { ...initial }
  return {
    getItem: (k) => (k in data ? data[k] : null),
    setItem: (k, v) => {
      data[k] = String(v)
    },
    data,
  }
}

const answer = {
  session_id: 's1',
  pulavar: 'kapilar',
  response_text: 'குறிஞ்சி நிலம்…',
  citations: [{ verse_id: 'kurunthokai_40', quote: 'செம்புலப் பெயல்நீர்' }],
}

test('an ask session collects its turns under one entry', () => {
  const s = fakeStorage()
  recordAskTurn(s, { sessionId: 's1', poet: 'kapilar', question: 'முதல் வினா', response: answer, now: new Date('2026-12-06T10:00:00Z') })
  recordAskTurn(s, {
    sessionId: 's1',
    poet: 'kapilar',
    question: 'இரண்டாம் வினா',
    response: { ...answer, citations: [{ verse_id: 'natrinai_1' }, { verse_id: 'kurunthokai_40' }] },
    now: new Date('2026-12-06T10:05:00Z'),
  })
  const entries = listEntries(s)
  assert.equal(entries.length, 1)
  assert.equal(entries[0].topic, 'முதல் வினா')
  assert.equal(entryTurnCount(entries[0]), 2)
  assert.deepEqual(entryVerseIds(entries[0]), ['kurunthokai_40', 'natrinai_1'])
})

test('offline and error replies are not saved as research', () => {
  const s = fakeStorage()
  const saved = recordAskTurn(s, { sessionId: 's2', question: 'வினா', response: { ...answer, isFallback: true } })
  assert.equal(saved, null)
  assert.equal(listEntries(s).length, 0)
})

test('a discussion is saved with its own id and verse list', () => {
  const s = fakeStorage()
  const result = {
    discussion: {
      topic: 'முல்லையில் காத்திருத்தல்',
      participants: ['avvaiyar', 'kapilar'],
      rounds: 1,
      turns: [{ round: 1, stage: 'opening', pulavar: 'avvaiyar', answer: { answer_text: 'உரை' }, accepted: true, cited_verse_ids: ['kurunthokai_40'] }],
      summary: { round: 2, stage: 'summary', pulavar: 'nakkirar', answer: { answer_text: 'தொகுப்பு' }, accepted: true, cited_verse_ids: [] },
      cited_verse_ids: ['kurunthokai_40'],
    },
    metadata: { model: 'm' },
  }
  const entry = recordDiscussion(s, { topic: 'x', result, now: new Date('2026-12-06T11:00:00Z') })
  assert.equal(entry.kind, 'discuss')
  assert.equal(getEntry(s, entry.id).topic, 'முல்லையில் காத்திருத்தல்')
  assert.equal(entryTurnCount(entry), 2)
  assert.deepEqual(entryVerseIds(entry), ['kurunthokai_40'])

  const md = entryToMarkdown(entry, { names: { avvaiyar: 'ஔவையார்', nakkirar: 'நக்கீரர்' }, stages: { opening: 'தொடக்க உரை', summary: 'தொகுப்புரை' } })
  assert.match(md, /^# முல்லையில் காத்திருத்தல்/)
  assert.match(md, /## ஔவையார் · தொடக்க உரை/)
  assert.match(md, /## நக்கீரர் · தொகுப்புரை/)
})

test('a broken store reads as empty and an entry can be removed', () => {
  const s = fakeStorage({ [JOURNAL_KEY]: '{not json' })
  assert.deepEqual(listEntries(s), [])
  recordAskTurn(s, { sessionId: 's3', question: 'வினா', response: answer })
  removeEntry(s, 's3')
  assert.equal(listEntries(s).length, 0)
})

test('newest entry comes first', () => {
  const s = fakeStorage()
  recordAskTurn(s, { sessionId: 'old', question: 'a', response: answer, now: new Date('2026-12-01T00:00:00Z') })
  recordAskTurn(s, { sessionId: 'new', question: 'b', response: answer, now: new Date('2026-12-05T00:00:00Z') })
  assert.deepEqual(listEntries(s).map((e) => e.id), ['new', 'old'])
})

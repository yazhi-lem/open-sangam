import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { buildPrereads } from '../../scripts/build-prereads.mjs'
import { CADENCE_DAYS, PREREADS, localDay, nextQueuedDate, nextScheduledDate, prereadBySlug, publishedPrereads } from './avaiPrereads.js'
import { POEM_BY_ID } from './poems.js'

// `fileURLToPath`, not `.pathname`: on Windows the latter returns `/C:/…`,
// which `fs` cannot open, so every corpus read in this file failed there (#331).
const SOURCE = fileURLToPath(new URL('../../../content/avai-prereads', import.meta.url))
const days = (a, b) => (new Date(`${b}T00:00:00Z`) - new Date(`${a}T00:00:00Z`)) / 86400000

test('the generated JSON matches the Markdown (run npm run prereads)', () => {
  const fresh = buildPrereads(SOURCE)
  assert.deepEqual(PREREADS, JSON.parse(JSON.stringify(fresh)))
})

test('one pre-read every three days, never two on a day', () => {
  const dates = PREREADS.map((p) => p.date).sort()
  assert.equal(new Set(dates).size, dates.length)
  for (let i = 1; i < dates.length; i++) assert.equal(days(dates[i - 1], dates[i]), CADENCE_DAYS, `${dates[i - 1]} → ${dates[i]}`)
})

test('a queued pre-read stays hidden until its day', () => {
  const all = [
    { slug: 'a', date: '2026-12-16' },
    { slug: 'b', date: '2026-12-19' },
  ]
  assert.deepEqual(publishedPrereads(all, '2026-12-18').map((p) => p.slug), ['a'])
  assert.equal(nextQueuedDate(all, '2026-12-18'), '2026-12-19')
  assert.deepEqual(publishedPrereads(all, '2026-12-19').map((p) => p.slug), ['b', 'a'])
  assert.equal(nextQueuedDate(all, '2026-12-19'), null)
  assert.equal(prereadBySlug('b', all, '2026-12-18'), null, 'a queued slug does not open early')
  assert.equal(nextScheduledDate(all), '2026-12-22')
  assert.match(localDay(new Date(2026, 0, 5)), /^2026-01-05$/)
})

test('every pre-read is Tamil only, in a room, citing real verses', () => {
  for (const p of PREREADS) {
    assert.ok(['agam', 'puram'].includes(p.room), `${p.slug}: room`)
    for (const text of [p.title, p.summary, p.body]) {
      assert.doesNotMatch(text, /[A-Za-z]/, `${p.slug}: Latin letters in visible text`)
    }
    assert.ok(p.verses.length > 0, `${p.slug}: cite at least one verse`)
    for (const id of p.verses) {
      const work = id.replace(/_\d+$/, '')
      assert.ok(POEM_BY_ID[work], `${p.slug}: unknown work ${work}`)
      const num = id.match(/_(\d+)$/)?.[1]
      const file = fileURLToPath(
        new URL(`../../../data/texts/${work}/normalized/${work}_${num}.json`, import.meta.url),
      )
      assert.ok(readFileSync(file, 'utf8').length > 0, `${p.slug}: ${id} is not in the corpus`)
    }
  }
})

test('quoted lines are the corpus text', () => {
  for (const p of PREREADS) {
    const quoted = [...p.body.matchAll(/^> (.+)$/gm)].map((m) => m[1].trim())
    const corpus = p.verses
      .map((id) => {
        const work = id.replace(/_\d+$/, '')
        return JSON.parse(readFileSync(fileURLToPath(new URL(`../../../data/texts/${work}/normalized/${id}.json`, import.meta.url)), 'utf8')).sangamTamil
      })
      .join('\n')
    for (const line of quoted) assert.ok(corpus.includes(line), `${p.slug}: “${line}” is not in ${p.verses.join(', ')}`)
  }
})

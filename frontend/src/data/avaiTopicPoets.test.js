/**
 * The suggested topics must be answerable by the poet they name.
 *
 * A topic that quotes somebody else's verse, or a poet who has no verses in
 * `data/texts`, leaves the அவை harness with nothing to cite, so the reader gets
 * an abstention where the app promised a discussion. The audit itself lives in
 * `scripts/audit-avai-topics.mjs`; `data/knowledge/avai_topic_poets.json` records
 * the findings a Tamil scholar still has to rule on (a grammarian legitimately
 * has none), and this file fails when the corpus disagrees with that record.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { BASELINE_PATH, auditTopics, baseline } from '../../scripts/audit-avai-topics.mjs'

const { topics } = auditTopics()

test('no topic quotes a verse that belongs to someone else', () => {
  const wrong = topics
    .filter((row) => row.finding === 'quoted-verse-belongs-to-another-poet')
    .map((row) => `${row.text} -> ${row.quotedVerse.id} by ${row.quotedVerse.poet ?? '(no poet recorded)'}, asked of ${row.poetName}`)
  assert.deepEqual(wrong, [])
})

test('the poet audit matches data/knowledge/avai_topic_poets.json', () => {
  const recorded = JSON.parse(readFileSync(BASELINE_PATH, 'utf8'))
  assert.deepEqual(
    baseline(),
    recorded,
    'the corpus and the recorded topic findings disagree; review the change, then run `npm run audit:avai-topics -- --write`',
  )
})

test('every topic carries a finding the audit recognises', () => {
  const known = new Set([
    'ok',
    'quoted-verse-belongs-to-another-poet',
    'poet-has-no-verses-in-corpus',
    'poet-has-no-verses-in-that-tinai',
  ])
  for (const row of topics) assert.ok(known.has(row.finding), `${row.text}: ${row.finding}`)
})

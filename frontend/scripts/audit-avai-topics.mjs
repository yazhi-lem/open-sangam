#!/usr/bin/env node
/**
 * audit-avai-topics.mjs — check the அவை app's suggested topics against the
 * corpus in `data/texts`.
 *
 * A topic is a question put to one poet, and the அவை harness only accepts an
 * answer backed by that poet's own verses (`agents/avai/harness.py`). So a topic
 * that names a poem somebody else wrote, or a poet with no verses here, produces
 * a screen where the poet can only abstain. This audit says which topics those
 * are; it does not decide what to do about them.
 *
 * Two checks per topic:
 *   - does the topic quote the opening line of a corpus verse? Then the corpus
 *     must attribute that verse to the topic's poet.
 *   - does the topic's poet have verses of their own in the corpus, and in the
 *     tiṇai the topic names (if it names one)?
 *
 * A finding on its own is not a bug: `tholkappiyar` is a grammarian, so a topic
 * asking about இலக்கணம் legitimately has no verses behind it. Findings are
 * recorded in `data/knowledge/avai_topic_poets.json`, which
 * `src/data/avaiTopicPoets.test.js` compares against this script's output: a
 * finding that appears, changes or disappears has to be written down
 * deliberately, the same way `data/schema/known_line_gaps.json` works.
 *
 * Usage:
 *   node scripts/audit-avai-topics.mjs            print the table
 *   node scripts/audit-avai-topics.mjs --write    rewrite the baseline file
 *   node scripts/audit-avai-topics.mjs --check    exit 1 when the baseline drifted
 */
import { readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { COUNCIL, TOPIC_GROUPS } from '../src/data/avaiCouncil.js'

const TEXTS_DIR = fileURLToPath(new URL('../../data/texts/', import.meta.url))
export const BASELINE_PATH = new URL('../../data/knowledge/avai_topic_poets.json', import.meta.url)

/**
 * Corpus poet names that read like another spelling of a council poet, but that
 * no source in this repository confirms as the same person. They are counted on
 * their own and never added to a council poet's verses: choosing between them
 * is a Tamil scholar's decision, not this script's.
 */
const SPELLINGS_AWAITING_A_SCHOLAR = ['அவ்வையார்']

/**
 * Tiṇai keywords a topic may name, mapped to the corpus `tinai` field. The stems
 * carry no final pulli where Tamil's own sandhi would drop it: the topic says
 * "நெய்தலில்", which does not contain "நெய்தல்", so the stem is "நெய்தல".
 */
const TINAI_WORDS = [
  ['குறிஞ்சி', 'kurinji'],
  ['முல்லை', 'mullai'],
  ['மருத', 'marutam'],
  ['நெய்தல', 'neytal'],
  ['பாலை', 'palai'],
]

/** The first line of a verse, as a topic would quote it. */
function openingLine(record) {
  return String(record.sangamTamil || '')
    .split('\n')[0]
    .replace(/[\s;,.'’"”]+$/, '')
    .trim()
}

let cache = null

/** Every corpus record, read once per process. */
export function loadCorpus(textsDir = TEXTS_DIR) {
  if (cache) return cache
  const records = []
  for (const dir of readdirSync(textsDir)) {
    const path = join(textsDir, dir)
    if (!statSync(path).isDirectory()) continue
    for (const file of readdirSync(path)) {
      if (!file.endsWith('.json')) continue
      const parsed = JSON.parse(readFileSync(join(path, file), 'utf8'))
      if (Array.isArray(parsed)) records.push(...parsed)
    }
  }
  cache = records
  return records
}

function tinaiOf(text) {
  const hit = TINAI_WORDS.find(([word]) => text.includes(word))
  return hit ? hit[1] : null
}

/** One row per suggested topic, in the order the app shows them. */
export function auditTopics(textsDir = TEXTS_DIR) {
  const records = loadCorpus(textsDir)
  const openings = records
    .map((record) => ({ id: record.id, poet: record.poet ?? null, line: openingLine(record) }))
    .filter((opening) => opening.line.length >= 8)

  const rows = []
  for (const group of TOPIC_GROUPS) {
    for (const topic of group.topics) {
      const name = COUNCIL[topic.poet]?.name ?? ''
      const own = records.filter((record) => record.poet === name)
      const tinai = tinaiOf(topic.text)
      const inTinai = tinai ? own.filter((record) => record.tinai === tinai) : []
      const quoted = openings.find((opening) => topic.text.includes(opening.line)) ?? null

      let finding = 'ok'
      if (quoted && quoted.poet !== name) finding = 'quoted-verse-belongs-to-another-poet'
      else if (own.length === 0) finding = 'poet-has-no-verses-in-corpus'
      else if (tinai && inTinai.length === 0) finding = 'poet-has-no-verses-in-that-tinai'

      rows.push({
        group: group.id,
        poet: topic.poet,
        poetName: name,
        tinai,
        ownVerses: own.length,
        tinaiVerses: tinai ? inTinai.length : null,
        quotedVerse: quoted ? { id: quoted.id, poet: quoted.poet } : null,
        finding,
        text: topic.text,
      })
    }
  }

  const unresolvedSpellings = SPELLINGS_AWAITING_A_SCHOLAR.map((spelling) => {
    const own = records.filter((record) => record.poet === spelling)
    const byTinai = {}
    for (const record of own) byTinai[record.tinai] = (byTinai[record.tinai] || 0) + 1
    return { name: spelling, verses: own.length, byTinai }
  }).filter((entry) => entry.verses > 0)

  return { topics: rows, unresolvedSpellings }
}

/** The baseline as it would be written: findings only, no wording churn hidden. */
export function baseline(textsDir = TEXTS_DIR) {
  const { topics, unresolvedSpellings } = auditTopics(textsDir)
  return {
    description:
      'Corpus audit of the அவை app suggested topics (frontend/src/data/avaiCouncil.js), one row per topic in the order the app shows them. A finding is a fact about the corpus, not automatically a bug: tholkappiyar is a grammarian and has no verses here at all. Rewording a topic or changing its poet needs `npm run audit:avai-topics -- --write` from frontend/, so the change is deliberate and reviewable. Which findings to accept is a Tamil scholar\'s call, not this file\'s.',
    generatedBy: 'cd frontend && npm run audit:avai-topics -- --write',
    textsDir: 'data/texts',
    findings: topics,
    unresolvedSpellings,
  }
}

function printTable() {
  const { topics, unresolvedSpellings } = auditTopics()
  const pad = (value, width) => String(value).padEnd(width)
  console.log([pad('group', 10), pad('poet', 14), pad('tiṇai', 9), pad('own', 5), pad('in-tiṇai', 9), 'finding / quoted verse'].join(' '))
  for (const row of topics) {
    const extra = row.quotedVerse ? `${row.quotedVerse.id} by ${row.quotedVerse.poet ?? '(no poet recorded)'}` : ''
    console.log(
      [pad(row.group, 10), pad(row.poet, 14), pad(row.tinai ?? '—', 9), pad(row.ownVerses, 5), pad(row.tinaiVerses ?? '—', 9), row.finding, extra]
        .join(' ')
        .trimEnd(),
    )
  }
  if (unresolvedSpellings.length) {
    console.log('\nSpellings awaiting a scholar (counted separately, never merged):')
    for (const entry of unresolvedSpellings) {
      console.log(`  ${entry.name}: ${entry.verses} verses ${JSON.stringify(entry.byTinai)}`)
    }
  }
  const needing = topics.filter((row) => row.finding !== 'ok')
  console.log(`\n${topics.length} topics, ${needing.length} with a finding, ${topics.length - needing.length} clean.`)
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const mode = process.argv[2]
  if (mode === '--write') {
    writeFileSync(BASELINE_PATH, `${JSON.stringify(baseline(), null, 2)}\n`, 'utf8')
    console.log(`wrote ${BASELINE_PATH.pathname}`)
  } else if (mode === '--check') {
    const current = `${JSON.stringify(baseline(), null, 2)}\n`
    if (current !== readFileSync(BASELINE_PATH, 'utf8')) {
      console.error('data/knowledge/avai_topic_poets.json drifted from the corpus. Review, then run --write.')
      process.exit(1)
    }
    console.log('avai topic audit matches the baseline')
  } else {
    printTable()
  }
}

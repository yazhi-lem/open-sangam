import test from 'node:test'
import assert from 'node:assert/strict'
import {
  LEAF_BUDGET,
  buildSuvadi,
  leafDate,
  plainText,
  splitIntoLeaves,
  suvadiFileName,
  tamilNumeral,
  wrapLines,
} from './olaiSuvadi.js'

const LABELS = {
  title: 'ஓலைச் சுவடி',
  summary: 'நக்கீரர் தொகுப்புரை',
  verses: 'அவையில் காட்டிய பாடல்கள்',
  question: 'வினா',
  silent: 'விலகி நின்றார்.',
  maker: 'சங்க அவை',
  colophon: 'மூலப் பாடலைப் படித்து உறுதிசெய்க.',
}
const NAMES = { nakkirar: 'நக்கீரர்', avvaiyar: 'ஔவையார்', kapilar: 'கபிலர்' }

const turn = (pulavar, round, text, { accepted = true, cited = [], stage = 'opening' } = {}) => ({
  pulavar,
  round,
  stage,
  accepted,
  answer: { answer_text_ta: text },
  cited_verse_ids: cited,
})

const discussEntry = {
  kind: 'discuss',
  id: 'avai-20261218103000-ab12',
  topic: 'முல்லையில் காத்திருத்தல்',
  createdAt: '2026-12-18T10:30:00.000Z',
  discussion: {
    topic: 'முல்லையில் காத்திருத்தல்',
    convener: 'nakkirar',
    participants: ['avvaiyar', 'kapilar'],
    turns: [
      turn('avvaiyar', 1, 'ஔவையின் **தொடக்க** உரை.', { cited: ['kurunthokai-40'] }),
      turn('kapilar', 1, 'கபிலர் விலகினார்', { accepted: false }),
      turn('avvaiyar', 2, 'ஔவையின் இறுதி உரை.', { stage: 'challenge', cited: ['purananuru-187'] }),
    ],
    summary: turn('nakkirar', 3, 'நக்கீரர் தொகுத்தார்.', { stage: 'summary' }),
    cited_verse_ids: ['kurunthokai-40', 'purananuru-187'],
  },
}

test('leaf numbers are Tamil numerals, the way a சுவடி counts', () => {
  assert.equal(tamilNumeral(1), '௧')
  assert.equal(tamilNumeral(9), '௯')
  assert.equal(tamilNumeral(10), '௰')
  assert.equal(tamilNumeral(12), '௰௨')
  assert.equal(tamilNumeral(20), '௨௰')
  assert.equal(tamilNumeral(100), '௱')
  assert.equal(tamilNumeral(234), '௨௱௩௰௪')
  assert.equal(tamilNumeral(0), '0')
})

test('markdown from a model answer becomes plain leaf text', () => {
  assert.equal(plainText('## தலைப்பு\n\n**அறம்** என்பது [குறள்](/book/x) _வழி_[^1]'), 'தலைப்பு அறம் என்பது குறள் வழி')
  assert.equal(plainText(null), '')
})

test('long text runs on over leaves, never past the budget, nothing lost', () => {
  const sentence = 'யாதும் ஊரே யாவரும் கேளிர். '
  const text = sentence.repeat(40)
  const pieces = splitIntoLeaves(text)
  assert.ok(pieces.length > 1)
  for (const p of pieces) assert.ok(p.length <= LEAF_BUDGET, `${p.length} > ${LEAF_BUDGET}`)
  assert.equal(pieces.join(' ').replace(/\s+/g, ' '), text.trim().replace(/\s+/g, ' '))
  // Prefers a sentence end.
  assert.ok(pieces[0].endsWith('.'))
  // A word longer than the budget is cut rather than overflowing.
  assert.ok(splitIntoLeaves('அ'.repeat(600)).every((p) => p.length <= LEAF_BUDGET))
  assert.deepEqual(splitIntoLeaves('  '), [])
})

test('a discussion becomes title, each poet, the summary, the verses and a colophon', () => {
  const s = buildSuvadi(discussEntry, { names: NAMES, labels: LABELS, verseLabel: (id) => `«${id}»` })
  const kinds = s.leaves.map((l) => l.kind)
  assert.deepEqual(kinds, ['title', 'poet', 'poet', 'summary', 'verses', 'colophon'])
  assert.deepEqual(
    s.leaves.map((l) => l.n),
    [1, 2, 3, 4, 5, 6],
  )
  assert.equal(s.leaves[5].numeral, '௬')

  const [title, avvai, kapilar, summary, verses] = s.leaves
  assert.equal(title.heading, LABELS.title)
  assert.equal(title.text, discussEntry.topic)
  assert.deepEqual(title.council, ['நக்கீரர்', 'ஔவையார்', 'கபிலர்'])
  assert.equal(title.date, leafDate(discussEntry.createdAt))

  // A poet's last accepted word, not the opening one.
  assert.equal(avvai.heading, 'ஔவையார்')
  assert.equal(avvai.text, 'ஔவையின் இறுதி உரை.')
  // A poet who was set aside every time is shown as standing aside, not dropped.
  assert.equal(kapilar.text, LABELS.silent)
  assert.equal(kapilar.muted, true)

  assert.equal(summary.heading, LABELS.summary)
  assert.equal(summary.text, 'நக்கீரர் தொகுத்தார்.')
  assert.deepEqual(verses.verses, ['«kurunthokai-40»', '«purananuru-187»'])
})

test('a rejected summary is left off the சுவடி', () => {
  const entry = structuredClone(discussEntry)
  entry.discussion.summary.accepted = false
  const s = buildSuvadi(entry, { names: NAMES, labels: LABELS })
  assert.ok(!s.leaves.some((l) => l.kind === 'summary'))
})

test('a long passage keeps its heading on its first leaf only', () => {
  const entry = structuredClone(discussEntry)
  entry.discussion.turns[2].answer.answer_text_ta = 'நீண்ட உரை இது. '.repeat(60)
  const s = buildSuvadi(entry, { names: NAMES, labels: LABELS })
  const avvai = s.leaves.filter((l) => l.pulavar === 'avvaiyar')
  assert.ok(avvai.length > 1)
  assert.equal(avvai[0].heading, 'ஔவையார்')
  assert.ok(avvai.slice(1).every((l) => l.heading === ''))
})

test('an ask session becomes question and answer leaves', () => {
  const entry = {
    kind: 'ask',
    id: '6f1c2d',
    topic: 'அறம் என்றால் என்ன?',
    createdAt: '2026-12-18T10:30:00.000Z',
    turns: [
      { question: 'அறம் என்றால் என்ன?', answer: 'அறம் என்பது…', pulavar: 'avvaiyar', citations: [{ verse_id: 'kural-1' }] },
      { question: 'இன்னும் சொல்க', answer: '', pulavar: 'avvaiyar', abstained: true, citations: [] },
    ],
  }
  const s = buildSuvadi(entry, { names: NAMES, labels: LABELS })
  assert.deepEqual(
    s.leaves.map((l) => l.kind),
    ['title', 'question', 'poet', 'question', 'poet', 'verses', 'colophon'],
  )
  assert.deepEqual(s.leaves[0].council, ['ஔவையார்'])
  assert.equal(s.leaves[4].muted, true)
  assert.deepEqual(s.leaves[5].verses, ['kural-1'])
})

test('no entry, no சுவடி', () => {
  assert.equal(buildSuvadi(null), null)
})

test('canvas wrapping breaks at spaces only and fills each line', () => {
  const measure = (s) => s.length * 10
  const lines = wrapLines('அவை கூடியது இன்று மாலை', 120, measure)
  assert.deepEqual(lines, ['அவை கூடியது', 'இன்று மாலை'])
  for (const l of lines) assert.ok(measure(l) <= 120)
  // A word wider than the line stands on its own line rather than being split.
  assert.deepEqual(wrapLines('தொல்காப்பியம்', 30, measure), ['தொல்காப்பியம்'])
})

test('the saved file name is ascii and safe on every phone', () => {
  assert.equal(suvadiFileName({ id: 'avai-2026/12:18 x' }), 'olai-suvadi-avai-20261218x.png')
  assert.equal(suvadiFileName({}), 'olai-suvadi.png')
})

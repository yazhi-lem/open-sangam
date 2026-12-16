import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { POEMS } from './poems.js'
import { POEM_TA_NAME } from './poemNames.js'

test('every poem has exactly one Tamil name', () => {
  assert.deepEqual(
    Object.keys(POEM_TA_NAME).sort(),
    POEMS.map((p) => p.id).sort(),
  )
  for (const poem of POEMS) {
    assert.equal(poem.ta, POEM_TA_NAME[poem.id], poem.id)
    assert.ok(poem.ta.trim(), poem.id)
  }
})

test('the Avai app labels a verse from poemNames, not from the poem registry', () => {
  // avaiCouncil.js used to import poems.js for the Tamil name, and its loaders
  // (`import('@data/texts/...')`) put ~100 MB of poem chunks in the APK (#215).
  const source = readFileSync(new URL('./avaiCouncil.js', import.meta.url), 'utf8')
  assert.match(source, /from '\.\/poemNames\.js'/)
  assert.doesNotMatch(source, /from '\.\/poems\.js'/)
})

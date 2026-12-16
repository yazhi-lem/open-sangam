import test from 'node:test'
import assert from 'node:assert/strict'
import { AVAI_MODES, modeForTheme, themeForMode, topicGroupForMode } from './avaiMode.js'
import { COPY, TOPIC_GROUPS } from './avaiCouncil.js'

test('அகம் is the dark room and புறம் the light one, both ways round', () => {
  assert.equal(modeForTheme('dark'), 'agam')
  assert.equal(modeForTheme('light'), 'puram')
  for (const mode of AVAI_MODES) assert.equal(modeForTheme(themeForMode(mode)), mode)
})

test('each room opens on its own topics', () => {
  assert.equal(topicGroupForMode('agam', TOPIC_GROUPS), 'akam')
  assert.equal(topicGroupForMode('puram', TOPIC_GROUPS), 'puram')
  assert.equal(topicGroupForMode('puram', [{ id: 'other' }]), 'other')
})

test('every mode has its name, traits and lead in the copy', () => {
  for (const mode of AVAI_MODES) {
    for (const key of ['name', 'traits', 'lead', 'switchTo']) assert.ok(COPY.modes[mode][key], `${mode}.${key}`)
  }
})

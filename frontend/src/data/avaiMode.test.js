import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { AVAI_MODES, topicGroupForMode } from './avaiMode.js'
import { COPY, TOPIC_GROUPS } from './avaiCouncil.js'

/**
 * The room was the site theme once — dark ⇄ அகம், light ⇄ புறம் — and choosing
 * புறம் therefore repainted the whole page white on the way out of the hall.
 * The room is its own stored state now; this pins the separation so a later
 * "tidy-up" cannot quietly put the page's light back on the room switch.
 */
test('the room is not the site theme', () => {
  const source = readFileSync(new URL('./avaiMode.js', import.meta.url), 'utf8')
  assert.ok(
    !/modeForTheme|themeForMode/.test(source),
    'the room must not be derived from, or drive, the site theme',
  )
  const hook = readFileSync(new URL('../hooks/useAvaiMode.js', import.meta.url), 'utf8')
  assert.ok(!/setTheme|useTheme/.test(hook), 'useAvaiMode must not write the site theme')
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

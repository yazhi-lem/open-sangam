import test from 'node:test'
import assert from 'node:assert/strict'
import {
  hasComposerRoute,
  isChatRoute,
  isMandapamSurface,
  nextSwitchTarget,
} from './avaiSwitch.js'

test('mandapam, home and library routes count as the mandapam surface', () => {
  assert.equal(isMandapamSurface('/avai/mandapam'), true)
  assert.equal(isMandapamSurface('/avai/home'), true)
  assert.equal(isMandapamSurface('/avai/read'), true)
  assert.equal(isMandapamSurface('/avai/read/kurinji-intro'), true)
  assert.equal(isMandapamSurface('/avai'), false)
  assert.equal(isMandapamSurface('/avai/ask'), false)
  assert.equal(isMandapamSurface('/avai/ask/kapilar'), false)
  assert.equal(isMandapamSurface('/avai/discuss'), false)
  assert.equal(isMandapamSurface('/avai/records'), false)
})

test('chat and discuss routes report the bottom composer', () => {
  assert.equal(isChatRoute('/avai'), true)
  assert.equal(isChatRoute('/avai/'), true)
  assert.equal(isChatRoute('/avai/ask'), true)
  assert.equal(isChatRoute('/avai/ask/avvaiyar'), true)
  assert.equal(isChatRoute('/avai/discuss'), false)

  assert.equal(hasComposerRoute('/avai'), true)
  assert.equal(hasComposerRoute('/avai/ask/kapilar'), true)
  assert.equal(hasComposerRoute('/avai/discuss'), true)
  assert.equal(hasComposerRoute('/avai/mandapam'), false)
  assert.equal(hasComposerRoute('/avai/home'), false)
  assert.equal(hasComposerRoute('/avai/records'), false)
})

test('stone switch toggles cleanly between chat and mandapam', () => {
  assert.equal(nextSwitchTarget('/avai', '/avai'), '/avai/mandapam')
  assert.equal(nextSwitchTarget('/avai/ask/kapilar', '/avai/ask/kapilar'), '/avai/mandapam')
  assert.equal(nextSwitchTarget('/avai/discuss', '/avai'), '/avai/mandapam')
  assert.equal(nextSwitchTarget('/avai/mandapam', '/avai/ask/kapilar'), '/avai/ask/kapilar')
  assert.equal(nextSwitchTarget('/avai/home', '/avai'), '/avai')
  // A stale mandapam path stored as lastChatPath falls back safely to /avai.
  assert.equal(nextSwitchTarget('/avai/mandapam', '/avai/mandapam'), '/avai')
})

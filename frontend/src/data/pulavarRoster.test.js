/**
 * The roster must follow the backend, and presentation must never be a reason
 * to drop a poet. These tests pin both halves of that contract, plus the
 * offline fallback that is display-only.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import {
  ASSEMBLY_ID,
  assemblyEntry,
  buildOfflineRoster,
  buildRoster,
  mergePoet,
  placeholderPoet,
} from './pulavarRoster.js'
import { ASSEMBLY_DISPLAY, PULAVAR_DISPLAY } from './pulavars.js'
import { OFFLINE_FALLBACK } from '../services/avaiService.js'

/** The shape `GET /avai/capabilities` serves for poets (agents/avai/health.py). */
const CAPABILITIES = {
  poets: [
    { id: 'poet-b', tamil_name: 'ஆதிப் புலவர்', english_name: 'Aadhi', role: 'qa', workflows: ['qa'], tools: [] },
    { id: 'poet-a', tamil_name: 'முதற் புலவர்', english_name: 'Mudhal', role: 'general', workflows: ['general'], tools: [] },
  ],
  workflows: { qa: 'poet-b', general: 'poet-a' },
}

test('the roster is the backend order, not a frontend list', () => {
  const roster = buildRoster(CAPABILITIES)

  assert.deepEqual(roster.map((poet) => poet.id), ['poet-b', 'poet-a'])
})

test('a new poet appears with no JS edit, and extras cannot add one', () => {
  const extrasOnly = Object.keys(PULAVAR_DISPLAY).filter(
    (id) => !CAPABILITIES.poets.some((poet) => poet.id === id),
  )
  assert.ok(extrasOnly.length > 0, 'precondition: extras know poets the API here does not')

  const roster = buildRoster(CAPABILITIES)

  for (const id of extrasOnly) {
    assert.ok(!roster.some((poet) => poet.id === id), `${id} must not be invented`)
  }
})

test('backend names win over the display fallback', () => {
  const roster = buildRoster({
    poets: [{ id: 'kapilar', tamil_name: 'கபிலர் (API)', english_name: 'Kapilar (API)' }],
  })

  assert.equal(roster[0].nameTa, 'கபிலர் (API)')
  assert.equal(roster[0].nameEn, 'Kapilar (API)')
  // Presentation still comes from the extras.
  assert.equal(roster[0].avatarEmoji, PULAVAR_DISPLAY.kapilar.avatarEmoji)
})

test('a poet with no display extras still renders', () => {
  const [poet] = buildRoster({
    poets: [{ id: 'unstyled', tamil_name: 'புதுப் புலவர்', english_name: 'New Poet', role: 'imagery' }],
  })

  assert.equal(poet.nameTa, 'புதுப் புலவர்')
  assert.equal(poet.nameEn, 'New Poet')
  assert.equal(poet.titleTa, 'புதுப் புலவர்')
  assert.equal(poet.titleEn, 'New Poet')
  // `role` is a machine token; a Tamil line must fall back to the title, not
  // to `imagery`.
  assert.equal(poet.role, 'imagery')
  assert.equal(poet.roleTa, 'புதுப் புலவர்')
  assert.equal(poet.roleEn, 'New Poet')
  assert.equal(poet.bioTa, '')
  assert.equal(poet.avatarEmoji, '🪶')
  assert.deepEqual(poet.suggestedPrompts, [])
  assert.equal(poet.accentColor.length > 0, true)
})

test('a poet the API sends without names falls back to extras, then to the id', () => {
  assert.equal(buildRoster({ poets: [{ id: 'nakkirar' }] })[0].nameTa, PULAVAR_DISPLAY.nakkirar.nameTa)
  assert.equal(buildRoster({ poets: [{ id: 'nobody' }] })[0].nameTa, 'nobody')
})

test('malformed capabilities produce an empty roster, never a guess', () => {
  assert.deepEqual(buildRoster(null), [])
  assert.deepEqual(buildRoster({ poets: 'nope' }), [])
  assert.deepEqual(buildRoster({ poets: [{}, { id: '' }] }), [])
})

test('the offline roster is display-only and never includes the assembly mode', () => {
  const roster = buildOfflineRoster()

  assert.deepEqual(
    roster.map((poet) => poet.id).sort(),
    Object.keys(PULAVAR_DISPLAY).sort(),
  )
  assert.ok(!roster.some((poet) => poet.id === ASSEMBLY_ID))
  assert.equal(OFFLINE_FALLBACK, 'offline-fallback')
})

test('mergePoet keeps the backend routing fields for callers that need them', () => {
  const poet = mergePoet({ id: 'x', role: 'qa', workflows: ['qa', 'search'], tools: ['corpus'], description: 'd' })

  assert.equal(poet.role, 'qa')
  assert.deepEqual(poet.workflows, ['qa', 'search'])
  assert.deepEqual(poet.tools, ['corpus'])
  assert.equal(poet.description, 'd')
})

test('a deep-linked id has a display-only placeholder until the roster lands', () => {
  const placeholder = placeholderPoet('kapilar')

  assert.equal(placeholder.id, 'kapilar')
  assert.equal(placeholder.nameTa, PULAVAR_DISPLAY.kapilar.nameTa)
  assert.deepEqual(placeholder.workflows, [])

  // An id nobody serves still renders, without crashing, and claims nothing.
  const unknown = placeholderPoet('not-a-poet')
  assert.equal(unknown.nameTa, 'not-a-poet')
  assert.deepEqual(unknown.workflows, [])
})

test('the assembly entry is the அவை mode, not a poet', () => {
  const assembly = assemblyEntry()

  assert.equal(assembly.id, ASSEMBLY_ID)
  assert.equal(assembly.nameTa, ASSEMBLY_DISPLAY[ASSEMBLY_ID].nameTa)
  assert.ok(assembly.roleTa.length > 0)
  assert.ok(!buildRoster(CAPABILITIES).some((poet) => poet.id === ASSEMBLY_ID))
})

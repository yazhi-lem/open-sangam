/**
 * The roster-state copy is user-visible Tamil that no translation pipeline
 * sees, and it is rendered by three surfaces. These tests are the mechanical
 * half only — both languages present, no Grantha letter in the Tamil side, and
 * a healthy roster stays silent. A native speaker still has to read it aloud;
 * the file header says so and nothing here claims otherwise.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { ROSTER_STATE_COPY, rosterStateCopy } from './avaiRosterStrings.js'

/** ஜ ஶ ஷ ஸ ஹ and the க்ஷ ligature — a தனித்தமிழ் claim dies on any of these. */
const GRANTHA = /[\u0B9C\u0BB6\u0BB7\u0BB8\u0BB9]|க்ஷ/
const TAMIL_SCRIPT = /[\u0B80-\u0BFF]/

const STATES = Object.keys(ROSTER_STATE_COPY)

test('every roster state has Tamil and English copy', () => {
  assert.deepEqual(STATES.sort(), ['empty', 'loading', 'offline'])

  for (const status of STATES) {
    const entry = ROSTER_STATE_COPY[status]
    assert.equal(typeof entry.ta, 'string', `${status}.ta is missing`)
    assert.equal(typeof entry.en, 'string', `${status}.en is missing`)
    assert.ok(entry.ta.trim().length > 0, `${status}.ta is empty`)
    assert.ok(entry.en.trim().length > 0, `${status}.en is empty`)
  }
})

test('the Tamil side is Tamil and is not a copy of the English side', () => {
  for (const status of STATES) {
    const { ta, en } = ROSTER_STATE_COPY[status]
    assert.ok(TAMIL_SCRIPT.test(ta), `${status}.ta carries no Tamil script`)
    assert.notEqual(ta.trim(), en.trim(), `${status}.ta and ${status}.en are the same string`)
  }
})

test('no Grantha letter appears in any Tamil string', () => {
  for (const status of STATES) {
    const { ta } = ROSTER_STATE_COPY[status]
    assert.ok(!GRANTHA.test(ta), `${status}.ta carries a Grantha letter: ${ta}`)
  }
})

test('a healthy live roster has nothing to say', () => {
  assert.equal(rosterStateCopy('live'), null)
  assert.equal(rosterStateCopy('loading').ta, ROSTER_STATE_COPY.loading.ta)
  assert.equal(rosterStateCopy('offline').en, ROSTER_STATE_COPY.offline.en)
  assert.equal(rosterStateCopy('empty').ta, ROSTER_STATE_COPY.empty.ta)
})

test('an unknown status is not invented into copy', () => {
  assert.equal(rosterStateCopy(undefined), null)
  assert.equal(rosterStateCopy(null), null)
  assert.equal(rosterStateCopy('nonsense'), null)
})

test('the offline line never claims the roster is current', () => {
  // The state means "this came from local display extras", so it must not read
  // as a description of the backend's roster.
  const { en } = ROSTER_STATE_COPY.offline
  assert.match(en, /display-only/i)
  assert.match(en, /unreachable/i)
})

test('the empty line says reachable, not unreachable', () => {
  // A reachable backend serving `poets: []` must not be described as offline.
  const { en } = ROSTER_STATE_COPY.empty
  assert.match(en, /reachable/i)
  assert.doesNotMatch(en, /unreachable/i)
})

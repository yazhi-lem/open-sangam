import test from 'node:test'
import assert from 'node:assert/strict'
import { SCENE_IDS, SCENE_SECONDS, SCENE_STARTS, TOTAL_SECONDS, sceneAt, sceneProgress } from './introTimeline.js'
import { COPY } from '../../../data/avaiCouncil.js'

test('the introduction runs thirty seconds, one timing per scene', () => {
  assert.equal(TOTAL_SECONDS, 30)
  assert.equal(SCENE_SECONDS.length, COPY.intro.scenes.length)
  assert.equal(SCENE_IDS.length, COPY.intro.scenes.length)
  assert.deepEqual(SCENE_STARTS, [0, 5, 10, 15, 20, 26])
})

test('the clock maps to the right scene and progress', () => {
  assert.equal(sceneAt(0), 0)
  assert.equal(sceneAt(4.99), 0)
  assert.equal(sceneAt(5), 1)
  assert.equal(sceneAt(25.9), 4)
  assert.equal(sceneAt(26), 5)
  assert.equal(sceneAt(99), 5)
  assert.equal(sceneProgress(1, 7.5), 0.5)
  assert.equal(sceneProgress(1, 0), 0)
  assert.equal(sceneProgress(1, 20), 1)
})

test('every scene has a title and words to read, and the lands and anthologies are named', () => {
  COPY.intro.scenes.forEach((s, i) => {
    assert.ok(s.title, SCENE_IDS[i])
    assert.ok(s.body || s.rules?.length, SCENE_IDS[i])
  })
  const byId = Object.fromEntries(COPY.intro.scenes.map((s, i) => [SCENE_IDS[i], s]))
  assert.equal(byId.tinai.marks.length, 5)
  assert.equal(byId.sangam.marks.length, 2)
  assert.equal(byId.rules.rules.length, 4)
})

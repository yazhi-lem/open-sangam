import test from 'node:test'
import assert from 'node:assert/strict'
import { loadThread, saveThread } from './avaiThreads.js'

function memory(seed = {}) {
  const data = new Map(Object.entries(seed))
  return { getItem: (k) => data.get(k) ?? null, setItem: (k, v) => data.set(k, v) }
}
const thread = (id) => ({ sessionId: id, messages: [{ id, from: 'user', text: id }] })

test('அகம் and புறம் keep separate threads, for the அவை and for each poet', () => {
  const storage = memory()
  const places = [['avai', 'puram'], ['avai', 'agam'], ['kapilar', 'puram'], ['kapilar', 'agam']]
  for (const [target, room] of places) saveThread(storage, target, room, thread(`${target}-${room}`))
  for (const [target, room] of places) assert.equal(loadThread(storage, target, room).sessionId, `${target}-${room}`)
})

test('a thread saved before the rooms parted opens in புறம் and never in அகம்', () => {
  const storage = memory({ 'open_sangam_avai_app_thread:avai': JSON.stringify(thread('old')) })
  assert.equal(loadThread(storage, 'avai', 'puram').sessionId, 'old')
  assert.deepEqual(loadThread(storage, 'avai', 'agam'), { sessionId: null, messages: [] })
})

test('unreadable or blocked storage gives an empty thread, not an error', () => {
  const blocked = { getItem: () => '{broken', setItem: () => { throw new Error('full') } }
  assert.deepEqual(loadThread(blocked, 'avai', 'agam'), { sessionId: null, messages: [] })
  assert.doesNotThrow(() => saveThread(blocked, 'avai', 'agam', thread('x')))
})

/**
 * stoneAssistThread.test.js — the contract for the stone assistant's conversation
 * store (PR 3A).
 *
 * Plain `node:test` with a fake Storage and injected clocks/ids: no React, no
 * DOM, no network. Each case names the behaviour a later stage (the conversation
 * UI, the Olai Suvadi summary) relies on, so a change here shows up before it can
 * drift into the screen or a saved manuscript.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import {
  THREAD_BACKUP_KEY,
  THREAD_KEY,
  THREAD_LIMIT,
  appendPoet,
  appendUser,
  clearBackup,
  clearThread,
  emptyThread,
  hasAnsweredTurn,
  loadThread,
  recoverThread,
  saveThread,
  setSessionId,
  threadFingerprint,
  threadRecoveryState,
  turnCount,
} from './stoneAssistThread.js'

const T0 = '2026-12-25T10:00:00.000Z'
const T1 = '2026-12-25T10:01:00.000Z'
const T2 = '2026-12-25T10:02:00.000Z'

/** A Storage stand-in that records what was written and can fail for chosen keys. */
function memoryStorage(initial = {}, { failKeys = [] } = {}) {
  const map = new Map(Object.entries(initial))
  return {
    getItem: (key) => (map.has(key) ? map.get(key) : null),
    setItem: (key, value) => {
      if (failKeys.includes(key)) throw new Error('QuotaExceededError')
      map.set(key, String(value))
    },
    removeItem: (key) => map.delete(key),
    keys: () => [...map.keys()],
  }
}

function threadWith(messages, overrides = {}) {
  return {
    conversationId: 'conv-1',
    sessionId: null,
    messages,
    createdAt: T0,
    updatedAt: T1,
    ...overrides,
  }
}

const user = (id, text) => ({ id, from: 'user', text })
const poet = (id, text, extra = {}) => ({ id, from: 'poet', text, pulavar: 'nakkirar', citations: [], ...extra })

const CORRUPT = '{"messages":[{"from":"user","text":"half a conversation"'

test('a new thread has an id, no session and injected timestamps', () => {
  const thread = emptyThread({ now: T0, conversationId: 'conv-pinned' })
  assert.deepEqual(thread, {
    conversationId: 'conv-pinned',
    sessionId: null,
    messages: [],
    createdAt: T0,
    updatedAt: T0,
  })
  const generated = emptyThread({ now: T0 })
  assert.equal(typeof generated.conversationId, 'string')
  assert.ok(generated.conversationId.startsWith('assist-'))
  assert.equal(generated.createdAt, T0)
})

test('ids and timestamps are injected, so an append is exact', () => {
  const thread = emptyThread({ now: T0, conversationId: 'conv-1' })
  const next = appendUser(thread, '  வினா  ', { now: T1, id: 'u1' })
  assert.deepEqual(next.messages, [{ id: 'u1', from: 'user', text: 'வினா' }])
  assert.equal(next.updatedAt, T1)
  assert.equal(next.createdAt, T0)
})

test('messages keep chronological order across user and poet appends', () => {
  let thread = emptyThread({ now: T0, conversationId: 'conv-1' })
  thread = appendUser(thread, 'q1', { now: T0, id: 'u1' })
  thread = appendPoet(thread, { text: 'a1' }, { now: T1, id: 'p1' })
  thread = appendUser(thread, 'q2', { now: T2, id: 'u2' })
  assert.deepEqual(
    thread.messages.map((m) => `${m.from}:${m.id}`),
    ['user:u1', 'poet:p1', 'user:u2'],
  )
})

test('updatedAt moves on every append while createdAt stays put', () => {
  const thread = emptyThread({ now: T0, conversationId: 'conv-1' })
  const first = appendUser(thread, 'q', { now: T1, id: 'u1' })
  const second = appendPoet(first, { text: 'a' }, { now: T2, id: 'p1' })
  assert.equal(thread.updatedAt, T0)
  assert.equal(first.updatedAt, T1)
  assert.equal(second.updatedAt, T2)
  assert.equal(second.createdAt, T0)
})

test(`the thread keeps at most ${THREAD_LIMIT} messages and drops the oldest`, () => {
  let thread = emptyThread({ now: T0, conversationId: 'conv-1' })
  for (let i = 0; i < THREAD_LIMIT + 5; i += 1) {
    thread = appendUser(thread, `q${i}`, { now: T1, id: `u${i}` })
  }
  assert.equal(thread.messages.length, THREAD_LIMIT)
  assert.equal(thread.messages[0].text, 'q5')
  assert.equal(thread.messages[THREAD_LIMIT - 1].text, `q${THREAD_LIMIT + 4}`)
})

test('the session id comes from the first real reply and is then preserved', () => {
  let thread = emptyThread({ now: T0, conversationId: 'conv-1' })
  thread = appendPoet(thread, { text: 'offline', fallback: true, sessionId: 'sess-from-fallback' }, { now: T1, id: 'p0' })
  assert.equal(thread.sessionId, null, 'a fallback reply must not record a session')

  thread = appendPoet(thread, { text: 'answer', sessionId: 'sess-1' }, { now: T1, id: 'p1' })
  assert.equal(thread.sessionId, 'sess-1')

  thread = appendPoet(thread, { text: 'later answer', sessionId: 'sess-2' }, { now: T2, id: 'p2' })
  assert.equal(thread.sessionId, 'sess-1', 'the first real session wins')

  assert.equal(setSessionId(thread, 'sess-3').sessionId, 'sess-1')
  assert.equal(setSessionId(thread, '   ').sessionId, 'sess-1')
  assert.equal(setSessionId(emptyThread({ now: T0, conversationId: 'c' }), 'sess-9').sessionId, 'sess-9')
})

test('a session id is rotated only when the caller asks for it', () => {
  const withSession = threadWith([poet('p1', 'a')], { sessionId: 'sess-1' })
  assert.equal(setSessionId(withSession, 'sess-2').sessionId, 'sess-1', 'default keeps the first session')
  assert.equal(setSessionId(withSession, 'sess-2', { replace: true }).sessionId, 'sess-2')
  assert.equal(setSessionId(withSession, '   ', { replace: true }).sessionId, 'sess-1', 'a blank never rotates')
  assert.equal(
    appendPoet(withSession, { text: 'a', sessionId: 'sess-9' }, { now: T2, id: 'p2' }).sessionId,
    'sess-1',
    'appending a reply never rotates on its own',
  )
})

test('a fallback reply can neither establish nor rotate a session id', () => {
  const fresh = appendPoet(threadWith([]), { text: 'offline', fallback: true, sessionId: 'sess-x' }, { now: T1, id: 'p1' })
  assert.equal(fresh.sessionId, null)
  const established = appendPoet(
    threadWith([poet('p1', 'a')], { sessionId: 'sess-1' }),
    { text: 'offline', fallback: true, sessionId: 'sess-x' },
    { now: T2, id: 'p2' },
  )
  assert.equal(established.sessionId, 'sess-1')
})

test('an absent key loads as an empty thread', () => {
  const loaded = loadThread(memoryStorage())
  assert.equal(loaded.messages.length, 0)
  assert.equal(loaded.sessionId, null)
  assert.equal(typeof loaded.conversationId, 'string')
})

test('no storage at all loads as an empty thread instead of throwing', () => {
  assert.deepEqual(loadThread(null).messages, [])
  assert.deepEqual(loadThread(undefined).messages, [])
  assert.deepEqual(loadThread({}).messages, [])
})

test('corrupt JSON loads as an empty thread', () => {
  const storage = memoryStorage({ [THREAD_KEY]: '{"messages":[' })
  assert.deepEqual(loadThread(storage).messages, [])
})

test('an invalid stored shape loads as an empty thread', () => {
  const cases = [
    '{"messages":"nope"}',
    '{"conversationId":"c","messages":[{"from":"ghost","id":"x","text":"y"}],"createdAt":"t","updatedAt":"t"}',
    '{"conversationId":"c","messages":[{"from":"user","id":"","text":"y"}],"createdAt":"t","updatedAt":"t"}',
    '{"conversationId":"c","messages":[],"createdAt":"","updatedAt":"t"}',
    '[]',
    'null',
  ]
  for (const body of cases) {
    const loaded = loadThread(memoryStorage({ [THREAD_KEY]: body }))
    assert.deepEqual(loaded.messages, [], body)
    assert.notEqual(loaded.conversationId, 'c', `${body} must not be half-restored`)
  }
})

test(`loading keeps only the newest ${THREAD_LIMIT} messages`, () => {
  const stored = threadWith(Array.from({ length: THREAD_LIMIT + 5 }, (_, i) => user(`u${i}`, `q${i}`)))
  const loaded = loadThread(memoryStorage({ [THREAD_KEY]: JSON.stringify(stored) }))
  assert.equal(loaded.messages.length, THREAD_LIMIT)
  assert.equal(loaded.messages[0].text, 'q5')
  assert.equal(loaded.messages[THREAD_LIMIT - 1].text, `q${THREAD_LIMIT + 4}`)
})

test('save then load round-trips the conversation', () => {
  const storage = memoryStorage()
  const thread = appendPoet(
    appendUser(emptyThread({ now: T0, conversationId: 'conv-1' }), 'q', { now: T0, id: 'u1' }),
    { text: 'a', citations: ['kural-1'], abstained: false, verdict: { accepted: true }, sessionId: 'sess-1' },
    { now: T1, id: 'p1' },
  )
  assert.deepEqual(saveThread(storage, thread), { ok: true })
  assert.deepEqual(loadThread(storage), thread)
})

test('save trims to the limit even when handed a longer thread', () => {
  const storage = memoryStorage()
  const messages = Array.from({ length: THREAD_LIMIT + 10 }, (_, i) => user(`u${i}`, `q${i}`))
  assert.deepEqual(saveThread(storage, threadWith(messages)), { ok: true })
  assert.equal(loadThread(storage).messages.length, THREAD_LIMIT)
})

test('a write failure is reported and leaves the thread intact', () => {
  const thread = threadWith([user('u1', 'q')])
  const before = JSON.parse(JSON.stringify(thread))
  const failing = { getItem: () => null, setItem: () => { throw new Error('QuotaExceededError') } }
  const result = saveThread(failing, thread)
  assert.deepEqual(result, { ok: false, error: 'QuotaExceededError' })
  assert.deepEqual(thread, before)
})

test('save reports missing storage and an invalid thread instead of guessing', () => {
  assert.deepEqual(saveThread(null, threadWith([])), { ok: false, error: 'no-storage' })
  assert.deepEqual(saveThread(memoryStorage(), { messages: 'nope' }), { ok: false, error: 'invalid-thread' })
})

test('clear removes only this conversation key', () => {
  const storage = memoryStorage({ [THREAD_KEY]: '{"anything":1}', 'open_sangam_avai_journal_v1': '[]' })
  assert.deepEqual(clearThread(storage), { ok: true })
  assert.deepEqual(storage.keys(), ['open_sangam_avai_journal_v1'])
  assert.deepEqual(clearThread(null), { ok: false, error: 'no-storage' })
})

test('recovery state is observable: missing, ok or unreadable', () => {
  assert.equal(threadRecoveryState(memoryStorage()), 'missing')
  assert.equal(threadRecoveryState(memoryStorage({ [THREAD_KEY]: JSON.stringify(threadWith([])) })), 'ok')
  assert.equal(threadRecoveryState(memoryStorage({ [THREAD_KEY]: CORRUPT })), 'unreadable')
  assert.equal(threadRecoveryState(memoryStorage({ [THREAD_KEY]: 'null' })), 'unreadable')
  assert.equal(threadRecoveryState(null), 'missing')
})

test('an unreadable stored conversation is preserved and blocks saving', () => {
  const storage = memoryStorage({ [THREAD_KEY]: CORRUPT })
  const loaded = loadThread(storage)
  assert.deepEqual(loaded.messages, [], 'the reader still gets a usable thread')
  assert.deepEqual(saveThread(storage, loaded), { ok: false, error: 'unreadable-store' })
  assert.equal(storage.getItem(THREAD_KEY), CORRUPT, 'the corrupt value is untouched')
})

test('recovery copies the raw value and leaves the original in place', () => {
  const storage = memoryStorage({ [THREAD_KEY]: CORRUPT })
  assert.deepEqual(recoverThread(storage), { ok: true, backupKey: THREAD_BACKUP_KEY })
  assert.equal(storage.getItem(THREAD_BACKUP_KEY), CORRUPT)
  assert.equal(storage.getItem(THREAD_KEY), CORRUPT, 'recovery is a copy, not a move')
  assert.equal(threadRecoveryState(storage), 'unreadable', 'the record is still there to inspect')
  assert.deepEqual(saveThread(storage, loadThread(storage)), { ok: false, error: 'unreadable-store' })
})

test('a failed backup does not touch the unreadable record', () => {
  const storage = memoryStorage({ [THREAD_KEY]: CORRUPT }, { failKeys: [THREAD_BACKUP_KEY] })
  assert.deepEqual(recoverThread(storage), { ok: false, error: 'QuotaExceededError' })
  assert.equal(storage.getItem(THREAD_KEY), CORRUPT)
  assert.equal(storage.getItem(THREAD_BACKUP_KEY), null)
})

test('recovery refuses when there is nothing wrong or nothing stored', () => {
  assert.deepEqual(recoverThread(memoryStorage()), { ok: false, error: 'nothing-to-recover' })
  const readable = memoryStorage({ [THREAD_KEY]: JSON.stringify(threadWith([])) })
  assert.deepEqual(recoverThread(readable), { ok: false, error: 'readable' })
  assert.deepEqual(recoverThread(null), { ok: false, error: 'no-storage' })
})

test('an explicit reset lets a save proceed, and an explicit overwrite too', () => {
  const reset = memoryStorage({ [THREAD_KEY]: CORRUPT })
  assert.deepEqual(clearThread(reset), { ok: true })
  assert.equal(threadRecoveryState(reset), 'missing')
  assert.deepEqual(saveThread(reset, threadWith([user('u1', 'q')])), { ok: true })

  const overwrite = memoryStorage({ [THREAD_KEY]: CORRUPT })
  recoverThread(overwrite)
  const thread = appendUser(emptyThread({ now: T0, conversationId: 'conv-2' }), 'q', { now: T0, id: 'u1' })
  assert.deepEqual(saveThread(overwrite, thread, { allowOverwrite: true }), { ok: true })
  assert.equal(loadThread(overwrite).conversationId, 'conv-2')
  assert.equal(overwrite.getItem(THREAD_BACKUP_KEY), CORRUPT, 'the backup survives the overwrite')
})

test('a fallback reply is kept but never counts as an answered turn', () => {
  let thread = emptyThread({ now: T0, conversationId: 'conv-1' })
  thread = appendUser(thread, 'q', { now: T0, id: 'u1' })
  const offline = appendPoet(thread, { text: 'offline', fallback: true }, { now: T1, id: 'p1' })
  assert.equal(hasAnsweredTurn(offline), false)
  assert.equal(offline.messages.length, 2, 'the reader still sees what came back')

  const answered = appendPoet(thread, { text: 'answer' }, { now: T1, id: 'p2' })
  assert.equal(hasAnsweredTurn(answered), true)
  const abstained = appendPoet(thread, { text: 'evidence too thin', abstained: true }, { now: T1, id: 'p3' })
  assert.equal(hasAnsweredTurn(abstained), true, 'an abstention is a real answer')
  assert.equal(hasAnsweredTurn(thread), false)
  assert.equal(hasAnsweredTurn(null), false)
})

test('turnCount counts questions, not messages', () => {
  assert.equal(turnCount(null), 0)
  assert.equal(turnCount(threadWith([])), 0)
  assert.equal(turnCount(threadWith([user('u1', 'q'), poet('p1', 'a'), user('u2', 'q')])), 2)
})

test('the fingerprint is stable for identical content and moves with content', () => {
  const a = threadWith([user('u1', 'q'), poet('p1', 'a', { citations: ['kural-1'] })])
  const sameContentOtherIds = threadWith(
    [user('zzz', 'q'), poet('yyy', 'a', { citations: ['kural-1'] })],
    { conversationId: 'conv-2', createdAt: T2, updatedAt: T2 },
  )
  const edited = threadWith([user('u1', 'q'), poet('p1', 'a', { citations: ['kural-2'] })])
  const longer = threadWith([user('u1', 'q'), poet('p1', 'a', { citations: ['kural-1'] }), user('u2', 'q2')])

  assert.equal(threadFingerprint(a), threadFingerprint(a))
  assert.equal(threadFingerprint(a), threadFingerprint(sameContentOtherIds))
  assert.notEqual(threadFingerprint(a), threadFingerprint(edited))
  assert.notEqual(threadFingerprint(a), threadFingerprint(longer))
  assert.equal(threadFingerprint(emptyThread({ now: T0, conversationId: 'c1' })), threadFingerprint(emptyThread({ now: T1, conversationId: 'c2' })))
  assert.equal(threadFingerprint(null), '0-811c9dc5')
})

test('the fingerprint does not depend on object key insertion order', () => {
  const one = threadWith([
    user('u1', 'q'),
    poet('p1', 'a', { verdict: { accepted: true, gates: { muppal: 'pass', recall: 'unknown' } } }),
  ])
  const reordered = threadWith([
    user('u2', 'q'),
    poet('p2', 'a', { verdict: { gates: { recall: 'unknown', muppal: 'pass' }, accepted: true } }),
  ])
  assert.equal(threadFingerprint(one), threadFingerprint(reordered))

  const changed = threadWith([
    user('u1', 'q'),
    poet('p1', 'a', { verdict: { accepted: true, gates: { muppal: 'fail', recall: 'unknown' } } }),
  ])
  assert.notEqual(threadFingerprint(one), threadFingerprint(changed))
})

test('an invalid thread is refused instead of being replaced by a new conversation', () => {
  const broken = { conversationId: 'old', messages: [{ from: 'ghost' }], createdAt: 't', updatedAt: 't' }
  const snapshot = JSON.parse(JSON.stringify(broken))
  const calls = [
    () => appendUser(broken, 'q', { now: T1 }),
    () => appendPoet(broken, { text: 'a' }, { now: T1 }),
    () => setSessionId(broken, 'sess-1'),
  ]
  for (const call of calls) assert.throws(call, /invalid thread shape/)
  assert.deepEqual(broken, snapshot, 'the caller keeps their thread and its identity')

  assert.throws(() => appendUser({ conversationId: 'c', messages: [] }, 'q', { now: T1 }), /invalid thread shape/)
})

test('null or undefined starts a first conversation, as an empty thread would', () => {
  const fromNull = appendUser(null, 'q', { now: T0, id: 'u1' })
  const fromUndefined = appendPoet(undefined, { text: 'a' }, { now: T0, id: 'p1' })
  assert.equal(fromNull.messages.length, 1)
  assert.equal(fromUndefined.messages.length, 1)
  assert.equal(typeof fromNull.conversationId, 'string')
})

test('a reply with no text never becomes a message', () => {
  const base = threadWith([user('u1', 'q')])
  for (const reply of [null, undefined, {}, { text: '' }, { text: '   ' }, { text: 42 }]) {
    const next = appendPoet(base, reply, { now: T1, id: 'p1' })
    assert.equal(next.messages.length, 1, `reply ${JSON.stringify(reply)} must not append`)
  }
})

test('the verdict is copied, so the caller cannot be mutated through the thread', () => {
  const verdict = { accepted: true, gates: { muppal: 'pass' }, reasons: ['ok'] }
  const thread = appendPoet(threadWith([]), { text: 'a', verdict }, { now: T1, id: 'p1' })
  assert.notEqual(thread.messages[0].verdict, verdict)
  assert.deepEqual(thread.messages[0].verdict, verdict)

  thread.messages[0].verdict.gates.muppal = 'fail'
  thread.messages[0].verdict.reasons.push('changed')
  assert.equal(verdict.gates.muppal, 'pass', 'nested gates are not shared')
  assert.deepEqual(verdict.reasons, ['ok'])

  const storage = memoryStorage()
  assert.deepEqual(saveThread(storage, thread), { ok: true })
  const loaded = loadThread(storage)
  loaded.messages[0].verdict.gates.muppal = 'unknown'
  assert.equal(thread.messages[0].verdict.gates.muppal, 'fail', 'a loaded copy is independent too')
})

test('the input thread and its message array are never mutated', () => {
  const original = threadWith([user('u1', 'q'), poet('p1', 'a', { verdict: { accepted: true } })])
  const snapshot = JSON.parse(JSON.stringify(original))
  Object.freeze(original.messages)
  Object.freeze(original)

  const appended = appendUser(original, 'next', { now: T2, id: 'u2' })
  const replied = appendPoet(original, { text: 'next answer' }, { now: T2, id: 'p2' })
  const session = setSessionId(original, 'sess-1')

  assert.deepEqual(original, snapshot)
  for (const next of [appended, replied, session]) {
    assert.notEqual(next, original)
    assert.deepEqual(original, snapshot)
  }
  assert.equal(appended.messages.length, 3)
  assert.equal(original.messages.length, 2)
})

test('a storage whose reads throw is treated as missing, and saving then proceeds', () => {
  // Known limit, pinned so it cannot drift silently: a throwing getItem is
  // indistinguishable from an empty store, so the corrupt-store protection of
  // saveThread cannot apply on such a storage.
  const writes = new Map()
  const throwingGet = {
    getItem: () => {
      throw new Error('SecurityError')
    },
    setItem: (key, value) => writes.set(key, String(value)),
    removeItem: (key) => writes.delete(key),
  }
  assert.equal(threadRecoveryState(throwingGet), 'missing')
  assert.deepEqual(loadThread(throwingGet).messages, [])
  assert.deepEqual(recoverThread(throwingGet), { ok: false, error: 'nothing-to-recover' })
  assert.deepEqual(saveThread(throwingGet, threadWith([user('u1', 'q')])), { ok: true })
  assert.equal(writes.size, 1, 'the write still lands')
})

test('the session id can come from the append option, and a reply value wins', () => {
  const base = threadWith([])
  assert.equal(appendPoet(base, { text: 'a' }, { now: T1, id: 'p1', sessionId: 'via-option' }).sessionId, 'via-option')
  assert.equal(
    appendPoet(base, { text: 'a', sessionId: 'from-reply' }, { now: T1, id: 'p2', sessionId: 'via-option' }).sessionId,
    'from-reply',
    'reply.sessionId is the first source',
  )
})

test('a stored session id that is not a string is dropped', () => {
  const stored = JSON.stringify({ conversationId: 'c', sessionId: 123, messages: [], createdAt: T0, updatedAt: T0 })
  assert.equal(loadThread(memoryStorage({ [THREAD_KEY]: stored })).sessionId, null)
})

test('the fingerprint survives a save and load unchanged', () => {
  const storage = memoryStorage()
  const thread = appendPoet(
    appendUser(emptyThread({ now: T0, conversationId: 'conv-1' }), 'q', { now: T0, id: 'u1' }),
    { text: 'a', verdict: { accepted: true, gates: { muppal: 'pass', recall: 'unknown' } } },
    { now: T1, id: 'p1' },
  )
  assert.deepEqual(saveThread(storage, thread), { ok: true })
  assert.equal(threadFingerprint(loadThread(storage)), threadFingerprint(thread))
})

test('recovering twice keeps one stable backup and never moves the original', () => {
  const storage = memoryStorage({ [THREAD_KEY]: CORRUPT })
  assert.deepEqual(recoverThread(storage), { ok: true, backupKey: THREAD_BACKUP_KEY })
  const first = storage.getItem(THREAD_BACKUP_KEY)
  assert.deepEqual(recoverThread(storage), { ok: true, backupKey: THREAD_BACKUP_KEY })
  assert.equal(storage.getItem(THREAD_BACKUP_KEY), first)
  assert.equal(storage.getItem(THREAD_KEY), CORRUPT)
})

test('trimming never opens the thread on an orphaned reply', () => {
  // Twenty question/answer pairs, then a 41st message. A count-only trim would
  // keep the last 40 and start on the answer `p0` with its question gone.
  let thread = emptyThread({ now: T0, conversationId: 'conv-1' })
  for (let i = 0; i < 20; i += 1) {
    thread = appendUser(thread, `q${i}`, { now: T0, id: `u${i}` })
    thread = appendPoet(thread, { text: `a${i}` }, { now: T0, id: `p${i}` })
  }
  thread = appendUser(thread, 'q20', { now: T1, id: 'u20' })
  assert.equal(thread.messages.length, THREAD_LIMIT - 1, 'the orphaned reply is dropped too')
  assert.equal(thread.messages[0].from, 'user', 'the thread opens on a question')
  assert.equal(thread.messages[0].id, 'u1')
  assert.equal(thread.messages.at(-1).id, 'u20')

  // Save and load apply the same rule, so the stored head agrees with memory.
  const stored = threadWith(
    Array.from({ length: 41 }, (_, i) => (i % 2 === 0 ? user(`u${i}`, `q${i}`) : poet(`p${i}`, `a${i}`))),
  )
  const storage = memoryStorage()
  assert.deepEqual(saveThread(storage, stored), { ok: true })
  const loaded = loadThread(storage)
  assert.equal(loaded.messages.length, THREAD_LIMIT - 1)
  assert.equal(loaded.messages[0].from, 'user')
})

test('clearBackup removes only the recovery copy', () => {
  const storage = memoryStorage({ [THREAD_KEY]: CORRUPT })
  assert.deepEqual(recoverThread(storage), { ok: true, backupKey: THREAD_BACKUP_KEY })
  assert.deepEqual(clearBackup(storage), { ok: true })
  assert.equal(storage.getItem(THREAD_BACKUP_KEY), null)
  assert.equal(storage.getItem(THREAD_KEY), CORRUPT, 'the conversation record is untouched')
  assert.deepEqual(clearBackup(null), { ok: false, error: 'no-storage' })
})

test('an unusable injected clock throws instead of reading the real one', () => {
  assert.throws(() => emptyThread({ now: 'not-a-date' }), /invalid `now`/)
  assert.throws(() => emptyThread({ now: null }), /invalid `now`/)
  assert.throws(() => appendUser(null, 'q', { now: 'yesterday-ish' }), /invalid `now`/)
  assert.throws(() => appendPoet(null, { text: 'a' }, { now: 1e99 }), /invalid `now`/)
  // Omitted means "the real clock", which is the one case that is allowed to move.
  assert.match(emptyThread().createdAt, /^\d{4}-\d{2}-\d{2}T/)
})

test('a non-string reply sessionId cannot shadow the valid option', () => {
  const base = threadWith([])
  assert.equal(
    appendPoet(base, { text: 'a', sessionId: 123 }, { now: T1, id: 'p1', sessionId: 'via-option' }).sessionId,
    'via-option',
  )
  assert.equal(
    appendPoet(base, { text: 'a', sessionId: { id: 'x' } }, { now: T1, id: 'p2', sessionId: 'via-option' }).sessionId,
    'via-option',
  )
})

test('the module stays free of React, the DOM and the network', () => {
  const source = readFileSync(new URL('./stoneAssistThread.js', import.meta.url), 'utf8')
  const code = source.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '')
  for (const forbidden of ['react', 'document.', 'window.', 'fetch(', 'localStorage']) {
    assert.ok(!code.includes(forbidden), `stoneAssistThread.js must not reference ${forbidden}`)
  }
})

/**
 * stoneAssistThread.js — the conversation the stone assistant keeps, on this device.
 *
 * PR 3A. This is only the data layer: the thread the floating-stone assistant
 * writes to while a reader talks to the convener, and the pure functions that
 * append to it and persist it. There is no React here, no DOM, no network and no
 * Tamil copy — a later stage mounts the UI on top of this model, and the storage
 * shape stays stable so a saved conversation can be summarised into an Olai
 * Suvadi without re-reading the screen.
 *
 * The message shape is the one `AskView` already writes (`{ id, from: 'user', text }`
 * and `{ id, from: 'poet', text, pulavar, citations, abstained, fallback, verdict }`).
 * `recordAskTurn` is not a consumer of that shape: it takes the raw backend
 * response (`response_text`, `isFallback`, `is_abstained`, `citations[].verse_id`),
 * which the caller passes separately, so the journal keeps working as it does now.
 *
 * Rules that matter and are pinned by the tests:
 *   - the input thread is never mutated; every append returns a new object,
 *     and a nested `verdict` is copied so changing it cannot reach the caller;
 *   - clocks and ids are injected, so a test can assert an exact timestamp;
 *   - an offline/fallback reply is kept in the thread but never counts as an
 *     answered turn and never sets or rotates a session id;
 *   - the session id is recorded from the first real reply and preserved; the
 *     only way to change it is an explicit `setSessionId(thread, id, { replace: true })`
 *     (PR 3B must call that when the backend issues a new session, because the
 *     thread value is what its next request sends);
 *   - a reply with no text is not a message: `appendPoet` no-ops, exactly as
 *     `appendUser` does for a blank question;
 *   - a corrupt or unknown stored shape is treated as "no thread" rather than
 *     half-restored, the raw value is left in place, and `saveThread` refuses to
 *     overwrite it until the caller recovers a backup or resets it;
 *   - the fingerprint is content-only (no ids, no timestamps, key-order
 *     independent), so the same conversation fingerprinted twice matches.
 *
 * ## Fingerprint limits and the PR 3C contract
 *
 * `threadFingerprint` is a 32-bit FNV-1a hash of the conversation content. It is
 * NOT a unique conversation identifier: two conversations with identical text
 * (the reader asking the same thing twice) hash identically by design, and any
 * 32-bit hash collides eventually. Deduplication must key on `conversationId`
 * and use the fingerprint only as a "this content is unchanged" check. Never
 * deduplicate on the fingerprint alone.
 *
 * ## Trimming
 *
 * Both `appendUser`/`appendPoet` and `saveThread`/`loadThread` keep the newest
 * `THREAD_LIMIT` messages. `appendUser` trims the question text; a reply keeps
 * its text as given, because answer formatting is the backend's.
 *
 * ## Failure modes
 *
 * The three mutators (`appendUser`, `appendPoet`, `setSessionId`) throw a
 * `TypeError` when handed something that is neither a valid thread nor
 * `null`/`undefined`: they never replace the reader's conversation with a new
 * one. An injected `now` that is present but unparseable also throws, rather
 * than quietly reading the real clock. Every other export returns a value — a
 * thread, a state string, or an `{ ok: false, error }` result — and never throws.
 *
 * ## Known limits
 *
 * - Two tabs on one device race: the last `saveThread` wins and the other tab's
 *   turns are lost. This store has no cross-tab coordination.
 * - `normalizeThread` requires `conversationId`, `createdAt` and `updatedAt`, so
 *   the older `open_sangam_avai_app_thread:<poet>` records that `AskView` still
 *   keeps cannot be read by this module as they stand.
 */

/** Storage key for this device's stone-assistant conversation. */
export const THREAD_KEY = 'open_sangam_avai_stone_assist_v1'

/**
 * Where `recoverThread` copies an unreadable record. The original stays under
 * `THREAD_KEY` until the caller resets it explicitly.
 */
export const THREAD_BACKUP_KEY = 'open_sangam_avai_stone_assist_v1_backup'

/**
 * Messages kept per conversation. Older messages fall off the front; the
 * original conversation is still the journal's business, not this file's.
 */
export const THREAD_LIMIT = 40

const FROM = new Set(['user', 'poet'])

let sequence = 0

/**
 * Accept a Date, an ISO string or epoch ms; always return one ISO string.
 *
 * An omitted `now` means "the real clock". A `now` that was supplied but cannot
 * be read throws: falling back to the real clock would hide a caller bug and turn
 * an exact-timestamp test into a flaky one.
 */
function toIso(value) {
  if (value === undefined) return new Date().toISOString()
  const parsed = value instanceof Date ? value : value === null ? new Date(Number.NaN) : new Date(value)
  if (Number.isNaN(parsed.getTime())) throw new TypeError('stoneAssistThread: invalid `now` value')
  return parsed.toISOString()
}

/** Fallback id generator; callers inject their own for deterministic tests. */
function nextId(seed) {
  sequence += 1
  return `m${seed.toString(36)}${sequence.toString(36)}`
}

function resolveId(id, seed) {
  if (typeof id === 'function') {
    const made = id()
    return typeof made === 'string' && made ? made : nextId(seed)
  }
  if (typeof id === 'string' && id) return id
  return nextId(seed)
}

function seedOf(at) {
  const parsed = Date.parse(at)
  return Number.isFinite(parsed) ? parsed : 0
}

/**
 * A verdict is stored as a deep copy: the thread owns its data, not the caller's,
 * so a later mutation of the returned verdict (including its nested gates) cannot
 * reach the object the caller handed in.
 */
function copyVerdict(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return null
  try {
    return JSON.parse(JSON.stringify(value))
  } catch {
    return null
  }
}

function isMessage(value) {
  return (
    Boolean(value) &&
    typeof value === 'object' &&
    typeof value.id === 'string' &&
    value.id !== '' &&
    FROM.has(value.from) &&
    typeof value.text === 'string'
  )
}

/**
 * One stored message, with only the fields this module understands. A poet
 * message keeps the same optional fields `AskView` builds a reply with; a user
 * message is only ever `{ id, from, text }`.
 */
function normalizeMessage(value) {
  if (!isMessage(value)) return null
  if (value.from === 'user') return { id: value.id, from: 'user', text: value.text }
  return {
    id: value.id,
    from: 'poet',
    text: value.text,
    pulavar: typeof value.pulavar === 'string' && value.pulavar ? value.pulavar : null,
    citations: Array.isArray(value.citations) ? value.citations.filter((id) => typeof id === 'string' && id) : [],
    abstained: Boolean(value.abstained),
    fallback: Boolean(value.fallback),
    verdict: copyVerdict(value.verdict),
  }
}

/**
 * A thread this module can work with, or `null` when the value is not one.
 * One unreadable message invalidates the whole record: half a conversation is
 * worse than none, because a later summary would silently drop part of it.
 */
function normalizeThread(value) {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return null
  if (typeof value.conversationId !== 'string' || !value.conversationId) return null
  if (typeof value.createdAt !== 'string' || !value.createdAt) return null
  if (typeof value.updatedAt !== 'string' || !value.updatedAt) return null
  if (!Array.isArray(value.messages)) return null
  const messages = []
  for (const entry of value.messages) {
    const message = normalizeMessage(entry)
    if (!message) return null
    messages.push(message)
  }
  return {
    conversationId: value.conversationId,
    sessionId: typeof value.sessionId === 'string' && value.sessionId ? value.sessionId : null,
    messages,
    createdAt: value.createdAt,
    updatedAt: value.updatedAt,
  }
}

/**
 * The thread to append to. `null`/`undefined` starts a new conversation, which
 * is what a first turn passes in; any other value that cannot be read throws
 * rather than quietly replacing the reader's conversation with a new one.
 */
function requireThread(thread, at) {
  if (thread === undefined || thread === null) return emptyThread({ now: at })
  const normalized = normalizeThread(thread)
  if (!normalized) throw new TypeError('stoneAssistThread: invalid thread shape')
  return normalized
}

/**
 * A new conversation. `now` fixes created/updated timestamps and the fallback
 * conversation id; pass `conversationId` to pin it exactly.
 */
export function emptyThread({ now, conversationId } = {}) {
  const at = toIso(now)
  const id =
    typeof conversationId === 'string' && conversationId
      ? conversationId
      : `assist-${at.replace(/[^0-9]/g, '').slice(0, 14)}-${(sequence += 1).toString(36)}`
  return { conversationId: id, sessionId: null, messages: [], createdAt: at, updatedAt: at }
}

/**
 * Apply a session id to a thread that is already normalised.
 *
 * Internal on purpose: `appendPoet` holds a normalised thread and must not pay
 * for a second `requireThread` pass, which would deep-copy every stored verdict
 * again on each reply.
 */
function withSession(thread, sessionId, { replace = false } = {}) {
  if (typeof sessionId !== 'string' || !sessionId.trim()) return thread
  if (thread.sessionId && !replace) return thread
  return { ...thread, sessionId: sessionId.trim() }
}

/**
 * Record the backend session. The first real reply wins by default; pass
 * `{ replace: true }` to rotate it when the backend issues a new one (PR 3B
 * must do that, because this value is what its next request sends). A blank
 * value is ignored, and a fallback reply never reaches this function.
 *
 * @throws {TypeError} when `thread` is neither a valid thread nor `null`/`undefined`.
 */
export function setSessionId(thread, sessionId, { replace = false } = {}) {
  return withSession(requireThread(thread), sessionId, { replace })
}

/**
 * The newest `THREAD_LIMIT` messages, never opening on an orphaned reply.
 *
 * Trimming by count alone can cut a turn in half, leaving a poet answer at index
 * 0 with the question that produced it gone. A summary built from these messages
 * must not open on an answer, so a leading reply goes too when its question was
 * the message that fell off. One rule, applied on append, save and load.
 */
function trimMessages(messages) {
  const kept = messages.slice(-THREAD_LIMIT)
  if (kept.length > 1 && kept[0].from === 'poet') return kept.slice(1)
  return kept
}

function withMessage(thread, message, at) {
  const messages = trimMessages([...thread.messages, message])
  return { ...thread, messages, updatedAt: at }
}

/**
 * Append the reader's question. The text is trimmed; blank text is a no-op that
 * returns the thread unchanged (as a normalized copy).
 *
 * @throws {TypeError} when `thread` is neither a valid thread nor `null`/`undefined`.
 */
export function appendUser(thread, text, { now, id } = {}) {
  const at = toIso(now)
  const base = requireThread(thread, at)
  const clean = typeof text === 'string' ? text.trim() : ''
  if (!clean) return base
  return withMessage(base, { id: resolveId(id, seedOf(at)), from: 'user', text: clean }, at)
}

/**
 * Append the convener's reply. A reply with no text is not a message: it is a
 * no-op, so an empty bubble can never reach the thread. A fallback (offline)
 * reply is kept — the reader needs to see it — but it does not set or rotate the
 * session id and does not count as an answered turn.
 *
 * @throws {TypeError} when `thread` is neither a valid thread nor `null`/`undefined`.
 */
export function appendPoet(thread, reply = {}, { now, id, sessionId } = {}) {
  const at = toIso(now)
  const base = requireThread(thread, at)
  const source = reply && typeof reply === 'object' ? reply : {}
  const text = typeof source.text === 'string' ? source.text : ''
  if (!text.trim()) return base
  const message = {
    id: resolveId(id, seedOf(at)),
    from: 'poet',
    text,
    pulavar: typeof source.pulavar === 'string' && source.pulavar ? source.pulavar : null,
    citations: Array.isArray(source.citations) ? source.citations.filter((c) => typeof c === 'string' && c) : [],
    abstained: Boolean(source.abstained),
    fallback: Boolean(source.fallback),
    verdict: copyVerdict(source.verdict),
  }
  const next = withMessage(base, message, at)
  if (message.fallback) return next
  // A malformed payload's non-string `sessionId` must not shadow the valid option
  // (a number/object is truthy, and `withSession` would reject it, dropping the id).
  const fromReply = typeof source.sessionId === 'string' ? source.sessionId : undefined
  return withSession(next, fromReply || sessionId)
}

/** The raw stored value, or null. A throwing `getItem` is treated as absent. */
function readRaw(storage) {
  if (!storage || typeof storage.getItem !== 'function') return null
  try {
    return storage.getItem(THREAD_KEY)
  } catch {
    return null
  }
}

/**
 * `'missing'` (nothing stored), `'ok'` (a readable conversation) or
 * `'unreadable'` (corrupt JSON or an unknown shape). Callers use this to show
 * the recovery prompt instead of silently starting a new conversation.
 */
export function threadRecoveryState(storage) {
  const raw = readRaw(storage)
  if (typeof raw !== 'string' || raw === '') return 'missing'
  try {
    return normalizeThread(JSON.parse(raw)) ? 'ok' : 'unreadable'
  } catch {
    return 'unreadable'
  }
}

/**
 * Copy an unreadable stored value to `THREAD_BACKUP_KEY` so it can be inspected
 * or restored by hand. The original is never modified or removed here: a failed
 * backup leaves it exactly as it was.
 *
 * @returns {{ok: true, backupKey: string} | {ok: false, error: string}}
 */
export function recoverThread(storage) {
  if (!storage || typeof storage.setItem !== 'function') return { ok: false, error: 'no-storage' }
  const raw = readRaw(storage)
  if (typeof raw !== 'string' || raw === '') return { ok: false, error: 'nothing-to-recover' }
  if (threadRecoveryState(storage) === 'ok') return { ok: false, error: 'readable' }
  try {
    storage.setItem(THREAD_BACKUP_KEY, raw)
    return { ok: true, backupKey: THREAD_BACKUP_KEY }
  } catch (error) {
    return { ok: false, error: (error && error.message) || 'backup-failed' }
  }
}

/** The stored conversation, or a fresh empty thread. Never throws. */
export function loadThread(storage) {
  const raw = readRaw(storage)
  if (typeof raw !== 'string' || raw === '') return emptyThread()
  let parsed
  try {
    parsed = normalizeThread(JSON.parse(raw))
  } catch {
    parsed = null
  }
  if (!parsed) return emptyThread()
  return { ...parsed, messages: trimMessages(parsed.messages) }
}

/**
 * Persist the conversation. The result is explicit so a caller can tell the
 * reader when nothing was saved; the in-memory thread is untouched either way.
 *
 * The stored conversation is trimmed to `THREAD_LIMIT`. An unreadable stored
 * value blocks the write (`'unreadable-store'`) so a corrupt record is never
 * silently replaced by an empty one: recover it with `recoverThread`, or start
 * over deliberately with `clearThread`, or pass `{ allowOverwrite: true }` after
 * taking your own copy.
 *
 * @returns {{ok: true} | {ok: false, error: string}}
 */
export function saveThread(storage, thread, { allowOverwrite = false } = {}) {
  const normalized = normalizeThread(thread)
  if (!normalized) return { ok: false, error: 'invalid-thread' }
  if (!storage || typeof storage.setItem !== 'function') return { ok: false, error: 'no-storage' }
  if (!allowOverwrite && threadRecoveryState(storage) === 'unreadable') {
    return { ok: false, error: 'unreadable-store' }
  }
  try {
    const capped = { ...normalized, messages: trimMessages(normalized.messages) }
    storage.setItem(THREAD_KEY, JSON.stringify(capped))
    return { ok: true }
  } catch (error) {
    return { ok: false, error: (error && error.message) || 'write-failed' }
  }
}

/**
 * Remove only this conversation's key. Other local data is left alone, including
 * the recovery backup — `clearBackup` is the only export that deletes that. This
 * is also the explicit reset that lets a save proceed after an unreadable record.
 */
export function clearThread(storage) {
  if (!storage || typeof storage.removeItem !== 'function') return { ok: false, error: 'no-storage' }
  try {
    storage.removeItem(THREAD_KEY)
    return { ok: true }
  } catch (error) {
    return { ok: false, error: (error && error.message) || 'remove-failed' }
  }
}

/**
 * Remove the recovery copy that `recoverThread` wrote. The conversation itself is
 * untouched; this is the only export that deletes the backup, so a corrupt-record
 * copy does not outlive the conversation on the reader's device forever.
 *
 * @returns {{ok: true} | {ok: false, error: string}}
 */
export function clearBackup(storage) {
  if (!storage || typeof storage.removeItem !== 'function') return { ok: false, error: 'no-storage' }
  try {
    storage.removeItem(THREAD_BACKUP_KEY)
    return { ok: true }
  } catch (error) {
    return { ok: false, error: (error && error.message) || 'remove-failed' }
  }
}

/** True only when the convener actually answered something. */
export function hasAnsweredTurn(thread) {
  const base = normalizeThread(thread)
  if (!base) return false
  return base.messages.some((m) => m.from === 'poet' && !m.fallback && m.text.trim() !== '')
}

/** Questions asked — the same "turn" meaning `avaiJournal.entryTurnCount` uses. */
export function turnCount(thread) {
  const base = normalizeThread(thread)
  return base ? base.messages.filter((m) => m.from === 'user').length : 0
}

/** Order-independent JSON so an object's key insertion order cannot move a hash. */
function canonicalJson(value) {
  if (Array.isArray(value)) return `[${value.map(canonicalJson).join(',')}]`
  if (value && typeof value === 'object') {
    const pairs = Object.keys(value)
      .sort()
      .map((key) => `${JSON.stringify(key)}:${canonicalJson(value[key])}`)
    return `{${pairs.join(',')}}`
  }
  return JSON.stringify(value) ?? 'null'
}

function fnv1a(text) {
  let hash = 0x811c9dc5
  for (let i = 0; i < text.length; i += 1) {
    hash ^= text.charCodeAt(i)
    hash = Math.imul(hash, 0x01000193) >>> 0
  }
  return hash.toString(16).padStart(8, '0')
}

/**
 * A stable content fingerprint of the conversation: `"<messageCount>-<hash>"`.
 *
 * Ids, timestamps and the conversation id are excluded, and objects are
 * canonicalised, so the same conversation fingerprinted twice matches and only
 * real content changes move it.
 *
 * This is NOT a unique conversation identifier — see the module header. PR 3C
 * must deduplicate on `conversationId` plus this fingerprint, never on the
 * 32-bit hash alone.
 */
export function threadFingerprint(thread) {
  const base = normalizeThread(thread)
  if (!base) return '0-811c9dc5'
  const canonical = base.messages
    .map((m) =>
      m.from === 'user'
        ? `u\u001f${m.text}`
        : [
            'p',
            m.pulavar || '',
            m.text,
            (m.citations || []).join(','),
            m.abstained ? 1 : 0,
            m.fallback ? 1 : 0,
            m.verdict ? canonicalJson(m.verdict) : '',
          ].join('\u001f'),
    )
    .join('\u001e')
  return `${base.messages.length}-${fnv1a(canonical)}`
}

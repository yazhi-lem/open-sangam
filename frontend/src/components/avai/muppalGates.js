/**
 * muppalGates.js — read the முப்பால் verdict out of an Avai answer.
 *
 * Pure and DOM-free so it can be unit-tested; `MuppalVerdict.jsx` only renders
 * what this returns.
 *
 * The shape the backend actually ships today (`agents/avai/api/schemas.py`,
 * `MuppalVerdict` / `MuppalGateVerdict`, filled by `HarnessResult.to_dict()`
 * in `agents/avai/harness.py` and attached at `api/app.py`):
 *
 *   "muppal": {
 *     "overall": false,
 *     "failed_gates": ["porul"],
 *     "gates": {
 *       "aram":  { "gate": "aram", "passed": true,  "score": 1.0,
 *                  "reasons": [], "evidence": { ... } },
 *       "porul": { ... }, "inbam": { ... }
 *     }
 *   }
 *
 * #157 is still open, so the flat contract discussed on #158
 * (`verdict: { aram: { passed, reason? }, ... }`) is accepted too: if there is
 * no `gates` object, the verdict itself is read as the gate map and `reason`
 * is accepted alongside `reasons`. Neither shape is invented here — whichever
 * one arrives, an unreadable gate is "unknown", never "pass".
 *
 * `weights`/`score` are machine detail from the harness; the UI shows pass,
 * fail or unknown, and the Tamil reason the gate supplied.
 */

/** The three gates, in the order the harness composes them. */
export const MUPPAL_GATES = [
  { key: 'aram', ta: 'அறம்', en: 'Aram', questionTa: 'உண்மையும் நேர்மையும்', questionEn: 'True and right' },
  { key: 'porul', ta: 'பொருள்', en: 'Porul', questionTa: 'பொருண்மை நிறைவு', questionEn: 'Carries the substance' },
  { key: 'inbam', ta: 'இன்பம்', en: 'Inbam', questionTa: 'இயல்பான நடை', questionEn: 'Reads well' },
]

/** Shown when a gate is neither pass nor fail. Never silently a pass. */
export const UNKNOWN_LABEL = { ta: 'தெரியவில்லை', en: 'unknown' }

function isPlainObject(value) {
  return Boolean(value) && typeof value === 'object' && !Array.isArray(value)
}

function reasonsOf(candidate) {
  const reasons = []
  const collect = (value) => {
    if (typeof value === 'string' && value.trim()) reasons.push(value.trim())
    else if (Array.isArray(value)) {
      for (const entry of value) {
        if (typeof entry === 'string' && entry.trim()) reasons.push(entry.trim())
      }
    }
  }
  collect(candidate.reasons)
  collect(candidate.reason)
  // `failed_gates` is a gate name, not a reason; evidence is machine detail.
  return [...new Set(reasons)]
}

function readGate(candidate) {
  if (!isPlainObject(candidate)) {
    return { state: 'unknown', score: null, reasons: [] }
  }
  const state =
    candidate.passed === true ? 'pass' : candidate.passed === false ? 'fail' : 'unknown'
  const score =
    typeof candidate.score === 'number' && candidate.score >= 0 && candidate.score <= 1
      ? candidate.score
      : null
  return { state, score, reasons: reasonsOf(candidate) }
}

/**
 * The verdict object of an answer, from either field name, or `null` when the
 * answer carries none (then the UI renders nothing at all).
 */
export function verdictFrom(response) {
  const candidate = response?.muppal ?? response?.verdict ?? null
  return isPlainObject(candidate) ? candidate : null
}

/**
 * Three render-ready gates, or `null` when there is no verdict to read.
 * A gate the backend did not send is `unknown`; a gate sent without a boolean
 * `passed` is `unknown`; only an explicit `passed: true` is `pass`.
 */
export function muppalGates(verdict) {
  if (!isPlainObject(verdict)) return null
  const source = isPlainObject(verdict.gates) ? verdict.gates : verdict

  return MUPPAL_GATES.map((gate) => ({ ...gate, ...readGate(source[gate.key]) }))
}

/**
 * The only thing worth keeping from an answer's verdict: the three gate states.
 *
 * `evidence` is machine detail (`harness.py` says "never shown to the user
 * raw"), so it is dropped here rather than carried on the message object and
 * written into localStorage with the thread — a long conversation would
 * otherwise fill the chat-history quota with spans and ids, and `saveChat`
 * swallows quota errors.
 *
 * Returns `null` when the answer has no verdict, so callers persist nothing.
 */
export function muppalSummary(response) {
  return muppalGates(verdictFrom(response))
}

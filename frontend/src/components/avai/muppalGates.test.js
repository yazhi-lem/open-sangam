/**
 * The verdict reader, tested against the shape the backend actually ships
 * (`agents/avai/api/schemas.py`) and the flat shape #158 agreed on while #157
 * was still open. The rendering rules live here too: unknown is never pass.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import {
  MUPPAL_GATES,
  UNKNOWN_LABEL,
  muppalGates,
  muppalSummary,
  normalizeGates,
  verdictFrom,
} from './muppalGates.js'

/** `HarnessResult.to_dict()` — what /avai/ask puts in `muppal`. */
function shippedVerdict(overrides = {}) {
  const gate = (name, passed, reasons = []) => ({
    gate: name,
    passed,
    score: passed ? 1 : 0,
    reasons,
    evidence: {},
  })
  return {
    overall: true,
    failed_gates: [],
    gates: {
      aram: gate('aram', true),
      porul: gate('porul', true),
      inbam: gate('inbam', true),
    },
    ...overrides,
  }
}

const states = (gates) => Object.fromEntries(gates.map((gate) => [gate.key, gate.state]))

test('all three gates pass', () => {
  const gates = muppalGates(shippedVerdict())

  assert.deepEqual(gates.map((gate) => gate.key), ['aram', 'porul', 'inbam'])
  assert.deepEqual(states(gates), { aram: 'pass', porul: 'pass', inbam: 'pass' })
})

test('one failed gate is a fail, with the gate Tamil name and its reason', () => {
  const verdict = shippedVerdict({
    overall: false,
    failed_gates: ['porul'],
    gates: {
      aram: { gate: 'aram', passed: true, score: 1, reasons: [], evidence: {} },
      porul: {
        gate: 'porul',
        passed: false,
        score: 0.2,
        reasons: ['உரிப்பொருள் இல்லை'],
        evidence: {},
      },
      inbam: { gate: 'inbam', passed: true, score: 0.9, reasons: [], evidence: {} },
    },
  })

  const gates = muppalGates(verdict)
  const porul = gates.find((gate) => gate.key === 'porul')

  assert.deepEqual(states(gates), { aram: 'pass', porul: 'fail', inbam: 'pass' })
  assert.equal(porul.ta, 'பொருள்')
  assert.deepEqual(porul.reasons, ['உரிப்பொருள் இல்லை'])
})

test('a gate the backend did not send is unknown, never pass', () => {
  const verdict = shippedVerdict()
  delete verdict.gates.inbam

  const gates = muppalGates(verdict)

  assert.equal(states(gates).inbam, 'unknown')
  assert.deepEqual(gates.find((gate) => gate.key === 'inbam').reasons, [])
})

test('a gate sent without a boolean passed is unknown, never pass', () => {
  for (const passed of [undefined, null, 'true', 1, 0]) {
    const verdict = shippedVerdict({
      gates: { inbam: { gate: 'inbam', passed, score: 1, reasons: [], evidence: {} } },
    })

    assert.equal(states(muppalGates(verdict)).inbam, 'unknown', `passed=${String(passed)}`)
  }
})

test('a verdict with no gate map at all reads three unknowns, not three passes', () => {
  const gates = muppalGates({ overall: false, failed_gates: ['aram'] })

  assert.deepEqual(states(gates), { aram: 'unknown', porul: 'unknown', inbam: 'unknown' })
})

test('no verdict in the answer means nothing to render', () => {
  assert.equal(verdictFrom({ response_text: 'x' }), null)
  assert.equal(muppalGates(null), null)
  assert.equal(muppalGates(undefined), null)
  assert.equal(muppalGates('passed'), null)
  assert.equal(muppalGates([]), null)

  assert.equal(verdictFrom(null), null)
  assert.equal(verdictFrom({ muppal: null }), null)
})

test('the flat contract from #158 is read too', () => {
  const flat = {
    aram: { passed: true },
    porul: { passed: false, reason: 'முதற்பொருள் இல்லை' },
    inbam: { passed: true },
  }

  assert.deepEqual(verdictFrom({ verdict: flat }), flat)
  const gates = muppalGates(flat)

  assert.deepEqual(states(gates), { aram: 'pass', porul: 'fail', inbam: 'pass' })
  assert.deepEqual(gates.find((gate) => gate.key === 'porul').reasons, ['முதற்பொருள் இல்லை'])
})

test('muppal wins over verdict when both are present', () => {
  const shipped = shippedVerdict()
  const flat = { aram: { passed: false } }

  assert.equal(verdictFrom({ muppal: shipped, verdict: flat }), shipped)
})

test('a score outside 0..1 is dropped, not shown as a percentage', () => {
  const verdict = shippedVerdict({
    gates: { aram: { gate: 'aram', passed: true, score: 7, reasons: [], evidence: {} } },
  })

  assert.equal(muppalGates(verdict)[0].score, null)
})

test('the persisted projection carries no harness evidence', () => {
  const verdict = shippedVerdict({
    gates: {
      aram: {
        gate: 'aram',
        passed: false,
        score: 0.4,
        reasons: ['சான்று பொருந்தவில்லை'],
        evidence: { spans: ['ஜனம்'], ids: ['kurunthokai_40'], counts: { impure: 1 } },
      },
    },
  })

  const summary = muppalSummary({ muppal: verdict })
  const serialized = JSON.stringify(summary)

  assert.ok(!serialized.includes('evidence'))
  assert.ok(!serialized.includes('spans'))
  assert.ok(!serialized.includes('kurunthokai_40'))
  // What the component reads survives the projection.
  const aram = summary.find((gate) => gate.key === 'aram')
  assert.equal(aram.state, 'fail')
  assert.deepEqual(aram.reasons, ['சான்று பொருந்தவில்லை'])
  assert.equal(aram.score, 0.4)
})

test('an answer with no verdict projects to nothing', () => {
  assert.equal(muppalSummary({ response_text: 'x' }), null)
  assert.equal(muppalSummary(null), null)
})

test('the projection keeps the muppal-over-verdict precedence', () => {
  const shipped = shippedVerdict()
  const flat = { aram: { passed: false }, porul: { passed: false }, inbam: { passed: false } }

  const states = Object.fromEntries(
    muppalSummary({ muppal: shipped, verdict: flat }).map((gate) => [gate.key, gate.state]),
  )

  assert.deepEqual(states, { aram: 'pass', porul: 'pass', inbam: 'pass' })
})

test('the three gate names are the ones the harness composes', () => {
  assert.deepEqual(MUPPAL_GATES.map((gate) => gate.key), ['aram', 'porul', 'inbam'])
  assert.deepEqual(MUPPAL_GATES.map((gate) => gate.ta), ['அறம்', 'பொருள்', 'இன்பம்'])
  assert.equal(UNKNOWN_LABEL.ta, 'தெரியவில்லை')
})

test('a projected gate without reasons does not break the render path', () => {
  // What a thread saved by another build can hold: the array the component
  // accepts, minus the field it reads unconditionally.
  const projected = [
    { key: 'aram', ta: 'அறம்', state: 'pass' },
    { key: 'porul', ta: 'பொருள்', state: 'fail', score: 0.2 },
    { key: 'inbam', ta: 'இன்பம்', state: 'pass', score: 0.9 },
  ]

  const gates = normalizeGates(projected)

  assert.equal(gates.length, 3)
  for (const gate of gates) {
    assert.deepEqual(gate.reasons, [], `${gate.key}.reasons is not an array`)
  }
  // The component reads `gate.reasons.length` and maps over it; both are safe.
  assert.equal(gates.filter((gate) => gate.reasons.length > 0).length, 0)
  assert.deepEqual(gates.flatMap((gate) => gate.reasons), [])
})

test('a projected gate with an unusable state reads unknown, never pass', () => {
  const gates = normalizeGates([
    { key: 'aram', ta: 'அறம்', state: 'PASS', reasons: [] },
    { key: 'porul', ta: 'பொருள்', reasons: [] },
    { key: 'inbam', ta: 'இன்பம்', state: null, reasons: [] },
  ])

  assert.deepEqual(gates.map((gate) => gate.state), ['unknown', 'unknown', 'unknown'])
})

test('a projection is normalised field by field', () => {
  const gates = normalizeGates([
    { key: 'aram', ta: 'அறம்', state: 'fail', score: 7, reasons: ['ஒன்று', '', 3] },
    { key: 'porul', ta: 'பொருள்', state: 'pass', score: 0.5, reasons: 'not-an-array' },
    { ta: 'இன்பம்', state: 'pass', score: 1 },
  ])

  assert.equal(gates[0].score, null, 'an out-of-range score is dropped')
  assert.deepEqual(gates[0].reasons, ['ஒன்று'], 'non-strings are dropped')
  assert.deepEqual(gates[1].reasons, [])
  assert.equal(gates[2].key, 'gate-2', 'a missing key still gets a stable one')
})

test('nothing renderable normalises to null', () => {
  assert.equal(normalizeGates(null), null)
  assert.equal(normalizeGates(undefined), null)
  assert.equal(normalizeGates([]), null)
  assert.equal(normalizeGates(['nope', 3, null]), null)
  // A verdict object with no gate map is three unknowns, never three passes —
  // the rule `muppalGates` already documents and tests.
  assert.deepEqual(
    normalizeGates({}).map((gate) => gate.state),
    ['unknown', 'unknown', 'unknown'],
  )
})

test('normalising a raw verdict agrees with reading it', () => {
  const verdict = shippedVerdict({ gates: { porul: { gate: 'porul', passed: false, score: 0.2, reasons: ['குறை'] } } })

  assert.deepEqual(
    normalizeGates(verdict).map((gate) => [gate.key, gate.state]),
    muppalGates(verdict).map((gate) => [gate.key, gate.state]),
  )
  assert.deepEqual(normalizeGates(verdict)[1].reasons, ['குறை'])
})

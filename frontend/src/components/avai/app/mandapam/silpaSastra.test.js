import test from 'node:test'
import assert from 'node:assert/strict'
import { TORANA_DISTANCE, PANCHARATHA_OUTER_HALF, PANCHARATHA_PROJECTION } from './mandapamPlan.js'
import {
  ADHISHTHANA,
  AVENUES,
  GOPURA_TYPES,
  PADA,
  PRAKARA,
  PRASTARA,
  courses,
  gopuraMassing,
  gopuraPlanParts,
  gopuraStoreys,
  kalasaCount,
  prakaraSegments,
} from './silpaSastra.js'

const close = (a, b, eps = 1e-9) => Math.abs(a - b) < eps

test('mouldings keep the Mayamata order, bottom to top', () => {
  assert.deepEqual(
    ADHISHTHANA.map((c) => c.id),
    ['upana', 'jagati', 'kumuda', 'kampa', 'kantha', 'kampa', 'pattika'],
  )
  assert.deepEqual(PRASTARA.map((c) => c.id), ['uttira', 'vajana', 'kapota', 'vyalavari'])
  assert.equal(PADA[0].id, 'sadura')
  assert.equal(PADA.at(-1).id, 'potika')
  // The neck (kaṇṭha) is recessed: nothing juts less.
  assert.equal(Math.min(...ADHISHTHANA.map((c) => c.reach)), ADHISHTHANA[4].reach)
  // The cornice juts furthest.
  assert.equal(Math.max(...PRASTARA.map((c) => c.reach)), PRASTARA[2].reach)
})

test('courses stack without gaps and fill the height', () => {
  for (const order of [ADHISHTHANA, PRASTARA, PADA]) {
    const stack = courses(order, 3.2)
    assert.equal(stack[0].y0, 0)
    assert.ok(close(stack.at(-1).y1, 3.2))
    stack.slice(1).forEach((c, i) => assert.ok(close(c.y0, stack[i].y1)))
  }
})

test('five gateway types with Kāśyapa storey ranges, inner to outer', () => {
  assert.deepEqual(
    GOPURA_TYPES.map((g) => [g.prakara, ...g.storeys]),
    [[1, 1, 3], [2, 2, 4], [3, 3, 5], [4, 4, 6], [5, 5, 7]],
  )
  assert.equal(gopuraStoreys(5), 7)
  assert.equal(gopuraStoreys(4, 'min'), 4)
  assert.throws(() => gopuraStoreys(6))
})

test('gateway plans match the Mayamata parts for five and seven storeys', () => {
  assert.equal(gopuraPlanParts(5).breadth, 14)
  assert.deepEqual(gopuraPlanParts(7), { breadth: 18, depth: 16 })
})

test('storeys narrow and shorten upward, with an odd row of kalaśas', () => {
  for (const n of [1, 3, 5, 6, 7]) {
    const g = gopuraMassing(n)
    assert.equal(g.tiers.length, n)
    assert.equal(g.kalasas % 2, 1)
    assert.ok(g.kalasas >= n)
    g.tiers.slice(1).forEach((t, i) => {
      const below = g.tiers[i]
      assert.ok(t.breadth < below.breadth && t.depth < below.depth && t.height < below.height)
      assert.ok(close(t.y, below.y + below.height))
    })
    assert.ok(g.tiers[0].breadth < g.base.breadth)
    assert.ok(g.base.door.height < g.base.height)
  }
  assert.equal(kalasaCount(6), 7)
})

test('a seven-storey gateway is tall but not a needle', () => {
  const g = gopuraMassing(7)
  const ratio = g.height / g.base.breadth
  assert.ok(ratio > 1.3 && ratio < 2.0, `height/breadth ${ratio.toFixed(2)}`)
  assert.ok(g.height > gopuraMassing(6).height)
})

test('the enclosure wraps the courtyard and the torana, and leaves the gates open', () => {
  assert.ok(PRAKARA.half > PANCHARATHA_OUTER_HALF + PANCHARATHA_PROJECTION)
  const mainGate = gopuraMassing(gopuraStoreys(PRAKARA.gates[0].prakara), PRAKARA.part)
  assert.ok(PRAKARA.half - mainGate.base.depth / 2 > TORANA_DISTANCE, 'gateway clears the torana')

  const segs = prakaraSegments()
  const wallLength = segs.reduce((s, w) => s + w.length, 0)
  const gaps = PRAKARA.gates.reduce(
    (s, g) => s + gopuraPlanParts(gopuraStoreys(g.prakara)).breadth * PRAKARA.part,
    0,
  )
  assert.ok(close(wallLength + gaps, 8 * PRAKARA.half, 1e-6))
  for (const w of segs) {
    const onX = close(Math.abs(w.x), PRAKARA.half, 1e-6)
    const onZ = close(Math.abs(w.z), PRAKARA.half, 1e-6)
    assert.ok(onX || onZ)
    // No wall piece stands in a gateway's opening on the axes.
    const along = onX ? Math.abs(w.z) : Math.abs(w.x)
    assert.ok(along + 1e-6 >= w.length / 2)
  }
})

test('the tables and the wall segments are frozen all the way down', () => {
  const segs = prakaraSegments()
  const writes = [
    () => (ADHISHTHANA[0].parts = 9),
    () => GOPURA_TYPES[4].storeys.push(9),
    () => (PRAKARA.gates[0].avenue = 1),
    () => segs.push({}),
    () => (segs[0].length = 0),
  ]
  for (const write of writes) assert.throws(write, TypeError)
})

test('an opening wider than a wall segment leaves no wall lost or misplaced', () => {
  const wide = { ...PRAKARA, half: 50, wall: { ...PRAKARA.wall, segment: 4 } }
  const segs = prakaraSegments(wide)
  const gap = (g) => gopuraPlanParts(gopuraStoreys(g.prakara)).breadth * wide.part
  assert.ok(gap(wide.gates[0]) > 4 * wide.wall.segment)
  const wallLength = segs.reduce((s, w) => s + w.length, 0)
  const gaps = wide.gates.reduce((s, g) => s + gap(g), 0)
  assert.ok(close(wallLength + gaps, 8 * wide.half, 1e-6))
  for (const w of segs) {
    assert.ok(w.length > 0)
    const onX = close(Math.abs(w.x), wide.half, 1e-6)
    const axis = onX ? (w.x > 0 ? 0 : Math.PI) : w.z > 0 ? Math.PI / 2 : (3 * Math.PI) / 2
    const gate = wide.gates.find((g) => close(AVENUES[g.avenue], axis, 1e-6))
    const along = onX ? Math.abs(w.z) : Math.abs(w.x)
    assert.ok(along - w.length / 2 + 1e-6 >= gap(gate) / 2, 'no wall inside an opening')
  }
})

test('bad input throws a RangeError instead of hanging or guessing', () => {
  for (const n of [0, -1, 2.5, Number.NaN]) {
    assert.throws(() => gopuraMassing(n), RangeError)
    assert.throws(() => gopuraPlanParts(n), RangeError)
  }
  assert.throws(() => gopuraStoreys(5, 'maxx'), RangeError)
  for (const segment of [0, -6, Number.NaN]) {
    assert.throws(() => prakaraSegments({ ...PRAKARA, wall: { ...PRAKARA.wall, segment } }), RangeError)
  }
  assert.throws(() => prakaraSegments({ ...PRAKARA, half: 0 }), RangeError)
  assert.throws(() => gopuraMassing(7, 0), RangeError)
  assert.throws(() => courses(PRASTARA, -1), RangeError)
  assert.throws(() => courses([], 2), RangeError)
  // A course with no parts, a gate off the wall, two gates on one avenue: each
  // used to produce a quiet wrong drawing instead of a RangeError.
  assert.throws(() => courses([{ id: 'kampa', parts: 0 }], 2), RangeError)
  assert.throws(() => prakaraSegments({ ...PRAKARA, gates: [{ avenue: 9, prakara: 5 }] }), RangeError)
  assert.throws(
    () => prakaraSegments({ ...PRAKARA, gates: [{ avenue: 0, prakara: 5 }, { avenue: 0, prakara: 4 }] }),
    RangeError,
  )
})

test('every gate names one of the four avenues, once', () => {
  assert.deepEqual(PRAKARA.gates.map((g) => g.avenue).sort(), [0, 1, 2, 3])
})

test('every course has a key unique within its stack', () => {
  for (const order of [ADHISHTHANA, PRASTARA, PADA]) {
    const keys = courses(order, 2).map((c) => c.key)
    assert.equal(new Set(keys).size, keys.length)
  }
})

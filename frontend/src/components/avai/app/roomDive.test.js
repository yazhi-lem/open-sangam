import test from 'node:test'
import assert from 'node:assert/strict'
import { diveOrigin, diveToRoom } from './roomDive.js'

const rect = { left: 100, top: 80, width: 120, height: 120 }

/** A page with (or without) the bubble, and a view transition that can be ended by hand. */
function page({ bubble = true, calm = false, api = true } = {}) {
  const props = {}
  const el = { getBoundingClientRect: () => rect }
  const doc = {
    querySelector: () => (bubble ? el : null),
    documentElement: { dataset: {}, style: { setProperty: (k, v) => (props[k] = v) } },
  }
  if (api) {
    doc.startViewTransition = (run) => {
      run()
      let end
      const finished = new Promise((resolve) => (end = resolve))
      return { ready: Promise.resolve(), finished, end }
    }
  }
  const win = { innerWidth: 390, innerHeight: 844, matchMedia: () => ({ matches: calm }) }
  return { env: { doc, win }, props, data: doc.documentElement.dataset }
}

test('the dive starts at the bubble and its solid core ends past the farthest corner', () => {
  const o = diveOrigin(rect, { innerWidth: 390, innerHeight: 844 })
  assert.deepEqual([o['--av-dive-x'], o['--av-dive-y'], o['--av-dive-from']], ['160px', '140px', '60px'])
  assert.ok(parseFloat(o['--av-dive-to']) * 0.86 >= Math.hypot(390 - 160, 844 - 140))
})

test('without a bubble, with reduced motion or without the API, the room just changes', () => {
  for (const options of [{ bubble: false }, { calm: true }, { api: false }]) {
    const { env, data } = page(options)
    let changed = 0
    assert.equal(diveToRoom('agam', () => (changed += 1), env), null)
    assert.equal(changed, 1)
    assert.equal(data.avDive, undefined)
  }
})

test('அகம் is entered inwards and left outwards, and a newer dive keeps its direction', async () => {
  const { env, data, props } = page()
  let changed = 0
  const first = diveToRoom('agam', () => (changed += 1), env)
  assert.equal(data.avDive, 'in')
  assert.equal(props['--av-dive-from'], '60px')
  const second = diveToRoom('puram', () => (changed += 1), env)
  assert.equal(changed, 2)
  first.end()
  await first.finished
  assert.equal(data.avDive, 'out')
  second.end()
  await second.finished
  assert.equal(data.avDive, undefined)
})

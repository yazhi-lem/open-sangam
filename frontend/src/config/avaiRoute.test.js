import test from 'node:test'
import assert from 'node:assert/strict'

import { avaiFallbackPath, isAvaiPath } from './avaiRoute.js'

test('the அவை path includes its sub-paths and nothing else', () => {
  for (const path of ['/avai', '/avai/', '/avai/ask', '/avai/records/42']) {
    assert.equal(isAvaiPath(path), true, path)
  }
  for (const path of ['/', '/avai2', '/books/avai', '', undefined]) {
    assert.equal(isAvaiPath(path), false, String(path))
  }
})

test('a disabled அவை route sends the visitor home instead of Not Found', () => {
  // The unsigned APK opens at /avai (capacitor server.appStartPath) with the
  // flag off: that must land on the library home, not the 404 page (#230).
  assert.equal(avaiFallbackPath('/avai', false), '/')
  assert.equal(avaiFallbackPath('/avai/ask', false), '/')
})

test('an enabled app or another path is left alone', () => {
  assert.equal(avaiFallbackPath('/avai', true), null)
  assert.equal(avaiFallbackPath('/', false), null)
  assert.equal(avaiFallbackPath('/book/kurunthokai', false), null)
})

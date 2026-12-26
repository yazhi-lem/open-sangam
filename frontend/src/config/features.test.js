/**
 * The public அவை page follows VITE_ENABLE_AVAI alone.
 *
 * A production build used to hide /avai until VITE_AVAI_API_URL was set.
 * That secret is absent, so the page stayed dark after the flag flipped.
 * The flag is enough. No API URL is not a second off switch.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { AVAI_ENABLED, resolveAvaiEnabled } from './features.js'

function code(source) {
  return source
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .split('\n')
    .filter((line) => !/^\s*\/\//.test(line))
    .join('\n')
}

test('AVAI_ENABLED shows the public page when the flag is true and no API URL is set', () => {
  assert.equal(resolveAvaiEnabled({ DEV: false, VITE_ENABLE_AVAI: 'true' }), true)
  assert.equal(
    resolveAvaiEnabled({ DEV: false, VITE_ENABLE_AVAI: 'true', VITE_AVAI_API_URL: '' }),
    true,
  )
  assert.equal(
    resolveAvaiEnabled({ DEV: false, VITE_ENABLE_AVAI: 'true', VITE_AVAI_API_URL: undefined }),
    true,
  )
  assert.equal(resolveAvaiEnabled({ DEV: false, VITE_ENABLE_AVAI: 'false' }), false)
  assert.equal(
    resolveAvaiEnabled({
      DEV: false,
      VITE_ENABLE_AVAI: 'false',
      VITE_AVAI_API_URL: 'https://avai.example',
    }),
    false,
    'an API URL must not show the page while the flag is off',
  )
  assert.equal(resolveAvaiEnabled({ DEV: true, VITE_ENABLE_AVAI: 'false' }), true)
  assert.equal(
    AVAI_ENABLED,
    resolveAvaiEnabled({
      DEV: import.meta.env?.DEV,
      VITE_ENABLE_AVAI: import.meta.env?.VITE_ENABLE_AVAI,
    }),
  )

  const source = code(readFileSync(new URL('./features.js', import.meta.url), 'utf8'))
  assert.match(source, /export const AVAI_ENABLED = resolveAvaiEnabled\(/)
  assert.match(source, /return env\.VITE_ENABLE_AVAI === 'true'/)
  assert.doesNotMatch(source, /VITE_AVAI_API_URL/)
})

import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, resolve } from 'node:path'

const css = readFileSync(resolve(dirname(fileURLToPath(import.meta.url)), '../index.css'), 'utf8')

// The site hides [lang="ta"] text when the reader picks English. The அவை app
// is Tamil-only with no toggle of its own, so every hide rule must exempt it,
// or /avai renders an empty screen for an English reader.
test('the interface-language hide rules exempt the அவை app', () => {
  const hideRules = css.split('\n').filter((l) => /data-ui-language=.*display:\s*none/.test(l))
  assert.ok(hideRules.length >= 2, 'expected the two strict-language rules')
  for (const rule of hideRules) assert.match(rule, /:not\(\.avai-app, \.avai-app \*\)/, rule)
})

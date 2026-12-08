/**
 * The அவை app is Tamil-only, and the site's strict-language policy must not
 * delete it. `html[data-ui-language="en"] [lang="ta"]` hid every tagged node
 * the app draws, so a reader who had picked English saw a blank /avai with no
 * way back to the library.
 *
 * What this file can check here: the stylesheet contract (every Tamil hide rule
 * keeps the app exempt), and that the app shell is a `.avai-app` with a link to
 * the library. A real render — set `sangam:language=en`, assert non-empty
 * innerText — needs a DOM; this repo's tests run on `node --test` with no jsdom,
 * so that check belongs to a browser smoke run, not here.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const read = (path) => readFileSync(new URL(path, import.meta.url), 'utf8')
const CSS = read('../index.css')
const APP = read('../pages/Avai.jsx')

/** Every declaration block in index.css that hides Tamil text. */
function tamilHideDeclarations(source) {
  return source
    .split('\n')
    .map((line) => line.trim())
    .filter((line) => line.includes('[lang="ta"]') && /display:\s*none\s*!important/.test(line))
}

test('English mode never hides the அவை app along with the site Tamil', () => {
  const hides = tamilHideDeclarations(CSS)
  assert.ok(hides.length > 0, 'the strict-language policy stopped hiding Tamil: has it moved?')
  for (const rule of hides) {
    assert.match(
      rule,
      /:not\([^)]*\.avai-app/,
      `this rule hides the Tamil-only app in English mode, leaving a blank screen: ${rule}`,
    )
  }
})

test('the அவை app is a Tamil surface with a way out to the library', () => {
  // The exemption above names .avai-app, so the shell must own that class.
  assert.match(APP, /className="avai-app"/, 'the app shell no longer carries .avai-app')
  // An English-mode reader lands here by accident; the header must offer the exit.
  assert.match(APP, /<Link to="\/"/, 'the அவை header has no link back to the library')
})

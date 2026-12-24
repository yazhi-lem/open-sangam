/**
 * StoneLogo.test.js — contract for the single AI entry point (PR 2).
 *
 * There is no DOM runner in this project, so these assertions read the source and
 * the stylesheet. They exist to hold three decisions still:
 *
 *   1. one entry point — the slab, and nothing else that opens the assistant
 *      (no microphone button, no second floating control);
 *   2. the official mark — `AvaiMark` (public/brand/avai/avai-mark*.svg), never
 *      the flat `MandapamMark` proposal and never a redrawn logo;
 *   3. voice is prepared, not implemented — the hold hooks exist for PR 4, but
 *      no microphone or speech API may appear in this file.
 *
 * It also pins that the component carries **no Tamil literal**: its copy comes
 * from `COPY`, which is listed in docs/avai/TAMIL_REVIEW.md. A new Tamil string
 * here would otherwise dodge the native-review gate in avaiTamilReview.test.js.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const src = readFileSync(new URL('./StoneLogo.jsx', import.meta.url), 'utf8')
const view = readFileSync(new URL('./MandapamView.jsx', import.meta.url), 'utf8')
const css = readFileSync(new URL('./avai.css', import.meta.url), 'utf8')

/**
 * Code without comments — the same discipline the Tamil review gate uses, so a
 * comment can explain what is *not* allowed without tripping the assertion that
 * it is absent.
 */
const stripComments = (text) =>
  text
    .replace(/\{?\/\*[\s\S]*?\*\/\}?/g, '')
    .split('\n')
    .filter((line) => !/^\s*(\/\/|\*)/.test(line))
    .join('\n')

const code = stripComments(src)

test('the mandapam has exactly one AI entry point, inside the scene viewport', () => {
  assert.equal((view.match(/<StoneLogo\b/g) ?? []).length, 1, 'exactly one <StoneLogo>')
  assert.ok(
    view.indexOf('<StoneLogo') > view.indexOf('av-mandapam-viewport'),
    'the slab floats inside the viewport, over the scene',
  )
  assert.equal((view.match(/<MandapamStage\b/g) ?? []).length, 1, 'the scene stays mounted behind it')
})

test('it uses the official AVAI mark, not the proposal or a redrawn logo', () => {
  assert.match(code, /import \{ AvaiMark \} from '\.\/parts'/, 'reuses the brand component')
  assert.match(code, /<AvaiMark\b/, 'renders the official mark')
  assert.ok(!/MandapamMark/.test(code), 'the flat stand-in is a proposal, not the logo')
  assert.ok(!/\.svg/.test(code), 'the mark path lives in parts.jsx, not duplicated here')
})

test('voice is prepared but not implemented', () => {
  // The extension points PR 4 will fill.
  assert.match(src, /onHoldStart/, 'exposes the hold-start callback')
  assert.match(src, /onHoldEnd/, 'exposes the hold-end callback')
  assert.match(src, /onPointerDown/, 'measures the press')
  assert.match(src, /onPointerUp/, 'resolves tap versus hold')
  assert.match(code, /HOLD_THRESHOLD_MS/, 'names the tap/hold threshold')

  // No microphone, no recording, no speech APIs in this PR.
  for (const api of ['getUserMedia', 'mediaDevices', 'MediaRecorder', 'SpeechRecognition', 'AudioContext', 'AudioWorklet']) {
    assert.ok(!code.includes(api), `${api} must not appear until the voice PR`)
  }
  assert.ok(!/\bmicrophone\b|\bmic\b/i.test(code), 'no microphone affordance yet')
})

test('a tap opens a dialog that can always be closed', () => {
  assert.match(src, /aria-haspopup="dialog"/, 'announces that it opens a dialog')
  assert.match(src, /aria-expanded=\{open\}/, 'exposes its open state')
  assert.match(src, /role="dialog"/, 'the shell is a dialog')
  assert.match(src, /aria-modal="true"/, 'and is modal while open')
  assert.match(src, /useDialogFocus\(dialogRef, close\)/, 'Escape closes and focus is restored')
  assert.ok((code.match(/M\.controls\.close/g) ?? []).length >= 2, 'scrim and close button are both labelled')
})

test('a tap never registers as a hold, and a hold never opens the shell', () => {
  // The rule itself is unit-tested in stoneGesture.test.js (injected time); this
  // file only checks the component delegates to it rather than re-implementing it.
  assert.match(code, /createGestureTracker/, 'the gesture rule comes from the tested module')
  assert.match(code, /gesture\.clickOpens\(\)/, 'the click is screened by the tracker')
  assert.match(code, /gesture\.reachedHold\(/, 'the hold is polled against the tracker')
  assert.ok(!/held\.current/.test(code), 'no second copy of the rule inline')
  assert.match(code, /onPointerCancel=\{onPointerCancel\}/, 'a cancelled press releases the hold')
})

test('the component carries no Tamil literal, so no copy dodges the review gate', () => {
  assert.ok(!/[\u0B80-\u0BFF]/.test(code), 'Tamil copy must come from COPY, which is listed for review')
  assert.match(code, /LABEL = COPY\.tabs\.ask/, 'the label is reused copy')
})

test('the slab is a real touch target that respects safe areas', () => {
  const rule = css.match(/\.av-stone-logo\s*{([^}]*)}/)
  assert.ok(rule, '.av-stone-logo rule exists')
  const body = rule[1]
  assert.match(body, /width:\s*3\.5rem/, '56px wide')
  assert.match(body, /height:\s*3\.5rem/, '56px tall — above the 44px target')
  assert.match(body, /env\(safe-area-inset-right/, 'keeps clear of the notch/rounded edge')
  assert.match(body, /z-index:\s*\d/, 'layered over the scene')

  const sheet = css.match(/\.av-stone-assist\s*{([^}]*)}/)
  assert.ok(sheet, '.av-stone-assist overlay exists')
  assert.match(sheet[1], /env\(safe-area-inset-bottom/, 'the sheet clears the home indicator')
  assert.match(css, /backdrop-filter:\s*blur/, 'glass, so the mandapam stays visible behind it')
  assert.match(css, /@media \(prefers-reduced-motion: reduce\)/, 'motion is opt-out')
})

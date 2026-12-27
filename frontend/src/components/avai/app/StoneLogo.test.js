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
  assert.match(code, /holdDelayMs\(/, 're-arms instead of dropping an early hold')
  assert.ok((code.match(/\barm\(\)/g) ?? []).length >= 2, 'the timer re-arms and starts')
  assert.match(code, /at - start < holdThresholdMs/, 'the re-arm stops once the threshold is past')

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
  assert.ok((code.match(/M\.controls\.close/g) ?? []).length >= 2, 'scrim and close button are both labelled')
})

test('focus is captured when the shell opens and given back to the slab when it closes', () => {
  // `useDialogFocus` remembers the opener at mount and restores it from its own
  // cleanup. Called unconditionally in StoneLogo — which outlives the dialog — it
  // captured document.body and ran no cleanup on close, so a regex that only
  // found the call passed while focus was never restored.
  assert.match(code, /\{open && <StoneAssistDialog/, 'the overlay only exists while open')
  assert.match(code, /function StoneAssistDialog\(/, 'the dialog is its own component')

  const dialog = code.slice(code.indexOf('function StoneAssistDialog('))
  assert.match(dialog, /useDialogFocus\(dialogRef, onClose\)/, 'the hook lives inside the dialog')
  assert.match(dialog, /role="dialog"/, 'the node the hook traps is the dialog')
  assert.equal((code.match(/useDialogFocus\(/g) ?? []).length, 1, 'and is not also mounted with the slab')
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
  // 3.5rem is 70px on the 20px desktop root and 63px on the 18px phone root.
  assert.match(body, /width:\s*3\.5rem/, '70px / 63px wide — above the 44px target')
  assert.match(body, /height:\s*3\.5rem/, '70px / 63px tall — above the 44px target')
  assert.match(body, /env\(safe-area-inset-right/, 'keeps clear of the notch/rounded edge')
  assert.match(body, /z-index:\s*\d/, 'layered over the scene')

  const sheet = css.match(/\.av-stone-assist\s*{([^}]*)}/)
  assert.ok(sheet, '.av-stone-assist overlay exists')
  assert.match(sheet[1], /env\(safe-area-inset-bottom/, 'the sheet clears the home indicator')
  assert.match(css, /backdrop-filter:\s*blur/, 'glass, so the mandapam stays visible behind it')
  assert.match(css, /@media \(prefers-reduced-motion: reduce\)/, 'motion is opt-out')
})

test('the modal sheet is above the switch, the header and the tab bar', () => {
  const overlay = css.match(/\.av-stone-assist\s*{([^}]*)}/)[1]
  assert.match(overlay, /position:\s*fixed/, 'the scrim covers the whole app, not just the scene')
  const z = Number(overlay.match(/z-index:\s*(\d+)/)?.[1])
  const stoneSwitch = Number(css.match(/\.av-stone-switch\s*{[^}]*z-index:\s*(\d+)/s)?.[1])
  assert.ok(Number.isFinite(z), 'the overlay declares a layer')
  assert.ok(Number.isFinite(stoneSwitch), 'the switch declares a layer')
  assert.ok(z > stoneSwitch, `.av-stone-assist (${z}) must outrank .av-stone-switch (${stoneSwitch})`)
})

test('the stone surfaces pin Ink ink, so Puram copy stays readable', () => {
  // Puram's --av-text is #0a0a0a, which is invisible on these dark surfaces; the
  // slab and the shell therefore pin the Ink pairing instead of inheriting it.
  const pinned = css.match(/\.av-stone-logo,\s*\.av-stone-assist\s*{([\s\S]*?)\n}/)
  assert.ok(pinned, 'the shared stone-surface token block exists')
  assert.match(pinned[1], /--av-text:\s*#f8f5ef/)
  assert.match(pinned[1], /--av-accent:\s*#c49a38/)
  // A `color` on the close button loses to `.avai-app button { color: inherit }`,
  // so the ink must sit on the surface the button inherits from.
  assert.match(pinned[1], /color:\s*var\(--av-text\)/)
})

test('the keyboard focus ring clears 3:1 in both rooms', () => {
  // The gold outline is 2.40:1 on Puram's cream ground, so it must sit on a dark
  // backing ring; this pins both the ring and the ratio it buys.
  const rules = [...css.matchAll(/\.av-stone-logo:focus-visible\s*{([^}]*)}/g)].map((m) => m[1])
  const ring = rules.find((body) => /outline:\s*2px solid var\(--av-accent\)/.test(body))
  assert.ok(ring, 'the focus ring rule exists')
  const backing = ring.match(/box-shadow:[^;]*0 0 0 \d+px (#[0-9a-f]{6})/i)?.[1]
  assert.ok(backing, 'the gold outline sits on a dark backing ring')

  const luminance = (hex) => {
    const linear = (value) => {
      const c = parseInt(value, 16) / 255
      return c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4
    }
    const [r, g, b] = [1, 3, 5].map((i) => linear(hex.slice(i, i + 2)))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b
  }
  const ratio = (a, b) => {
    const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
    return (hi + 0.05) / (lo + 0.05)
  }
  assert.ok(ratio('#c49a38', backing) >= 3, `gold on ${backing} must clear the 3:1 non-text floor`)
})

test('the modal region owns the scrim, and focus names the close button', () => {
  // P4: with role/aria-modal on the sheet, the scrim was a sibling outside the
  // modal region — inert background behind a modal for assistive tech.
  const dialog = code.slice(code.indexOf('function StoneAssistDialog'))
  assert.match(dialog, /className="av-stone-assist"[\s\S]*role="dialog"/, 'the overlay is the dialog')
  assert.match(dialog, /aria-modal="true"/)
  assert.match(dialog, /ref=\{dialogRef\}/)
  // P5: "the first button" is the scrim now and becomes a chip in 3B.
  assert.match(code, /closeRef/, 'focus targets the close button by ref')
  assert.doesNotMatch(code, /querySelector\('button'\)/, 'no first-button fallback')
})

test('zoom and reset shortcuts survive a focused control', () => {
  // P7: only activation keys defer to a control; +, - and R are scene shortcuts.
  assert.match(view, /closest\?\.\('\[role="dialog"\]'\)/, 'the shell still owns every key while open')
  assert.match(view, /e\.key === ' ' \|\| e\.key === 'Enter'/, 'only Space/Enter defer to a focused control')
})

test('the circular close button cannot be stretched into an oval on phones', () => {
  const close = css.match(/\.av-stone-assist-close\s*{([^}]*)}/)[1]
  assert.match(close, /min-width:\s*(44px|2\.45rem)/, 'index.css only floors min-height')
  assert.match(close, /min-height:\s*(44px|2\.45rem)/)
})

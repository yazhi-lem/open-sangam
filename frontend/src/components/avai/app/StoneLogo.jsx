/**
 * StoneLogo — the single AI entry point for the அவை, as a floating stone slab
 * on the mandapam. PR 2 of the mobile redesign.
 *
 * It is a button, not a panel: the scene keeps the whole surface (see
 * MandapamView.layout.test.js) and this sits over it on the right edge. Tapping
 * opens a minimal assistant shell — deliberately empty, because the assistant
 * itself is a later PR. The shell is an overlay, so `MandapamStage` is never
 * unmounted and the reader's camera position survives opening and closing.
 *
 * Voice is prepared, not implemented: pointer-hold is already measured and
 * reported through `onHoldStart` / `onHoldEnd`, so PR 4 only has to attach
 * recording to those two callbacks. There is no microphone permission request,
 * no `MediaRecorder`, and no speech API in this file — by design.
 *
 * The mark is the official brand asset (`AvaiMark` → public/brand/avai/
 * avai-mark-bronze.svg on Ink, avai-mark.svg on Cream), never redrawn and never
 * replaced by the flat 3D stand-in (`MandapamMark`), which is a proposal.
 *
 * Copy comes from `COPY` — this file contains no Tamil literal, so it cannot
 * slip unreviewed wording past the native-review gate
 * (frontend/src/data/avaiTamilReview.test.js).
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { X } from 'lucide-react'
import { COPY } from '../../../data/avaiCouncil'
import { useDialogFocus } from '../../../hooks/useDialogFocus'
import { AvaiMark } from './parts'
import { createGestureTracker, createHoldLifecycle, holdDelayMs, HOLD_THRESHOLD_MS } from './stoneGesture'

const M = COPY.mandapam
const LABEL = COPY.tabs.ask
const NOOP = () => {}

/** Long enough that a tap never registers as a hold; short enough to feel live. */
export { HOLD_THRESHOLD_MS }

/**
 * The assistant shell. It is a component of its own because its focus handling
 * has to begin when the shell opens: `useDialogFocus` remembers the opener at
 * mount and restores it from its cleanup. Mounted unconditionally inside
 * `StoneLogo` — which outlives the dialog — it captured `document.body` as the
 * opener, kept a `keydown` listener live while the shell was closed, and never
 * gave focus back to the slab. Every other caller mounts the hook inside the
 * conditionally rendered dialog, and so does this one now.
 */
function StoneAssistDialog({ onClose }) {
  const dialogRef = useRef(null)
  const closeRef = useRef(null)
  useDialogFocus(dialogRef, onClose)

  // The shell takes focus when it appears, and the hook returns it to the slab
  // when the shell unmounts. The target is named explicitly: "the first button"
  // is the scrim now, and becomes a suggestion chip once 3B adds the conversation.
  useEffect(() => {
    closeRef.current?.focus()
  }, [])

  return (
    <div
      ref={dialogRef}
      id="av-stone-assist"
      className="av-stone-assist"
      data-open="true"
      role="dialog"
      aria-modal="true"
      aria-label={LABEL}
    >
      <button type="button" className="av-stone-assist-scrim" aria-label={M.controls.close} onClick={onClose} />
      <div className="av-stone-assist-sheet">
        <div className="av-stone-assist-head">
          <span className="av-stone-assist-mark" aria-hidden="true">
            {/* The sheet is an Ink-like surface in both rooms, so the mark is the Bronze variant. */}
            <AvaiMark width={22} onInk />
          </span>
          <span className="av-stone-assist-title" lang="ta">
            {LABEL}
          </span>
          <button
            ref={closeRef}
            type="button"
            className="av-stone-assist-close"
            onClick={onClose}
            aria-label={M.controls.close}
            title={M.controls.close}
          >
            <X size={16} aria-hidden="true" />
          </button>
        </div>
        {/* Empty by design: the assistant conversation lands in a later PR. */}
        <div className="av-stone-assist-empty" aria-live="polite">
          <span className="av-stone-assist-dots" aria-hidden="true">
            <i />
            <i />
            <i />
          </span>
        </div>
      </div>
    </div>
  )
}

export default function StoneLogo({
  onHoldStart = NOOP,
  onHoldEnd = NOOP,
  // Initial-only: the gesture rule is created with this value on mount, and a
  // later prop change would desynchronise it from the timer. Remount to change it.
  holdThresholdMs = HOLD_THRESHOLD_MS,
}) {
  const [open, setOpen] = useState(false)
  const [holding, setHolding] = useState(false)
  const holdTimer = useRef(null)
  // Tap-versus-hold lives in a tested pure module (stoneGesture.js): a hold must
  // never open the sheet, and that rule is easy to break inline.
  const [gesture] = useState(() => createGestureTracker({ thresholdMs: holdThresholdMs }))
  // Whether a hold really started, so onHoldEnd cannot run without onHoldStart.
  const [lifecycle] = useState(() => createHoldLifecycle())

  const close = useCallback(() => setOpen(false), [])

  const clearHoldTimer = useCallback(() => {
    if (!holdTimer.current) return
    clearTimeout(holdTimer.current)
    holdTimer.current = null
  }, [])

  useEffect(() => () => clearHoldTimer(), [clearHoldTimer])

  const endHold = useCallback(() => {
    clearHoldTimer()
    setHolding(false)
    // `up()` can report a hold that never raised the ring (release past the
    // threshold while the timer was still pending); that press has no start to end.
    if (lifecycle.end()) onHoldEnd()
  }, [clearHoldTimer, lifecycle, onHoldEnd])

  // One timer per press, armed at the threshold and re-armed only if it fires
  // before the threshold the tracker measured. A single-shot timer that fired a
  // hair early used to drop the hold entirely: `reachedHold` said no, nothing
  // re-armed, and the later pointerup still reported a hold — so `onHoldEnd` ran
  // without `onHoldStart` and the ring (and, in PR 4, recording) never started.
  const onPointerDown = useCallback(
    (event) => {
      const start = performance.now()
      if (gesture.down(start, event.button) !== 'pressed') return
      lifecycle.begin()
      clearHoldTimer()
      const arm = () => {
        holdTimer.current = setTimeout(() => {
          holdTimer.current = null
          const at = performance.now()
          if (gesture.reachedHold(at)) {
            lifecycle.start()
            setHolding(true)
            onHoldStart()
            return
          }
          // Re-arm only while the press is still short of the threshold. Past it,
          // a false answer means the press is over or the hold already fired, so
          // re-arming would only spin (the tracker returns false in both cases).
          if (at - start < holdThresholdMs) arm()
        }, holdDelayMs(performance.now() - start, holdThresholdMs))
      }
      arm()
    },
    [gesture, lifecycle, onHoldStart, holdThresholdMs, clearHoldTimer],
  )

  const onPointerUp = useCallback(() => {
    const outcome = gesture.up(performance.now())
    clearHoldTimer()
    // A hold ends here; the click the browser dispatches next is consumed by
    // gesture.clickOpens(), so one gesture never opens the sheet and records.
    if (outcome === 'hold') endHold()
    else setHolding(false)
  }, [gesture, endHold, clearHoldTimer])

  // Leaving the slab abandons the press, and that is deliberate: on touch a
  // finger that slides off the 56px target must not keep a hold — and, in PR 4,
  // a microphone — alive after the reader has moved away from it. The cost is
  // on mouse: with no pointer capture yet, a hold dies if the cursor drifts a
  // pixel off the slab. `setPointerCapture` on pointerdown, which makes the hold
  // follow the pointer until release instead of the hit test, was deferred from
  // the 26 Dec review of #314 to the voice PR and is not in this one.
  const onPointerCancel = useCallback(() => {
    const outcome = gesture.cancel()
    clearHoldTimer()
    if (outcome === 'hold') endHold()
    else setHolding(false)
  }, [gesture, endHold, clearHoldTimer])

  const onClick = useCallback(() => {
    if (!gesture.clickOpens()) return
    setOpen(true)
  }, [gesture])

  // The dialog element only exists while open, and a reference to a node that is
  // not in the document is a broken one: publish it only alongside the node.
  const controls = open ? 'av-stone-assist' : undefined

  return (
    <>
      <button
        type="button"
        className="av-stone-logo"
        data-open={open ? 'true' : 'false'}
        data-holding={holding ? 'true' : 'false'}
        aria-label={LABEL}
        title={LABEL}
        aria-haspopup="dialog"
        aria-expanded={open}
        aria-controls={controls}
        onClick={onClick}
        onPointerDown={onPointerDown}
        onPointerUp={onPointerUp}
        onPointerCancel={onPointerCancel}
        onPointerLeave={onPointerCancel}
        onContextMenu={(e) => e.preventDefault()}
      >
        <span className="av-stone-logo-glow" aria-hidden="true" />
        <span className="av-stone-logo-slab">
          {/* Granite over the scene is an Ink surface in both rooms: Bronze mark. */}
          <AvaiMark width={30} onInk />
        </span>
        <span className="av-stone-logo-ring" aria-hidden="true" />
      </button>

      {open && <StoneAssistDialog onClose={close} />}
    </>
  )
}

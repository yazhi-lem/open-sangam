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

const M = COPY.mandapam
const LABEL = COPY.tabs.ask

/** Long enough that a tap never registers as a hold; short enough to feel live. */
export const HOLD_THRESHOLD_MS = 450

export default function StoneLogo({
  onHoldStart = () => {},
  onHoldEnd = () => {},
  holdThresholdMs = HOLD_THRESHOLD_MS,
}) {
  const [open, setOpen] = useState(false)
  const [holding, setHolding] = useState(false)
  const dialogRef = useRef(null)
  const holdTimer = useRef(null)
  const held = useRef(false)

  const close = useCallback(() => setOpen(false), [])
  useDialogFocus(dialogRef, close)

  // The shell owns focus when it opens; `useDialogFocus` puts it back on the
  // slab (the opener) when the shell unmounts, so close restores the button.
  useEffect(() => {
    if (!open) return
    dialogRef.current?.querySelector('button')?.focus()
  }, [open])

  useEffect(
    () => () => {
      if (holdTimer.current) clearTimeout(holdTimer.current)
    },
    [],
  )

  const cancelHold = useCallback(() => {
    if (holdTimer.current) clearTimeout(holdTimer.current)
    holdTimer.current = null
    setHolding(false)
    if (held.current) {
      held.current = false
      onHoldEnd()
    }
  }, [onHoldEnd])

  const startHold = useCallback(() => {
    held.current = false
    holdTimer.current = setTimeout(() => {
      held.current = true
      setHolding(true)
      onHoldStart()
    }, holdThresholdMs)
  }, [holdThresholdMs, onHoldStart])

  // A pointer press is either a tap (open) or a hold (voice, later). The hold
  // path suppresses the click that follows it so one gesture never does both.
  const onClick = useCallback(() => {
    if (held.current) return
    setOpen(true)
  }, [])

  const onPointerUp = useCallback(() => {
    const wasHeld = held.current
    cancelHold()
    if (wasHeld) setOpen(false) // held gestures never open the shell
  }, [cancelHold])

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
        onClick={onClick}
        onPointerDown={startHold}
        onPointerUp={onPointerUp}
        onPointerCancel={cancelHold}
        onPointerLeave={cancelHold}
        onContextMenu={(e) => e.preventDefault()}
      >
        <span className="av-stone-logo-glow" aria-hidden="true" />
        <span className="av-stone-logo-slab">
          <AvaiMark width={30} />
        </span>
        <span className="av-stone-logo-ring" aria-hidden="true" />
      </button>

      {open && (
        <div className="av-stone-assist" data-open="true">
          <button type="button" className="av-stone-assist-scrim" aria-label={M.controls.close} onClick={close} />
          <div
            ref={dialogRef}
            className="av-stone-assist-sheet"
            role="dialog"
            aria-modal="true"
            aria-label={LABEL}
          >
            <div className="av-stone-assist-head">
              <span className="av-stone-assist-mark" aria-hidden="true">
                <AvaiMark width={22} />
              </span>
              <span className="av-stone-assist-title" lang="ta">
                {LABEL}
              </span>
              <button
                type="button"
                className="av-stone-assist-close"
                onClick={close}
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
      )}
    </>
  )
}

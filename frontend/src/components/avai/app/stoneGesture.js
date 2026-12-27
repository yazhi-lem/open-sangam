/**
 * stoneGesture — tap versus hold, as a pure state machine.
 *
 * The stone slab has to serve two gestures on the same button: a **tap** opens
 * the assistant, a **hold** starts voice (PR 4). They must never fire together —
 * the brief is explicit that a hold must not "accidentally activate" the
 * assistant, and a tap must not start recording.
 *
 * This lived inline in the component as a `held` ref, and it was wrong: the
 * pointerup path cleared the flag before the browser dispatched the click, so a
 * press-and-hold still opened the sheet. Keeping the rule here, with injected
 * time, makes it testable without a DOM and impossible to quietly regress —
 * see stoneGesture.test.js.
 *
 * Time is passed in (`performance.now()` in the component) so a 450ms hold is a
 * two-line test rather than a real wait.
 */

/** Long enough that a tap never registers as a hold; short enough to feel live. */
export const HOLD_THRESHOLD_MS = 450

/**
 * Milliseconds until the next `reachedHold` poll for a press that started
 * `elapsedMs` ago.
 *
 * A timer can fire a fraction of a millisecond before the threshold measured with
 * the same clock. A single-shot timer would then see `reachedHold` say no, give
 * up, and leave the hold to be reported only on release — so the ring never rises
 * and `onHoldEnd` would run without `onHoldStart`. The caller re-arms with this
 * instead of deciding once. Never 0: the caller only asks after `reachedHold` has
 * already said no, and a 0 ms timer would spin.
 */
export function holdDelayMs(elapsedMs, thresholdMs = HOLD_THRESHOLD_MS) {
  const remaining = thresholdMs - elapsedMs
  return remaining <= 0 ? 1 : Math.max(1, Math.ceil(remaining))
}

export const GESTURE = {
  /** No press in progress. */
  NONE: 'none',
  /** The press became a hold. */
  HOLD: 'hold',
  /** A short press: opens the assistant on click. */
  TAP: 'tap',
  /** The press was abandoned (pointer left, or was cancelled). */
  CANCELLED: 'cancelled',
}

/**
 * @param {{ thresholdMs?: number }} [options]
 */
export function createGestureTracker({ thresholdMs = HOLD_THRESHOLD_MS } = {}) {
  let downAt = null
  let held = false
  // Set when a press became a hold, and only cleared when the click it belongs
  // to has been rejected. That is the bug this module exists to prevent.
  let suppressClick = false

  return {
    /**
     * Begin a press. Only the primary button counts — a right-click or middle
     * click must not arm a voice gesture.
     * @returns {'pressed'|'ignored'}
     */
    down(now, button = 0) {
      // One press at a time: a second pointer landing mid-hold used to clear
      // `held` and `suppressClick`, so the first finger's release re-armed the
      // click and a live hold could open the sheet (accidental activation).
      if (button !== 0 || downAt !== null) return 'ignored'
      downAt = now
      held = false
      suppressClick = false
      return 'pressed'
    },

    /**
     * Polled while the pointer is down. True exactly once per press, at the
     * moment the press becomes a hold, so the caller can start recording and
     * raise the ring.
     */
    reachedHold(now) {
      if (downAt === null || held) return false
      if (now - downAt < thresholdMs) return false
      held = true
      suppressClick = true
      return true
    },

    /** @returns {'hold'|'tap'|'none'} */
    up(now) {
      if (downAt === null) return GESTURE.NONE
      const isHold = held || now - downAt >= thresholdMs
      downAt = null
      held = false
      if (isHold) {
        suppressClick = true
        return GESTURE.HOLD
      }
      return GESTURE.TAP
    },

    /** @returns {'hold'|'cancelled'|'none'} */
    cancel() {
      if (downAt === null && !held) return GESTURE.NONE
      const wasHold = held
      downAt = null
      held = false
      if (wasHold) {
        suppressClick = true
        return GESTURE.HOLD
      }
      return GESTURE.CANCELLED
    },

    /**
     * Whether the click that follows a pointerup should open the assistant.
     * A hold consumes its click; the next tap gets a fresh answer.
     */
    clickOpens() {
      if (suppressClick) {
        suppressClick = false
        return false
      }
      return true
    },
  }
}

/**
 * Whether a hold actually started, so `onHoldEnd` can never run without
 * `onHoldStart`.
 *
 * `up()` reports HOLD from elapsed time alone, and that includes a release past
 * the threshold whose armed timer never fired — one long frame in the WebGL loop
 * is enough. The component must not treat that as "the hold is ending". Call
 * `begin()` on pointerdown, `start()` when `reachedHold` fires, and `end()` when
 * the press ends: it returns true exactly once, and only if `start()` ran for
 * that press.
 */
export function createHoldLifecycle() {
  let started = false
  return {
    begin() {
      started = false
    },
    start() {
      started = true
    },
    end() {
      const was = started
      started = false
      return was
    },
  }
}

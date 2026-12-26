/**
 * stoneGesture.test.js — the rule that a tap opens the assistant and a hold
 * does not. This is the regression test for a real bug in PR 2: the component
 * cleared its `held` flag on pointerup, so the click that followed still opened
 * the sheet, and a press-and-hold activated the assistant — the exact accident
 * the brief forbids.
 *
 * Time is injected, so a 450ms hold is two lines.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { createGestureTracker, holdDelayMs, HOLD_THRESHOLD_MS, GESTURE } from './stoneGesture.js'

test('a quick tap is a tap, and its click opens the assistant', () => {
  const g = createGestureTracker()
  assert.equal(g.down(1000), 'pressed')
  assert.equal(g.reachedHold(1020), false, 'a 20ms press is not a hold')
  assert.equal(g.up(1200), GESTURE.TAP)
  assert.equal(g.clickOpens(), true, 'the tap opens the sheet')
})

test('a press-and-hold never opens the assistant (the PR 2 regression)', () => {
  const g = createGestureTracker()
  g.down(1000)
  assert.equal(g.reachedHold(1000 + HOLD_THRESHOLD_MS), true, 'the hold starts at the threshold')
  assert.equal(g.up(1000 + HOLD_THRESHOLD_MS + 300), GESTURE.HOLD)
  assert.equal(g.clickOpens(), false, 'the click that follows a hold must NOT open the sheet')
})

test('a hold that is cancelled mid-press still suppresses its click', () => {
  const g = createGestureTracker()
  g.down(0)
  assert.equal(g.reachedHold(600), true)
  assert.equal(g.cancel(), GESTURE.HOLD, 'cancelling a held press reports the hold ending')
  assert.equal(g.clickOpens(), false)
})

test('cancelling a short press reports cancelled and does not suppress the next tap', () => {
  const g = createGestureTracker()
  g.down(0)
  assert.equal(g.reachedHold(100), false)
  assert.equal(g.cancel(), GESTURE.CANCELLED)
  assert.equal(g.clickOpens(), true, 'an abandoned tap leaves the next tap working')
})

test('the threshold is inclusive, and reachedHold fires once per press', () => {
  const g = createGestureTracker({ thresholdMs: 400 })
  g.down(0)
  assert.equal(g.reachedHold(399), false)
  assert.equal(g.reachedHold(400), true, 'exactly at the threshold counts as a hold')
  assert.equal(g.reachedHold(900), false, 'it must not fire twice for one press')
  assert.equal(g.up(1000), GESTURE.HOLD)
})

test('releasing at the threshold without polling still counts as a hold', () => {
  const g = createGestureTracker({ thresholdMs: 450 })
  g.down(0)
  assert.equal(g.up(450), GESTURE.HOLD, 'up() decides from elapsed time, not only from polling')
  assert.equal(g.clickOpens(), false)
})

test('suppression lasts exactly one click — the next tap opens again', () => {
  const g = createGestureTracker()
  g.down(0)
  g.up(900)
  assert.equal(g.clickOpens(), false, 'hold click rejected')
  g.down(2000)
  g.up(2100)
  assert.equal(g.clickOpens(), true, 'the following tap works — the slab is not stuck')
})

test('a non-primary button never arms the gesture', () => {
  const g = createGestureTracker()
  assert.equal(g.down(0, 2), 'ignored', 'right-click is ignored')
  assert.equal(g.reachedHold(900), false)
  assert.equal(g.up(900), GESTURE.NONE)
  assert.equal(g.clickOpens(), true)
})

test('an early timer re-arms for the remaining time instead of dropping the hold', () => {
  const threshold = 450
  assert.equal(holdDelayMs(threshold - 0.2, threshold), 1, 'sub-millisecond early')
  assert.equal(holdDelayMs(440, threshold), 10, 'ceil of what is left')
  assert.equal(holdDelayMs(threshold, threshold), 1, 'never 0, so a re-arm always runs')
  assert.equal(holdDelayMs(threshold * 3, threshold), 1)
  assert.equal(holdDelayMs(0), HOLD_THRESHOLD_MS, 'defaults to the shipped threshold')

  // Why the re-arm exists: the tracker refuses a poll a hair early and still
  // reports a hold on release, so a single-shot timer would lose the gesture —
  // the ring would never rise, and onHoldEnd would run without onHoldStart.
  const tracker = createGestureTracker({ thresholdMs: threshold })
  tracker.down(1000)
  assert.equal(tracker.reachedHold(1449.8), false)
  assert.equal(tracker.up(1455), 'hold')
})

test('an up without a down is a no-op, not a tap', () => {
  const g = createGestureTracker()
  assert.equal(g.up(500), GESTURE.NONE)
  assert.equal(g.cancel(), GESTURE.NONE)
  assert.equal(g.clickOpens(), true)
})

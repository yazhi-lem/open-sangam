/**
 * roomDive.js — the passage between புறம் and அகம்.
 *
 * அகம் floats as a small bubble inside the அவை. Entering it grows that bubble,
 * cloud-edged, until it holds the whole screen; leaving shrinks it back to where
 * it floats. The browser's view transition draws both rooms; the motion itself
 * is in bubble-chat.css. With no bubble on screen, reduced motion, or a browser
 * without view transitions, the room simply changes.
 */
export const BUBBLE_SELECTOR = '[data-agam-bubble]'

/** The dive's centre, its first radius (the bubble) and its last (past the farthest corner). */
export function diveOrigin(rect, { innerWidth, innerHeight }) {
  const x = rect.left + rect.width / 2
  const y = rect.top + rect.height / 2
  const corner = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y))
  return {
    '--av-dive-x': `${Math.round(x)}px`,
    '--av-dive-y': `${Math.round(y)}px`,
    '--av-dive-from': `${Math.round(rect.width / 2)}px`,
    // The mask's solid core is 0.86 of the radius (bubble-chat.css).
    '--av-dive-to': `${Math.ceil(corner / 0.86)}px`,
  }
}

/** The dive under way; a quicker second one takes over from it. */
let latest = null

/** React draws a store change in a microtask, so one task later it is on the page. */
const drawn = () => new Promise((resolve) => setTimeout(resolve))

/** Run `change` (a room change), diving through the bubble when it can. */
export function diveToRoom(mode, change, { doc = document, win = window } = {}) {
  const bubble = doc.querySelector(BUBBLE_SELECTOR)
  const calm = win.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  if (!bubble || calm || !doc.startViewTransition) {
    change()
    return null
  }
  const root = doc.documentElement
  const place = (el) => {
    if (!el) return
    const lengths = diveOrigin(el.getBoundingClientRect(), win)
    for (const [name, value] of Object.entries(lengths)) root.style.setProperty(name, value)
  }
  place(bubble)
  root.dataset.avDive = mode === 'agam' ? 'in' : 'out'
  const transition = doc.startViewTransition(async () => {
    change()
    await drawn()
    // Leaving: the bubble shrinks to where it floats in the room we return to.
    if (mode === 'puram') place(doc.querySelector(BUBBLE_SELECTOR))
  })
  latest = transition
  const done = () => {
    if (latest === transition) delete root.dataset.avDive
  }
  transition.ready?.catch(() => {}) // skipped by a newer dive: the room still changed
  transition.finished.then(done, done)
  return transition
}

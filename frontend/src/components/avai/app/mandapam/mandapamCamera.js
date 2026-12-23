/**
 * mandapamCamera.js — where the camera stands for each view, as plain numbers.
 */
import { GOPURAM_TOP, PODIUM_TOP } from './mandapamPlan.js'

/** The camera looks in along the entry axis, from the welcome garden. */
export const ENTRY_ANGLE = Math.PI / 4

/** Vertical field of view in degrees: the full screen, and the small preview. */
export const FOV = { full: 42, compact: 36 }

/** Below this width-to-height ratio a screen counts as narrow and the camera stands back. */
export const NARROW = 1.35

/** Camera viewpoints. `turn` swings the eye off the entry axis so two sides of the hall show. */
export const VIEWS = {
  compact: { distance: 130, rise: 0.27, turn: 0.42, target: [0, 26, 0] },
  mandapam: { distance: 126, rise: 0.25, turn: 0.42, target: [0, 25, 0] },
  closeup: { distance: 52, rise: 0.14, target: [0, 12, 0] },
  peak: { distance: 17.5, rise: 0.09, target: [0, PODIUM_TOP + 3.6, 0] },
  gopuram: { distance: 80, rise: 0.3, turn: 0.42, target: [0, GOPURAM_TOP + 12, 0] },
  world: { distance: 680, rise: 1.12, target: [0, 12, 0] },
}

/** Camera position and target for a view, as [x, y, z] in metres, fitted to the screen's shape. */
export function viewFraming(view, aspect = 16 / 9) {
  const v = VIEWS[view] || VIEWS.mandapam
  const target = [...v.target]
  let dist = v.distance
  if (aspect < NARROW) {
    if (view === 'mandapam' || view === 'compact' || view === 'gopuram') {
      const fit = Math.min(2.15, Math.max(1, 1.38 / Math.max(0.48, aspect)))
      dist *= fit
      if (view !== 'gopuram') target[1] += (fit - 1) * 7.5
    }
    // Step back through the doorway to take in the seats
    if (view === 'peak') dist *= 1.5
  }
  const angle = ENTRY_ANGLE + (v.turn || 0)
  const dir = [Math.cos(angle), v.rise, Math.sin(angle)]
  const len = Math.hypot(...dir)
  return { position: dir.map((d, i) => (d / len) * dist + target[i]), target }
}

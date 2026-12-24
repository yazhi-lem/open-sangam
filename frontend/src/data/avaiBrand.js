/**
 * avaiBrand — the AVAI brand mark, in one place.
 *
 * Every logo reference in the app reads from here: the mark component
 * (`components/avai/app/parts.jsx` → `AvaiMark`), the onboarding seal, the
 * floating council launcher, the mark painted on the 3D Bubble, the header and
 * the pulavar roster. Before this module those five call sites each carried their
 * own `'/brand/avai/avai-mark-*.svg'` string, which is how a logo drifts.
 *
 * Brand pairing, from the brand kit: **Bronze sits only on Ink**, so the mark
 * follows the room — `avaiMarkFor(isDark)` returns Bronze on the dark Ἀkam
 * surface and Deep Bronze on the light Puram one. Nothing here recolours the
 * artwork; it only picks which official variant belongs on that surface.
 *
 * When the official stone artwork is adopted, it is referenced here (and painted
 * by `AvaiMark`), and every call site follows without another edit. Keep the
 * aspect ratio 88:100 — `AvaiMark` derives its height from the width with
 * `MARK_ASPECT`.
 */

export const AVAI_MARK = '/brand/avai/avai-mark.svg'
export const AVAI_MARK_BRONZE = '/brand/avai/avai-mark-bronze.svg'

/** width / height of the brand mark, so callers can size it without distorting. */
export const MARK_ASPECT = 88 / 100

/** The variant that belongs on the given surface: Bronze on Ink, else Deep Bronze. */
export function avaiMarkFor(isDark) {
  return isDark ? AVAI_MARK_BRONZE : AVAI_MARK
}

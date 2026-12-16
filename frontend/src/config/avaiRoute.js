/**
 * Where a request for the அவை path goes when the app is switched off.
 *
 * The Android shell always opens at `/avai`
 * (`mobile/capacitor.config.json` → `server.appStartPath`), and an unsigned
 * build ships with `VITE_ENABLE_AVAI` off — so `/avai` is not routed and the
 * app landed on Not Found (#230). The route decision lives here, apart from
 * React, so the mapping can be tested without a DOM.
 */
export const AVAI_PATH = '/avai'

/** True for `/avai` and anything under it, including `/avai/`. */
export function isAvaiPath(pathname) {
  const path = typeof pathname === 'string' ? pathname : ''
  return path === AVAI_PATH || path.startsWith(`${AVAI_PATH}/`)
}

/**
 * The path to send the visitor to, or `null` when the route should be left
 * alone (the app is enabled, or this is not the அவை path).
 */
export function avaiFallbackPath(pathname, avaiEnabled) {
  return !avaiEnabled && isAvaiPath(pathname) ? '/' : null
}

/**
 * Feature flags, resolved at build time.
 *
 * Avai (சங்க அவை) stays on in `npm run dev` (the Vite proxy handles it).
 * A production build shows the public page when VITE_ENABLE_AVAI is 'true',
 * even with no VITE_AVAI_API_URL. On 25 Dec 2026 the owner ordered that page
 * shipped while the API URL is still unset. Asking with no URL is the offline
 * notice in avaiService.js, not a live answer and not a made-up host.
 * This does not sign the Tamil review. The APK still sets the flag from the
 * worksheet, so an unsigned APK stays off.
 */
export function resolveAvaiEnabled(env = {}) {
  if (env.DEV) return true
  return env.VITE_ENABLE_AVAI === 'true'
}

export const AVAI_ENABLED = resolveAvaiEnabled({
  DEV: import.meta.env?.DEV,
  VITE_ENABLE_AVAI: import.meta.env?.VITE_ENABLE_AVAI,
})

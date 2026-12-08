/**
 * avaiRosterStrings.js — the copy for "we are still loading the council",
 * "the backend is unreachable" and "the backend is up but serves no poets".
 *
 * Three surfaces show the poet roster (`/avai`, the floating council and the
 * research desk). They used to describe these states differently, and only one
 * of them in Tamil. The copy lives here so a reviewer reads one file and the
 * three surfaces cannot drift.
 *
 * Status: **needs-native-review** for every Tamil string in this file.
 * The English side is an equivalent, not a translation of a translated text.
 */

export const ROSTER_STATE_COPY = {
  loading: {
    ta: 'புலவர்களை ஏற்றுகிறது…',
    en: 'Loading the council…',
  },
  /**
   * Display-only: what is on screen came from local display extras, not from
   * the backend. Never word this as if the roster were current.
   */
  offline: {
    ta: 'புலவர் விவரங்கள் காட்சிக்கு மட்டும் — அவைச் சேவையகம் இணைப்பில் இல்லை',
    en: 'Poet details are display-only — the Avai backend is unreachable',
  },
  /** Reachable backend, empty `poets[]`: say that, not "unreachable". */
  empty: {
    ta: 'அவைச் சேவையகம் இணைப்பில் உள்ளது, ஆனால் புலவர் பட்டியல் காலியாக வந்தது',
    en: 'The Avai backend is reachable but returned no poets',
  },
}

/**
 * The copy for a roster state, or `null` for a healthy live roster.
 * `status` is the value `useAvaiRoster()` reports.
 */
export function rosterStateCopy(status) {
  return ROSTER_STATE_COPY[status] || null
}

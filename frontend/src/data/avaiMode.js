/**
 * avaiMode.js — அகம் and புறம், the two rooms of the அவை மண்டபம்.
 *
 * Valav's design (2026-12-16): அகம் is dark, inner, secret, the self — personal
 * and love life, held up by the அகப்பாடல்கள். புறம் is light, outer, public, the
 * common world — relationships, pride, fame and the life skills drawn from the
 * புறப்பாடல்கள். The pair is the app's theme, so the site's dark/light switch
 * and the reader's mode are one state: no second toggle to fall out of step.
 */

/** @typedef {'agam' | 'puram'} AvaiMode */

export const AVAI_MODES = /** @type {const} */ (['agam', 'puram'])

/** @param {'dark' | 'light' | string} theme @returns {AvaiMode} */
export function modeForTheme(theme) {
  return theme === 'dark' ? 'agam' : 'puram'
}

/** @param {AvaiMode} mode @returns {'dark' | 'light'} */
export function themeForMode(mode) {
  return mode === 'agam' ? 'dark' : 'light'
}

/** The topic group a room opens on: அகம் topics in அகம், புறம் topics in புறம். */
export function topicGroupForMode(mode, groups) {
  const wanted = mode === 'agam' ? 'akam' : 'puram'
  return (groups.find((g) => g.id === wanted) || groups[0]).id
}

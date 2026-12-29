/**
 * avaiMode.js — அகம் and புறம், the two rooms of the அவை மண்டபம்.
 *
 * Valav's design (2026-12-16): அகம் is dark, inner, secret, the self — personal
 * and love life, held up by the அகப்பாடல்கள். புறம் is light, outer, public, the
 * common world — relationships, pride, fame and the life skills drawn from the
 * புறப்பாடல்கள்.
 *
 * The room owns the mandapam's camera — அகம் stands inside the hall, புறம்
 * outside it in the one wide shot — and which topics the chat opens on.
 *
 * It is not the site's theme. It used to be (dark ⇄ அகம், light ⇄ புறம், "one
 * state, no second toggle"), and that made choosing புறம் repaint the whole page
 * light on the way out of the hall. The room now persists on its own
 * (`avaiMode` in store/useAppStore.js); the site keeps its light/dark switch in
 * the reader, and the mandapam's light is the day/night chip over the scene.
 */

/** @typedef {'agam' | 'puram'} AvaiMode */

export const AVAI_MODES = /** @type {const} */ (['agam', 'puram'])

/** The topic group a room opens on: அகம் topics in அகம், புறம் topics in புறம். */
export function topicGroupForMode(mode, groups) {
  const wanted = mode === 'agam' ? 'akam' : 'puram'
  return (groups.find((g) => g.id === wanted) || groups[0]).id
}

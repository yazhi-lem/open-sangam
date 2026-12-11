/**
 * introTimeline.js — the timing of the 30-second அவை introduction
 * (AvaiIntro.jsx). Scene order and words are COPY.intro.scenes.
 */

/** The scenes, in order; COPY.intro.scenes holds their words in the same order. */
export const SCENE_IDS = ['tamil', 'sangam', 'tinai', 'council', 'rules', 'summary']

/** Seconds per scene, in SCENE_IDS order. */
export const SCENE_SECONDS = [5, 5, 5, 5, 6, 4]
export const TOTAL_SECONDS = SCENE_SECONDS.reduce((a, b) => a + b, 0)

/** When each scene starts, in seconds. */
export const SCENE_STARTS = SCENE_SECONDS.map((_, i) => SCENE_SECONDS.slice(0, i).reduce((a, b) => a + b, 0))

/** Which scene a moment (in seconds) falls in; past the end stays on the last. */
export function sceneAt(seconds) {
  for (let i = SCENE_SECONDS.length - 1; i >= 0; i -= 1) if (seconds >= SCENE_STARTS[i]) return i
  return 0
}

/** How far through scene `i` the clock is, from 0 to 1. */
export function sceneProgress(i, seconds) {
  const t = (seconds - SCENE_STARTS[i]) / SCENE_SECONDS[i]
  return Math.max(0, Math.min(1, t))
}

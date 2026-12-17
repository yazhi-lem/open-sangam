/**
 * avaiPrereads.js — the சங்க நூலகம் under the மண்டபம்: one pre-read every
 * three days (Valav, 2026-12-16).
 *
 * The texts are content/avai-prereads/*.md, built into
 * avaiPrereads.generated.json. A pre-read dated after today is in the bundle
 * but not shown; home names the day the next one opens.
 */
import ALL from './avaiPrereads.generated.json' with { type: 'json' }

export const CADENCE_DAYS = 3
export const PREREADS = ALL

/** Today as YYYY-MM-DD in the reader's own calendar, not UTC. */
export function localDay(now = new Date()) {
  const pad = (n) => String(n).padStart(2, '0')
  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`
}

/** Pre-reads whose day has come, newest first. */
export function publishedPrereads(all = PREREADS, today = localDay()) {
  return all.filter((p) => p.date <= today).sort((a, b) => b.date.localeCompare(a.date))
}

/** The next queued pre-read's date, or null when the queue is empty. */
export function nextQueuedDate(all = PREREADS, today = localDay()) {
  const queued = all.filter((p) => p.date > today).map((p) => p.date).sort()
  return queued[0] || null
}

/** Three days after the newest pre-read: where the next one should go. */
export function nextScheduledDate(all = PREREADS) {
  const last = all.map((p) => p.date).sort().at(-1)
  const d = last ? new Date(`${last}T00:00:00Z`) : new Date()
  d.setUTCDate(d.getUTCDate() + (last ? CADENCE_DAYS : 0))
  return d.toISOString().slice(0, 10)
}

export function prereadBySlug(slug, all = PREREADS, today = localDay()) {
  return publishedPrereads(all, today).find((p) => p.slug === slug) || null
}

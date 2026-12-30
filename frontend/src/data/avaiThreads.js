/**
 * avaiThreads.js — the chat's threads on this device: one per target (the அவை or
 * a poet) and room (அகம் or புறம்).
 */
export const THREAD_KEY = 'open_sangam_avai_app_thread:'

/** புறம் keeps the original key, so threads saved before the rooms parted stay there. */
export const threadKey = (target, room) => `${THREAD_KEY}${target}${room === 'agam' ? ':agam' : ''}`

export function loadThread(storage, target, room) {
  try {
    const parsed = JSON.parse(storage.getItem(threadKey(target, room)) || 'null')
    if (parsed && Array.isArray(parsed.messages)) return parsed
  } catch {
    // fall through to an empty thread
  }
  return { sessionId: null, messages: [] }
}

export function saveThread(storage, target, room, thread) {
  try {
    storage.setItem(threadKey(target, room), JSON.stringify({ ...thread, messages: thread.messages.slice(-40) }))
  } catch {
    // storage full or blocked: the thread still works for this visit
  }
}

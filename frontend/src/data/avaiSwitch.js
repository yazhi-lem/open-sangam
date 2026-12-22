/**
 * avaiSwitch.js — pure routing helpers for the chat-first `/avai` shell and
 * the bottom-left carved stone Yazhi switch.
 *
 * The stone switch toggles between the chat side (`/avai`, `/avai/ask/*`,
 * `/avai/discuss`, `/avai/records*`) and the world/mandapam side
 * (`/avai/mandapam`, `/avai/home`, `/avai/read*`).
 */

function normalizePath(pathname) {
  return String(pathname || '/avai').replace(/\/+$/, '') || '/avai'
}

/** True when the reader is in the 3D mandapam, front room, or pre-read library. */
export function isMandapamSurface(pathname) {
  const path = normalizePath(pathname)
  return (
    path === '/avai/mandapam' ||
    path === '/avai/home' ||
    path === '/avai/read' ||
    path.startsWith('/avai/read/')
  )
}

/** True when the current view is one of the direct chat routes (`/avai` or `/avai/ask/*`). */
export function isChatRoute(pathname) {
  const path = normalizePath(pathname)
  return path === '/avai' || path === '/avai/ask' || path.startsWith('/avai/ask/')
}

/** True when the current view renders a bottom composer bar above the tab bar. */
export function hasComposerRoute(pathname) {
  const path = normalizePath(pathname)
  return isChatRoute(path) || path === '/avai/discuss'
}

/**
 * Target route when tapping the bottom-left carved stone Yazhi switch.
 * From any mandapam/home/library screen it returns to the last chat route
 * (default `/avai`). From chat/discuss/records it enters `/avai/mandapam`.
 */
export function nextSwitchTarget(pathname, lastChatPath = '/avai') {
  if (isMandapamSurface(pathname)) {
    const remembered = normalizePath(lastChatPath)
    return isMandapamSurface(remembered) ? '/avai' : remembered
  }
  return '/avai/mandapam'
}

/**
 * avaiService.js — Client communication service for Sangam Avai Pulavar Multi-Agent Swarm.
 * Integrates with FastAPI /avai/ask endpoint with resilient offline fallback.
 */

import { AVAI_FALLBACK_STRINGS, format } from '../i18n/avaiFallbackStrings.js'

/**
 * Strip a trailing slash so `${base}${path}` never builds `//avai/ask`.
 * `VITE_AVAI_API_URL="http://127.0.0.1:8080/"` is easy to write by hand.
 *
 * @param {string} [raw] - configured base URL
 * @returns {string} the base URL without trailing slashes ('' when unset)
 */
export function normalizeApiBase(raw) {
  return (raw || '').replace(/\/+$/, '')
}

// Optional-chained so this module can be imported outside Vite (the node:test
// suite imports it directly) instead of throwing on `import.meta.env`.
const AVAI_API_BASE = normalizeApiBase(import.meta.env?.VITE_AVAI_API_URL)

/**
 * A production build with no API URL cannot ask. Dev keeps the relative
 * proxy, and node tests have no PROD flag, so they still exercise fetch.
 * This never substitutes a placeholder host.
 *
 * @param {object} [env]
 * @returns {boolean}
 */
export function askGoesOffline(env = {}) {
  return env.PROD === true && !normalizeApiBase(env.VITE_AVAI_API_URL)
}

/** The Agam/Puram values `AskRequest.session_focus` accepts (api/schemas.py). */
const SESSION_FOCUS_VALUES = new Set(['auto', 'agam', 'puram'])

/** Marker for anything the frontend shows while the API cannot be reached. */
export const OFFLINE_FALLBACK = 'offline-fallback'

/** In-flight/resolved GET /avai/capabilities, shared by every caller. */
let capabilitiesRequest = null
/** The last *resolved* probe, readable synchronously by the ask path. */
let capabilitiesCache = null
/** Surfaces that re-render when a probe resolves (useAvaiRoster). */
const capabilitiesListeners = new Set()

/**
 * Subscribe to resolved capabilities probes. Every subscriber is called with
 * the same result shape as `fetchCapabilities()`, so a page that failed its
 * first probe recovers when a later one succeeds instead of staying offline
 * for the session.
 */
export function subscribeCapabilities(listener) {
  capabilitiesListeners.add(listener)
  return () => capabilitiesListeners.delete(listener)
}

function publishCapabilities(result) {
  for (const listener of capabilitiesListeners) listener(result)
}

const STORAGE_KEY_PREFIX = 'open_sangam_avai_chat_'

async function getJson(path, timeoutMs = 8000) {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const res = await fetch(`${AVAI_API_BASE}${path}`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
      signal: controller.signal,
    })
    if (!res.ok) {
      return { data: null, status: res.status, error: `HTTP ${res.status}` }
    }
    return { data: await res.json(), status: res.status, error: null }
  } catch (err) {
    return { data: null, status: 0, error: err?.message || 'network error' }
  } finally {
    clearTimeout(timeoutId)
  }
}

/** Live/ready status for the Avai backend (no model call, cheap to poll). */
export async function fetchAvaiHealth() {
  const { data, status, error } = await getJson('/avai/health/ready', 5000)
  return {
    isLive: Boolean(data && data.status !== 'not_ready'),
    status: data?.status || 'unreachable',
    httpStatus: status,
    error,
    checks: data?.checks || [],
    corpus: data?.corpus || null,
  }
}

/**
 * Cached GET /avai/capabilities. The page header, the floating council and
 * every /avai/ask request share one probe instead of each fetching its own.
 *
 * @returns {Promise<{capabilities: Object|null, httpStatus: number,
 *   error: string|null, isLive: boolean, source: string}>}
 */
export function fetchCapabilities({ force = false } = {}) {
  if (!force && capabilitiesRequest) return capabilitiesRequest

  const request = getJson('/avai/capabilities').then(({ data, status, error }) => ({
    capabilities: data,
    httpStatus: status,
    error,
    isLive: Boolean(data),
    source: data ? 'capabilities' : OFFLINE_FALLBACK,
  }))

  capabilitiesRequest = request.then((result) => {
    // A failed probe must not be cached, or one flaky boot pins the frontend
    // into offline mode for the rest of the session.
    if (!result.capabilities) capabilitiesRequest = null
    else {
      capabilitiesCache = result
      publishCapabilities(result)
    }
    return result
  })
  return capabilitiesRequest
}

/**
 * The probe if it has already resolved, otherwise `null`. The ask path uses
 * this so a cold first question never waits on a display-only probe: with no
 * cached answer it sends no workflow and lets the backend decide.
 */
export function cachedCapabilities() {
  return capabilitiesCache
}

/** True while a probe is in flight, so the ask path does not start a second. */
function probePending() {
  return Boolean(capabilitiesRequest)
}

/** Pre-cache name for `fetchCapabilities`; kept so callers keep working. */
export function fetchAvaiCapabilities() {
  return fetchCapabilities()
}

/** Drop the cached capabilities probe (tests, and a retry after a failure). */
export function resetCapabilitiesCache() {
  capabilitiesRequest = null
  capabilitiesCache = null
}

/**
 * What to show instead of the backend's answer when the API is unreachable.
 * Display-only by construction: it carries no workflows, so it can never pick
 * a poet or a workflow — it only labels the UI as offline.
 */
export function offlineFallbackCapabilities() {
  return { source: OFFLINE_FALLBACK, workflows: {}, poets: [] }
}

/**
 * The workflow to send for a pulavar, read from the backend's own table.
 *
 * `capabilities.workflows` is `WORKFLOW_TO_PULAVAR` (agents/avai/routing.py) —
 * workflow -> pulavar — so it is inverted here.
 *
 * A workflow is sent **only when the backend leaves exactly one choice** for
 * that poet. A poet with several workflows (kapilar: search, reimagine) has a
 * default that `/avai/capabilities` does not expose: it lives in
 * `PULAVAR_TO_DEFAULT_WORKFLOW` (`agents/avai/routing.py`), which is not part
 * of the probe. Guessing `workflows[0]` here would be a second copy of that
 * table, and `api/app.py:273` would honour the guess over the backend's own
 * default — so for those poets the field is omitted and the backend decides.
 *
 * Nothing in this file names a workflow or a poet.
 *
 * @returns {{workflow: string|null, source: string}} `workflow: null` means
 *   "send no workflow field": the backend's routing decides.
 */
export function resolveWorkflow(pulavarId, capabilities) {
  if (!pulavarId) return { workflow: null, source: 'backend-classifier' }

  const poets = Array.isArray(capabilities?.poets) ? capabilities.poets : []
  const poet = poets.find((entry) => entry?.id === pulavarId)
  const declared = Array.isArray(poet?.workflows) ? poet.workflows.filter(Boolean) : []
  const workflows = capabilities?.workflows
  const owned = declared.length === 0 && workflows && typeof workflows === 'object'
    ? Object.keys(workflows).filter((id) => workflows[id] === pulavarId)
    : []
  const candidates = declared.length > 0 ? declared : owned

  if (candidates.length === 1) return { workflow: candidates[0], source: 'capabilities' }
  if (candidates.length > 1) return { workflow: null, source: 'backend-default' }

  return {
    workflow: null,
    source: capabilities?.source === OFFLINE_FALLBACK ? OFFLINE_FALLBACK : 'unknown-pulavar',
  }
}

async function executeFetch(url, payload, timeoutMs = 25000) {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const res = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
      signal: controller.signal,
    })
    return { res, error: null }
  } catch (err) {
    return { res: null, error: err }
  } finally {
    clearTimeout(timeoutId)
  }
}

/**
 * Send a user query to a specific Pulavar agent or the Avai Swarm.
 *
 * @param {Object} params
 * @param {string} [params.pulavar] - a poet id from GET /avai/capabilities
 *   (`capabilities.poets[].id`); omit it to let Nakkirar act as entry point
 * @param {string} [params.poet] - Alias for pulavar
 * @param {string} params.message - User prompt text
 * @param {string} [params.workflow] - Explicit override; normally omitted so
 *   the backend decides
 * @param {string} [params.sessionFocus] - Optional 'auto', 'agam', or 'puram';
 *   any other value is rejected here rather than silently dropped
 * @param {boolean|null} [params.strict] - Optional override for strict scholarly
 *   mode; `null`/omitted leaves the server's `AVAI_STRICT_MODE` in charge
 * @param {string} [params.sessionId] - Session ID for multi-turn conversation
 * @param {Object} [params.context] - { tinai: string, poem: string, limit: number }
 * @returns {Promise<Object>} AskResponse object
 */
export async function askAvaiAgent({
  pulavar = null,
  poet = null,
  message,
  workflow = null,
  sessionFocus = null,
  strict = null,
  sessionId,
  context = {},
}) {
  const targetPulavar = pulavar || poet || null

  // No API URL on the public build: say so. Do not POST to the Pages origin
  // and do not invent a host. The notice is the resting copy, not an answer.
  if (askGoesOffline({
    PROD: import.meta.env?.PROD,
    VITE_AVAI_API_URL: import.meta.env?.VITE_AVAI_API_URL,
  })) {
    return generateClientFallbackResponse({
      pulavar: targetPulavar,
      sessionId,
    })
  }

  // Routing comes from the backend, never from a table in this file, and the
  // display probe never delays a question: if it has not resolved yet, we warm
  // it for the next turn and send no workflow, so this POST goes out at once
  // and the backend's own routing decides.
  if (!cachedCapabilities()) void fetchCapabilities()
  const { workflow: capabilitiesWorkflow } = resolveWorkflow(
    targetPulavar,
    cachedCapabilities()?.capabilities || offlineFallbackCapabilities(),
  )
  const targetWorkflow = workflow || capabilitiesWorkflow

  // No poet is named in this file: the backend says who the convener is
  // (`capabilities.swarm.entry_point`), and a cold or unreachable probe names
  // nobody. Read lazily, because the probe may resolve while the POST runs.
  const fallbackPulavar = () =>
    targetPulavar || cachedCapabilities()?.capabilities?.swarm?.entry_point || null

  const payload = {
    message,
    pulavar: targetPulavar,
    poet: targetPulavar,
    session_id: sessionId || undefined,
    context: {
      tinai: context.tinai || null,
      poem: context.poem || null,
      limit: context.limit || 10,
    },
  }
  // An absent `workflow` field lets the backend choose (Nakkirar entry by
  // default in personal mode). Only attach optional controls when provided.
  if (targetWorkflow) payload.workflow = targetWorkflow
  if (sessionFocus != null) {
    if (!SESSION_FOCUS_VALUES.has(sessionFocus)) {
      throw new TypeError(
        `sessionFocus must be one of ${[...SESSION_FOCUS_VALUES].join(', ')}; got ${JSON.stringify(sessionFocus)}`,
      )
    }
    payload.session_focus = sessionFocus
  }
  if (typeof strict === 'boolean') payload.strict = strict

  // Attempt 1: primary endpoint (${AVAI_API_BASE}/avai/ask)
  const primaryUrl = `${AVAI_API_BASE}/avai/ask`
  let { res, error } = await executeFetch(primaryUrl, payload)

  // Attempt 2: direct localhost fallback if primary failed on network error and was a relative proxy URL.
  // Dev only: from a deployed HTTPS origin this is blocked as mixed content and
  // triggers the browser's "access devices on your local network" prompt.
  if (error && !AVAI_API_BASE && import.meta.env?.DEV) {
    const fallbackUrl = 'http://127.0.0.1:8080/avai/ask'
    const fallback = await executeFetch(fallbackUrl, payload)
    if (fallback.res) {
      res = fallback.res
      error = null
    } else {
      error = fallback.error
    }
  }

  if (res) {
    if (res.ok) {
      let data
      try {
        data = await res.json()
      } catch {
        // A 200 HTML document (the site shell) is not an answer.
        console.warn('[AvaiService] /avai/ask returned a non-JSON body. Returning offline notice.')
        return generateClientFallbackResponse({
          pulavar: fallbackPulavar(),
          sessionId,
          workflow: targetWorkflow,
        })
      }
      // The backend just answered, so a probe that failed earlier is out of
      // date. Re-probe once (never while one is already in flight); the result
      // is published through subscribeCapabilities(), so a surface stuck on the
      // display-only roster recovers instead of staying offline for the session.
      if (!cachedCapabilities() && !probePending()) void fetchCapabilities({ force: true })
      return {
        ...data,
        isLive: true,
      }
    }

    // Inspect non-OK HTTP responses: FastAPI JSON error vs gateway/proxy 502/empty
    const contentType = res.headers.get('content-type') || ''
    let isJson = contentType.includes('application/json')
    let errorDetail = ''

    if (isJson) {
      try {
        const errorJson = await res.json()
        errorDetail = errorJson.message || errorJson.detail || (typeof errorJson === 'string' ? errorJson : JSON.stringify(errorJson))
      } catch {
        isJson = false
      }
    }

    // FastAPI errors (structured JSON with error message/detail)
    if (isJson && errorDetail) {
      console.warn(`[AvaiService] Backend error HTTP ${res.status}: ${errorDetail}`)
      return generateBackendErrorResponse({
        pulavar: fallbackPulavar(),
        sessionId,
        status: res.status,
        errorDetail,
        workflow: targetWorkflow,
      })
    }

    // Proxy-generated failures (empty body or non-JSON, like Vite 502 Bad Gateway)
    console.warn(`[AvaiService] Proxy gateway failure (HTTP ${res.status}). Returning offline notice.`)
    return generateClientFallbackResponse({
      pulavar: fallbackPulavar(),
      sessionId,
      workflow: targetWorkflow,
    })
  }

  // Network down, timeout, or DNS resolution failure
  console.warn(`[AvaiService] Live backend unreachable (${error?.message || 'network error'}). Returning offline notice.`)
  return generateClientFallbackResponse({
    pulavar: fallbackPulavar(),
    sessionId,
    workflow: targetWorkflow,
  })
}

/**
 * Clearly labeled backend error message returned when backend responds with a FastAPI error (4xx/5xx JSON).
 */
export function generateBackendErrorResponse({ pulavar, sessionId, status, errorDetail, workflow = null }) {
  const currentSessionId = sessionId || `sess_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`
  const strings = AVAI_FALLBACK_STRINGS.backendError
  const detailText = errorDetail
    ? `\n\n${format(strings.detail, { detail: errorDetail })}`
    : ''

  const responseText = `${format(strings.title, { status })}

${format(strings.body, { status })}${detailText}

${format(strings.english, { status })}`

  return {
    session_id: currentSessionId,
    workflow,
    pulavar,
    poet: pulavar,
    response_text: responseText,
    citations: [],
    scenario: null,
    imageUrl: null,
    metadata: {
      model: 'error',
      elapsed_ms: 0,
      timestamp: new Date().toISOString(),
      error: true,
      status,
    },
    isFallback: true,
    isLive: false,
  }
}

/**
 * Clearly labeled offline fallback message returned when live backend is unreachable.
 */
export function generateClientFallbackResponse({ pulavar, sessionId, workflow = null }) {
  const currentSessionId = sessionId || `sess_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`

  // Visitors on the deployed site get a plain "try again" notice; the
  // how-to-start-the-backend steps only make sense on a developer's machine.
  // Every user-visible string is in i18n/avaiFallbackStrings.js.
  const responseText = import.meta.env?.DEV
    ? [
        AVAI_FALLBACK_STRINGS.backendUnreachable.title,
        '',
        AVAI_FALLBACK_STRINGS.backendUnreachable.body,
        '',
        AVAI_FALLBACK_STRINGS.backendUnreachable.english,
        '',
        AVAI_FALLBACK_STRINGS.backendUnreachable.howToTitle,
        AVAI_FALLBACK_STRINGS.backendUnreachable.step1,
        AVAI_FALLBACK_STRINGS.backendUnreachable.command,
        AVAI_FALLBACK_STRINGS.backendUnreachable.step1Alternative,
        AVAI_FALLBACK_STRINGS.backendUnreachable.step2,
      ].join('\n')
    : [
        AVAI_FALLBACK_STRINGS.poetsResting.title,
        '',
        AVAI_FALLBACK_STRINGS.poetsResting.body,
        '',
        AVAI_FALLBACK_STRINGS.poetsResting.english,
      ].join('\n')

  return {
    session_id: currentSessionId,
    workflow,
    pulavar,
    poet: pulavar,
    response_text: responseText,
    citations: [],
    scenario: null,
    imageUrl: null,
    // Display-only marker: this answer was not produced by the backend.
    source: OFFLINE_FALLBACK,
    metadata: {
      model: 'offline',
      elapsed_ms: 0,
      timestamp: new Date().toISOString(),
      offline: true,
    },
    isFallback: true,
    isLive: false,
  }
}

/**
 * Storage helpers for chat history
 */
export function getSavedChat(pulavarId) {
  try {
    const raw = localStorage.getItem(`${STORAGE_KEY_PREFIX}${pulavarId}`)
    if (!raw) return { messages: [], title: '' }

    const parsed = JSON.parse(raw)
    if (Array.isArray(parsed)) {
      return { messages: parsed, title: '' }
    } else if (typeof parsed === 'object' && parsed !== null) {
      return { messages: parsed.messages || [], title: parsed.title || '' }
    }
    return { messages: [], title: '' }
  } catch {
    return { messages: [], title: '' }
  }
}

export function saveChat(pulavarId, messages, title = '') {
  try {
    localStorage.setItem(`${STORAGE_KEY_PREFIX}${pulavarId}`, JSON.stringify({ messages, title }))
  } catch (err) {
    console.error('[AvaiService] Failed to persist chat history:', err)
  }
}

export function clearSavedChat(pulavarId) {
  try {
    localStorage.removeItem(`${STORAGE_KEY_PREFIX}${pulavarId}`)
  } catch (err) {
    console.error('[AvaiService] Failed to clear chat history:', err)
  }
}

/* ------------------------------------------------------------------------- */
/* அவை discussion mode and research records.                                  */
/*                                                                           */
/* These wrap POST /avai/discuss (open-sangam#182) and /avai/records/*       */
/* (open-sangam#180). Each returns `{ data, status, error }` and never throws: */
/* a 404 means the deployed backend does not have the route yet, and the UI  */
/* says so plainly instead of pretending.                                    */
/* ------------------------------------------------------------------------- */

async function requestJson(path, { method = 'GET', body, timeoutMs = 15000 } = {}) {
  const controller = new AbortController()
  const timeoutId = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const res = await fetch(`${AVAI_API_BASE}${path}`, {
      method,
      headers: body
        ? { 'Content-Type': 'application/json', Accept: 'application/json' }
        : { Accept: 'application/json' },
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    })
    let data = null
    if ((res.headers.get('content-type') || '').includes('application/json')) {
      try {
        data = await res.json()
      } catch {
        data = null
      }
    }
    if (!res.ok) {
      const detail = data?.detail || data?.message || `HTTP ${res.status}`
      return { data: null, status: res.status, error: typeof detail === 'string' ? detail : JSON.stringify(detail) }
    }
    return { data, status: res.status, error: null }
  } catch (err) {
    return { data: null, status: 0, error: err?.name === 'AbortError' ? 'timeout' : err?.message || 'network error' }
  } finally {
    clearTimeout(timeoutId)
  }
}

/**
 * Convene the அவை on a topic: நக்கீரர் opens, the pulavars share perspectives
 * for 1–3 rounds, and he sums up. Several model calls, so the timeout is long.
 *
 * @param {{ topic: string, rounds?: number, participants?: string[], strict?: boolean|null }} params
 * @returns {Promise<{ data: { discussion: object, metadata: object } | null, status: number, error: string | null }>}
 */
export function discussAvai({ topic, rounds = 2, participants = null, strict = null }) {
  const body = { topic, rounds }
  if (participants && participants.length >= 2) body.participants = participants
  if (typeof strict === 'boolean') body.strict = strict
  return requestJson('/avai/discuss', { method: 'POST', body, timeoutMs: 120000 })
}

/**
 * Swagger UI, ReDoc, OpenAPI 3.1 JSON, and Postman Collection v2.1 URLs.
 *
 * @returns {{ swaggerUi: string, redoc: string, openApi: string, postmanCollection: string }}
 */
export function avaiDocsUrls() {
  return {
    swaggerUi: `${AVAI_API_BASE}/docs`,
    redoc: `${AVAI_API_BASE}/redoc`,
    openApi: `${AVAI_API_BASE}/avai/openapi.json`,
    postmanCollection: `${AVAI_API_BASE}/avai/postman-collection.json`,
  }
}

/** The research record for one /avai/ask session (404 until it has an answered turn). */
export function fetchAvaiRecord(sessionId) {
  return requestJson(`/avai/records/${encodeURIComponent(sessionId)}`)
}

/** Download URL for a record export: `markdown`, `json` or `bibtex`. */
export function avaiRecordExportUrl(sessionId, format) {
  return `${AVAI_API_BASE}/avai/records/${encodeURIComponent(sessionId)}/export?format=${encodeURIComponent(format)}`
}

/** Add a researcher's note to a record, optionally on one turn or one cited verse. */
export function annotateAvaiRecord(sessionId, { note, author, turn, verseId }) {
  const body = { note }
  if (author) body.author = author
  if (turn) body.turn = turn
  if (verseId) body.verse_id = verseId
  return requestJson(`/avai/records/${encodeURIComponent(sessionId)}/annotations`, {
    method: 'POST',
    body,
  })
}

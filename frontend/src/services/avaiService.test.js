/**
 * Tests for the one place the frontend talks to the Avai API.
 *
 * The point of these tests is the routing contract: the workflow sent with
 * POST /avai/ask must come from GET /avai/capabilities (which is built from
 * agents/avai/routing.py), never from a table inside this repo's JS.
 */
import test, { afterEach } from 'node:test'
import assert from 'node:assert/strict'
import {
  askAvaiAgent,
  offlineFallbackCapabilities,
  resetCapabilitiesCache,
  resolveWorkflow,
} from './avaiService.js'

const originalFetch = globalThis.fetch

/** Shape of the real probe, narrowed to the fields the frontend reads. */
const CAPABILITIES = {
  service: 'avai-api',
  version: '0.1.0',
  poets: [
    { id: 'nakkirar', workflows: ['general'] },
    { id: 'avvaiyar', workflows: ['qa'] },
    { id: 'kapilar', workflows: ['search', 'reimagine'] },
    { id: 'tholkappiyar', workflows: ['scenario'] },
    { id: 'paranar', workflows: ['imagery'] },
  ],
  workflows: {
    qa: 'avvaiyar',
    search: 'kapilar',
    reimagine: 'kapilar',
    scenario: 'tholkappiyar',
    imagery: 'paranar',
    general: 'nakkirar',
  },
}

const ASK_REPLY = {
  session_id: 'sess_1',
  workflow: 'search',
  pulavar: 'kapilar',
  poet: 'kapilar',
  response_text: 'answer',
  citations: [],
}

function jsonResponse(payload) {
  return {
    ok: true,
    status: 200,
    headers: { get: () => 'application/json' },
    json: async () => payload,
  }
}

/**
 * Replace the global fetch with one that answers the two endpoints this module
 * calls, and record every request so a test can read the POST body.
 */
function stubFetch({ capabilities = CAPABILITIES, ask = ASK_REPLY, capabilitiesDown = false, askDown = false } = {}) {
  const calls = []
  globalThis.fetch = async (url, options = {}) => {
    const target = String(url)
    calls.push({
      url: target,
      method: options.method,
      body: options.body ? JSON.parse(options.body) : null,
    })
    if (target.endsWith('/avai/capabilities')) {
      if (capabilitiesDown) throw new Error('network error')
      return jsonResponse(capabilities)
    }
    if (askDown) throw new Error('network error')
    return jsonResponse(ask)
  }
  return calls
}

const askBody = (calls) => calls.find((call) => call.url.endsWith('/avai/ask')).body

afterEach(() => {
  globalThis.fetch = originalFetch
  resetCapabilitiesCache()
})

test('a picked pulavar runs the workflow the backend declares for it', async () => {
  const calls = stubFetch()

  const result = await askAvaiAgent({ pulavar: 'kapilar', message: 'find verses about mullai' })

  const body = askBody(calls)
  assert.equal(body.workflow, 'search')
  assert.equal(body.pulavar, 'kapilar')
  assert.equal(result.pulavar, 'kapilar')
})

test('changing the backend routing table changes the request with no JS edit', async () => {
  // Only the probe changes here — exactly what happens when routing.py changes.
  const calls = stubFetch({
    capabilities: {
      ...CAPABILITIES,
      poets: [{ id: 'kapilar', workflows: ['reimagine'] }],
      workflows: { reimagine: 'kapilar' },
    },
  })

  await askAvaiAgent({ pulavar: 'kapilar', message: 'find verses about mullai' })

  assert.equal(askBody(calls).workflow, 'reimagine')
})

test('an unknown pulavar sends no workflow field so the backend classifies', async () => {
  const calls = stubFetch()

  await askAvaiAgent({ pulavar: 'some-future-poet', message: 'yaadhum oore' })

  assert.equal(askBody(calls).pulavar, 'some-future-poet')
  assert.ok(!('workflow' in askBody(calls)), 'workflow must be absent, not null')
})

test('the assembly mode (no pulavar) sends no workflow field', async () => {
  const calls = stubFetch()

  await askAvaiAgent({ message: 'explain kurunthokai 40' })

  assert.equal(askBody(calls).pulavar, null)
  assert.ok(!('workflow' in askBody(calls)), 'workflow must be absent, not null')
})

test('capabilities are probed once and shared by every call', async () => {
  const calls = stubFetch()

  await askAvaiAgent({ pulavar: 'kapilar', message: 'one' })
  await askAvaiAgent({ pulavar: 'avvaiyar', message: 'two' })

  const probes = calls.filter((call) => call.url.endsWith('/avai/capabilities'))
  assert.equal(probes.length, 1)
})

test('API down returns a flagged, display-only fallback with no workflow', async () => {
  const calls = stubFetch({ capabilitiesDown: true, askDown: true })

  const result = await askAvaiAgent({ pulavar: 'kapilar', message: 'find verses' })

  assert.equal(result.isFallback, true)
  assert.equal(result.isLive, false)
  assert.equal(result.metadata.offline, true)
  assert.equal(result.source, 'offline-fallback')
  assert.equal(result.workflow, null)
  assert.ok(!('workflow' in askBody(calls)), 'routing must never be guessed offline')
})

test('resolveWorkflow inverts capabilities.workflows when poets are silent', () => {
  const resolved = resolveWorkflow('avvaiyar', { workflows: { qa: 'avvaiyar' } })

  assert.deepEqual(resolved, { workflow: 'qa', source: 'capabilities' })
})

test('resolveWorkflow reports the offline fallback instead of a workflow', () => {
  const resolved = resolveWorkflow('kapilar', offlineFallbackCapabilities())

  assert.deepEqual(resolved, { workflow: null, source: 'offline-fallback' })
})

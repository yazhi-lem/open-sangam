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
  askGoesOffline,
  avaiDocsUrls,
  discussAvai,
  fetchCapabilities,
  generateClientFallbackResponse,
  normalizeApiBase,
  offlineFallbackCapabilities,
  resetCapabilitiesCache,
  resolveWorkflow,
  subscribeCapabilities,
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

test('a successful answer re-probes after a failed probe and publishes it', async () => {
  let probes = 0
  globalThis.fetch = async (url) => {
    if (String(url).endsWith('/avai/capabilities')) {
      probes += 1
      if (probes === 1) throw new Error('network error')
      return jsonResponse(CAPABILITIES)
    }
    return jsonResponse(ASK_REPLY)
  }
  const published = []
  const unsubscribe = subscribeCapabilities((result) => published.push(result))

  const failed = await fetchCapabilities()
  assert.equal(failed.isLive, false)
  assert.equal(published.length, 0, 'nothing is published for a failed probe')

  await askAvaiAgent({ message: 'yaadhum oore' })
  await new Promise((resolve) => setTimeout(resolve, 0))

  assert.equal(probes, 2)
  assert.equal(published.length, 1)
  assert.equal(published[0].isLive, true)
  unsubscribe()
})

test('a poet with one workflow runs the workflow the backend declares', async () => {
  const calls = stubFetch()
  await fetchCapabilities()

  await askAvaiAgent({ pulavar: 'avvaiyar', message: 'explain kurunthokai 40' })

  const body = askBody(calls)
  assert.equal(body.workflow, 'qa')
  assert.equal(body.pulavar, 'avvaiyar')
})

test('a poet with several workflows sends none, so the router picks the default', async () => {
  // kapilar owns search + reimagine. /avai/capabilities does not expose
  // PULAVAR_TO_DEFAULT_WORKFLOW, so choosing one here would be a second table.
  const calls = stubFetch()
  await fetchCapabilities()

  await askAvaiAgent({ pulavar: 'kapilar', message: 'find verses about mullai' })

  assert.equal(askBody(calls).pulavar, 'kapilar')
  assert.ok(!('workflow' in askBody(calls)), 'workflow must be absent, not guessed')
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
  await fetchCapabilities()

  await askAvaiAgent({ pulavar: 'kapilar', message: 'find verses about mullai' })

  assert.equal(askBody(calls).workflow, 'reimagine')
})

test('a cold first question does not wait on the display probe', async () => {
  const calls = stubFetch()

  // No capabilities fetched yet: the POST must go out immediately, with no
  // workflow, and must not block on /avai/capabilities.
  const answer = await askAvaiAgent({ pulavar: 'avvaiyar', message: 'yaadhum oore' })

  const order = calls.map((call) => call.url.replace(/^.*\/avai\//, ''))
  // The POST is issued straight after the probe is *started*, not after it
  // resolves, and it carries no workflow because none is known yet.
  assert.deepEqual(order.slice(0, 2), ['capabilities', 'ask'])
  assert.ok(!('workflow' in askBody(calls)), 'a cold ask must not guess a workflow')
  assert.equal(askBody(calls).pulavar, 'avvaiyar')
  assert.equal(answer.isFallback, undefined)

  // The probe it warmed is used by the next turn.
  await fetchCapabilities()
  await askAvaiAgent({ pulavar: 'avvaiyar', message: 'second' })
  assert.equal(calls.filter((call) => call.url.endsWith('/avai/ask')).at(-1).body.workflow, 'qa')
})

test('an unknown pulavar sends no workflow field so the backend classifies', async () => {
  const calls = stubFetch()
  await fetchCapabilities()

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
  await fetchCapabilities()

  await askAvaiAgent({ pulavar: 'kapilar', message: 'one' })
  await askAvaiAgent({ pulavar: 'avvaiyar', message: 'two' })

  const probes = calls.filter((call) => call.url.endsWith('/avai/capabilities'))
  assert.equal(probes.length, 1)
})

test('a production build with no API URL stays an offline notice and invents no host', () => {
  assert.equal(askGoesOffline({ PROD: true }), true)
  assert.equal(askGoesOffline({ PROD: true, VITE_AVAI_API_URL: '' }), true)
  assert.equal(askGoesOffline({ PROD: true, VITE_AVAI_API_URL: 'https://avai.example' }), false)
  assert.equal(askGoesOffline({ DEV: true }), false)
  assert.equal(askGoesOffline({}), false)

  const notice = generateClientFallbackResponse({ pulavar: null, sessionId: 's' })
  assert.equal(notice.isFallback, true)
  assert.equal(notice.isLive, false)
  assert.equal(notice.metadata.offline, true)
  assert.equal(notice.source, 'offline-fallback')
  assert.match(notice.response_text, /புலவர்கள் இப்போது ஓய்வில் உள்ளனர்/)
  assert.doesNotMatch(JSON.stringify(notice), /avai-api\.invalid|https?:\/\//)
})

test('a non-JSON success body is an offline notice, not an answer', async () => {
  globalThis.fetch = async () => ({
    ok: true,
    status: 200,
    headers: { get: () => 'text/html' },
    json: async () => {
      throw new SyntaxError('Unexpected token')
    },
  })

  const result = await askAvaiAgent({ message: 'hello' })

  assert.equal(result.isFallback, true)
  assert.equal(result.isLive, false)
  assert.equal(result.metadata.offline, true)
  assert.match(result.response_text, /புலவர்கள் இப்போது ஓய்வில் உள்ளனர்/)
  assert.doesNotMatch(result.response_text, /hello/)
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

test('resolveWorkflow refuses to invent a default for a multi-workflow poet', () => {
  const resolved = resolveWorkflow('kapilar', {
    workflows: { search: 'kapilar', reimagine: 'kapilar' },
  })

  assert.deepEqual(resolved, { workflow: null, source: 'backend-default' })
})

test('resolveWorkflow reports the offline fallback instead of a workflow', () => {
  const resolved = resolveWorkflow('kapilar', offlineFallbackCapabilities())

  assert.deepEqual(resolved, { workflow: null, source: 'offline-fallback' })
})

test('an offline answer names no poet when the backend named none', async () => {
  stubFetch({ capabilitiesDown: true, askDown: true })

  const result = await askAvaiAgent({ message: 'explain kurunthokai 40' })

  assert.equal(result.pulavar, null)
  assert.equal(result.poet, null)
})

test('an offline answer uses the entry point the backend advertises', async () => {
  stubFetch({
    capabilities: { ...CAPABILITIES, swarm: { entry_point: 'nakkirar' } },
    askDown: true,
  })
  // The page probes capabilities on mount, so the roster is known before the
  // backend goes down.
  await fetchCapabilities()

  const result = await askAvaiAgent({ message: 'explain kurunthokai 40' })

  assert.equal(result.pulavar, 'nakkirar')
})

test('askAvaiAgent forwards sessionFocus and strict override when provided', async () => {
  const calls = stubFetch()
  await fetchCapabilities()

  await askAvaiAgent({ message: 'மனசு அமைதியா இருக்கணும்', sessionFocus: 'agam', strict: false })

  const body = askBody(calls)
  assert.equal(body.session_focus, 'agam')
  assert.equal(body.strict, false)
})

test('discussAvai forwards strict override when provided', async () => {
  const calls = stubFetch()

  await discussAvai({ topic: 'வேலை அழுத்தம்', rounds: 2, strict: true })

  const call = calls.find((c) => c.url.endsWith('/avai/discuss'))
  assert.equal(call.method, 'POST')
  assert.equal(call.body.topic, 'வேலை அழுத்தம்')
  assert.equal(call.body.strict, true)
})

test('askAvaiAgent omits session_focus and strict when the caller sends none', async () => {
  const calls = stubFetch()
  await fetchCapabilities()

  await askAvaiAgent({ message: 'explain kurunthokai 40' })

  const body = askBody(calls)
  assert.ok(!('session_focus' in body), 'session_focus must be absent, not null')
  assert.ok(!('strict' in body), 'strict must be absent, not null')
})

test('askAvaiAgent rejects a sessionFocus outside auto/agam/puram', async () => {
  const calls = stubFetch()
  await fetchCapabilities()

  await assert.rejects(
    askAvaiAgent({ message: 'explain kurunthokai 40', sessionFocus: 'puramm' }),
    TypeError,
  )
  assert.equal(
    calls.filter((call) => call.url.endsWith('/avai/ask')).length,
    0,
    'a rejected focus must not reach the API',
  )
})

test('discussAvai omits strict when the caller sends none', async () => {
  const calls = stubFetch()

  await discussAvai({ topic: 'வேலை அழுத்தம்', rounds: 2 })

  const call = calls.find((c) => c.url.endsWith('/avai/discuss'))
  assert.ok(!('strict' in call.body), 'strict must be absent, not null')
})

test('normalizeApiBase strips the trailing slash that would double the path', () => {
  assert.equal(normalizeApiBase('http://127.0.0.1:8080/'), 'http://127.0.0.1:8080')
  assert.equal(normalizeApiBase('http://127.0.0.1:8080///'), 'http://127.0.0.1:8080')
  assert.equal(normalizeApiBase('http://127.0.0.1:8080'), 'http://127.0.0.1:8080')
  assert.equal(normalizeApiBase(undefined), '')
})

test('avaiDocsUrls exposes Swagger, ReDoc, OpenAPI, and Postman URLs', () => {
  const urls = avaiDocsUrls()
  assert.ok(urls.swaggerUi.endsWith('/docs'))
  assert.ok(urls.redoc.endsWith('/redoc'))
  assert.ok(urls.openApi.endsWith('/avai/openapi.json'))
  assert.ok(urls.postmanCollection.endsWith('/avai/postman-collection.json'))
})

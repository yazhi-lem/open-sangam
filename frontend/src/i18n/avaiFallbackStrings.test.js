/**
 * The frontend writes these notices itself, so no translation pipeline sees
 * them. These tests are the mechanical half of the தனித்தமிழ் claim only:
 * Grantha-free prose and intact placeholders. A native speaker still has to
 * read them aloud — #158 E3 stays open until then.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { AVAI_FALLBACK_STRINGS, format } from './avaiFallbackStrings.js'
import {
  generateBackendErrorResponse,
  generateClientFallbackResponse,
} from '../services/avaiService.js'

/** ஜ ஶ ஷ ஸ ஹ and the க்ஷ ligature — a தனித்தமிழ் claim dies on any of these. */
const GRANTHA = /[\u0B9C\u0BB6\u0BB7\u0BB8\u0BB9]|க்ஷ/

function allStrings(node, path = '') {
  if (typeof node === 'string') return [{ path, value: node }]
  return Object.entries(node).flatMap(([key, child]) =>
    allStrings(child, path ? `${path}.${key}` : key),
  )
}

test('no Grantha letter survives anywhere in the fallback copy', () => {
  for (const { path, value } of allStrings(AVAI_FALLBACK_STRINGS)) {
    assert.ok(!GRANTHA.test(value), `${path} carries a Grantha letter: ${value}`)
  }
})

test('the two Tamil words that were loans are gone', () => {
  const copy = allStrings(AVAI_FALLBACK_STRINGS)
    .map(({ value }) => value)
    .join('\n')

  assert.ok(!copy.includes('விவரம்'), 'விவரம் (வடமொழி) must be விளக்கம்')
  assert.ok(!copy.includes('ஸ்கிரிப்ட்'), 'ஸ்கிரிப்ட் carries the Grantha letter ஸ')
  assert.ok(!copy.includes('(Retry / Send again)'), 'no English gloss of an action Tamil already labels')
})

test('format fills placeholders and leaves unknown ones visible', () => {
  assert.equal(format('HTTP {status}', { status: 503 }), 'HTTP 503')
  assert.equal(format('{missing} here'), '{missing} here')
})

test('the notice copy uses only {status} and {detail} placeholders', () => {
  const used = new Set()
  for (const { value } of allStrings(AVAI_FALLBACK_STRINGS)) {
    for (const match of value.matchAll(/\{(\w+)\}/g)) used.add(match[1])
  }

  assert.deepEqual([...used].sort(), ['detail', 'status'])
})

test('both builders resolve every placeholder they render', () => {
  const error = generateBackendErrorResponse({ pulavar: 'kapilar', status: 503, errorDetail: 'x' })
  const offline = generateClientFallbackResponse({ pulavar: 'kapilar' })

  for (const response of [error, offline]) {
    assert.ok(!/\{\w+\}/.test(response.response_text), response.response_text)
  }
})

test('a backend error notice keeps its honesty flags and shows the status', () => {
  const response = generateBackendErrorResponse({
    pulavar: 'kapilar',
    sessionId: null,
    status: 503,
    errorDetail: 'upstream timeout',
  })

  assert.match(response.response_text, /சேவையகப் பிழை/)
  assert.match(response.response_text, /HTTP 503/)
  assert.match(response.response_text, /பிழை விளக்கம்/)
  assert.match(response.response_text, /upstream timeout/)
  assert.equal(response.isFallback, true)
  assert.equal(response.isLive, false)
  assert.equal(response.metadata.error, true)
})

test('a backend error notice without a detail line does not leave an empty label', () => {
  const response = generateBackendErrorResponse({ pulavar: 'kapilar', status: 400 })

  assert.ok(!response.response_text.includes('பிழை விளக்கம்'))
  assert.ok(!response.response_text.includes('{detail}'))
})

test('the offline notice keeps metadata.offline, isFallback and isLive', () => {
  const response = generateClientFallbackResponse({ pulavar: 'nakkirar' })

  assert.equal(response.isFallback, true)
  assert.equal(response.isLive, false)
  assert.equal(response.metadata.offline, true)
  assert.equal(response.metadata.model, 'offline')
  assert.ok(!GRANTHA.test(response.response_text))
})

test('the offline notice renders no unresolved placeholder', () => {
  const response = generateClientFallbackResponse({ pulavar: 'nakkirar' })

  assert.ok(!/\{\w+\}/.test(response.response_text))
})

test('the developer notice spells out how to start the backend', () => {
  const dev = AVAI_FALLBACK_STRINGS.backendUnreachable

  assert.match(dev.command, /uvicorn avai\.api\.app:app/)
  assert.match(dev.step1Alternative, /start_open_sangam\.sh/)
  assert.ok(!GRANTHA.test(dev.step1Alternative))
})

test('the unreachable notice keeps its Tamil sentence free of English glosses', () => {
  // The port and the service name belong in `english` / `command`, not inside
  // the Tamil sentence the file's own header rule protects.
  const { body } = AVAI_FALLBACK_STRINGS.backendUnreachable
  assert.ok(!/[A-Za-z]/.test(body), `Tamil body carries Latin text: ${body}`)
})

test('the developer detail still says where the backend listens', () => {
  const dev = AVAI_FALLBACK_STRINGS.backendUnreachable
  assert.match(dev.english, /port 8080/)
  assert.match(dev.command, /--port 8080/)
  assert.match(dev.command, /uvicorn avai\.api\.app:app/)
})

test('the production notices are the ones a visitor can reach', () => {
  // The header claims poetsResting and backendError are production copy and
  // backendUnreachable is dev-only; the builders must agree with that.
  const offline = generateClientFallbackResponse({ sessionId: 's' })
  assert.match(offline.response_text, /புலவர்கள் இப்போது ஓய்வில் உள்ளனர்/)

  const error = generateBackendErrorResponse({ sessionId: 's', status: 503, errorDetail: 'boom' })
  assert.match(error.response_text, /சேவையகப் பிழை/)
})

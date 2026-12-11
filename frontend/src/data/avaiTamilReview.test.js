/**
 * No unreviewed Tamil copy in production.
 *
 * The அவை app's words are drafts until a native speaker signs them off. Two
 * things keep that honest:
 *   - every visible string in avaiCouncil.js is listed in
 *     docs/avai/TAMIL_REVIEW.md, so a new string cannot ship unlisted;
 *   - while that review is unsigned, the Cloudflare Pages deploy keeps
 *     VITE_ENABLE_AVAI at 'false', so /avai is not published.
 * Filling in the reviewer and signing re-enables the deploy; see the doc.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { COPY, COUNCIL, REJECTION_LABELS, STAGE_LABELS, TOPIC_GROUPS } from './avaiCouncil.js'

const DOC = readFileSync(new URL('../../../docs/avai/TAMIL_REVIEW.md', import.meta.url), 'utf8')
const DEPLOY = readFileSync(new URL('../../../.github/workflows/deploy-cloudflare-pages.yml', import.meta.url), 'utf8')

const UNFILLED = /^(?:|\(unfilled\)|_unfilled_|todo)$/i

/** Every visible string, with the path a reviewer and a developer both need. */
function inventory() {
  const out = []
  const walk = (value, path) => {
    if (typeof value === 'string') out.push({ path, text: value })
    else if (typeof value === 'function') out.push({ path, text: String(value(1, 3)) })
    else if (Array.isArray(value)) value.forEach((item, i) => walk(item, `${path}[${i}]`))
    else if (value && typeof value === 'object') {
      for (const [key, item] of Object.entries(value)) walk(item, path ? `${path}.${key}` : key)
    }
    return out
  }
  walk(COPY, 'COPY')
  for (const [id, member] of Object.entries(COUNCIL)) {
    walk(member.name, `COUNCIL.${id}.name`)
    walk(member.role, `COUNCIL.${id}.role`)
  }
  TOPIC_GROUPS.forEach((group, gi) => {
    walk(group.title, `TOPIC_GROUPS[${gi}].title`)
    walk(group.hint, `TOPIC_GROUPS[${gi}].hint`)
    group.topics.forEach((topic, ti) => walk(topic.text, `TOPIC_GROUPS[${gi}].topics[${ti}].text`))
  })
  walk(STAGE_LABELS, 'STAGE_LABELS')
  walk(REJECTION_LABELS, 'REJECTION_LABELS')
  return out
}

function field(name) {
  const match = DOC.match(new RegExp(`^${name}:\\s*(.*)$`, 'm'))
  return match ? match[1].trim() : ''
}

test('every visible Tamil string is listed for the native reviewer', () => {
  const missing = inventory().filter(({ text }) => !DOC.includes(text))
  assert.deepEqual(missing.map((m) => m.path), [], 'these strings are not in docs/avai/TAMIL_REVIEW.md')
})

test('an unsigned Tamil review keeps /avai out of the production deploy', () => {
  const reviewer = field('Reviewer')
  const flag = DEPLOY.match(/VITE_ENABLE_AVAI:\s*'(\w+)'/)?.[1]
  assert.ok(flag, 'deploy-cloudflare-pages.yml no longer sets VITE_ENABLE_AVAI')
  if (UNFILLED.test(reviewer)) {
    assert.equal(flag, 'false', 'the Tamil review is unsigned, so the deploy must not publish /avai')
  } else {
    assert.ok(field('Signed'), 'a reviewer is named but the sign-off date is empty')
  }
})

/**
 * The அவை app's own screens show Tamil, never Latin.
 *
 * `avaiCouncil.test.js` checks the copy in the data module. This file checks the
 * components that draw it, because a raw id can reach the screen without ever
 * passing through `COPY`: `{v}` in a verse picker, `{a.verse_id}` on a note,
 * `{record?.record_id}` in a record header.
 *
 * Scope is the app's own screens — `src/pages/Avai.jsx` and
 * `src/components/avai/app/*.jsx`. `components/avai/FloatingAvai.jsx` is the
 * bilingual launcher for the rest of the site and keeps Latin ids in monospace,
 * which docs/LANGUAGE_POLICY.md rule 3 allows.
 *
 * Two exemptions, both named in the markup:
 *   - anything inside `<code>…</code>` or an element carrying `data-tech-id`
 *     may hold a technical identifier (rule 3);
 *   - a bare identifier child is only read as an id when the file itself maps
 *     over verse or record ids, so a variable holding Tamil copy stays legal;
 *   - an expression that names an id field is legal once it calls verseLabel().
 *
 * The scanner is a small JSX lexer rather than a regex: `=>` and `<` inside
 * expressions would confuse a pattern match, and jsx returned from a `.map()`
 * has to be walked too.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readdirSync, readFileSync } from 'node:fs'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const APP_DIR = fileURLToPath(new URL('../components/avai/app/', import.meta.url))
const SOURCES = [
  ...readdirSync(APP_DIR)
    .filter((name) => name.endsWith('.jsx'))
    .sort()
    .map((name) => ({ name: `components/avai/app/${name}`, path: join(APP_DIR, name) })),
  { name: 'pages/Avai.jsx', path: fileURLToPath(new URL('../pages/Avai.jsx', import.meta.url)) },
]

const ID_FIELD = /\b(verse_id|record_id|session_id|citation_id)\b/
const TAG_START = /[A-Za-z>]/

/** Drop comments: a doc comment may name a URL or an id without drawing it. */
function stripComments(source) {
  return source.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^[ \t]*\/\/.*$/gm, '')
}

/** Skip a quoted string, a template literal (with its `${}` holes) or a regex. */
function skipString(source, start) {
  const quote = source[start]
  let i = start + 1
  while (i < source.length) {
    const char = source[i]
    if (char === '\\') {
      i += 2
      continue
    }
    if (char === quote) return i + 1
    if (quote === '`' && char === '$' && source[i + 1] === '{') {
      i = skipBraces(source, i + 1)
      continue
    }
    i += 1
  }
  return i
}

/** Skip from an opening `{` to just past its matching `}`. */
function skipBraces(source, start) {
  let depth = 0
  let i = start
  while (i < source.length) {
    const char = source[i]
    if (char === '{') depth += 1
    else if (char === '}') {
      depth -= 1
      if (depth === 0) return i + 1
    } else if (char === '"' || char === "'" || char === '`') i = skipString(source, i) - 1
    i += 1
  }
  return i
}

/**
 * Walk the file and report what it draws: literal text and expression children.
 * Each event carries the line it starts on and whether a `<code>` (or
 * `data-tech-id`) element encloses it.
 */
export function drawnEvents(rawSource) {
  const source = stripComments(rawSource)
  const events = []
  const stack = [{ mode: 'code', braces: 0, mono: false, exprStart: null }]
  const lines = source.split('\n')
  const lineStarts = []
  let offset = 0
  for (const line of lines) {
    lineStarts.push(offset)
    offset += line.length + 1
  }
  const lineOf = (index) => {
    let low = 0
    let high = lineStarts.length - 1
    while (low < high) {
      const mid = Math.ceil((low + high) / 2)
      if (lineStarts[mid] <= index) low = mid
      else high = mid - 1
    }
    return low + 1
  }

  const mono = () => stack.some((frame) => frame.mono)
  let i = 0

  while (i < source.length) {
    const frame = stack[stack.length - 1]
    const char = source[i]

    if (frame.mode === 'code') {
      if (char === '"' || char === "'" || char === '`') {
        i = skipString(source, i)
        continue
      }
      if (char === '{') {
        frame.braces += 1
        i += 1
        continue
      }
      if (char === '}') {
        if (frame.braces > 0) {
          frame.braces -= 1
          i += 1
          continue
        }
        stack.pop()
        if (frame.exprStart !== null) {
          const text = source.slice(frame.exprStart + 1, i)
          // A block that builds elements was already walked as children; only a
          // block that yields a value is something the screen draws here.
          if (!/<[A-Za-z/>]/.test(text)) {
            events.push({ type: 'expression', text, line: lineOf(frame.exprStart), mono: frame.mono })
          }
        }
        i += 1
        continue
      }
      if (char === '<' && TAG_START.test(source[i + 1] || '')) {
        const tag = readTag(source, i)
        if (!tag.closing && !tag.selfClosing) {
          stack.push({ mode: 'children', tag: tag.name, mono: mono() || tag.mono, exprStart: null })
        }
        i = tag.end
        continue
      }
      i += 1
      continue
    }

    // children
    if (char === '{') {
      stack.push({ mode: 'code', braces: 0, mono: mono(), exprStart: i })
      i += 1
      continue
    }
    if (char === '<') {
      const tag = readTag(source, i)
      if (tag.closing) stack.pop()
      else if (!tag.selfClosing) stack.push({ mode: 'children', tag: tag.name, mono: mono() || tag.mono, exprStart: null })
      i = tag.end
      continue
    }
    const next = source.slice(i).search(/[<{]/)
    const end = next === -1 ? source.length : i + next
    events.push({ type: 'text', text: source.slice(i, end), line: lineOf(i), mono: mono() })
    i = end
  }
  return events
}

/** Read one tag from its `<`, respecting strings and attribute expressions. */
function readTag(source, start) {
  let i = start + 1
  const closing = source[i] === '/'
  if (closing) i += 1
  let name = ''
  while (i < source.length && /[\w.:-]/.test(source[i])) {
    name += source[i]
    i += 1
  }
  let attributes = ''
  while (i < source.length && source[i] !== '>') {
    if (source[i] === '"' || source[i] === "'") i = skipString(source, i)
    else if (source[i] === '{') i = skipBraces(source, i)
    else {
      attributes += source[i]
      i += 1
    }
  }
  const selfClosing = source[i - 1] === '/'
  return {
    name,
    closing,
    selfClosing,
    mono: name === 'code' || /\bdata-tech-id\b/.test(attributes),
    end: Math.min(i + 1, source.length),
  }
}

function findOffenders() {
  const found = []
  for (const { name, path } of SOURCES) {
    const source = stripComments(readFileSync(path, 'utf8'))
    const events = drawnEvents(readFileSync(path, 'utf8'))
    const mapParams = new Set([...source.matchAll(/\.map\(\s*\(?(\w+)\)?\s*=>/g)].map((match) => match[1]))
    const drawsIds = ID_FIELD.test(source)

    for (const event of events) {
      if (event.mono) continue
      const code = event.text.trim()
      if (event.type === 'text') {
        if (/[A-Za-z]/.test(code)) found.push(`${name}:${event.line} draws the Latin text "${code}"`)
        continue
      }
      // An id is fine once verseLabel() has turned it into (நற்றிணை 1): the
      // expression may decide whether to draw it, but not draw it raw.
      if (ID_FIELD.test(code) && !/verseLabel\(/.test(code)) {
        found.push(`${name}:${event.line} draws a raw id: {${code.length > 70 ? `${code.slice(0, 70)}…` : code}}`)
      } else if (drawsIds && /^[A-Za-z_$][\w$]*$/.test(code) && mapParams.has(code)) {
        found.push(`${name}:${event.line} draws the raw id {${code}} straight from a verse map`)
      }
    }
  }
  return found
}

test('the அவை app draws Tamil only, with ids in <code> when they must appear', () => {
  // Sanity: the scanner has to see the files it is meant to guard.
  assert.ok(SOURCES.length > 5, 'the scan lost its files')
  assert.deepEqual(findOffenders(), [])
})

/**
 * build-prereads.mjs — the அவை pre-reads (content/avai-prereads/*.md) into
 * src/data/avaiPrereads.generated.json, which the app imports.
 *
 * GENERATED OUTPUT: do not edit the JSON by hand. See
 * content/avai-prereads/README.md for the front matter and the cadence.
 *
 * Every pre-read is built, including ones dated in the future: the app hides
 * those until their day, so a queue of files publishes itself.
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { marked } from 'marked'

const here = path.dirname(fileURLToPath(import.meta.url))
const sourceDir = path.resolve(here, '../../content/avai-prereads')
const outFile = path.resolve(here, '../src/data/avaiPrereads.generated.json')

/** Front matter: `key: value` lines; `[a, b]` lists; quoted strings; numbers and booleans. */
export function parsePreread(text) {
  const match = text.match(/^---\r?\n([\s\S]+?)\r?\n---\r?\n([\s\S]*)$/)
  if (!match) throw new Error('missing front matter')
  const data = {}
  for (const line of match[1].split('\n')) {
    const at = line.indexOf(':')
    if (at < 0) continue
    const key = line.slice(0, at).trim()
    let value = line.slice(at + 1).replace(/\s+#.*$/, '').trim()
    if (value.startsWith('[') && value.endsWith(']')) {
      value = value.slice(1, -1).split(',').map((v) => v.trim().replace(/^['"]|['"]$/g, '')).filter(Boolean)
    } else if (/^".*"$|^'.*'$/.test(value)) value = value.slice(1, -1)
    else if (value === 'true' || value === 'false') value = value === 'true'
    else if (/^\d+$/.test(value)) value = Number(value)
    data[key] = value
  }
  return { data, body: match[2].trim() }
}

export function buildPrereads(dir = sourceDir) {
  const files = fs
    .readdirSync(dir)
    .filter((f) => f.endsWith('.md') && f.toLowerCase() !== 'readme.md')
    .sort()
  return files
    .map((file) => {
      const { data, body } = parsePreread(fs.readFileSync(path.join(dir, file), 'utf8'))
      for (const key of ['title', 'slug', 'date', 'room', 'summary']) {
        if (!data[key]) throw new Error(`${file}: front matter needs ${key}`)
      }
      return {
        slug: data.slug,
        title: data.title,
        date: String(data.date),
        room: data.room,
        verses: Array.isArray(data.verses) ? data.verses : [],
        summary: data.summary,
        minutes: Number(data.minutes) || 3,
        reviewed: data.reviewed === true,
        body,
        html: marked.parse(body),
        file,
      }
    })
    .sort((a, b) => b.date.localeCompare(a.date))
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const prereads = buildPrereads()
  fs.writeFileSync(outFile, `${JSON.stringify(prereads, null, 2)}\n`)
  console.log(`[Pre-reads] ${prereads.length} written to ${path.relative(process.cwd(), outFile)}`)
}

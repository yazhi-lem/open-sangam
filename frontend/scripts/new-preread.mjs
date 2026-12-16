/**
 * new-preread.mjs — start the next அவை pre-read, dated three days after the
 * last one. Usage: npm run prereads:new -- <slug>
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { buildPrereads } from './build-prereads.mjs'
import { nextScheduledDate } from '../src/data/avaiPrereads.js'

const here = path.dirname(fileURLToPath(import.meta.url))
const dir = path.resolve(here, '../../content/avai-prereads')
const slug = process.argv[2]
if (!slug || !/^[a-z0-9-]+$/.test(slug)) {
  console.error('usage: npm run prereads:new -- <slug> (lower-case letters, digits, hyphens)')
  process.exit(1)
}
const date = nextScheduledDate(buildPrereads(dir))
const file = path.join(dir, `${date}-${slug}.md`)
if (fs.existsSync(file)) {
  console.error(`${file} exists`)
  process.exit(1)
}
fs.writeFileSync(
  file,
  `---
title: ""
slug: ${slug}
date: ${date}
room: puram
verses: []
summary: ""
minutes: 3
reviewed: false
---

## பாடல்

> 

## பொருள்

## இன்று இதை எப்படிப் படிப்பது?

## அவையில் பேச ஒரு வினா
`,
)
console.log(`created ${path.relative(process.cwd(), file)} for ${date}`)

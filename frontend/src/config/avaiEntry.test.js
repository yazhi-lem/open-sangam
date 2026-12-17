/**
 * #215: the Android shell's build carries the Avai app and nothing else.
 *
 * The site's build mounts `App.jsx` — reader, 3D world, articles, every poem
 * chunk (~100 MB). `AVAI_ONLY=1` builds `avai.html` instead. These tests pin
 * the three things that keep the shell small and openable:
 *   - the entry's import graph never reaches the reader, the poem loaders or
 *     three.js (the review gate drops the Avai app itself when unsigned);
 *   - the plugin points Vite at `avai.html`, copies only the Avai brand kit and
 *     emits the entry as `index.html` (what Capacitor serves for `/avai`);
 *   - the public files the app opens are all in the copied set.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import avaiEntry, { AVAI_ENTRY_HTML, AVAI_PUBLIC } from '../../scripts/avai-entry.js'

const FRONTEND = resolve(fileURLToPath(new URL('.', import.meta.url)), '../..')
const SRC = join(FRONTEND, 'src')

/** Import specifiers of one module: static, side-effect, re-export and dynamic. */
function importsOf(source) {
  const specs = []
  const lines = source.split('\n')
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim()
    if (!/^(?:import|export)\b/.test(line)) continue
    let statement = line
    let j = i
    // An import list can span lines: `import {\n  a,\n} from './x'`.
    while (
      !/\bfrom\s*['"]/.test(statement) &&
      /^(?:import|export)\s*[{*]/.test(statement) &&
      j + 1 < lines.length
    ) {
      j += 1
      statement += ` ${lines[j].trim()}`
    }
    const from = statement.match(/\bfrom\s*['"]([^'"]+)['"]/)
    const sideEffect = statement.match(/^import\s*['"]([^'"]+)['"]/)
    if (from) specs.push(from[1])
    else if (sideEffect) specs.push(sideEffect[1])
    i = j
  }
  for (const match of source.matchAll(/\bimport\s*\(\s*['"]([^'"]+)['"]\s*\)/g)) {
    specs.push(match[1])
  }
  return specs
}

/** Every module reachable from `entry`, following relative imports only. */
function importGraph(entry) {
  const seen = new Set()
  const queue = [entry]
  while (queue.length) {
    const file = queue.pop()
    if (seen.has(file)) continue
    seen.add(file)
    if (file.endsWith('.css')) continue
    for (const specifier of importsOf(readFileSync(file, 'utf8'))) {
      if (!specifier.startsWith('.')) continue
      const base = resolve(dirname(file), specifier)
      const resolved = [base, `${base}.js`, `${base}.jsx`].find((p) => existsSync(p))
      assert.ok(resolved, `${file}: cannot resolve ${specifier}`)
      queue.push(resolved)
    }
  }
  return seen
}

/** Packages the Avai shell may import. The reader or a new library must not
 * enter the APK by accident. three.js / @react-three/* are pinned in by the
 * 300-pillar avai mandapam (#236), which is an Avai feature. */
const ALLOWED_PACKAGES = [
  '@react-three/drei',
  '@react-three/fiber',
  'dompurify',
  'lucide-react',
  'marked',
  'react',
  'react-dom/client',
  'react-router-dom',
  'three',
  'zustand',
]

test('the Avai entry never reaches the reader, the poem loaders or three.js', () => {
  const graph = importGraph(join(SRC, 'avai-main.jsx'))
  const relative = [...graph].map((file) => file.slice(SRC.length + 1).replaceAll('\\', '/'))

  // The lazy page import is the whole app surface.
  assert.ok(relative.includes('pages/Avai.jsx'), 'the graph must contain the Avai page')
  assert.ok(
    !relative.includes('data/poems.js'),
    'avai must not import poems.js: its loaders pull every poem chunk into the APK',
  )
  const forbidden = relative.filter(
    (path) =>
      path === 'App.jsx' ||
      path.startsWith('pages/') && path !== 'pages/Avai.jsx' ||
      path.startsWith('data/library') ||
      path.startsWith('data/poemSlices'),
  )
  assert.deepEqual(forbidden, [], 'the APK entry reached a site-only module')

  // Bare packages in the graph: only the pinned set and the fonts are allowed.
  const packages = new Set()
  for (const file of graph) {
    if (file.endsWith('.css')) continue
    for (const specifier of importsOf(readFileSync(file, 'utf8'))) {
      if (!specifier.startsWith('.')) packages.add(specifier)
    }
  }
  for (const pkg of packages) {
    assert.ok(
      ALLOWED_PACKAGES.some((allowed) => pkg === allowed || pkg.startsWith(`${allowed}/`)) ||
        pkg.startsWith('@fontsource/'),
      `unexpected package in the Avai bundle: ${pkg}`,
    )
  }
})

test('the Avai app is behind the review gate, dynamically imported', () => {
  const source = readFileSync(join(SRC, 'components', 'avai', 'AvaiShell.jsx'), 'utf8')
  assert.match(
    source,
    /AVAI_ENABLED\s*\?\s*lazy\(\(\)\s*=>\s*import\('\.\.\/\.\.\/pages\/Avai\.jsx'\)\)\s*:\s*null/,
    'the page must be lazy and gated on AVAI_ENABLED, like the site route',
  )
})

test('avai.html loads the Avai entry, not the site', () => {
  const html = readFileSync(join(FRONTEND, 'avai.html'), 'utf8')
  assert.match(html, /src="\/src\/avai-main\.jsx"/)
  assert.doesNotMatch(html, /\/src\/main\.jsx/)
  // The identity links the app swaps at mount must exist to be found.
  for (const marker of ['avai.webmanifest', 'theme-color-meta', 'brand/avai/favicon.svg']) {
    assert.ok(html.includes(marker), `avai.html is missing ${marker}`)
  }
})

test('the plugin builds avai.html alone and does not copy the whole public dir', () => {
  const plugin = avaiEntry({ root: FRONTEND })
  assert.equal(plugin.apply, 'build')
  const config = plugin.config()
  assert.equal(config.build.copyPublicDir, false)
  assert.ok(String(config.build.rollupOptions.input).endsWith(AVAI_ENTRY_HTML))
})

test('the output is what Capacitor serves: index.html plus only the Avai public files', () => {
  const root = mkdtempSync(join(tmpdir(), 'avai-entry-'))
  try {
    mkdirSync(join(root, 'public', 'brand', 'avai'), { recursive: true })
    writeFileSync(join(root, 'public', 'avai.webmanifest'), '{"name":"x"}')
    writeFileSync(join(root, 'public', 'brand', 'avai', 'favicon.svg'), '<svg/>')
    writeFileSync(join(root, 'public', 'feed.xml'), '<rss/>')
    mkdirSync(join(root, 'dist'), { recursive: true })
    writeFileSync(join(root, 'dist', AVAI_ENTRY_HTML), '<html>avai</html>')

    const plugin = avaiEntry({ root })
    plugin.writeBundle()

    assert.equal(readFileSync(join(root, 'dist', 'index.html'), 'utf8'), '<html>avai</html>')
    assert.equal(existsSync(join(root, 'dist', AVAI_ENTRY_HTML)), false, 'avai.html must be renamed')
    assert.equal(readFileSync(join(root, 'dist', 'avai.webmanifest'), 'utf8'), '{"name":"x"}')
    assert.equal(
      readFileSync(join(root, 'dist', 'brand', 'avai', 'favicon.svg'), 'utf8'),
      '<svg/>',
    )
    assert.equal(existsSync(join(root, 'dist', 'feed.xml')), false, 'site-only public files must stay out')
  } finally {
    rmSync(root, { recursive: true, force: true })
  }
})

test('every public file the Avai app opens is in the copied set', () => {
  for (const entry of AVAI_PUBLIC) {
    assert.ok(existsSync(join(FRONTEND, 'public', entry)), `public/${entry} is missing`)
  }
  const sources = [
    join(SRC, 'pages', 'Avai.jsx'),
    join(SRC, 'components', 'avai', 'app', 'parts.jsx'),
    join(SRC, 'components', 'avai', 'FloatingAvai.jsx'),
    join(FRONTEND, 'avai.html'),
  ]
  for (const file of sources) {
    const text = readFileSync(file, 'utf8')
    for (const match of text.matchAll(/['"](\/(?:brand\/avai\/[^'"]+|avai\.webmanifest))['"]/g)) {
      const asset = match[1].slice(1)
      assert.ok(existsSync(join(FRONTEND, 'public', asset)), `${file} points at public/${asset}`)
      assert.ok(
        AVAI_PUBLIC.some((entry) => asset === entry || asset.startsWith(`${entry}/`)),
        `public/${asset} is referenced by the app but not copied (AVAI_PUBLIC)`,
      )
    }
  }
})

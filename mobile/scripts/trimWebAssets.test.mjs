/**
 * The `.woff` trim must drop only the fallbacks it can prove are unreachable
 * (#329).
 *
 * The dangerous version of this feature is "delete every .woff". It looks like a
 * 22 % saving and silently removes the only source for any face that ships
 * without a `.woff2`, or a source some stylesheet lists *first*. These tests hold
 * the precondition, the path resolution and the failure mode.
 *
 * They also hold why the rule is not "match by file name": Vite hashes each
 * asset separately, so the two formats of one face never share a stem.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { mkdirSync, mkdtempSync, writeFileSync, existsSync, readdirSync, readFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import {
  DROPPABLE_EXTENSION,
  KEPT_EXTENSION,
  formatTrimReport,
  trimWebAssets,
} from './trimWebAssets.mjs'

/** A Vite-shaped dist: hashed fonts under assets/, stylesheets at the top. */
function makeDist({ css = {}, files = {} } = {}) {
  const root = mkdtempSync(join(tmpdir(), 'trim-web-assets-'))
  mkdirSync(join(root, 'assets'), { recursive: true })
  for (const [name, content] of Object.entries(files)) writeFileSync(join(root, 'assets', name), content)
  for (const [name, content] of Object.entries(css)) writeFileSync(join(root, name), content)
  return root
}

/** `@font-face` with the given `src` urls, in order. */
const fontFace = (family, ...urls) => `@font-face{font-family:"${family}";font-display:swap;src:${urls.map((url) => `url(${url})format("x")`).join(',')}}`

const bytes = (n) => 'x'.repeat(n)
const present = (root, name) => existsSync(join(root, 'assets', name))
const names = (root) => readdirSync(join(root, 'assets')).sort()

test('a .woff listed after a .woff2 in the same src is removed, with a different hash', () => {
  // The real shape: `inter-latin-400-normal-C38fXH4l.woff2` beside
  // `inter-latin-400-normal-CyCys3Eg.woff`.
  const dist = makeDist({
    files: { 'inter-400-AAAA.woff2': bytes(60), 'inter-400-BBBB.woff': bytes(100) },
    css: { 'index.css': fontFace('Inter', '/assets/inter-400-AAAA.woff2', '/assets/inter-400-BBBB.woff') },
  })

  const removed = trimWebAssets(dist)
  assert.deepEqual(removed.files, [join(dist, 'assets', 'inter-400-BBBB.woff')])
  assert.equal(removed.bytes, 100, 'the report counts the bytes actually removed')
  assert.deepEqual(removed.kept, [])
  assert.deepEqual(names(dist), ['inter-400-AAAA.woff2'])
})

test('a .woff listed before the .woff2 is kept: an engine may request it first', () => {
  // Only files past the first woff2 are unreachable. A stylesheet that prefers
  // the fallback would get a 404 and a re-request for every reader if the file
  // were deleted, so the conservative order is the rule.
  const dist = makeDist({
    files: { 'inter-400-AAAA.woff2': bytes(60), 'inter-400-BBBB.woff': bytes(100) },
    css: { 'index.css': fontFace('Inter', '/assets/inter-400-BBBB.woff', '/assets/inter-400-AAAA.woff2') },
  })

  const removed = trimWebAssets(dist)
  assert.deepEqual(removed.files, [])
  assert.equal(removed.bytes, 0)
  assert.deepEqual(removed.kept, [join(dist, 'assets', 'inter-400-BBBB.woff')])
  assert.deepEqual(names(dist), ['inter-400-AAAA.woff2', 'inter-400-BBBB.woff'])
})

test('a face with only a .woff keeps it: it is the only source that face has', () => {
  const dist = makeDist({
    files: { 'legacy-400-CCCC.woff': bytes(90) },
    css: { 'index.css': fontFace('Legacy', '/assets/legacy-400-CCCC.woff') },
  })

  const removed = trimWebAssets(dist)
  assert.deepEqual(removed.files, [])
  assert.deepEqual(names(dist), ['legacy-400-CCCC.woff'], 'a woff with no woff2 sibling is not dead weight')
  assert.match(formatTrimReport(removed), /kept 1 \.woff files no stylesheet supersedes/)
})

test('a .woff no stylesheet references is kept and reported', () => {
  // It may still be fetched by something this trim cannot read; deleting it
  // would be a guess, and an unreferenced file is not the 22 % this PR exists for.
  const dist = makeDist({
    files: { 'inter-400-AAAA.woff2': bytes(10), 'orphan-400-DDDD.woff': bytes(70) },
    css: {
      'index.css': fontFace('Inter', '/assets/inter-400-AAAA.woff2', '/assets/inter-400-EEEE.woff'),
    },
  })

  const removed = trimWebAssets(dist)
  assert.deepEqual(removed.files, [], 'the sibling named in the css does not exist, so nothing is removed')
  assert.ok(present(dist, 'orphan-400-DDDD.woff'))
})

test('both root-absolute and relative urls resolve to the file they name', () => {
  const dist = makeDist({
    files: { 'a-E1.woff2': bytes(5), 'a-E2.woff': bytes(11), 'b-F1.woff2': bytes(5), 'b-F2.woff': bytes(13) },
    css: {
      'index.css': fontFace('A', '/assets/a-E1.woff2', '/assets/a-E2.woff'),
      'assets/nested.css': fontFace('B', './b-F1.woff2', './b-F2.woff'),
    },
  })

  const removed = trimWebAssets(dist)
  assert.equal(removed.bytes, 24, 'both the absolute and the relative pair were trimmed')
  assert.deepEqual(names(dist), ['a-E1.woff2', 'b-F1.woff2', 'nested.css'])
})

test('urls that are not local files are ignored', () => {
  const dist = makeDist({
    files: { 'inter-400-AAAA.woff2': bytes(10) },
    css: {
      'index.css': fontFace('Inter', '/assets/inter-400-AAAA.woff2', 'data:font/woff;base64,AAAA'),
    },
  })
  const removed = trimWebAssets(dist)
  assert.deepEqual(removed.files, [], 'a data: uri has no file to remove')
})

test('a url outside the dist tree is refused, so no stylesheet can delete repo files', () => {
  const dist = makeDist({
    files: { 'inter-400-AAAA.woff2': bytes(10) },
    css: { 'index.css': fontFace('Inter', '/assets/inter-400-AAAA.woff2', '/../outside.woff') },
  })
  const outside = join(dist, '..', 'outside.woff')
  writeFileSync(outside, bytes(40))

  const removed = trimWebAssets(dist)
  assert.deepEqual(removed.files, [])
  assert.ok(existsSync(outside), 'a traversal url must not reach outside the build')
})

test('a url outside @font-face is not treated as a font', () => {
  const dist = makeDist({
    files: { 'hero-AAAA.woff': bytes(30) },
    css: { 'index.css': '.hero{background:url(/assets/hero-AAAA.woff)}' },
  })
  const removed = trimWebAssets(dist)
  assert.deepEqual(removed.files, [])
  assert.ok(present(dist, 'hero-AAAA.woff'))
})

test('stylesheets are not rewritten', () => {
  const css = fontFace('Inter', '/assets/inter-400-AAAA.woff2', '/assets/inter-400-BBBB.woff')
  const dist = makeDist({
    files: { 'inter-400-AAAA.woff2': bytes(10), 'inter-400-BBBB.woff': bytes(20) },
    css: { 'index.css': css },
  })
  trimWebAssets(dist)
  assert.equal(readFileSync(join(dist, 'index.css'), 'utf8'), css, 'only files are removed; the css still lists both sources')
})

test('a .woff another block still needs is kept, even when one block supersedes it', () => {
  // The block is the decision unit, the deletion is per file. Family B asks for
  // `shared.woff` as its only source while family A prefers `shared.woff2`;
  // deleting the file would leave B rendering in a fallback face, and the report
  // would say nothing because the file is not in `kept` either.
  const dist = makeDist({
    files: { 'shared-AAAA.woff2': bytes(8), 'shared-BBBB.woff': bytes(8), 'only-CCCC.woff': bytes(8) },
    css: {
      'index.css': [
        fontFace('A', '/assets/shared-AAAA.woff2', '/assets/shared-BBBB.woff'),
        fontFace('B', '/assets/shared-BBBB.woff'),
        fontFace('C', '/assets/only-CCCC.woff'),
      ].join('\n'),
    },
  })

  const removed = trimWebAssets(dist)

  assert.deepEqual(removed.files, [], 'a file any block may request is never removed')
  assert.deepEqual(
    removed.kept.sort(),
    [join(dist, 'assets', 'only-CCCC.woff'), join(dist, 'assets', 'shared-BBBB.woff')],
  )
  assert.deepEqual(names(dist), ['only-CCCC.woff', 'shared-AAAA.woff2', 'shared-BBBB.woff'])
})

test('a .woff2 that is not in the tree cannot supersede the .woff beside it', () => {
  // A stale stylesheet can name a hashed `.woff2` this build never emitted.
  // Treating the suffix as proof would delete the only source the face has.
  const dist = makeDist({
    files: { 'inter-400-BBBB.woff': bytes(12) },
    css: { 'index.css': fontFace('Inter', '/assets/inter-400-AAAA.woff2', '/assets/inter-400-BBBB.woff') },
  })

  const removed = trimWebAssets(dist)

  assert.deepEqual(removed.files, [])
  assert.ok(present(dist, 'inter-400-BBBB.woff'))
})

test('a remote .woff2 cannot supersede a local .woff', () => {
  const dist = makeDist({
    files: { 'inter-400-BBBB.woff': bytes(12) },
    css: {
      'index.css': fontFace('Inter', 'https://cdn.example.com/inter-400-AAAA.woff2', '/assets/inter-400-BBBB.woff'),
    },
  })

  const removed = trimWebAssets(dist)

  assert.deepEqual(removed.files, [], 'a URL this trim cannot measure is not proof of a local copy')
  assert.ok(present(dist, 'inter-400-BBBB.woff'))
})

test('the extension match is case-insensitive', () => {
  // A tree assembled on a case-insensitive filesystem can carry `.WOFF`; a
  // case-sensitive suffix test would skip it and trim nothing.
  const dist = makeDist({
    files: { 'inter-400-AAAA.WOFF2': bytes(10), 'inter-400-BBBB.WOFF': bytes(20) },
    css: { 'index.css': fontFace('Inter', '/assets/inter-400-AAAA.WOFF2', '/assets/inter-400-BBBB.WOFF') },
  })

  const removed = trimWebAssets(dist)

  assert.equal(removed.bytes, 20)
  assert.deepEqual(names(dist), ['inter-400-AAAA.WOFF2'])
})

test('a second run removes nothing: the trim is idempotent', () => {
  const dist = makeDist({
    files: { 'inter-400-AAAA.woff2': bytes(10), 'inter-400-BBBB.woff': bytes(20) },
    css: { 'index.css': fontFace('Inter', '/assets/inter-400-AAAA.woff2', '/assets/inter-400-BBBB.woff') },
  })
  assert.equal(trimWebAssets(dist).bytes, 20)

  const second = trimWebAssets(dist)
  assert.deepEqual(second.files, [])
  assert.equal(second.bytes, 0)
})

test('a missing dist directory is an error, not "0 bytes trimmed"', () => {
  const root = mkdtempSync(join(tmpdir(), 'trim-web-assets-'))
  assert.throws(() => trimWebAssets(join(root, 'dist')), /is not a directory/, 'a broken build must not report a clean trim')
})

test('the extensions are the ones the trim means, and the report names them', () => {
  assert.equal(DROPPABLE_EXTENSION, '.woff')
  assert.equal(KEPT_EXTENSION, '.woff2')

  const dist = makeDist({
    files: { 'inter-400-AAAA.woff2': bytes(10), 'inter-400-BBBB.woff': bytes(958_636) },
    css: { 'index.css': fontFace('Inter', '/assets/inter-400-AAAA.woff2', '/assets/inter-400-BBBB.woff') },
  })
  const report = formatTrimReport(trimWebAssets(dist))
  assert.match(report, /dropped 1 \.woff fallbacks \(958636 bytes \/ 0\.96 MB\)/)
  assert.match(report, /\.woff2 is the only format this shell can use/)
  assert.doesNotMatch(report, /kept/, 'nothing was kept, so the line says nothing about keeping')

  const nothing = formatTrimReport({ files: [], bytes: 0, kept: [] })
  assert.match(nothing, /dropped no \.woff files/, 'an empty trim says so instead of printing 0 MB as a feature')
})

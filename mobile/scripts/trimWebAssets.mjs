/**
 * Drop the font fallbacks the Android shell cannot use (#329).
 *
 * Every `@fontsource` stylesheet ships each face twice:
 *
 *     @font-face{... src:url(...woff2) format("woff2"), url(...woff) format("woff")}
 *
 * The `.woff` half is the fallback for browsers without woff2 support. The shell
 * is a Capacitor WebView on `minSdkVersion = 26` (`mobile/android/variables.gradle`,
 * Android 8), where woff2 has been supported since Chrome 36 — so that half is
 * weight the app can never download. On the 2026-12-25 APK it was 958,636 bytes
 * of a 4,451,548-byte web-asset budget: 22 % of the budget, every byte of it
 * unreachable.
 *
 * This runs on `frontend/dist` after the shell's Vite build and before
 * `cap sync` copies it into the APK. The site build is untouched: Cloudflare
 * Pages serves the same tree to every browser, including the ones the fallback
 * exists for.
 *
 * ## Why this reads the CSS instead of matching file names
 *
 * The obvious rule — "delete `x.woff` when `x.woff2` exists" — deletes nothing
 * here, and silently: Vite hashes each asset separately, so the two formats of
 * one face are `…-C38fXH4l.woff2` and `…-CyCys3Eg.woff`. A name-based rule would
 * report a clean 0 bytes and look like it had run.
 *
 * So the redundancy is read from the one place that states it: the `@font-face`
 * block. A `.woff` is removed only when the same block already lists a `.woff2`
 * **earlier** in its `src` list *and* that `.woff2` exists in the tree. That is
 * the browser's own preference order, so the file being removed is one no engine
 * on this target would ever request — and a face that lists `.woff` first, lists
 * it alone, or points at a missing or remote `.woff2` keeps every file it has.
 *
 * The block is the decision unit but the deletion is per file, so a `.woff` any
 * block may still need is never removed, even when another block supersedes it.
 * That cannot happen with today's `@fontsource` output — one pair per face — but
 * a fallback shared by two `@font-face` blocks would otherwise be deleted and
 * leave one family rendering in a fallback font, with a clean-looking report.
 */

import { existsSync, readFileSync, readdirSync, rmSync, statSync } from 'node:fs'
import { dirname, join, normalize, sep } from 'node:path'

/** The format removed: superseded for this target, kept for the site. */
export const DROPPABLE_EXTENSION = '.woff'

/** The format kept. Listing it earlier in the same `src` is the precondition. */
export const KEPT_EXTENSION = '.woff2'

/**
 * The font extension a `url()` names, lowercased.
 *
 * Matched case-insensitively because a dist tree can be assembled on a
 * case-insensitive filesystem and measured on a case-sensitive one; a `.WOFF`
 * that slipped past the filter would simply never be trimmed.
 */
function fontExtension(url) {
  const path = url.split(/[?#]/)[0].toLowerCase()
  if (path.endsWith(KEPT_EXTENSION)) return KEPT_EXTENSION
  if (path.endsWith(DROPPABLE_EXTENSION)) return DROPPABLE_EXTENSION
  return null
}

/** Depth-first walk, so the caller does not care how Vite nests `assets/`. */
function* walkFiles(dir) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const path = join(dir, entry.name)
    if (entry.isDirectory()) {
      yield* walkFiles(path)
    } else if (entry.isFile()) {
      yield path
    }
  }
}

/** A `@font-face` block, minified or not. No nesting, so the no-`}` class works. */
const FONT_FACE = /@font-face\s*\{([^}]*)\}/g

/** The `src:` declaration inside one block. */
const SRC_DECLARATION = /src\s*:\s*([^;}]+)/i

/** Every `url(...)` in a declaration, in source order. */
const URL_TOKEN = /url\(\s*(['"]?)([^'")]+)\1\s*\)/g

/**
 * Resolve a CSS `url()` to the file it names.
 *
 * Vite emits root-absolute `/assets/…` paths; a relative one resolves against
 * the stylesheet that declared it. A query string or fragment is not part of the
 * path. Returns null for anything that is not a local file (a `data:` URI, an
 * absolute `http(s)://` URL) — those are never the files this trim removes.
 */
function resolveUrl(url, cssFile, distDir) {
  const path = url.split(/[?#]/)[0]
  if (!path || /^(data:|https?:|blob:|#)/i.test(path)) return null
  const resolved = path.startsWith('/') ? normalize(join(distDir, path.slice(1))) : normalize(join(dirname(cssFile), path))
  // Containment: a stylesheet must not be able to name a file outside the build.
  const root = normalize(distDir).replace(new RegExp(`\\${sep}$`), '')
  return resolved === root || resolved.startsWith(root + sep) ? resolved : null
}

/**
 * Remove every `.woff` a `@font-face` block already supersedes with a `.woff2`.
 *
 * @returns {{files: string[], bytes: number, kept: string[]}} what was removed,
 *   and the `.woff` files left behind, so the build log can say both.
 * @throws when `distDir` is not a directory: a missing build output is a broken
 *   pipeline, and reporting "0 bytes trimmed" for it would hide that.
 */
export function trimWebAssets(distDir) {
  if (!statSync(distDir, { throwIfNoEntry: false })?.isDirectory()) {
    throw new Error(`trimWebAssets: ${distDir} is not a directory — nothing was built, so nothing can be trimmed`)
  }

  const files = [...walkFiles(distDir)]
  // A `.woff` is a *candidate* when one block reaches its `.woff2` first — but
  // the decision unit is the block and the deletion is per file, so another
  // block may still name the same file as its only source. `needed` is that
  // guard: a file any block may still request is never removed.
  const candidates = new Set()
  const needed = new Set()

  for (const file of files.filter((path) => path.toLowerCase().endsWith('.css'))) {
    const css = readFileSync(file, 'utf8')
    for (const [, block] of css.matchAll(FONT_FACE)) {
      const declaration = SRC_DECLARATION.exec(block)
      if (!declaration) continue
      const sources = [...declaration[1].matchAll(URL_TOKEN)]
        .map((match) => ({ extension: fontExtension(match[2]), path: resolveUrl(match[2], file, distDir) }))
        .filter((source) => source.extension && source.path)

      // The `.woff2` has to be really there to supersede anything: a missing or
      // remote one leaves the `.woff` as the only source this face has.
      const firstKept = sources.findIndex(
        (source) => source.extension === KEPT_EXTENSION && existsSync(source.path)
      )
      sources.forEach((source, index) => {
        if (source.extension !== DROPPABLE_EXTENSION) return
        // Only the ones the engine would never reach: after the woff2 source.
        if (firstKept !== -1 && index > firstKept) candidates.add(source.path)
        else needed.add(source.path)
      })
    }
  }

  const removed = { files: [], bytes: 0, kept: [] }
  for (const path of candidates) {
    if (needed.has(path)) continue
    if (!existsSync(path)) continue
    removed.bytes += statSync(path).size
    rmSync(path)
    removed.files.push(path)
  }
  removed.kept = files.filter(
    (path) => path.toLowerCase().endsWith(DROPPABLE_EXTENSION) && existsSync(path)
  )
  return removed
}

/** One line for the build log, in the same voice as the budget report. */
export function formatTrimReport(removed) {
  const mb = (removed.bytes / 1_000_000).toFixed(2)
  const dropped =
    removed.files.length === 0
      ? `trimWebAssets: dropped no ${DROPPABLE_EXTENSION} files — no stylesheet lists one after a ${KEPT_EXTENSION}`
      : `trimWebAssets: dropped ${removed.files.length} ${DROPPABLE_EXTENSION} fallbacks (${removed.bytes} bytes / ${mb} MB); ${KEPT_EXTENSION} is the only format this shell can use`
  if (removed.kept.length === 0) return dropped
  // Named, because a kept .woff is either an orphan nobody references or a face
  // that really needs it — both are worth seeing in the build log.
  return `${dropped}; kept ${removed.kept.length} ${DROPPABLE_EXTENSION} files no stylesheet supersedes`
}

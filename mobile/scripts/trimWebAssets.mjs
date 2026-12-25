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
 * **earlier** in its `src` list. That is the browser's own preference order, so
 * the file being removed is one no engine on this target would ever request —
 * and a face that lists `.woff` first, or only `.woff`, keeps every file it has.
 */

import { existsSync, readFileSync, readdirSync, rmSync, statSync } from 'node:fs'
import { dirname, join, normalize, sep } from 'node:path'

/** The format removed: superseded for this target, kept for the site. */
export const DROPPABLE_EXTENSION = '.woff'

/** The format kept. Listing it earlier in the same `src` is the precondition. */
export const KEPT_EXTENSION = '.woff2'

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
  const removable = new Set()
  const referenced = new Set()

  for (const file of files.filter((path) => path.endsWith('.css'))) {
    const css = readFileSync(file, 'utf8')
    for (const [, block] of css.matchAll(FONT_FACE)) {
      const declaration = SRC_DECLARATION.exec(block)
      if (!declaration) continue
      const urls = [...declaration[1].matchAll(URL_TOKEN)].map((match) => match[2])
      const firstKept = urls.findIndex((url) => url.split(/[?#]/)[0].endsWith(KEPT_EXTENSION))
      if (firstKept === -1) continue
      urls.forEach((url, index) => {
        if (!url.split(/[?#]/)[0].endsWith(DROPPABLE_EXTENSION)) return
        const path = resolveUrl(url, file, distDir)
        if (!path) return
        referenced.add(path)
        // Only the ones the engine would never reach: after the woff2 source.
        if (index > firstKept) removable.add(path)
      })
    }
  }

  const removed = { files: [], bytes: 0, kept: [] }
  for (const path of removable) {
    if (!existsSync(path)) continue
    removed.bytes += statSync(path).size
    rmSync(path)
    removed.files.push(path)
  }
  removed.kept = files.filter((path) => path.endsWith(DROPPABLE_EXTENSION) && existsSync(path))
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

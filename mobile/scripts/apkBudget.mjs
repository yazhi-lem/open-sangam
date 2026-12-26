/**
 * The APK size budgets (#215).
 *
 * M1 made the size visible on every run, M2 stopped the APK carrying the whole
 * site build. Neither stops it growing back: without a limit, "the artifact got
 * smaller" and "the artifact stayed small" are both unverifiable claims, and a
 * reader feature that lands in the /avai chunk set adds weight nobody sees.
 *
 * There are two build types and they are two different artifacts (#240):
 *
 * - `debug` — symbols kept, no shrinking. The cheap early warning, measured on
 *   every pull request.
 * - `release` — signed, `minifyEnabled true` (`android/app/build.gradle`), and
 *   the only one a reader downloads from a store. Measured on the release job,
 *   which used to upload it with no size gate at all.
 *
 * This module is the policy only. Reading the APK is `measure_apk.py`'s job;
 * this file takes the measurement as JSON and answers one question:
 *
 *     is this build inside its budget?
 *
 * `REFERENCE_MEASUREMENT` is the build the debug limits were set from — the
 * `-offline` debug APK of run 49815052965 on `4b5674d7`, 2026-12-16. It is
 * exported so the tests can hold the limits to it: a limit that drifts far above
 * the build it was set from is not a budget, it is a rubber stamp.
 */

/** Where the numbers came from, so a reviewer can check them. */
export const REFERENCE_MEASUREMENT = Object.freeze({
  run: 49815052965,
  commit: '4b5674d7',
  date: '2026-12-16',
  downloadBytes: 7_040_416,
  payloadBytes: 14_279_593,
  webAssetsBytes: 3_253_661,
  fileCount: 582,
})

/**
 * The budget. Every field maps to a way the APK can grow without anyone
 * deciding to grow it:
 *
 * - `downloadBytes` — what a reader pays for on metered data.
 * - `payloadBytes` — what the phone unpacks and scans at install.
 * - `webAssetsBytes` — the /avai shell, fonts and brand kit; the part a
 *   frontend change can inflate while Gradle and the SDK stay the same.
 *
 * Headroom over the reference is ~25-40%: enough for one feature and a Gradle
 * bump without a fight, small enough that the next site-sized regression fails.
 */
export const LIMITS = Object.freeze({
  downloadBytes: 9_000_000,
  payloadBytes: 18_000_000,
  webAssetsBytes: 4_500_000,
})

/**
 * The signed release APK's budget (#215, absorbs #240).
 *
 * No signed release build has been measured yet, so these are not a recording of
 * one — inventing a reference number would be a claim with no source. They are
 * the debug limits, used as an upper bound, and that is defensible: release sets
 * `minifyEnabled true` while debug does not, and both build types package the
 * same `assets/public/` tree, so the minified artifact is expected to be smaller
 * than the unminified one it is built from.
 *
 * "Expected", not "guaranteed byte-for-byte": both artifacts are signed and the
 * signing metadata is not identical, which is why this module compares limits and
 * never promises an artifact size. The recorded debug build leaves 2.0 MB of
 * headroom on `downloadBytes` and 3.7 MB on `payloadBytes`, so the signature
 * cannot be what decides the gate.
 *
 * That makes this the weaker of the two gates, which is why the release step
 * also writes its measurement into the job summary. The first signed release
 * build should be recorded as `RELEASE_REFERENCE_MEASUREMENT` and these limits
 * tightened to it — the same rule as debug: a limit is set from a build, and
 * the commit that moves it says why.
 */
export const RELEASE_LIMITS = Object.freeze({
  downloadBytes: 9_000_000,
  payloadBytes: 18_000_000,
  webAssetsBytes: 4_500_000,
})

/**
 * The budget per build type.
 *
 * The workflow names a build type, never a set of numbers, and `formatReport`
 * uses `constant` so the fix it prints points at the constant that was actually
 * breached instead of the debug one.
 */
export const BUDGETS = Object.freeze({
  debug: Object.freeze({ name: 'debug', constant: 'LIMITS', apk: 'app-debug.apk', limits: LIMITS }),
  release: Object.freeze({ name: 'release', constant: 'RELEASE_LIMITS', apk: 'app-release.apk', limits: RELEASE_LIMITS }),
})

/** The budget a build is checked against when the caller names none. */
export const DEFAULT_BUDGET = BUDGETS.debug

/**
 * Every measured field must be an integer (and the web-asset count positive).
 *
 * Exported so the tests iterate the same list the policy does: a second copy in
 * the test file is a copy that drifts while the suite stays green.
 */
export const SIZE_FIELDS = Object.freeze(['downloadBytes', 'payloadBytes', 'webAssetsBytes'])

/**
 * Where `cap sync android` puts the built web app inside the APK
 * (`node_modules/@capacitor/android` copies the web assets to
 * `app/src/main/assets/public`). The measurement step in
 * `.github/workflows/android-apk.yml` filters on this string, and a test reads
 * the workflow to hold the two to the same value: a layout change that is not
 * mirrored here would make the web budget measure nothing.
 */
export const WEB_ASSETS_PREFIX = 'assets/public/'

/** A limit may not sit more than this far above the build it was set from. */
export const MAX_DRIFT = 3

/**
 * Check a measurement against a budget.
 *
 * Throws on a malformed measurement: a missing field is a broken workflow, and
 * answering "inside budget" because a number was absent is the silent fallback
 * this repository does not allow.
 *
 * A measurement of 0 is an error, not a comfortable number. An APK with no
 * entries, no bytes or no web assets was not measured; passing it is the silent
 * fallback this repository does not allow. `webAssetsBytes` is the one that
 * happens in practice: it counts entries under `assets/public/`, so the day
 * `cap sync` writes the web build somewhere else the budget becomes
 * `0 <= 4_500_000` and every build passes forever.
 *
 * @returns {{ok: boolean, breaches: Array<{field: string, limit: number, actual: number}>}}
 */
export function checkBudget(measured, limits = LIMITS) {
  if (measured === null || typeof measured !== 'object') {
    throw new TypeError('apk budget: measurement must be an object')
  }
  for (const field of SIZE_FIELDS) {
    const value = measured[field]
    if (!Number.isInteger(value) || value <= 0) {
      throw new TypeError(`apk budget: measured.${field} must be a positive integer, got ${JSON.stringify(value)}${zeroHint(field, value)}`)
    }
  }
  const breaches = []
  for (const field of SIZE_FIELDS) {
    const limit = limits[field]
    if (!Number.isInteger(limit) || limit <= 0) {
      throw new TypeError(`apk budget: limits.${field} must be a positive integer, got ${JSON.stringify(limit)}`)
    }
    if (measured[field] > limit) {
      breaches.push({ field, limit, actual: measured[field] })
    }
  }
  return { ok: breaches.length === 0, breaches }
}

/** Why a 0 is a broken workflow for this particular field, when it is known. */
function zeroHint(field, value) {
  if (value === 0 && field === 'webAssetsBytes') {
    return `: nothing matched \`${WEB_ASSETS_PREFIX}\`, so the web budget is measuring nothing. Check \`mobile/scripts/measure_apk.py\` against what \`cap sync android\` writes.`
  }
  return ''
}

const mb = (bytes) => `${(bytes / 1_000_000).toFixed(1)} MB`

/** The job summary. Reads as a table whether or not the build is inside budget. */
export function formatReport(measured, budget = DEFAULT_BUDGET) {
  const { limits, name, constant } = budget
  const { ok, breaches } = checkBudget(measured, limits)
  const lines = [`### Avai APK size — ${name} (#215)`, '']
  lines.push(`- ${ok ? 'inside' : '**over**'} the budget`)
  lines.push('')
  lines.push('| measurement | bytes | budget | |')
  lines.push('|---|---:|---:|---|')
  for (const field of SIZE_FIELDS) {
    lines.push(`| ${field} | ${measured[field]} (${mb(measured[field])}) | ${limits[field]} | ${ok || !breaches.some((b) => b.field === field) ? '' : 'over'} |`)
  }
  lines.push(`| fileCount | ${measured.fileCount ?? '—'} | — | |`)
  for (const breach of breaches) {
    lines.push('')
    const excess = breach.actual - breach.limit
    lines.push(`> \`${breach.field}\` is over by ${excess} byte${excess === 1 ? '' : 's'}: raise \`${constant}.${breach.field}\` in \`mobile/scripts/apkBudget.mjs\` **in a commit that says why**.`)
  }
  if (Array.isArray(measured.largest) && measured.largest.length > 0) {
    lines.push('')
    lines.push('| largest entry | uncompressed bytes |')
    lines.push('|---|---:|')
    for (const entry of measured.largest) {
      lines.push(`| \`${entry.name}\` | ${entry.bytes} |`)
    }
  }
  return lines.join('\n')
}

/** CLI: `node scripts/apkBudget.mjs <measurement.json> [--budget debug|release]` */
const USAGE = 'usage: node scripts/apkBudget.mjs <measurement.json> [--budget debug|release]'

/**
 * Read the CLI arguments.
 *
 * An unknown budget name is an error, not the debug budget: a typo in the
 * workflow would otherwise enforce the debug limits on the release APK and the
 * job would stay green while measuring the wrong thing.
 */
function parseArgs(argv) {
  const positional = []
  let budgetName = DEFAULT_BUDGET.name
  for (let index = 2; index < argv.length; index += 1) {
    const arg = argv[index]
    if (arg === '--budget' || arg.startsWith('--budget=')) {
      if (arg === '--budget') {
        budgetName = argv[index + 1]
        index += 1
        if (budgetName === undefined) return { error: `--budget needs a name: ${Object.keys(BUDGETS).join(' | ')}` }
      } else {
        budgetName = arg.slice('--budget='.length)
      }
      continue
    }
    positional.push(arg)
  }
  if (positional.length !== 1) return { error: USAGE }
  if (!Object.hasOwn(BUDGETS, budgetName)) {
    return { error: `apk budget: unknown budget ${JSON.stringify(budgetName)}; expected one of ${Object.keys(BUDGETS).join(', ')}` }
  }
  return { path: positional[0], budget: BUDGETS[budgetName] }
}

async function main(argv) {
  const parsed = parseArgs(argv)
  if (parsed.error) {
    console.error(parsed.error)
    return 2
  }
  const { path, budget } = parsed
  let measured
  try {
    const { readFileSync } = await import('node:fs')
    measured = JSON.parse(readFileSync(path, 'utf8'))
  } catch (error) {
    console.error(`apk budget: cannot read ${path}: ${error.message}`)
    return 2
  }
  let report
  try {
    report = formatReport(measured, budget)
  } catch (error) {
    console.error(error.message)
    return 2
  }
  const { ok } = checkBudget(measured, budget.limits)
  console.log(report)
  return ok ? 0 : 1
}

if (process.argv[1] && process.argv[1].endsWith('apkBudget.mjs')) {
  process.exit(await main(process.argv))
}

/**
 * The APK size budget must fail a build, not describe it (#215).
 *
 * M1 printed the size, M2 shrank it, and neither notices the day a reader
 * feature lands back in the /avai chunk set. These tests hold the two halves
 * that make the limit real: every field is enforced on its own, and a missing
 * measurement is an error rather than a pass.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, statSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

import {
  BUDGETS,
  DEFAULT_BUDGET,
  LIMITS,
  MAX_DRIFT,
  REFERENCE_MEASUREMENT,
  RELEASE_LIMITS,
  SIZE_FIELDS,
  WEB_ASSETS_PREFIX,
  checkBudget,
  formatReport,
} from './apkBudget.mjs'

const BUDGET = fileURLToPath(new URL('./apkBudget.mjs', import.meta.url))
const MEASURE = fileURLToPath(new URL('./measure_apk.py', import.meta.url))
const WORKFLOW = fileURLToPath(new URL('../../.github/workflows/android-apk.yml', import.meta.url))

/**
 * The interpreter that runs the measurement script.
 *
 * The workflow calls `python3` (ubuntu runners have it); Windows developers have
 * `python`. Probing keeps `npm test` honest on both, and the failure below is
 * loud rather than a skip: a suite that silently stops exercising the script is
 * exactly the gap this test exists to close.
 */
function resolvePython() {
  for (const candidate of ['python3', 'python']) {
    const probe = spawnSync(candidate, ['-c', 'import zipfile'], { encoding: 'utf8' })
    if (probe.status === 0) return candidate
  }
  assert.fail('no Python interpreter with zipfile on PATH (tried python3, python): measure_apk.py cannot be exercised')
}

const PYTHON = resolvePython()

/** The reference build, with one field pushed over its limit. */
const over = (field) => ({ ...REFERENCE_MEASUREMENT, [field]: LIMITS[field] + 1 })

test('the build the limits were set from is inside the budget', () => {
  const result = checkBudget(REFERENCE_MEASUREMENT)
  assert.deepEqual(result.breaches, [])
  assert.equal(result.ok, true)
})

test('each measurement has its own limit', () => {
  for (const field of SIZE_FIELDS) {
    const result = checkBudget(over(field))
    assert.equal(result.ok, false, `${field} over its limit must fail the build`)
    assert.deepEqual(
      result.breaches.map((b) => b.field),
      [field],
      `${field} over its limit must name only that measurement`,
    )
    assert.equal(result.breaches[0].limit, LIMITS[field])
  }
})

test('a build exactly at a limit is still inside it', () => {
  const atLimit = { ...REFERENCE_MEASUREMENT, ...Object.fromEntries(SIZE_FIELDS.map((f) => [f, LIMITS[f]])) }
  assert.equal(checkBudget(atLimit).ok, true, 'the boundary is inclusive: > is a breach, == is not')
})

test('a measurement that is missing a field is an error, not a pass', () => {
  for (const field of SIZE_FIELDS) {
    const measured = { ...REFERENCE_MEASUREMENT }
    delete measured[field]
    assert.throws(() => checkBudget(measured), /measured\./, `${field} absent must throw`)
  }
  assert.throws(() => checkBudget({ ...REFERENCE_MEASUREMENT, downloadBytes: '7040416' }), /positive integer/)
  assert.throws(() => checkBudget({ ...REFERENCE_MEASUREMENT, payloadBytes: -1 }), /positive integer/)
  assert.throws(() => checkBudget(null), /must be an object/)
})

test('a measurement of 0 is an error, not a free pass', () => {
  // 0 is what `webAssetsBytes` becomes the day `cap sync` stops writing the web
  // build under `assets/public/`: the APK was read, but nothing matched the
  // prefix. Passing that would disable the web-asset budget silently. The other
  // two are never legitimately 0 either, so the rule is one rule.
  for (const field of SIZE_FIELDS) {
    assert.throws(
      () => checkBudget({ ...REFERENCE_MEASUREMENT, [field]: 0 }),
      /positive integer/,
      `${field} reading 0 means nothing was measured; it must fail rather than pass`,
    )
  }
  // The web-asset case gets the diagnosis, not just the verdict.
  assert.throws(() => checkBudget({ ...REFERENCE_MEASUREMENT, webAssetsBytes: 0 }), /measuring nothing/)
  assert.throws(() => formatReport({ ...REFERENCE_MEASUREMENT, webAssetsBytes: 0 }), /measuring nothing/)
})

test('every limit is justified by a recorded measurement', () => {
  // This proves the limits cannot be raised without writing down the build they
  // came from. It cannot prove the build is a good reason: one commit can raise
  // a limit and re-record the reference together, which is why the commit that
  // does it has to say why.
  for (const field of SIZE_FIELDS) {
    assert.ok(
      LIMITS[field] <= REFERENCE_MEASUREMENT[field] * MAX_DRIFT,
      `${field} limit drifted more than ${MAX_DRIFT}x above the recorded ${REFERENCE_MEASUREMENT.commit} build`,
    )
    assert.ok(LIMITS[field] > REFERENCE_MEASUREMENT[field], `${field} limit leaves no headroom`)
  }
})

test('the measurement script filters on the prefix the budget assumes', () => {
  // The prefix lives in two languages, so this is the join between them: a
  // layout change on one side makes webAssetsBytes measure the whole payload
  // (or nothing) while every test above stays green.
  const script = readFileSync(MEASURE, 'utf8')
  const filter = script.match(/WEB_ASSETS_PREFIX\s*=\s*"([^"]+)"/)
  assert.ok(filter, 'the measurement must filter entries by a prefix, or webAssetsBytes is the whole payload')
  assert.equal(
    filter[1],
    WEB_ASSETS_PREFIX,
    'the measurement prefix and WEB_ASSETS_PREFIX must agree: a layout change on one side makes the web budget measure nothing',
  )
})

test('each build type has its own budget, and release is not the debug one by accident', () => {
  assert.equal(DEFAULT_BUDGET.name, 'debug', 'a caller that names no budget is measuring a debug build')
  assert.equal(BUDGETS.debug.apk, 'app-debug.apk')
  assert.equal(BUDGETS.release.apk, 'app-release.apk')
  assert.equal(BUDGETS.debug.limits, LIMITS)
  assert.equal(BUDGETS.release.limits, RELEASE_LIMITS)
})

test('the release budget is enforced per field, not just reported (#240)', () => {
  for (const field of SIZE_FIELDS) {
    const result = checkBudget({ ...REFERENCE_MEASUREMENT, [field]: RELEASE_LIMITS[field] + 1 }, RELEASE_LIMITS)
    assert.equal(result.ok, false, `release ${field} over its limit must fail the build`)
    assert.deepEqual(result.breaches.map((b) => b.field), [field])
    assert.equal(result.breaches[0].limit, RELEASE_LIMITS[field])
  }
})

test('the release budget cannot be looser than the recorded debug budget', () => {
  // Release sets `minifyEnabled true` and debug does not, and both package the
  // same `assets/public/` tree, so the release artifact is expected to be
  // smaller. Not strictly guaranteed — both are signed and the signing metadata
  // is not byte-identical — which is why this compares limits rather than
  // promising an artifact size: a release limit above the debug one would pass a
  // build the measured budget rejected, i.e. a rubber stamp.
  for (const field of SIZE_FIELDS) {
    assert.ok(
      RELEASE_LIMITS[field] <= LIMITS[field],
      `${field}: the release limit ${RELEASE_LIMITS[field]} is looser than the measured debug limit ${LIMITS[field]}`,
    )
  }
})

test('a breach report names the constant that was actually checked', () => {
  const report = formatReport(
    { ...REFERENCE_MEASUREMENT, payloadBytes: RELEASE_LIMITS.payloadBytes + 1 },
    BUDGETS.release,
  )
  assert.match(report, /— release \(#215\)/)
  assert.match(report, /RELEASE_LIMITS\.payloadBytes/)
  assert.doesNotMatch(report, /raise `LIMITS\./, 'a release breach must not point the reader at the debug constant')
})

test('the report names the breached measurement', () => {
  const report = formatReport(over('webAssetsBytes'))
  assert.match(report, /\*\*over\*\* the budget/)
  assert.match(report, /webAssetsBytes/)
  assert.match(report, /is over by 1 byte:/)
  assert.match(report, /LIMITS\.webAssetsBytes/)
  assert.doesNotMatch(report, /downloadBytes \| .*over/)
})

test('a measurement without fileCount still prints a report, not "undefined"', () => {
  const withoutCount = { ...REFERENCE_MEASUREMENT }
  delete withoutCount.fileCount
  const report = formatReport(withoutCount)
  assert.doesNotMatch(report, /undefined/, 'the summary must not read "undefined"')
  assert.match(report, /\| fileCount \| — \|/)
})

test('the command fails the build on a breach and passes the reference', () => {
  const dir = mkdtempSync(join(tmpdir(), 'apk-budget-'))
  const write = (name, measured) => {
    const path = join(dir, name)
    writeFileSync(path, JSON.stringify(measured))
    return path
  }

  const reference = spawnSync(process.execPath, [BUDGET, write('reference.json', REFERENCE_MEASUREMENT)], { encoding: 'utf8' })
  assert.equal(reference.status, 0, reference.stderr)
  assert.match(reference.stdout, /inside the budget/)

  const breach = spawnSync(process.execPath, [BUDGET, write('breach.json', over('payloadBytes'))], { encoding: 'utf8' })
  assert.equal(breach.status, 1, 'a breach must exit non-zero so the workflow step fails')
  assert.match(breach.stdout, /payloadBytes/)

  const missing = spawnSync(process.execPath, [BUDGET, join(dir, 'absent.json')], { encoding: 'utf8' })
  assert.equal(missing.status, 2, 'an unreadable measurement must not be a pass')

  const zero = spawnSync(process.execPath, [BUDGET, write('zero.json', { ...REFERENCE_MEASUREMENT, webAssetsBytes: 0 })], {
    encoding: 'utf8',
  })
  assert.equal(zero.status, 2, 'a field that measured nothing must fail the step, not pass it')

  // #240: the release build is gated by its own budget selected on the command
  // line, and a breach there names the release constant.
  const releasePass = spawnSync(process.execPath, [BUDGET, write('release-pass.json', REFERENCE_MEASUREMENT), '--budget', 'release'], {
    encoding: 'utf8',
  })
  assert.equal(releasePass.status, 0, releasePass.stderr)
  assert.match(releasePass.stdout, /— release \(#215\)/)

  const releaseBreach = spawnSync(
    process.execPath,
    [BUDGET, write('release-breach.json', over('payloadBytes')), '--budget', 'release'],
    { encoding: 'utf8' },
  )
  assert.equal(releaseBreach.status, 1, 'a release breach must exit non-zero so the workflow step fails')
  assert.match(releaseBreach.stdout, /RELEASE_LIMITS\.payloadBytes/)

  const unknown = spawnSync(process.execPath, [BUDGET, write('unknown.json', REFERENCE_MEASUREMENT), '--budget', 'relase'], {
    encoding: 'utf8',
  })
  assert.equal(unknown.status, 2, 'a misspelled budget must fail rather than fall back to debug')
  assert.match(unknown.stderr, /unknown budget/)
})

test('the measurement script is executed, and its JSON is the shape the budget reads', () => {
  // The prefix test above reads the script's source; this one runs it. A
  // plausible-but-wrong measurement (a renamed key, `compress_size` instead of
  // `file_size`, every entry instead of the prefixed ones) would satisfy the
  // source check and enforce a number nobody can trust.
  const dir = mkdtempSync(join(tmpdir(), 'apk-measure-'))
  const apk = join(dir, 'app-release.apk')
  const build = spawnSync(
    PYTHON,
    [
      '-c',
      [
        'import sys, zipfile',
        'with zipfile.ZipFile(sys.argv[1], "w") as z:',
        '    z.writestr("assets/public/a", "a" * 1000)',
        '    z.writestr("assets/public/b", "b" * 500)',
        '    z.writestr("classes.dex", "c" * 300)',
      ].join('\n'),
      apk,
    ],
    { encoding: 'utf8' },
  )
  assert.equal(build.status, 0, build.stderr)

  const measured = spawnSync(PYTHON, [MEASURE, apk], { encoding: 'utf8' })
  assert.equal(measured.status, 0, measured.stderr)
  const parsed = JSON.parse(measured.stdout)

  assert.deepEqual(
    Object.keys(parsed).sort(),
    [...SIZE_FIELDS, 'fileCount', 'largest'].sort(),
    'the keys must include every SIZE_FIELD: a renamed key is undefined, and the budget throws instead of passing',
  )
  assert.equal(parsed.webAssetsBytes, 1_500, 'webAssetsBytes is the uncompressed size of the prefixed entries only')
  assert.equal(parsed.payloadBytes, 1_800, 'payloadBytes is every entry, prefixed or not')
  assert.equal(parsed.fileCount, 3)
  assert.equal(parsed.downloadBytes, statSync(apk).size, 'downloadBytes is the file on disk')
  assert.deepEqual(
    parsed.largest.map((entry) => entry.name),
    ['assets/public/a', 'assets/public/b', 'classes.dex'],
    'largest is sorted by uncompressed size, biggest first',
  )

  // The error paths are exit 2 — a broken workflow, not the budget's breach (1).
  const corrupt = join(dir, 'corrupt.apk')
  writeFileSync(corrupt, 'not a zip')
  const truncated = spawnSync(PYTHON, [MEASURE, corrupt], { encoding: 'utf8' })
  assert.equal(truncated.status, 2, 'a corrupt APK must be a workflow error, never a breach')
  assert.match(truncated.stderr, /not a readable APK/)
  assert.equal(truncated.stdout, '', 'nothing is measured, so nothing is printed for the budget to read')

  const absent = spawnSync(PYTHON, [MEASURE, join(dir, 'absent.apk')], { encoding: 'utf8' })
  assert.equal(absent.status, 2)
  assert.match(absent.stderr, /no such APK/)

  const noArgs = spawnSync(PYTHON, [MEASURE], { encoding: 'utf8' })
  assert.equal(noArgs.status, 2)
  assert.match(noArgs.stderr, /usage:/)
})

test('the workflow measures both APKs, and gates the release one before uploading it', () => {
  const yaml = readFileSync(WORKFLOW, 'utf8')
  assert.match(yaml, /measure_apk\.py[\s\S]*app-debug\.apk/, 'the debug APK must be measured by the shared script')
  assert.match(yaml, /measure_apk\.py[\s\S]*app-release\.apk/, 'the signed release APK must be measured by the shared script')
  assert.match(yaml, /--budget debug/)
  assert.match(yaml, /--budget release/)
  const gate = yaml.indexOf('Enforce the release APK size budget')
  const upload = yaml.indexOf('avai-release-')
  assert.ok(gate > 0, 'the release budget must be enforced in the workflow')
  assert.ok(upload > gate, 'the release budget must fail the job before the artifact is uploaded')
})

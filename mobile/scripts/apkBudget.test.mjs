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
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

import {
  LIMITS,
  MAX_DRIFT,
  REFERENCE_MEASUREMENT,
  SIZE_FIELDS,
  WEB_ASSETS_PREFIX,
  checkBudget,
  formatReport,
} from './apkBudget.mjs'

const BUDGET = fileURLToPath(new URL('./apkBudget.mjs', import.meta.url))
const WORKFLOW = fileURLToPath(new URL('../../.github/workflows/android-apk.yml', import.meta.url))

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

test('the workflow measures the prefix the budget assumes', () => {
  const yaml = readFileSync(WORKFLOW, 'utf8')
  const filter = yaml.match(/entry\.filename\.startswith\("([^"]+)"\)/)
  assert.ok(filter, 'the measure step must filter entries by a prefix, or webAssetsBytes is the whole payload')
  assert.equal(
    filter[1],
    WEB_ASSETS_PREFIX,
    'the workflow prefix and WEB_ASSETS_PREFIX must agree: a layout change on one side makes the web budget measure nothing',
  )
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
})

/**
 * MandapamView.lighting.test.js — the room owns the camera, the hour owns the light.
 *
 * Three promises are asserted here, because they are what a later edit would
 * break silently:
 *
 *   1. அகம் opens the interior camera and புறம் the one wide exterior shot;
 *   2. the day/night switch writes lighting ALONE — never the view, never the
 *      selected seat, never the OrbitControls distance — so it cannot move the eye;
 *   3. the existing controls survive: four view chips, seven dock buttons, and
 *      the previews (which pass no `lighting`) still read their hour from `mode`.
 *
 * Read from source, like every other layout test in this folder: this project
 * runs plain `node:test` with no DOM runner, and the 3D camera is not reachable
 * without one.
 */
import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const view = readFileSync(new URL('./MandapamView.jsx', import.meta.url), 'utf8')
const stage = readFileSync(new URL('./mandapam/MandapamStage.jsx', import.meta.url), 'utf8')
const scene = readFileSync(new URL('./mandapam/MandapamScene.jsx', import.meta.url), 'utf8')
const copy = readFileSync(new URL('../../../data/avaiCouncil.js', import.meta.url), 'utf8')
const store = readFileSync(new URL('../../../store/useAppStore.js', import.meta.url), 'utf8')
const hook = readFileSync(new URL('../../../hooks/useAvaiMode.js', import.meta.url), 'utf8')

/** The slice of the view between two markers, so an assertion stays local. */
const between = (text, from, to) => {
  const start = text.indexOf(from)
  const end = text.indexOf(to, start + 1)
  assert.ok(start !== -1 && end !== -1, `expected ${from} before ${to}`)
  return text.slice(start, end)
}

const TAMIL = /[\u0B80-\u0BFF]/

test('the room picks the camera: அகம் inside, புறம் outside', () => {
  assert.match(view, /const ROOM_VIEW = \{ agam: 'interior', puram: 'mandapam' \}/)
  // Derived from the room press, so a press re-flies without an effect and a
  // chip's override lapses with the press it was made in
  assert.match(view, /const view = holding\(viewPick\) \? viewPick\.view : ROOM_VIEW\[mode\]/)
})

// Pressing புறம் while already in புறம் used to do nothing — the room had not
// changed — so a visitor who had wandered to the world view never got the
// mandapam back. The press counter makes every press a fresh start.
test('pressing a room again brings the mandapam back', () => {
  assert.match(view, /const \{ mode, modeSeq \} = useAvaiMode\(\)/)
  assert.match(view, /const holding = \(pick\) => pick\?\.mode === mode && pick\?\.seq === modeSeq/)
  // every override records the press it was made in
  for (const pick of ['setViewPick', 'setHourPick']) {
    assert.match(view, new RegExp(`${pick}\\(\\{ mode, seq: modeSeq`), `${pick} must record the press`)
  }
  // the store counts presses, not changes, so an unchanged room still bumps it
  assert.match(store, /avaiModeSeq: state\.avaiModeSeq \+ 1/)
  assert.match(hook, /const modeSeq = useAppStore\(\(s\) => s\.avaiModeSeq\)/)
})

// புறம் opened in daylight once, and that whitewashed the page on the way out of
// the hall: the room switched the hour as well as the camera. Both rooms now
// open dark, and the day/night chip is the only way in and out of daylight.
test('both rooms open at night; only the day/night chip reaches daylight', () => {
  assert.match(view, /const roomLighting = \(\) => 'night'/)
  assert.match(view, /const lighting = holding\(hourPick\) \? hourPick\.lighting : roomLighting\(mode\)/)
  // Nothing above the toggle may reach daylight: the room cannot bring it back
  const beforeToggle = view.slice(0, view.indexOf('const toggleLighting'))
  assert.ok(!beforeToggle.includes("'day'"), 'no default hour above the toggle may be day')
  // The small previews on /avai/home and /avai/discuss keep their room's own hour
  assert.match(stage, /lighting = mode === 'agam' \? 'night' : 'day'/, 'preview default unchanged')
})

test('the day/night switch cannot move the camera', () => {
  // The handler writes the hour and nothing else: not the view, not the seat.
  const toggle = between(view, 'const toggleLighting', 'const triggerSpace')
  assert.match(toggle, /setHourPick\(/)
  for (const forbidden of ['setViewPick', 'setSeatPick', 'triggerSpace', 'setLampChoice', 'setSpaceCommand']) {
    assert.ok(!toggle.includes(forbidden), `the day/night switch must not call ${forbidden}`)
  }
  // lighting never reaches the camera rig or the controls' distance
  const rig = between(scene, '<CameraRig', '/>')
  assert.ok(!rig.includes('lighting'), 'CameraRig must not be handed the hour')
  const controls = between(scene, '<OrbitControls', '/>')
  assert.ok(!controls.includes('lighting'), 'OrbitControls must not be handed the hour')
  // and the camera is only ever re-picked from a view chip
  assert.equal((view.match(/setViewPick\(/g) ?? []).length, 1, 'only a view chip picks the camera')
})

test('the hour is what picks the look, not the room', () => {
  assert.match(scene, /const lookFor = \(lighting\) => \(lighting === 'day' \? LOOKS\.puram : LOOKS\.agam\)/)
  assert.match(scene, /useLook\(lighting, view,/)
  assert.ok(!/LOOKS\[mode\]/.test(scene), 'no look may still be chosen by mode')
})

test('one day/night toggle sits in the existing views row', () => {
  const chips = between(view, 'className="av-space-views"', 'className="av-space-dock"')
  assert.ok(chips.includes('onClick={toggleLighting}'), 'the toggle lives with the camera chips')
  assert.ok(chips.includes("aria-pressed={lighting === 'day'}"), 'the toggle reports its state')
  assert.ok(chips.includes('aria-label={M.controls.lighting}'), 'the toggle is named for screen readers')
  // exactly one toggle: day and night are one button, not two
  assert.equal((view.match(/onClick=\{toggleLighting\}/g) ?? []).length, 1)
})

test('the existing controls are all still there', () => {
  for (const id of ['mandapam', 'peak', 'gopuram', 'world']) {
    assert.ok(view.includes(`{ id: '${id}',`), `the ${id} view chip survived`)
  }
  assert.equal((view.match(/className="av-space-btn"/g) ?? []).length, 7, 'all seven dock buttons')
  assert.ok(view.includes('av-focus-card'), 'the focus card survived')
  assert.ok(view.includes('av-space-dock'), 'the navigation dock survived')
})

test('the new controls speak Tamil', () => {
  for (const key of ['lighting', 'toDay', 'toNight']) {
    const match = new RegExp(`\\b${key}: '([^']+)'`).exec(copy)
    assert.ok(match, `COPY.mandapam.controls.${key} is missing`)
    assert.match(match[1], TAMIL, `COPY.mandapam.controls.${key} must be Tamil copy`)
  }
})

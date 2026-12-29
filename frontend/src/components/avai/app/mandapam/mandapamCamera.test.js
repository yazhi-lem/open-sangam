import test from 'node:test'
import assert from 'node:assert/strict'
import { ENTRY_ANGLE, FOV, NARROW, viewFraming } from './mandapamCamera.js'
import { BUBBLE, LOW_LAYER, PEAK_LAYER, PODIUM_TOP, cornerHalf } from './mandapamPlan.js'

const sub = (a, b) => a.map((v, i) => v - b[i])
const dot = (a, b) => a.reduce((sum, v, i) => sum + v * b[i], 0)
const unit = (a) => a.map((v) => v / Math.hypot(...a))
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]

/** Where a point lands on the screen, −1 to 1 each way. */
function project(point, { position, target }, aspect, fov) {
  const ahead = unit(sub(target, position))
  const right = unit(cross(ahead, [0, 1, 0]))
  const up = cross(right, ahead)
  const d = sub(point, position)
  const scale = Math.tan((fov * Math.PI) / 360) * dot(d, ahead)
  return [dot(d, right) / (scale * aspect), dot(d, up) / scale]
}

test('the whole roof and the Bubble fit on screen, from a tall phone to a wide desktop', () => {
  const k = cornerHalf(LOW_LAYER.canopyOuter)
  const corners = [[k, k], [k, -k], [-k, k], [-k, -k]].map(([x, z]) => {
    const [c, s] = [Math.cos(ENTRY_ANGLE), Math.sin(ENTRY_ANGLE)]
    return [x * c - z * s, LOW_LAYER.roofTop, x * s + z * c]
  })
  const bubble = [[0, BUBBLE.y + BUBBLE.radius, 0]]
  for (const [view, fov] of [['mandapam', FOV.full], ['compact', FOV.compact]]) {
    for (const aspect of [0.46, 0.56, 0.75, 1, NARROW - 0.01, NARROW + 0.01, 16 / 9, 2.2]) {
      const frame = viewFraming(view, aspect)
      for (const p of [...corners, ...bubble]) {
        const [x, y] = project(p, frame, aspect, fov)
        assert.ok(Math.abs(x) < 1 && Math.abs(y) < 1, `${view} at ${aspect.toFixed(2)}: ${x.toFixed(2)}, ${y.toFixed(2)}`)
      }
    }
  }
})

/**
 * அகம் is the interior: the eye stands in the hall, not in front of it. The tall
 * pillars (ring 3, 15 m out) are what makes the shot read as inside, so the
 * camera must stay within them on every screen shape.
 */
test('the interior view stands inside the hall, under the high roof', () => {
  for (const aspect of [0.46, 0.56, 0.75, 1, NARROW - 0.01, NARROW + 0.01, 16 / 9, 2.2]) {
    const { position, target } = viewFraming('interior', aspect)
    const [x, y, z] = position
    assert.ok(
      Math.abs(x) < PEAK_LAYER.line - 1 && Math.abs(z) < PEAK_LAYER.line - 1,
      `inside the tall pillars at ${aspect.toFixed(2)}: ${x.toFixed(2)}, ${z.toFixed(2)}`,
    )
    assert.ok(
      y > PODIUM_TOP + 1 && y < PEAK_LAYER.canopyY - 1,
      `between the floor and the roof at ${aspect.toFixed(2)}: y ${y.toFixed(2)}`,
    )
    // Aimed at the debate circle under the sky shaft, never out at the horizon
    assert.ok(Math.hypot(target[0], target[2]) < 1e-9, 'the interior camera looks at the centre')
    assert.ok(Math.hypot(x, z) > 2, 'the interior camera is not standing on the lamp')
  }
})

// Standing inside, the hall must not shrink to fit: that is what makes it a room
// and not another exterior shot on a phone.
test('the interior keeps its distance at every screen shape', () => {
  const far = ({ position, target }) => Math.hypot(...sub(position, target))
  const wide = far(viewFraming('interior', 16 / 9))
  const phone = far(viewFraming('interior', 0.46))
  assert.ok(Math.abs(phone - wide) < 1e-9, `interior stood back on a phone: ${phone} vs ${wide}`)
})

test('a narrow screen stands further back and lifts its aim', () => {
  const far = ({ position, target }) => Math.hypot(...sub(position, target))
  const [wide, phone] = [viewFraming('mandapam', 16 / 9), viewFraming('mandapam', 0.5)]
  assert.ok(far(phone) > far(wide) * 1.5)
  assert.ok(phone.target[1] > wide.target[1])
  assert.ok(far(viewFraming('peak', 0.5)) > far(viewFraming('peak', 16 / 9)))
})

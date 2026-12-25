import test from 'node:test'
import assert from 'node:assert/strict'
import { ENTRY_ANGLE, FOV, NARROW, viewFraming } from './mandapamCamera.js'
import { BUBBLE, LOW_LAYER, cornerHalf } from './mandapamPlan.js'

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

test('a narrow screen stands further back and lifts its aim', () => {
  const far = ({ position, target }) => Math.hypot(...sub(position, target))
  const [wide, phone] = [viewFraming('mandapam', 16 / 9), viewFraming('mandapam', 0.5)]
  assert.ok(far(phone) > far(wide) * 1.5)
  assert.ok(phone.target[1] > wide.target[1])
  assert.ok(far(viewFraming('peak', 0.5)) > far(viewFraming('peak', 16 / 9)))
})

/**
 * MandapamStage — where the அவை மண்டபம் is shown: the 3D scene when the device
 * can draw it, the flat stone-slab mark when it cannot.
 *
 * The scene is a lazy chunk, so three.js loads only when a stage is on screen.
 * Reduced motion keeps the 3D but stills it: no turning, no bobbing, frames
 * drawn on demand. The stage carries one label for screen readers; the canvas
 * inside is decorative.
 */
import { Component, lazy, Suspense } from 'react'
import { COPY } from '../../../../data/avaiCouncil'
import { useDeviceCapability } from '../../../../hooks/useDeviceCapability'
import MandapamMark from './MandapamMark'

const MandapamScene = lazy(() => import('./MandapamScene'))

function Still() {
  return (
    <div className="av-scene-still">
      <MandapamMark view="side" size={150} />
    </div>
  )
}

/** A lost WebGL context or a failed chunk shows the still, never a blank box. */
class SceneBoundary extends Component {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    return this.state.failed ? <Still /> : this.props.children
  }
}

export default function MandapamStage({ mode, framing = 'compact', view = 'mandapam', className = '' }) {
  const { supportsWebGL, prefersReducedMotion, tier } = useDeviceCapability()
  return (
    <div
      className={`av-scene ${className}`}
      data-mode={mode}
      data-framing={framing}
      role="img"
      aria-label={COPY.mandapam.sceneLabel}
    >
      {supportsWebGL ? (
        <SceneBoundary>
          <Suspense fallback={<Still />}>
            <MandapamScene mode={mode} tier={tier} reducedMotion={prefersReducedMotion} framing={framing} view={view} />
          </Suspense>
        </SceneBoundary>
      ) : (
        <Still />
      )}
    </div>
  )
}

/**
 * ModeSwitch — அகம் | புறம், the two rooms of the அவை. It replaces the old
 * sun/moon button: அகம் is the dark theme and புறம் the light one.
 */
import { COPY } from '../../../data/avaiCouncil'
import { AVAI_MODES } from '../../../data/avaiMode'
import { useAvaiMode } from '../../../hooks/useAvaiMode'

export default function ModeSwitch() {
  const { mode, setMode } = useAvaiMode()
  return (
    <div className="av-mode-switch" role="group" aria-label={COPY.modes.label} lang="ta">
      {AVAI_MODES.map((id) => (
        <button
          key={id}
          type="button"
          className="av-mode-btn"
          data-mode={id}
          aria-pressed={mode === id}
          title={COPY.modes[id].switchTo}
          onClick={() => setMode(id)}
        >
          {COPY.modes[id].name}
        </button>
      ))}
    </div>
  )
}

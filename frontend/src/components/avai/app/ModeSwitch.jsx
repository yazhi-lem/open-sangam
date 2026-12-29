/**
 * ModeSwitch — அகம் | புறம், the two rooms of the அவை. It replaces the old
 * sun/moon button, but not its job: the room picks the mandapam's camera (அகம்
 * stands inside the hall, புறம் outside it) and the chat's opening topics. It
 * deliberately leaves the site theme alone — it used to drive it, which made
 * புறம் repaint the page light. The scene's light is the day/night chip.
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

/**
 * MandapamView — /avai/mandapam, the மண்டப நிலை. The அவை மண்டபம் fills the
 * screen: turn it, switch between அகம் and புறம், and walk in — convene the
 * அவை or ask one poet.
 */
import { Link } from 'react-router-dom'
import { ArrowLeft, MessageCircle, Users } from 'lucide-react'
import { COPY } from '../../../data/avaiCouncil'
import { AVAI_MODES } from '../../../data/avaiMode'
import { useAvaiMode } from '../../../hooks/useAvaiMode'
import MandapamStage from './mandapam/MandapamStage'

const M = COPY.mandapam

export default function MandapamView() {
  const { mode, setMode } = useAvaiMode()
  const room = COPY.modes[mode]
  return (
    <div className="av-mandapam" data-mode={mode} lang="ta">
      <MandapamStage mode={mode} framing="full" className="av-mandapam-scene" />
      <header className="av-mandapam-top">
        <Link to="/avai" className="av-icon-btn" aria-label={M.back} title={M.back}>
          <ArrowLeft size={18} aria-hidden="true" />
        </Link>
        <div>
          <h1 className="av-mandapam-title">{M.title}</h1>
          <p className="av-mandapam-motto">{M.motto}</p>
        </div>
      </header>
      <section className="av-mandapam-panel" aria-labelledby="av-room-name">
        <p className="av-small av-mandapam-courtyard">{M.courtyard}</p>
        <div className="av-room-cards" role="group" aria-label={COPY.modes.label}>
          {AVAI_MODES.map((id) => (
            <button
              key={id}
              type="button"
              className="av-room-card"
              data-mode={id}
              aria-pressed={mode === id}
              onClick={() => setMode(id)}
            >
              <span className="av-room-card-name" id={mode === id ? 'av-room-name' : undefined}>
                {COPY.modes[id].name}
              </span>
              <span className="av-room-card-traits">{COPY.modes[id].traits}</span>
            </button>
          ))}
        </div>
        <p className="av-mandapam-lead">{room.lead}</p>
        <div className="av-row">
          <Link to="/avai/discuss" className="av-btn">
            <Users size={18} aria-hidden="true" />
            {COPY.homeView.convene}
          </Link>
          <Link to="/avai/ask" className="av-btn" data-variant="ghost">
            <MessageCircle size={18} aria-hidden="true" />
            {COPY.homeView.askOne}
          </Link>
        </div>
        <p className="av-small av-mandapam-hint">{M.dragHint}</p>
      </section>
    </div>
  )
}

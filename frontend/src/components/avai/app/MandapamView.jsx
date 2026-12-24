/**
 * MandapamView — /avai/mandapam, the மண்டப நிலை. The spread-out, three-layered
 * 1,000-pillar அவை மண்டபம், Lotus Gopuram, floating Bubble, and 30-hectare
 * ஔவை உலகம் fill the screen with spatial navigation controls and interactive
 * 3D elements (Pulavar council seats, Kutthu Vilakku oil lamps, floating Bubble,
 * and clickable five-tiṇai zones).
 */
import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowDown,
  ArrowLeft,
  ArrowUp,
  Crown,
  Flame,
  Landmark,
  Map,
  MessageCircle,
  Moon,
  Pause,
  Play,
  RotateCcw,
  Sparkles,
  Sun,
  Users,
  X,
  ZoomIn,
  ZoomOut,
} from 'lucide-react'
import { COPY, COUNCIL } from '../../../data/avaiCouncil'
import { AVAI_MODES } from '../../../data/avaiMode'
import { WORLD_ZONES } from '../../../data/avaiWorld'
import { useAvaiMode } from '../../../hooks/useAvaiMode'
import MandapamStage from './mandapam/MandapamStage'

const M = COPY.mandapam
const W = COPY.world
const ROOM_ICONS = { agam: Moon, puram: Sun }

const VIEW_TABS = [
  { id: 'mandapam', Icon: Landmark },
  { id: 'peak', Icon: Users },
  { id: 'gopuram', Icon: Crown },
  { id: 'world', Icon: Map },
]

export default function MandapamView() {
  const { mode, setMode } = useAvaiMode()
  const [view, setView] = useState('mandapam')
  const [autoRotate, setAutoRotate] = useState(true)
  const [lampOverride, setLampOverride] = useState(null)
  const [selected, setSelected] = useState(null)
  const [focusZone, setFocusZone] = useState(null)
  const [spaceCommand, setSpaceCommand] = useState(null)

  const room = COPY.modes[mode]
  const nextMode = mode === 'agam' ? 'puram' : 'agam'
  const ActiveRoomIcon = ROOM_ICONS[mode]
  const lampsLit = lampOverride === null ? mode === 'agam' : lampOverride

  const handleSetMode = useCallback(
    (next) => {
      setMode(next)
      setLampOverride(null)
    },
    [setMode],
  )

  const triggerSpace = useCallback((type) => {
    setSpaceCommand((prev) => ({ type, seq: (prev?.seq || 0) + 1 }))
  }, [])

  const handleToggleLamps = useCallback(() => {
    setLampOverride((prev) => {
      const cur = prev === null ? mode === 'agam' : prev
      return !cur
    })
  }, [mode])

  const handleZoneFly = useCallback((zoneId) => {
    setView(zoneId === 'centre' ? 'mandapam' : 'world')
    setFocusZone((prev) => ({ id: zoneId, seq: (prev?.seq || 0) + 1 }))
    setSelected({ kind: 'zone', id: zoneId })
  }, [])

  const handleSelectView = useCallback((id) => {
    setView(id)
    setFocusZone(null)
    if (id === 'mandapam' || id === 'world') setSelected(null)
  }, [])

  // Keyboard shortcuts for orbit toggle (Space), zoom (+/-), and reset (R)
  useEffect(() => {
    const onKey = (e) => {
      const tag = e.target?.tagName
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || e.target?.isContentEditable) return
      if (e.key === ' ') {
        e.preventDefault()
        setAutoRotate((v) => !v)
      } else if (e.key === '+' || e.key === '=') {
        triggerSpace('zoomIn')
      } else if (e.key === '-') {
        triggerSpace('zoomOut')
      } else if (e.key === 'r' || e.key === 'R') {
        triggerSpace('reset')
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [triggerSpace])

  return (
    <div className="av-mandapam" data-mode={mode} lang="ta">
      <div className="av-mandapam-viewport">
        <MandapamStage
          mode={mode}
          framing="full"
          view={view}
          autoRotate={autoRotate}
          lampOverride={lampOverride}
          selected={selected}
          focusZone={focusZone}
          spaceCommand={spaceCommand}
          onSelectElement={setSelected}
          onToggleLamps={handleToggleLamps}
          className="av-mandapam-scene"
        />
        <header className="av-mandapam-top">
        <Link to="/avai" className="av-icon-btn" aria-label={M.back} title={M.back}>
          <ArrowLeft size={18} aria-hidden="true" />
        </Link>
        <div>
          <h1 className="av-mandapam-title">{M.title}</h1>
          <p className="av-mandapam-motto">
            {M.motto} · {M.pillars}
          </p>
        </div>
      </header>

      {/* Camera viewpoint presets: Mandapam, Peak Sanctuary, Lotus Gopuram, World */}
      <div className="av-space-views" role="group" aria-label={M.title}>
        {VIEW_TABS.map(({ id, Icon }) => (
          <button
            key={id}
            type="button"
            className="av-chip av-space-tab"
            data-active={view === id ? 'true' : 'false'}
            aria-pressed={view === id}
            onClick={() => handleSelectView(id)}
          >
            <Icon size={15} aria-hidden="true" />
            {M.views[id]}
          </button>
        ))}
      </div>

      {/* On-canvas space navigation & interactive lamp dock */}
      <div className="av-space-dock" role="toolbar" aria-label={M.dragHint}>
        <button type="button" className="av-space-btn" onClick={() => triggerSpace('up')} aria-label={M.controls.up} title={M.controls.up}>
          <ArrowUp size={16} aria-hidden="true" />
        </button>
        <button type="button" className="av-space-btn" onClick={() => triggerSpace('down')} aria-label={M.controls.down} title={M.controls.down}>
          <ArrowDown size={16} aria-hidden="true" />
        </button>
        <button type="button" className="av-space-btn" onClick={() => triggerSpace('zoomIn')} aria-label={M.controls.zoomIn} title={M.controls.zoomIn}>
          <ZoomIn size={16} aria-hidden="true" />
        </button>
        <button type="button" className="av-space-btn" onClick={() => triggerSpace('zoomOut')} aria-label={M.controls.zoomOut} title={M.controls.zoomOut}>
          <ZoomOut size={16} aria-hidden="true" />
        </button>
        <button
          type="button"
          className="av-space-btn"
          data-active={autoRotate ? 'true' : 'false'}
          aria-pressed={autoRotate}
          onClick={() => setAutoRotate((v) => !v)}
          aria-label={M.controls.orbit}
          title={M.controls.orbit}
        >
          {autoRotate ? <Pause size={15} aria-hidden="true" /> : <Play size={15} aria-hidden="true" />}
        </button>
        <button
          type="button"
          className="av-space-btn"
          data-active={lampsLit ? 'true' : 'false'}
          aria-pressed={lampsLit}
          onClick={handleToggleLamps}
          aria-label={M.controls.lamps}
          title={M.controls.lamps}
        >
          <Flame size={16} aria-hidden="true" />
        </button>
        <button type="button" className="av-space-btn" onClick={() => triggerSpace('reset')} aria-label={M.controls.reset} title={M.controls.reset}>
          <RotateCcw size={15} aria-hidden="true" />
        </button>
      </div>

      {/* Interactive 3D focus card when clicking a Pulavar seat, Bubble, Lamp, or Zone */}
      {selected && (
        <aside className="av-focus-card" aria-live="polite">
          <button
            type="button"
            className="av-focus-close"
            onClick={() => setSelected(null)}
            aria-label={M.controls.close}
          >
            <X size={15} aria-hidden="true" />
          </button>
          {selected.kind === 'poet' && COUNCIL[selected.id] && (
            <>
              <p className="av-focus-title">{COUNCIL[selected.id].name}</p>
              <p className="av-focus-body">{COUNCIL[selected.id].role}</p>
              <Link to={`/avai/ask?poet=${encodeURIComponent(selected.id)}`} className="av-chip av-focus-cta">
                <MessageCircle size={14} aria-hidden="true" />
                {M.interactive.askPoet}
              </Link>
            </>
          )}
          {selected.kind === 'bubble' && (
            <>
              <p className="av-focus-title">{M.interactive.bubbleTitle}</p>
              <p className="av-focus-body">{M.interactive.bubbleNote}</p>
              <Link to="/avai/discuss" className="av-chip av-focus-cta">
                <Users size={14} aria-hidden="true" />
                {COPY.homeView.convene}
              </Link>
            </>
          )}
          {selected.kind === 'lamp' && (
            <>
              <p className="av-focus-title">{M.interactive.lampTitle}</p>
              <p className="av-focus-body">{lampsLit ? M.interactive.lampOn : M.interactive.lampOff}</p>
            </>
          )}
          {selected.kind === 'zone' && W.zones[selected.id] && (
            <>
              <p className="av-focus-title">{W.zones[selected.id].name}</p>
              <p className="av-focus-body">{W.zones[selected.id].theme}</p>
            </>
          )}
        </aside>
      )}
      </div>

      <section className="av-mandapam-panel" aria-labelledby="av-room-name">
        <p className="av-small av-mandapam-courtyard">{M.courtyard}</p>
        <div className="av-room-cards" role="group" aria-label={COPY.modes.label}>
          {AVAI_MODES.map((id) => {
            const RoomIcon = ROOM_ICONS[id]
            return (
              <button
                key={id}
                type="button"
                className="av-room-card"
                data-mode={id}
                aria-pressed={mode === id}
                onClick={() => handleSetMode(id)}
              >
                <span className="av-room-card-orb" aria-hidden="true">
                  <RoomIcon size={26} strokeWidth={1.7} />
                  <Sparkles className="av-room-card-spark" data-spark="a" size={12} />
                  <Sparkles className="av-room-card-spark" data-spark="b" size={9} />
                </span>
                <span className="av-room-card-body">
                  <span className="av-room-card-name" id={mode === id ? 'av-room-name' : undefined}>
                    {COPY.modes[id].name}
                  </span>
                  <span className="av-room-card-traits">{COPY.modes[id].traits}</span>
                </span>
              </button>
            )
          })}
        </div>
        <button
          type="button"
          className="av-room-card av-room-card-single"
          data-mode={mode}
          onClick={() => handleSetMode(nextMode)}
          aria-label={COPY.modes[mode].switchTo}
        >
          <span className="av-room-card-orb" aria-hidden="true">
            <ActiveRoomIcon size={26} strokeWidth={1.7} />
            <Sparkles className="av-room-card-spark" data-spark="a" size={12} />
            <Sparkles className="av-room-card-spark" data-spark="b" size={9} />
          </span>
          <span className="av-room-card-body">
            <span className="av-room-card-name">{COPY.modes[mode].name}</span>
            <span className="av-room-card-traits">{COPY.modes[mode].traits}</span>
          </span>
          <span className="av-room-card-next">{COPY.modes[mode].switchTo}</span>
        </button>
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

        <h2 className="av-h2">{W.title}</h2>
        <p className="av-small">{W.lead}</p>
        <h3 className="av-h3">{W.zonesTitle}</h3>
        <ul className="av-zones">
          {WORLD_ZONES.map((z) => (
            <li key={z.id} className="av-zone" data-kind={z.kind}>
              <button
                type="button"
                className="av-zone-btn"
                data-active={selected?.kind === 'zone' && selected.id === z.id ? 'true' : 'false'}
                onClick={() => handleZoneFly(z.id)}
              >
                <span className="av-zone-name">{W.zones[z.id].name}</span>
                <span className="av-zone-theme">{W.zones[z.id].theme}</span>
              </button>
            </li>
          ))}
        </ul>
      </section>
    </div>
  )
}

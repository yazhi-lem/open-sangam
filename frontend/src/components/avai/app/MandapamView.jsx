/**
 * MandapamView — /avai/mandapam, the மண்டப நிலை. The 30-pillar அவை மண்டபம், its
 * lotus and floating Bubble, and the 30-hectare ஔவை உலகம் fill the whole screen.
 * Only the view tabs and the navigation dock sit over the scene: the அகம் / புறம்
 * switch is in the header, and கேள் and அவை are in the tab bar. Details appear
 * when something in the scene is chosen (a Pulavar's seat, the lamp, the Bubble,
 * a tiṇai zone).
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
  Pause,
  Play,
  RotateCcw,
  Users,
  X,
  ZoomIn,
  ZoomOut,
} from 'lucide-react'
import { COPY, COUNCIL } from '../../../data/avaiCouncil'
import { useAvaiMode } from '../../../hooks/useAvaiMode'
import MandapamStage from './mandapam/MandapamStage'
import StoneLogo from './StoneLogo'

const M = COPY.mandapam
const W = COPY.world

const VIEW_TABS = [
  { id: 'mandapam', Icon: Landmark },
  { id: 'peak', Icon: Users },
  { id: 'gopuram', Icon: Crown },
  { id: 'world', Icon: Map },
]

export default function MandapamView() {
  const { mode } = useAvaiMode()
  const [view, setView] = useState('mandapam')
  const [autoRotate, setAutoRotate] = useState(true)
  // The visitor's own lamp choice; it lasts until the room changes
  const [lampChoice, setLampChoice] = useState(null)
  const [selected, setSelected] = useState(null)
  const [spaceCommand, setSpaceCommand] = useState(null)

  const lampOverride = lampChoice?.mode === mode ? lampChoice.lit : null
  const lampsLit = lampOverride ?? mode === 'agam'

  const triggerSpace = useCallback((type) => {
    setSpaceCommand((prev) => ({ type, seq: (prev?.seq || 0) + 1 }))
  }, [])

  const handleToggleLamps = useCallback(() => setLampChoice({ mode, lit: !lampsLit }), [mode, lampsLit])

  const handleSelectView = useCallback((id) => {
    setView(id)
    if (id === 'mandapam' || id === 'world') setSelected(null)
  }, [])

  // Keyboard shortcuts for orbit toggle (Space), zoom (+/-), and reset (R)
  useEffect(() => {
    const onKey = (e) => {
      const target = e.target
      const tag = target?.tagName
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || target?.isContentEditable) return
      // The shell owns every key while it is open. Outside it, only an activation
      // key defers to the focused control: Space on the stone slab must open it,
      // while +, - and R are scene shortcuts that never collide with a button or
      // a link and must keep working when a chip has focus.
      if (target?.closest?.('[role="dialog"]')) return
      if ((e.key === ' ' || e.key === 'Enter') && target?.closest?.('button, a, [role="button"]')) return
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

        {/* The single AI entry point: a floating stone slab over the scene.
            The shell it opens is an overlay, so the stage stays mounted and the
            camera position survives opening and closing. */}
        <StoneLogo />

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
    </div>
  )
}

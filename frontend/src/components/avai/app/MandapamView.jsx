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
  Moon,
  Pause,
  Play,
  RotateCcw,
  Sun,
  Users,
  X,
  ZoomIn,
  ZoomOut,
} from 'lucide-react'
import { COPY, COUNCIL } from '../../../data/avaiCouncil'
import { useAvaiMode } from '../../../hooks/useAvaiMode'
import { useTheme } from '../../../hooks/useTheme'
import MandapamStage from './mandapam/MandapamStage'

const M = COPY.mandapam
const W = COPY.world

const VIEW_TABS = [
  { id: 'mandapam', Icon: Landmark },
  { id: 'peak', Icon: Users },
  { id: 'gopuram', Icon: Crown },
  { id: 'world', Icon: Map },
]

/**
 * The room picks the camera: அகம் stands inside the hall, புறம் outside it in the
 * one wide shot that shows the whole Mandapam. The hour is separate — see
 * `lighting` below — so changing the light never moves the eye.
 */
const ROOM_VIEW = { agam: 'interior', puram: 'mandapam' }

/**
 * Both rooms open at night, until the visitor chooses otherwise. புறம் used to
 * open in daylight, which turned the whole page white on the way out of the hall;
 * the day/night chip is now the only way in and out of daylight, so switching
 * room changes the camera and nothing else.
 */
const roomLighting = () => 'night'

export default function MandapamView() {
  const { mode, modeSeq } = useAvaiMode()
  const { setTheme } = useTheme()
  // The room owns the camera and its opening hour (night, both rooms). A view
  // chip, the day/night switch or a clicked seat overrides it, and that override
  // lapses on the next press of a room button — `modeSeq` counts presses, not
  // changes, so pressing புறம் while already in புறம் brings the mandapam back
  // instead of doing nothing. Derived rather than copied into state, so a room
  // press is one render and never a second one that writes stale state back.
  const [viewPick, setViewPick] = useState(null) // { mode, seq, view }
  const [hourPick, setHourPick] = useState(null) // { mode, seq, lighting }
  const [seatPick, setSeatPick] = useState(null) // { mode, seq, item }
  const [autoRotate, setAutoRotate] = useState(true)
  // The visitor's own lamp choice; it lasts until the room or the hour changes
  const [lampChoice, setLampChoice] = useState(null)
  const [spaceCommand, setSpaceCommand] = useState(null)

  /** A pick only counts while it belongs to the room press it was made in. */
  const holding = (pick) => pick?.mode === mode && pick?.seq === modeSeq

  const view = holding(viewPick) ? viewPick.view : ROOM_VIEW[mode]
  const lighting = holding(hourPick) ? hourPick.lighting : roomLighting(mode)
  const selected = holding(seatPick) ? seatPick.item : null
  const lampOverride = lampChoice?.lighting === lighting ? lampChoice.lit : null
  const lampsLit = lampOverride ?? lighting === 'night'

  /** A clicked seat, Bubble, lamp or zone: the focus card and its camera flight. */
  const pickSeat = useCallback(
    (item) => setSeatPick(item ? { mode, seq: modeSeq, item } : null),
    [mode, modeSeq],
  )
  const closeSeat = useCallback(() => setSeatPick(null), [])

  // The hour only — never the view — so the eye stays where the visitor left it
  const toggleLighting = useCallback(
    () => setHourPick({ mode, seq: modeSeq, lighting: lighting === 'day' ? 'night' : 'day' }),
    [mode, modeSeq, lighting],
  )

  // The hour carries the page's light as well as the scene's: night is the dark
  // room the mandapam opens in, and only the day chip turns the page white. The
  // room used to do this, which whitened the page on the way out of the hall —
  // and left anyone who had pressed புறம் stuck in the light theme.
  useEffect(() => {
    setTheme(lighting === 'day' ? 'light' : 'dark')
  }, [lighting, setTheme])

  const triggerSpace = useCallback((type) => {
    setSpaceCommand((prev) => ({ type, seq: (prev?.seq || 0) + 1 }))
  }, [])

  const handleToggleLamps = useCallback(
    () => setLampChoice({ lighting, lit: !lampsLit }),
    [lighting, lampsLit],
  )

  const handleSelectView = useCallback(
    (id) => {
      setViewPick({ mode, seq: modeSeq, view: id })
      if (id === 'mandapam' || id === 'world') setSeatPick(null)
    },
    [mode, modeSeq],
  )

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
          lighting={lighting}
          framing="full"
          view={view}
          autoRotate={autoRotate}
          lampOverride={lampOverride}
          selected={selected}
          spaceCommand={spaceCommand}
          onSelectElement={pickSeat}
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
          {/* Day / night: lighting only, so the chosen view keeps its camera */}
          <button
            type="button"
            className="av-chip av-space-tab"
            data-active={lighting === 'day' ? 'true' : 'false'}
            aria-pressed={lighting === 'day'}
            aria-label={M.controls.lighting}
            title={lighting === 'day' ? M.controls.toNight : M.controls.toDay}
            onClick={toggleLighting}
          >
            {lighting === 'day' ? <Sun size={15} aria-hidden="true" /> : <Moon size={15} aria-hidden="true" />}
          </button>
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
              onClick={closeSeat}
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

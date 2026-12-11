/**
 * AvaiIntro — the 30-second introduction to the அவை, shown before a reader's
 * first discussion and again from "அவை அறிமுகத்தைக் காண்".
 *
 * Six scenes of line-drawn vector art: the Tamil language, the Sangam era,
 * அகம் / புறம் and the five lands, the council, its rules, and Nakkirar's
 * summary. Everything is inline SVG and CSS (avai-intro.css): no video, no
 * animation library, nothing to download.
 *
 * One clock drives the whole thing, so pausing stops both the scene timer and
 * the CSS animations (they pause through `data-paused`). Each scene's artwork
 * remounts on entry, which restarts its animations when the reader seeks.
 * The words are HTML captions below the art, read out through a live region;
 * the art is decorative. Under reduced motion the drawings appear whole.
 *
 * Skippable at any moment (button or Escape), pausable, seekable by scene,
 * and replayable at the end. All words come from COPY.intro in avaiCouncil.js.
 */
import { memo, useCallback, useEffect, useRef, useState } from 'react'
import { ChevronLeft, ChevronRight, Pause, Play, RotateCcw, Users } from 'lucide-react'
import { COPY, COUNCIL, CONVENER_ID, DISCUSSANT_IDS } from '../../../data/avaiCouncil'
import { useDialogFocus } from '../../../hooks/useDialogFocus'
import { SCENE_IDS, SCENE_SECONDS, SCENE_STARTS as STARTS, TOTAL_SECONDS, sceneAt, sceneProgress } from './introTimeline'
import './avai-intro.css'

const T = COPY.intro

/** Delay for a staggered element, as a CSS custom property. */
const d = (seconds) => ({ '--d': `${seconds}s` })

const VOWELS = ['அ', 'ஆ', 'இ', 'ஈ', 'உ', 'ஊ', 'எ', 'ஏ', 'ஐ', 'ஒ', 'ஓ', 'ஔ']

function SceneTamil() {
  return (
    <g>
      {VOWELS.map((v, i) => {
        const a = (i / VOWELS.length) * Math.PI * 2 - Math.PI / 2
        return (
          <text key={v} className="ai-letter ai-pop" style={d(0.15 * i)} x={180 + Math.cos(a) * 132} y={128 + Math.sin(a) * 96}>
            {v}
          </text>
        )
      })}
      <text className="ai-word ai-rise" style={d(1.6)} x="180" y="140">
        தமிழ்
      </text>
      <path className="ai-line ai-draw" style={d(2.2)} pathLength="1" d="M134 158 Q180 168 226 158" />
    </g>
  )
}

/** Palm-leaf stacks: eight leaves and ten, for the two anthologies. */
function SceneSangam({ marks }) {
  const stack = (count, x, delay0) =>
    Array.from({ length: count }, (_, i) => {
      const y = 182 - i * 13
      return (
        <g key={i} className="ai-slide" style={d(delay0 + i * 0.18)}>
          <rect className="ai-leaf" x={x} y={y} width="128" height="9" rx="4.5" />
          <circle className="ai-hole" cx={x + 30} cy={y + 4.5} r="1.6" />
          <circle className="ai-hole" cx={x + 98} cy={y + 4.5} r="1.6" />
        </g>
      )
    })
  return (
    <g>
      {stack(8, 32, 0.1)}
      {stack(10, 200, 1.2)}
      <path className="ai-line ai-draw" style={d(2.8)} pathLength="1" d="M62 190 V82 M130 190 V82" />
      <path className="ai-line ai-draw" style={d(3.0)} pathLength="1" d="M230 190 V56 M298 190 V56" />
      <text className="ai-mark ai-fade" style={d(1.0)} x="96" y="214">
        {marks[0]}
      </text>
      <text className="ai-mark ai-fade" style={d(2.6)} x="264" y="214">
        {marks[1]}
      </text>
    </g>
  )
}

/** The five lands, each drawn in a 72-unit cell. */
const LANDS = [
  // குறிஞ்சி: mountains
  <path key="k" d="M6 60 L26 22 L38 40 L48 28 L66 60" />,
  // முல்லை: forest
  <g key="m">
    <path d="M24 60 V40 M48 60 V36" />
    <circle cx="24" cy="32" r="10" />
    <circle cx="48" cy="27" r="11" />
  </g>,
  // மருதம்: paddy by the water
  <path key="ma" d="M6 60 H66 M22 60 Q24 42 18 26 M36 60 V22 M50 60 Q48 42 54 26 M36 34 L28 28 M36 42 L44 36" />,
  // நெய்தல்: sea
  <path key="n" d="M4 36 q8 -8 16 0 t16 0 t16 0 t16 0 M4 50 q8 -8 16 0 t16 0 t16 0 t16 0" />,
  // பாலை: sun over dry land
  <g key="p">
    <circle cx="40" cy="26" r="9" />
    <path d="M4 60 Q22 42 40 60 Q52 48 68 60" />
  </g>,
]

function SceneTinai({ marks }) {
  return (
    <g>
      {LANDS.map((art, i) => (
        <g key={marks[i]} transform={`translate(${i * 72} 64)`}>
          <g className="ai-icon ai-draw-all" style={d(0.3 + i * 0.6)}>
            {art}
          </g>
          <text className="ai-mark ai-fade" style={d(0.7 + i * 0.6)} x="36" y="94">
            {marks[i]}
          </text>
        </g>
      ))}
    </g>
  )
}

const SEATS = [
  [180, 40],
  [266, 120],
  [180, 200],
  [94, 120],
]

function Seat({ id, x, y, r, delay }) {
  const letter = COUNCIL[id].letter
  // Wide letters (ஔ, தொ) get a smaller size so they sit inside the circle.
  const size = r * (letter === 'ஔ' || letter.length > 1 ? 0.62 : 0.85)
  return (
    <g className="ai-pop" style={d(delay)}>
      <circle className="ai-seat" cx={x} cy={y} r={r} />
      <text className="ai-seat-letter" x={x} y={y + size * 0.36} style={{ fontSize: `${size}px` }}>
        {letter}
      </text>
    </g>
  )
}

function SceneCouncil() {
  return (
    <g>
      {SEATS.map(([x, y], i) => (
        <path key={i} className="ai-line ai-draw" style={d(0.8 + i * 0.3)} pathLength="1" d={`M180 120 L${x} ${y}`} />
      ))}
      <Seat id={CONVENER_ID} x={180} y={120} r={30} delay={0.1} />
      {DISCUSSANT_IDS.map((id, i) => (
        <Seat key={id} id={id} x={SEATS[i][0]} y={SEATS[i][1]} r={22} delay={1.2 + i * 0.35} />
      ))}
    </g>
  )
}

/** A poet, a line to their own palm leaf, and a tick. */
function SceneRules() {
  return (
    <g>
      <Seat id="kapilar" x={84} y={120} r={26} delay={0.1} />
      <path className="ai-line ai-draw" style={d(0.6)} pathLength="1" d="M112 120 C140 120 150 120 176 120" />
      <g className="ai-slide" style={d(0.9)}>
        <rect className="ai-leaf" x="180" y="96" width="120" height="48" rx="14" />
        <circle className="ai-hole" cx="204" cy="120" r="2.4" />
        <circle className="ai-hole" cx="276" cy="120" r="2.4" />
      </g>
      <path className="ai-ink ai-draw" style={d(1.4)} pathLength="1" d="M214 110 H266 M214 120 H262 M214 130 H252" />
      <path className="ai-tick ai-draw" style={d(2.2)} pathLength="1" d="M276 152 L290 166 L318 134" />
    </g>
  )
}

/** Three rounds as rings, voices on each, all gathering to Nakkirar. */
function SceneSummary() {
  const rings = [44, 68, 92]
  return (
    <g>
      {rings.map((r, i) => (
        <circle key={r} className="ai-ring ai-draw" style={d(0.2 + i * 0.45)} pathLength="1" cx="180" cy="120" r={r} />
      ))}
      {rings.flatMap((r, i) =>
        [0.2, 0.45, 0.7, 0.95].map((t, j) => {
          const a = (t + i * 0.08) * Math.PI * 2
          return (
            <circle key={`${r}-${j}`} className="ai-voice ai-gather" style={{ ...d(0.6 + i * 0.45 + j * 0.08), '--x': `${-Math.cos(a) * r}px`, '--y': `${-Math.sin(a) * r}px` }} cx={180 + Math.cos(a) * r} cy={120 + Math.sin(a) * r} r="4" />
          )
        }),
      )}
      <Seat id={CONVENER_ID} x={180} y={120} r={28} delay={0} />
    </g>
  )
}

// The clock re-renders the dialog every frame; memo keeps the scene art (the
// biggest tree) from re-rendering with it. Its only prop, `marks`, is a
// stable array from COPY, so each scene renders once per entry.
const ART = {
  tamil: memo(SceneTamil),
  sangam: memo(SceneSangam),
  tinai: memo(SceneTinai),
  council: memo(SceneCouncil),
  rules: memo(SceneRules),
  summary: memo(SceneSummary),
}
const NO_MARKS = []

export default function AvaiIntro({ onClose, onStart }) {
  const [elapsed, setElapsed] = useState(0)
  const [playing, setPlaying] = useState(true)
  const dialogRef = useRef(null)
  const playRef = useRef(null)
  useDialogFocus(dialogRef, onClose)

  const ended = elapsed >= TOTAL_SECONDS
  const scene = ended ? SCENE_SECONDS.length - 1 : sceneAt(elapsed)
  const current = T.scenes[scene]
  const sceneId = SCENE_IDS[scene]
  const Art = ART[sceneId]

  useEffect(() => {
    playRef.current?.focus()
  }, [])

  // The clock. A frame gap is capped so a hidden tab does not leap ahead.
  useEffect(() => {
    if (!playing) return undefined
    let raf = 0
    let last = performance.now()
    const tick = (now) => {
      const dt = Math.min((now - last) / 1000, 0.1)
      last = now
      setElapsed((e) => Math.min(e + dt, TOTAL_SECONDS))
      raf = requestAnimationFrame(tick)
    }
    raf = requestAnimationFrame(tick)
    return () => cancelAnimationFrame(raf)
  }, [playing])

  const isPlaying = playing && !ended
  const seek = useCallback((i) => {
    setElapsed(STARTS[Math.max(0, Math.min(i, SCENE_SECONDS.length - 1))])
    setPlaying(true)
  }, [])

  return (
    <div className="av-intro" ref={dialogRef} role="dialog" aria-modal="true" aria-label={T.label} lang="ta">
      <div className="av-intro-top">
        <ol className="av-intro-progress">
          {SCENE_SECONDS.map((_, i) => {
            const fill = ended ? 1 : sceneProgress(i, elapsed)
            return (
              <li key={SCENE_IDS[i]}>
                <button
                  type="button"
                  onClick={() => seek(i)}
                  aria-label={`${T.sceneOf(i + 1, SCENE_SECONDS.length)} · ${T.scenes[i].title}`}
                  aria-current={i === scene ? 'step' : undefined}
                >
                  <span style={{ transform: `scaleX(${fill})` }} />
                </button>
              </li>
            )
          })}
        </ol>
        <button type="button" className="av-btn" data-variant="ghost" onClick={onClose}>
          {T.skip}
        </button>
      </div>

      <div className="av-intro-stage" data-paused={isPlaying ? undefined : 'true'}>
        <svg viewBox="0 0 360 240" className="av-intro-art" aria-hidden="true" focusable="false">
          <Art key={sceneId} marks={current.marks || NO_MARKS} />
        </svg>

        <div className="av-intro-caption" aria-live="polite">
          <div key={sceneId}>
          <p className="av-small av-intro-count">{T.sceneOf(scene + 1, SCENE_SECONDS.length)}</p>
          <h2 className="av-h1 ai-rise" style={d(0.1)}>
            {current.title}
          </h2>
          {current.body && (
            <p className="av-lead ai-rise" style={d(0.4)}>
              {current.body}
            </p>
          )}
          {current.rules && (
            <ol className="av-intro-rules">
              {current.rules.map((rule, i) => (
                <li key={rule} className="ai-rise" style={d(0.4 + i * 1.1)}>
                  {rule}
                </li>
              ))}
            </ol>
          )}
          </div>
        </div>
      </div>

      <div className="av-intro-controls">
        {ended ? (
          <>
            <button type="button" className="av-btn" data-variant="ghost" onClick={() => seek(0)}>
              <RotateCcw size={18} aria-hidden="true" />
              {T.replay}
            </button>
            <button type="button" className="av-btn" onClick={onStart}>
              <Users size={18} aria-hidden="true" />
              {T.start}
            </button>
          </>
        ) : (
          <>
            <button type="button" className="av-icon-btn" onClick={() => seek(scene - 1)} disabled={scene === 0} aria-label={T.prev} title={T.prev}>
              <ChevronLeft size={20} aria-hidden="true" />
            </button>
            <button
              ref={playRef}
              type="button"
              className="av-icon-btn av-intro-play"
              onClick={() => setPlaying((p) => !p)}
              aria-label={isPlaying ? T.pause : T.play}
              title={isPlaying ? T.pause : T.play}
            >
              {isPlaying ? <Pause size={20} aria-hidden="true" /> : <Play size={20} aria-hidden="true" />}
            </button>
            <button type="button" className="av-icon-btn" onClick={() => (scene === SCENE_SECONDS.length - 1 ? setElapsed(TOTAL_SECONDS) : seek(scene + 1))} aria-label={T.next} title={T.next}>
              <ChevronRight size={20} aria-hidden="true" />
            </button>
          </>
        )}
      </div>
    </div>
  )
}

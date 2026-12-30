/**
 * BubbleRoom — the chat's setting: the inside of a bubble seen from very close,
 * with clouds drifting through it, and the smaller அகம் bubble that floats there.
 */
import { useId } from 'react'
import { COPY } from '../../../data/avaiCouncil'
import { useAvaiMode } from '../../../hooks/useAvaiMode'

/** One cloud's puffs, [cx, cy, r] in a 220 by 130 box, back to front. */
const PUFFS = [[60, 62, 26], [104, 48, 34], [148, 60, 28], [36, 82, 20], [184, 82, 20], [78, 82, 26], [112, 80, 30], [148, 84, 24]]

function Cloud({ at, ids }) {
  return (
    <svg className="av-cloud" data-at={at} viewBox="0 0 220 130">
      <g filter={`url(#${ids}-fluff)`} fill={`url(#${ids}-shade)`}>
        {PUFFS.map(([cx, cy, r]) => (
          <circle key={cx + cy} cx={cx} cy={cy} r={r} />
        ))}
      </g>
    </svg>
  )
}

/** The close-up behind the chat: decorative, still under reduced motion. */
export function BubbleSky() {
  const ids = `av-cloud-${useId().replace(/:/g, '')}`
  return (
    <div className="av-sky" aria-hidden="true">
      <svg width="0" height="0" className="av-sky-defs">
        <linearGradient id={`${ids}-shade`} x2="0" y2="1">
          <stop offset="0%" stopColor="var(--av-cloud-lit)" />
          <stop offset="60%" stopColor="var(--av-cloud)" />
          <stop offset="100%" stopColor="var(--av-cloud)" stopOpacity="0" />
        </linearGradient>
        {/* Ragged, soft edges: the puffs melt into one cloud. */}
        <filter id={`${ids}-fluff`} x="-10%" y="-20%" width="120%" height="140%">
          <feTurbulence type="fractalNoise" baseFrequency="0.045" numOctaves="3" seed="4" />
          <feDisplacementMap in="SourceGraphic" scale="20" xChannelSelector="R" yChannelSelector="G" />
          <feGaussianBlur stdDeviation="1.6" />
        </filter>
      </svg>
      <div className="av-sky-bubble" />
      {['high', 'far', 'left', 'right', 'low'].map((at) => (
        <Cloud key={at} at={at} ids={ids} />
      ))}
    </div>
  )
}

/**
 * The அகம் bubble. In புறம் it is a small dark world to enter; from inside அகம்
 * it is the light left open to go back out.
 */
export function AgamBubble({ size }) {
  const { mode, setMode } = useAvaiMode()
  const other = mode === 'agam' ? 'puram' : 'agam'
  return (
    <button
      type="button"
      className="av-room-bubble"
      data-agam-bubble=""
      data-room={other}
      data-size={size}
      aria-label={COPY.modes[other].switchTo}
      title={COPY.modes[other].switchTo}
      onClick={() => setMode(other)}
      lang="ta"
    >
      <span aria-hidden="true">{COPY.modes[other].name}</span>
    </button>
  )
}

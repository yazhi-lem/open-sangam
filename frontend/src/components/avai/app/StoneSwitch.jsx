/**
 * StoneSwitch — the chunky, slightly goofy carved-granite Yazhi / Urupaanar
 * stone emblem pinned to the bottom-left corner of `/avai`.
 *
 * Clicking it toggles between the chat-first experience (`/avai`, `/avai/ask/*`)
 * and the 3D அவை மண்டபம் (`/avai/mandapam`). The silhouette follows the
 * megalithic stone figure sketch, with chiseled granite grain, slightly
 * lopsided playful pebble eyes, a cheeky brow, and a subtle hop on hover.
 */
import { useId } from 'react'
import { COPY } from '../../../data/avaiCouncil'
import { useAvaiMode } from '../../../hooks/useAvaiMode'

/**
 * Hand-hewn megalithic stone figure silhouette (faithful to the Urupaanar
 * sketch, with a slight playful organic tilt and broad curved arms over a
 * chunky stone base).
 */
const STONE_SILHOUETTE =
  'M58 13 C62 11 67 13 71 16 C82 14 96 15 104 23 C112 31 114 45 108 55 C105 60 100 63 97 61 C94 58 92 50 87 45 C80 39 71 44 71 53 C71 63 81 69 94 69 L98 69 C99 76 98 84 96 89 C94 92 88 92 60 92 C32 92 22 92 19 90 C17 86 18 75 21 68 C25 66 31 65 37 61 C45 56 49 48 44 41 C39 36 30 39 26 47 C23 53 21 58 16 57 C11 56 9 48 11 37 C13 24 20 15 31 15 C39 15 44 17 49 17 C52 14 55 13 58 13 Z'

export function YazhiStoneLogo({ mode = 'agam', active = false, size = 56 }) {
  const uid = useId().replace(/:/g, '')
  const gradId = `av-stone-grad-${uid}`
  const rimId = `av-stone-rim-${uid}`
  const noiseId = `av-stone-noise-${uid}`
  const clipId = `av-stone-clip-${uid}`

  const isAgam = mode === 'agam'
  const topTone = isAgam ? '#979ca3' : '#c7a779'
  const midTone = isAgam ? '#616367' : '#896c48'
  const deepTone = isAgam ? '#34363a' : '#4d3a24'
  const edgeTone = isAgam ? '#202124' : '#312416'
  const glintTone = isAgam ? '#e5efff' : '#fff0c7'
  const eyeSocket = isAgam ? '#1b1d21' : '#2a1e12'

  return (
    <svg
      viewBox="0 0 120 104"
      width={size}
      height={Math.round((size * 104) / 120)}
      className="av-stone-svg"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id={gradId} x1="16%" y1="8%" x2="84%" y2="96%">
          <stop offset="0%" stopColor={topTone} />
          <stop offset="52%" stopColor={midTone} />
          <stop offset="100%" stopColor={deepTone} />
        </linearGradient>
        <linearGradient id={rimId} x1="0%" y1="0%" x2="0%" y2="100%">
          <stop offset="0%" stopColor="#ffffff" stopOpacity="0.48" />
          <stop offset="45%" stopColor="#ffffff" stopOpacity="0.06" />
          <stop offset="100%" stopColor="#000000" stopOpacity="0.42" />
        </linearGradient>
        <filter id={noiseId} x="0%" y="0%" width="100%" height="100%">
          <feTurbulence type="fractalNoise" baseFrequency="0.82" numOctaves="2" seed="7" result="grain" />
          <feColorMatrix type="saturate" values="0" in="grain" result="mono" />
          <feComponentTransfer in="mono" result="soft">
            <feFuncA type="linear" slope="0.24" />
          </feComponentTransfer>
          <feComposite in="soft" in2="SourceGraphic" operator="in" />
        </filter>
        <clipPath id={clipId}>
          <path d={STONE_SILHOUETTE} />
        </clipPath>
      </defs>

      {/* Thick carved stone slab underside / pedestal shadow */}
      <path d={STONE_SILHOUETTE} transform="translate(0 5)" fill={edgeTone} />

      {/* Main carved granite body */}
      <path d={STONE_SILHOUETTE} fill={`url(#${gradId})`} stroke={edgeTone} strokeWidth="2.2" strokeLinejoin="round" />

      {/* Subtle granite grain & mineral speckles clipped to the figure */}
      <g clipPath={`url(#${clipId})`}>
        <rect x="0" y="0" width="120" height="104" fill="#ffffff" filter={`url(#${noiseId})`} />
        <circle cx="28" cy="28" r="1.4" fill="#ffffff" opacity="0.28" />
        <circle cx="88" cy="27" r="1.6" fill="#000000" opacity="0.22" />
        <circle cx="40" cy="78" r="1.5" fill="#ffffff" opacity="0.22" />
        <circle cx="76" cy="80" r="1.8" fill="#000000" opacity="0.26" />
        <circle cx="62" cy="64" r="1.3" fill="#ffffff" opacity="0.2" />
        <circle cx="96" cy="40" r="1.3" fill="#ffffff" opacity="0.22" />
        {/* Chiseled top-shoulder light catch */}
        <path
          d="M24 22 C35 17 48 21 58 17 C69 20 84 17 98 25"
          fill="none"
          stroke={glintTone}
          strokeWidth="2.4"
          strokeLinecap="round"
          opacity="0.35"
        />
      </g>

      {/* Bevel rim over the stone edge */}
      <path d={STONE_SILHOUETTE} fill="none" stroke={`url(#${rimId})`} strokeWidth="2" strokeLinejoin="round" />

      {/* Goofy chiseled face — mismatched pebble eyes, cheeky raised brow, crooked smirk */}
      <g className="av-stone-face" data-active={active ? 'true' : 'false'}>
        {/* Cheeky raised left brow */}
        <path
          d="M45 25 Q50 21 55 24"
          fill="none"
          stroke={eyeSocket}
          strokeWidth="2.1"
          strokeLinecap="round"
          opacity="0.72"
        />
        {/* Left eye: slightly bigger, wide & curious */}
        <circle cx="51" cy="31.5" r="4.1" fill={eyeSocket} />
        <circle cx={active ? '52.2' : '49.8'} cy="30.2" r="1.45" fill={glintTone} />
        {/* Right eye: slightly smaller & perkier for a goofy tilt */}
        <circle cx="65.5" cy="33" r="3.2" fill={eyeSocket} />
        <circle cx={active ? '66.4' : '64.6'} cy="31.9" r="1.15" fill={glintTone} />
        {/* Little goofy lopsided carved smile */}
        <path
          d={active ? 'M52.5 41.5 Q59 46.5 66 40.5' : 'M53 42 Q59.5 45.2 65.5 40.2'}
          fill="none"
          stroke={eyeSocket}
          strokeWidth="2.2"
          strokeLinecap="round"
          opacity="0.82"
        />
        {/* Tiny carved cheek dimple */}
        <circle cx="67.5" cy="40" r="1" fill={glintTone} opacity="0.45" />
      </g>
    </svg>
  )
}

export default function StoneSwitch({ inMandapam, hasComposer, onToggle }) {
  const { mode } = useAvaiMode()
  const label = inMandapam ? COPY.tabs.ask : COPY.mandapam.title
  const title = inMandapam ? COPY.homeView.askOne : COPY.mandapam.enter

  return (
    <button
      type="button"
      className="av-stone-switch"
      data-mode={mode}
      data-in-mandapam={inMandapam ? 'true' : 'false'}
      data-has-composer={hasComposer ? 'true' : 'false'}
      aria-pressed={inMandapam}
      aria-label={title}
      title={title}
      onClick={onToggle}
      lang="ta"
    >
      <span className="av-stone-figure">
        <YazhiStoneLogo mode={mode} active={inMandapam} size={58} />
      </span>
      <span className="av-stone-tag">{label}</span>
    </button>
  )
}

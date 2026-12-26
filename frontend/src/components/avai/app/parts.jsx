/**
 * Small shared pieces of the சங்க அவை app: the brand mark, a poet's emblem
 * bubble, verse chips and the message composer.
 */
import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUp } from 'lucide-react'
import { avaiMarkFor, MARK_ASPECT } from '../../../data/avaiBrand'
import { councilMember, verseLabel, verseLink } from '../../../data/avaiCouncil'
import { useTheme } from '../../../hooks/useTheme'
import { MUPPAL_LABELS_TA, normalizeGates } from '../muppalGates'

/**
 * The AVAI emblem. Brand kit pairing: Bronze only on Ink, Deep Bronze on Cream.
 * Decorative unless `label` is given.
 *
 * `onInk` is for surfaces that are Ink whatever the room is — the carved stone
 * slab and the assistant shell over the mandapam are dark in Puram too, and the
 * Deep Bronze variant would disappear on them (#5c422d on #6f6552 is 1.06:1).
 */
export function AvaiMark({ className = '', label = '', width = 26, onInk = false }) {
  const { isDark } = useTheme()
  const src = avaiMarkFor(isDark || onInk)
  return (
    <img
      src={src}
      width={width}
      height={Math.round(width / MARK_ASPECT)}
      alt={label}
      aria-hidden={label ? undefined : 'true'}
      draggable={false}
      className={className}
    />
  )
}

/** 32-bit pixel-art portrait avatars for the five Sangam pulavars. */
const PULAVAR_AVATARS = {
  nakkirar: '/brand/avai/avatars/nakkirar.png',
  avvaiyar: '/brand/avai/avatars/avvaiyar.png',
  kapilar: '/brand/avai/avatars/kapilar.png',
  paranar: '/brand/avai/avatars/paranar.png',
  tholkappiyar: '/brand/avai/avatars/tholkappiyar.png',
}

/** A poet's 32-bit pixel-art avatar bubble, with a lettered fallback for unknown ids. */
export function Emblem({ id, size, muted = false }) {
  const member = councilMember(id)
  const avatar = PULAVAR_AVATARS[id]
  return (
    <span
      className="av-emblem"
      data-hue={member.hue}
      data-size={size}
      data-muted={muted ? 'true' : undefined}
      data-avatar={avatar ? 'true' : undefined}
      aria-hidden="true"
      lang="ta"
    >
      {avatar ? (
        <img src={avatar} alt="" draggable="false" className="av-emblem-img" />
      ) : (
        member.letter
      )}
    </span>
  )
}

/** Cited verses as chips that open the reader. */
export function VerseChips({ ids = [], limit = 8 }) {
  if (!ids.length) return null
  return (
    <div className="av-cites">
      {ids.slice(0, limit).map((id) => (
        <Link key={id} to={verseLink(id)} className="av-chip" data-kind="verse" lang="ta">
          {verseLabel(id)}
        </Link>
      ))}
      {ids.length > limit && <span className="av-small">+{ids.length - limit}</span>}
    </div>
  )
}

/** Three blinking dots for "thinking". */
export function Typing() {
  return (
    <span className="av-typing" aria-hidden="true">
      <span />
      <span />
      <span />
    </span>
  )
}

/**
 * The bottom composer. Enter sends, Shift+Enter is a new line. The textarea
 * grows with its text up to a cap.
 */
export function Composer({ value, onChange, onSubmit, placeholder, sendLabel, disabled, autoFocus }) {
  const ref = useRef(null)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    el.style.height = 'auto'
    el.style.height = `${Math.min(el.scrollHeight, 140)}px`
  }, [value])

  useEffect(() => {
    if (autoFocus) ref.current?.focus()
  }, [autoFocus])

  const send = (event) => {
    event?.preventDefault()
    if (!disabled && value.trim()) onSubmit(value.trim())
  }

  return (
    <form className="av-composer" onSubmit={send}>
      <div className="av-composer-inner">
        <label className="av-sr" htmlFor="av-composer-input">
          {placeholder}
        </label>
        <textarea
          id="av-composer-input"
          ref={ref}
          rows={1}
          lang="ta"
          value={value}
          placeholder={placeholder}
          onChange={(e) => onChange(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) send(e)
          }}
        />
        <button type="submit" className="av-send" disabled={disabled || !value.trim()} aria-label={sendLabel}>
          <ArrowUp size={18} aria-hidden="true" />
        </button>
      </div>
    </form>
  )
}

/**
 * The முப்பால் verdict on one answer, in the app's own Tamil and CSS.
 *
 * It reads the same `muppalGates.js` projection as the site-wide launcher
 * (`components/avai/MuppalVerdict.jsx`) but draws with `av-*` classes instead
 * of Tailwind, because everything inside `.avai-app` is Tamil-only and branded
 * by `avai.css`. The rules it must not break are the launcher's: a failed gate
 * is always visible and never softened, and a gate with no data reads
 * "தெரியவில்லை", never "தேர்ந்தது". No verdict at all draws nothing, so a
 * saved thread from before this existed, or an offline fallback, is unchanged.
 */
export function MuppalVerdict({ verdict }) {
  const gates = normalizeGates(verdict)
  if (!gates) return null

  const failed = gates.filter((gate) => gate.state === 'fail')
  const labels = MUPPAL_LABELS_TA

  return (
    <section className="av-verdict" data-state={failed.length > 0 ? 'fail' : 'pass'} aria-label={labels.label}>
      {failed.length > 0 && <p className="av-verdict-banner">{labels.failedBanner}</p>}
      <ul className="av-gates">
        {gates.map((gate) => {
          const stateLabel = labels[gate.state]
          const score = gate.score === null ? null : `${Math.round(gate.score * 100)}%`
          return (
            <li
              key={gate.key}
              className="av-gate"
              data-gate={gate.key}
              data-state={gate.state}
              // The score only lives in the tooltip otherwise, so it goes into
              // the accessible name too; the visible text stays small.
              title={score === null ? stateLabel : `${stateLabel} · ${score}`}
              aria-label={score === null ? `${gate.ta} · ${stateLabel}` : `${gate.ta} · ${stateLabel} · ${score}`}
            >
              <span lang="ta">{gate.ta}</span>
              <span className="av-gate-state">{stateLabel}</span>
            </li>
          )
        })}
        <li className="av-gate-label">{labels.label}</li>
      </ul>
      {/* The gate's own Tamil reason, always shown for a failure. */}
      {failed.some((gate) => gate.reasons.length > 0) && (
        <ul className="av-verdict-reasons">
          {failed.map((gate) =>
            gate.reasons.map((reason, index) => <li key={`${gate.key}-${index}`}>{reason}</li>),
          )}
        </ul>
      )}
    </section>
  )
}

/**
 * Small shared pieces of the சங்க அவை app: the brand mark, a poet's emblem
 * bubble, verse chips and the message composer.
 */
import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUp } from 'lucide-react'
import { councilMember, verseLabel, verseLink } from '../../../data/avaiCouncil'
import { useTheme } from '../../../hooks/useTheme'

/**
 * The AVAI emblem. Brand kit pairing: Bronze only on Ink, Deep Bronze on Cream.
 * Decorative unless `label` is given.
 */
export function AvaiMark({ className = '', label = '', width = 26 }) {
  const { isDark } = useTheme()
  const src = isDark ? '/brand/avai/avai-mark-bronze.svg' : '/brand/avai/avai-mark.svg'
  return (
    <img
      src={src}
      width={width}
      height={Math.round((width * 100) / 88)}
      alt={label}
      aria-hidden={label ? undefined : 'true'}
      className={className}
    />
  )
}

/** A poet as a lettered bubble. No portraits and no emoji faces. */
export function Emblem({ id, size, muted = false }) {
  const member = councilMember(id)
  return (
    <span
      className="av-emblem"
      data-hue={member.hue}
      data-size={size}
      data-muted={muted ? 'true' : undefined}
      aria-hidden="true"
      lang="ta"
    >
      {member.letter}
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

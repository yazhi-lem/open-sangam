/**
 * Library — சங்க அறிவு நூலகம், the pre-reads under the மண்டபம்.
 *
 * Home shows the latest few as cards right below the மண்டபம் (scroll down
 * past it and the library opens), /avai/read lists them all, and
 * /avai/read/:slug is one pre-read. A new one opens every three days; a
 * queued one stays hidden until its date (data/avaiPrereads.js).
 */
import { useMemo } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ArrowLeft, BookOpen, CalendarClock, ChevronRight, Users } from 'lucide-react'
import DOMPurify from 'dompurify'
import { COPY, formatDate } from '../../../data/avaiCouncil'
import { localDay, nextQueuedDate, prereadBySlug, publishedPrereads } from '../../../data/avaiPrereads'
import { VerseChips } from './parts'

const L = COPY.library

function PrereadCard({ preread }) {
  return (
    <Link to={`/avai/read/${preread.slug}`} className="av-preread-card" data-room={preread.room}>
      <span className="av-preread-meta">
        <span className="av-preread-room">{COPY.modes[preread.room]?.name}</span>
        <span>{formatDate(preread.date)}</span>
        <span>{L.minutes(preread.minutes)}</span>
      </span>
      <span className="av-preread-title">{preread.title}</span>
      <span className="av-preread-summary">{preread.summary}</span>
    </Link>
  )
}

function NextLine({ today }) {
  const next = nextQueuedDate(undefined, today)
  if (!next) return null
  return (
    <p className="av-small av-preread-next">
      <CalendarClock size={14} aria-hidden="true" />
      {L.next(formatDate(next))}
    </p>
  )
}

/** The section on home: heading, cadence, the latest three. */
export function LibraryShelf({ limit = 3 }) {
  const today = localDay()
  const list = useMemo(() => publishedPrereads(undefined, today), [today])
  return (
    <section className="av-library" aria-labelledby="av-library-title">
      <h2 id="av-library-title" className="av-h2">
        <BookOpen size={18} aria-hidden="true" />
        {L.title}
      </h2>
      <p className="av-small" style={{ margin: '0 0 0.6rem' }}>
        {L.lead}
      </p>
      {list.length === 0 && <p className="av-small">{L.empty}</p>}
      <div className="av-preread-list">
        {list.slice(0, limit).map((p) => (
          <PrereadCard key={p.slug} preread={p} />
        ))}
      </div>
      <NextLine today={today} />
      {list.length > limit && (
        <Link to="/avai/read" className="av-btn" data-variant="ghost" style={{ marginTop: '0.5rem' }}>
          {L.all}
          <ChevronRight size={16} aria-hidden="true" />
        </Link>
      )}
    </section>
  )
}

/** /avai/read — every pre-read whose day has come. */
export function LibraryList() {
  const today = localDay()
  const list = publishedPrereads(undefined, today)
  return (
    <div className="av-column" lang="ta">
      <h1 className="av-h1">{L.title}</h1>
      <p className="av-lead">{L.lead}</p>
      {list.length === 0 && <p className="av-small">{L.empty}</p>}
      <div className="av-preread-list">
        {list.map((p) => (
          <PrereadCard key={p.slug} preread={p} />
        ))}
      </div>
      <NextLine today={today} />
    </div>
  )
}

/** /avai/read/:slug — one pre-read. The HTML is built from our own Markdown and sanitised anyway. */
export function PrereadView() {
  const { slug } = useParams()
  const preread = prereadBySlug(slug)
  const html = useMemo(() => (preread ? DOMPurify.sanitize(preread.html) : ''), [preread])
  if (!preread) {
    return (
      <div className="av-column" lang="ta">
        <p className="av-lead">{L.notFound}</p>
        <Link to="/avai/read" className="av-btn" data-variant="ghost">
          <ArrowLeft size={16} aria-hidden="true" />
          {L.back}
        </Link>
      </div>
    )
  }
  return (
    <article className="av-column av-preread" lang="ta" data-room={preread.room}>
      <Link to="/avai/read" className="av-chip" style={{ marginBottom: '0.8rem' }}>
        <ArrowLeft size={16} aria-hidden="true" />
        {L.back}
      </Link>
      <p className="av-preread-meta">
        <span className="av-preread-room">{COPY.modes[preread.room]?.name}</span>
        <span>{formatDate(preread.date)}</span>
        <span>{L.minutes(preread.minutes)}</span>
      </p>
      <h1 className="av-h1">{preread.title}</h1>
      {!preread.reviewed && <p className="av-small av-preread-draft">{L.draft}</p>}
      <div className="av-preread-body" dangerouslySetInnerHTML={{ __html: html }} />
      <h2 className="av-h2">{L.verses}</h2>
      <VerseChips ids={preread.verses} />
      <Link
        to={`/avai/discuss?topic=${encodeURIComponent(preread.title)}`}
        className="av-btn"
        style={{ marginTop: '1rem' }}
      >
        <Users size={18} aria-hidden="true" />
        {L.discuss}
      </Link>
    </article>
  )
}

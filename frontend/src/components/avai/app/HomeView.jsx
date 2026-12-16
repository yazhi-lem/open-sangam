/**
 * HomeView — the அவை's front room. The அவை மண்டபம் on its podium, the room
 * the reader is in (அகம் or புறம்), the சங்க நூலகம் pre-reads just below it, a greeting, the five poets as bubbles,
 * topics grouped by அகம் / புறம் / இயற்கை / இலக்கணம் — opening on the room's
 * own group — and the latest records.
 * Tapping a topic opens a small sheet: ask one poet, or convene the அவை.
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { BookMarked, ChevronRight, Maximize2, MessageCircle, Play, Users } from 'lucide-react'
import { COPY, COUNCIL, COUNCIL_IDS, TOPIC_GROUPS } from '../../../data/avaiCouncil'
import { topicGroupForMode } from '../../../data/avaiMode'
import { useAvaiMode } from '../../../hooks/useAvaiMode'
import { useDialogFocus } from '../../../hooks/useDialogFocus'
import MandapamStage from './mandapam/MandapamStage'
import { LibraryShelf } from './Library'
import { Emblem } from './parts'
import RecordCard from './RecordCard'

const T = COPY.homeView
const M = COPY.mandapam

/** The mandapam on its podium, with the room's name, traits and promise. */
function MandapamHero({ mode }) {
  const room = COPY.modes[mode]
  return (
    <section className="av-hero" data-mode={mode} aria-labelledby="av-hero-title">
      <MandapamStage mode={mode} />
      <div className="av-hero-text">
        <p className="av-hero-kicker">
          <span id="av-hero-title">{M.title}</span>
          <span aria-hidden="true"> · </span>
          <span>{M.motto}</span>
        </p>
        <p className="av-hero-room">{room.name}</p>
        <p className="av-hero-traits">{room.traits}</p>
        <p className="av-hero-lead">{room.lead}</p>
        <Link to="/avai/mandapam" className="av-chip" data-kind="enter">
          <Maximize2 size={16} aria-hidden="true" />
          {M.enter}
        </Link>
      </div>
    </section>
  )
}

function TopicSheet({ topic, onClose }) {
  const navigate = useNavigate()
  const firstRef = useRef(null)
  const dialogRef = useRef(null)
  useDialogFocus(dialogRef, onClose)
  useEffect(() => {
    firstRef.current?.focus()
  }, [])

  const poet = COUNCIL[topic.poet]
  const go = (to) => {
    onClose()
    navigate(to)
  }
  return (
    <div className="av-overlay" onClick={onClose}>
      <div
        ref={dialogRef}
        className="av-sheet"
        role="dialog"
        aria-modal="true"
        aria-labelledby="av-topic-title"
        lang="ta"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 id="av-topic-title" className="av-h2" style={{ marginTop: 0 }}>
          {topic.text}
        </h2>
        <button
          ref={firstRef}
          type="button"
          className="av-choice"
          onClick={() => go(`/avai/discuss?topic=${encodeURIComponent(topic.text)}`)}
        >
          <span className="av-choice-icon">
            <Users size={18} aria-hidden="true" />
          </span>
          <span>
            <span className="av-choice-title">{T.convene}</span>
            <span className="av-choice-body">{COPY.onboarding.paths.discuss.body}</span>
          </span>
        </button>
        <button
          type="button"
          className="av-choice"
          onClick={() => go(`/avai/ask/${topic.poet}?q=${encodeURIComponent(topic.text)}`)}
        >
          <Emblem id={topic.poet} />
          <span>
            <span className="av-choice-title">
              {poet.name} — {T.askOne}
            </span>
            <span className="av-choice-body">{poet.role}</span>
          </span>
        </button>
      </div>
    </div>
  )
}

export default function HomeView({ entries, onReplayGuide, onPlayIntro }) {
  const { mode } = useAvaiMode()
  // A picked group holds until the reader changes room; then the room's own group leads.
  const [picked, setPicked] = useState(null)
  const groupId = picked && picked.mode === mode ? picked.id : topicGroupForMode(mode, TOPIC_GROUPS)
  const setGroupId = (id) => setPicked({ mode, id })
  const [openTopic, setOpenTopic] = useState(null)
  const closeTopic = useCallback(() => setOpenTopic(null), [])
  const group = TOPIC_GROUPS.find((g) => g.id === groupId) || TOPIC_GROUPS[0]
  const recent = entries.slice(0, 3)

  return (
    <div className="av-column" lang="ta">
      <MandapamHero mode={mode} />
      <LibraryShelf />
      <h1 className="av-h1">{T.greeting}</h1>
      <p className="av-lead">{T.lead}</p>

      <div className="av-row" style={{ marginBottom: '0.4rem' }}>
        <Link to="/avai/discuss" className="av-btn">
          <Users size={18} aria-hidden="true" />
          {T.convene}
        </Link>
        <Link to="/avai/ask" className="av-btn" data-variant="ghost">
          <MessageCircle size={18} aria-hidden="true" />
          {T.askOne}
        </Link>
      </div>

      <h2 className="av-h2">{T.council}</h2>
      <div className="av-poets" role="list">
        {COUNCIL_IDS.map((id) => (
          <Link key={id} to={`/avai/ask/${id}`} className="av-poet" role="listitem">
            <Emblem id={id} size="lg" />
            <span className="av-poet-name">{COUNCIL[id].name}</span>
            <span className="av-poet-role">{COUNCIL[id].role}</span>
          </Link>
        ))}
      </div>

      <h2 className="av-h2">{T.topics}</h2>
      <div className="av-group-tabs" role="group" aria-label={T.topics}>
        {TOPIC_GROUPS.map((g) => (
          <button
            key={g.id}
            type="button"
            className="av-chip"
            aria-pressed={g.id === groupId}
            onClick={() => setGroupId(g.id)}
          >
            {g.title}
          </button>
        ))}
      </div>
      <p className="av-small" style={{ margin: '0 0 0.4rem' }}>
        {group.hint}
      </p>
      {group.topics.map((topic) => (
        <button key={topic.text} type="button" className="av-topic" onClick={() => setOpenTopic(topic)}>
          {topic.text}
        </button>
      ))}

      {recent.length > 0 && (
        <>
          <h2 className="av-h2">{T.recent}</h2>
          {recent.map((entry) => (
            <RecordCard key={entry.id} entry={entry} />
          ))}
          <Link to="/avai/records" className="av-btn" data-variant="ghost" style={{ marginTop: '0.6rem' }}>
            <BookMarked size={18} aria-hidden="true" />
            {T.allRecords}
            <ChevronRight size={16} aria-hidden="true" />
          </Link>
        </>
      )}

      <p className="av-row" style={{ marginTop: '1.6rem', justifyContent: 'center' }}>
        <button type="button" className="av-chip" onClick={onPlayIntro}>
          <Play size={16} aria-hidden="true" />
          {COPY.intro.open}
        </button>
        <button type="button" className="av-chip" onClick={onReplayGuide}>
          {T.guide}
        </button>
      </p>

      {openTopic && <TopicSheet topic={openTopic} onClose={closeTopic} />}
    </div>
  )
}

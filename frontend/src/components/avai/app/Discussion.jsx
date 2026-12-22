/**
 * The அவை in session: convene a discussion (POST /avai/discuss) and read its
 * transcript.
 *
 * நக்கீரர் puts the topic to the pulavars; each answers from their own poems,
 * they answer each other over the rounds, and he sums up citing only verses
 * already cited. A turn the validator or the முப்பால் harness set aside stays
 * in the transcript, dimmed, with its reason: the reader sees what was not
 * accepted, not a cleaned-up story.
 */
import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { BookMarked, MessageCircle, Play, RotateCcw } from 'lucide-react'
import Markdown from '../../ui/Markdown'
import { discussAvai } from '../../../services/avaiService'
import {
  COPY,
  COUNCIL,
  CONVENER_ID,
  DISCUSSANT_IDS,
  REJECTION_LABELS,
  STAGE_LABELS,
  TOPIC_GROUPS,
  councilMember,
} from '../../../data/avaiCouncil'
import { recordDiscussion } from '../../../data/avaiJournal'
import { Composer, Emblem, VerseChips } from './parts'
import OlaiSuvadi from './OlaiSuvadi'
import MandapamStage from './mandapam/MandapamStage'

const T = COPY.discuss

/** A quiet close-up of the அவை மண்டபம் in its Agam lighting, blurred behind the council. */
function DiscussBackdrop() {
  return (
    <div className="av-discuss-bg" aria-hidden="true">
      <MandapamStage
        mode="agam"
        framing="closeup"
        view="closeup"
        still
        decorative
        className="av-discuss-scene"
      />
    </div>
  )
}

function turnText(turn) {
  return turn?.answer?.answer_text_ta || turn?.answer?.answer_text || turn?.answer?.abstention_message_ta || ''
}

function Turn({ turn }) {
  const member = councilMember(turn.pulavar)
  const isSummary = turn.stage === 'summary'
  const setAside = !turn.accepted
  return (
    <div className="av-msg" data-from="poet">
      <Emblem id={turn.pulavar} muted={setAside} />
      <div
        className="av-bubble"
        data-muted={setAside ? 'true' : undefined}
        data-summary={isSummary && !setAside ? 'true' : undefined}
      >
        <div className="av-bubble-head">
          <span className="av-bubble-name">{member.name}</span>
          {turn.responds_to && <span className="av-small">{T.respondsTo(councilMember(turn.responds_to).name)}</span>}
          {setAside && (
            <span className="av-small">
              {T.setAside} · {REJECTION_LABELS[turn.rejection] || REJECTION_LABELS.abstained}
            </span>
          )}
        </div>
        <Markdown text={turnText(turn)} />
        <VerseChips ids={turn.cited_verse_ids || []} />
      </div>
    </div>
  )
}

/** The whole transcript, grouped into stages and rounds. Shared with the record view. */
export function DiscussionTranscript({ discussion }) {
  const blocks = useMemo(() => {
    const out = []
    let lastKey = ''
    for (const turn of discussion?.turns || []) {
      const key = `${turn.stage}:${turn.round}`
      if (key !== lastKey) {
        out.push({ heading: turn.stage === 'opening' ? STAGE_LABELS.opening : `${STAGE_LABELS.challenge} · ${T.round(turn.round)}`, turns: [] })
        lastKey = key
      }
      out[out.length - 1].turns.push(turn)
    }
    if (discussion?.summary) out.push({ heading: STAGE_LABELS.summary, turns: [discussion.summary] })
    return out
  }, [discussion])

  if (!discussion) return null
  return (
    <div className="av-thread" lang="ta">
      {blocks.map((block, i) => (
        <section key={`${block.heading}-${i}`} className="av-thread" aria-label={block.heading}>
          <h3 className="av-stage">{block.heading}</h3>
          {block.turns.map((turn, j) => (
            <Turn key={`${turn.pulavar}-${turn.round}-${j}`} turn={turn} />
          ))}
        </section>
      ))}
      {discussion.is_abstained && <p className="av-notice">{T.allSilent}</p>}
      {discussion.cited_verse_ids?.length > 0 && (
        <div className="av-card">
          <h3 className="av-h2" style={{ marginTop: 0 }}>
            {T.citedAll}
          </h3>
          <VerseChips ids={discussion.cited_verse_ids} limit={30} />
        </div>
      )}
    </div>
  )
}

export default function DiscussView({ onJournalChange, onPlayIntro }) {
  const [params, setParams] = useSearchParams()
  const [topic, setTopic] = useState(() => params.get('topic') || '')
  const [rounds, setRounds] = useState(2)
  const [members, setMembers] = useState(DISCUSSANT_IDS)
  const [phase, setPhase] = useState('form') // form | convening | done | error
  const [errorKind, setErrorKind] = useState(null)
  const [result, setResult] = useState(null)
  const [entry, setEntry] = useState(null)
  // The call can take minutes; a reader may leave meanwhile. The result is
  // still saved to the journal, but no state is set on an unmounted view.
  const mounted = useRef(true)
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  useEffect(() => {
    if (params.get('topic')) setParams({}, { replace: true })
  }, [params, setParams])

  const toggle = (id) =>
    setMembers((cur) => (cur.includes(id) ? cur.filter((m) => m !== id) : DISCUSSANT_IDS.filter((m) => cur.includes(m) || m === id)))

  const convene = async (text) => {
    const clean = (text || topic).trim()
    if (!clean || members.length < 2) return
    setTopic(clean)
    setPhase('convening')
    const { data, status } = await discussAvai({ topic: clean, rounds, participants: members })
    // A helpline reply is never kept as a record or drawn as a palm leaf.
    const entry = data?.discussion && !data.care_notice ? recordDiscussion(localStorage, { topic: clean, result: data }) : null
    if (entry) onJournalChange()
    if (!mounted.current) return
    if (!data?.discussion) {
      setErrorKind(status === 404 || status === 405 ? 'notOpen' : 'failed')
      setPhase('error')
      return
    }
    setResult({ ...data.discussion, careNotice: Boolean(data.care_notice) })
    setEntry(entry)
    setPhase('done')
  }

  const reset = () => {
    setPhase('form')
    setResult(null)
    setEntry(null)
    setTopic('')
  }

  const canStart = topic.trim().length > 0 && members.length >= 2

  if (phase === 'convening') {
    return (
      <div className="av-discuss">
        <DiscussBackdrop />
        <div className="av-scroll">
          <div className="av-column" lang="ta" style={{ textAlign: 'center' }} role="status">
            <div className="av-convening" aria-hidden="true">
              {[CONVENER_ID, ...members].map((id) => (
                <Emblem key={id} id={id} size="lg" />
              ))}
            </div>
            <h1 className="av-h1">{T.convening}</h1>
            <p className="av-lead">{topic}</p>
            <p className="av-small">{T.patience}</p>
          </div>
        </div>
      </div>
    )
  }

  if (phase === 'done' && result?.careNotice) {
    return (
      <div className="av-discuss">
        <div className="av-scroll">
          <div className="av-column" lang="ta" role="status">
            <Markdown text={turnText(result.summary)} />
            <button type="button" className="av-btn" data-variant="ghost" onClick={reset}>
              <RotateCcw size={18} aria-hidden="true" />
              {T.again}
            </button>
          </div>
        </div>
      </div>
    )
  }

  if (phase === 'done' && result) {
    return (
      <div className="av-discuss">
        <DiscussBackdrop />
        <div className="av-scroll">
          <div className="av-column" lang="ta">
            <p className="av-small" style={{ margin: 0 }}>
              {result.rounds} {T.rounds} · {(result.participants || []).length + 1} {T.members}
            </p>
            <h1 className="av-h1">{result.topic}</h1>
            <DiscussionTranscript discussion={result} />
            {entry && <OlaiSuvadi entry={entry} />}
            <p className="av-notice" style={{ marginTop: '1rem' }}>
              {T.saved}
            </p>
            <div className="av-row" style={{ marginTop: '0.6rem' }}>
              {entry && (
                <Link to={`/avai/records/${encodeURIComponent(entry.id)}`} className="av-btn">
                  <BookMarked size={18} aria-hidden="true" />
                  {T.openRecord}
                </Link>
              )}
              <button type="button" className="av-btn" data-variant="ghost" onClick={reset}>
                <RotateCcw size={18} aria-hidden="true" />
                {T.again}
              </button>
            </div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="av-discuss">
      <DiscussBackdrop />
      <div className="av-scroll">
        <div className="av-column" lang="ta">
          <h1 className="av-h1">{T.title}</h1>
          <p className="av-lead">{T.lead}</p>
          {onPlayIntro && (
            <p style={{ margin: '0 0 1rem' }}>
              <button type="button" className="av-chip" onClick={onPlayIntro}>
                <Play size={16} aria-hidden="true" />
                {COPY.intro.open}
              </button>
            </p>
          )}

          {phase === 'error' && (
            <div className="av-notice" data-tone={errorKind === 'notOpen' ? undefined : 'error'} role="alert" style={{ marginBottom: '1rem' }}>
              <p style={{ margin: 0 }}>{T[errorKind] || T.failed}</p>
              {errorKind === 'notOpen' && (
                <Link to="/avai/ask" className="av-chip" style={{ marginTop: '0.5rem' }}>
                  <MessageCircle size={16} aria-hidden="true" />
                  {COPY.homeView.askOne}
                </Link>
              )}
            </div>
          )}

          <h2 className="av-h2" style={{ marginTop: 0 }}>
            {T.members}
          </h2>
          <div className="av-poets" role="group" aria-label={T.members}>
            <span className="av-poet" aria-current="true">
              <Emblem id={CONVENER_ID} size="lg" />
              <span className="av-poet-name">{COUNCIL[CONVENER_ID].name}</span>
              <span className="av-poet-role">{COUNCIL[CONVENER_ID].role}</span>
            </span>
            {DISCUSSANT_IDS.map((id) => (
              <button key={id} type="button" className="av-poet" aria-pressed={members.includes(id)} onClick={() => toggle(id)}>
                <Emblem id={id} size="lg" muted={!members.includes(id)} />
                <span className="av-poet-name">{COUNCIL[id].name}</span>
                <span className="av-poet-role">{COUNCIL[id].role}</span>
              </button>
            ))}
          </div>
          {members.length < 2 && <p className="av-small">{T.membersHint}</p>}

          <h2 className="av-h2">{T.rounds}</h2>
          <div className="av-chips" role="group" aria-label={T.rounds}>
            {[1, 2, 3].map((n) => (
              <button key={n} type="button" className="av-chip" aria-pressed={rounds === n} onClick={() => setRounds(n)}>
                {n} · {T.roundsHint[n - 1]}
              </button>
            ))}
          </div>

          <h2 className="av-h2">{COPY.homeView.topics}</h2>
          {TOPIC_GROUPS.map((g) => g.topics[0]).map((t) => (
            <button key={t.text} type="button" className="av-topic" aria-pressed={topic === t.text} onClick={() => setTopic(t.text)}>
              {t.text}
            </button>
          ))}
        </div>
      </div>
      <Composer
        value={topic}
        onChange={setTopic}
        onSubmit={convene}
        placeholder={T.placeholder}
        sendLabel={T.start}
        disabled={!canStart}
        autoFocus={Boolean(topic)}
      />
    </div>
  )
}

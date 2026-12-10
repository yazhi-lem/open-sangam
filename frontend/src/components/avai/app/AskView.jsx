/**
 * AskView — one question, one poet, an answer with its verses.
 *
 * Posts to POST /avai/ask with `pulavar=<id>` through `askAvaiAgent`, so the
 * request runs on that poet's runner. The thread and its session id are kept
 * per poet on this device, and each answered turn is added to the journal so
 * it shows under பதிவுகள் (the server keeps the durable record).
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { BookMarked, RotateCcw } from 'lucide-react'
import Markdown from '../../ui/Markdown'
import { askAvaiAgent } from '../../../services/avaiService'
import { COPY, COUNCIL, COUNCIL_IDS, TOPIC_GROUPS, councilMember } from '../../../data/avaiCouncil'
import { recordAskTurn } from '../../../data/avaiJournal'
import MuppalVerdict from '../MuppalVerdict'
import { muppalSummary } from '../muppalGates'
import { Composer, Emblem, Typing, VerseChips } from './parts'

const T = COPY.ask
const THREAD_KEY = 'open_sangam_avai_app_thread:'

function loadThread(poet) {
  try {
    const parsed = JSON.parse(localStorage.getItem(THREAD_KEY + poet) || 'null')
    if (parsed && Array.isArray(parsed.messages)) return parsed
  } catch {
    // fall through to an empty thread
  }
  return { sessionId: null, messages: [] }
}

function saveThread(poet, thread) {
  try {
    localStorage.setItem(THREAD_KEY + poet, JSON.stringify({ ...thread, messages: thread.messages.slice(-40) }))
  } catch {
    // storage full or blocked: the thread still works for this visit
  }
}

let seq = 0
const nextId = () => `m${Date.now().toString(36)}${(seq += 1)}`

function PoetChooser() {
  return (
    <div className="av-scroll">
      <div className="av-column" lang="ta">
        <h1 className="av-h1">{T.title}</h1>
        <p className="av-lead">{T.choose}</p>
        {COUNCIL_IDS.map((id) => (
          <Link key={id} to={`/avai/ask/${id}`} className="av-choice">
            <Emblem id={id} />
            <span>
              <span className="av-choice-title">{COUNCIL[id].name}</span>
              <span className="av-choice-body">{COUNCIL[id].role}</span>
            </span>
          </Link>
        ))}
      </div>
    </div>
  )
}

function Thread({ poet, onJournalChange }) {
  const navigate = useNavigate()
  const [params, setParams] = useSearchParams()
  const [thread, setThread] = useState(() => loadThread(poet))
  const [draft, setDraft] = useState(() => params.get('q') || '')
  const [busy, setBusy] = useState(false)
  const endRef = useRef(null)
  const member = councilMember(poet)
  const starters = TOPIC_GROUPS.flatMap((g) => g.topics).filter((t) => t.poet === poet).slice(0, 3)

  // Drop ?q= once it is in the box, so a reload does not refill it.
  useEffect(() => {
    if (params.get('q')) setParams({}, { replace: true })
  }, [params, setParams])

  useEffect(() => {
    endRef.current?.scrollIntoView({ block: 'end' })
  }, [thread.messages.length, busy])

  const update = useCallback(
    (next) => {
      setThread(next)
      saveThread(poet, next)
    },
    [poet],
  )

  const send = async (text) => {
    const userMsg = { id: nextId(), from: 'user', text }
    const withUser = { ...thread, messages: [...thread.messages, userMsg] }
    update(withUser)
    setDraft('')
    setBusy(true)
    const response = await askAvaiAgent({ pulavar: poet, message: text, sessionId: thread.sessionId })
    setBusy(false)
    const reply = {
      id: nextId(),
      from: 'poet',
      pulavar: response.pulavar || poet,
      text: response.isFallback ? T.offline : response.response_text,
      citations: (response.citations || []).map((c) => c.verse_id).filter(Boolean),
      abstained: Boolean(response.is_abstained),
      fallback: Boolean(response.isFallback),
      // Only the gate states are kept, never the harness `evidence`: the thread
      // is written to localStorage on every turn.
      verdict: muppalSummary(response),
    }
    const sessionId = response.isFallback ? withUser.sessionId : response.session_id || withUser.sessionId
    update({ sessionId, messages: [...withUser.messages, reply] })
    if (recordAskTurn(localStorage, { sessionId, poet, question: text, response })) onJournalChange()
  }

  const hasRecord = thread.sessionId && thread.messages.some((m) => m.from === 'poet' && !m.fallback)

  return (
    <>
      <div className="av-scroll">
        <div className="av-column" lang="ta">
          <div className="av-poets" role="list" style={{ marginBottom: '0.6rem' }}>
            {COUNCIL_IDS.map((id) => (
              <Link
                key={id}
                to={`/avai/ask/${id}`}
                className="av-poet"
                role="listitem"
                aria-current={id === poet ? 'true' : undefined}
              >
                <Emblem id={id} />
                <span className="av-poet-name">{COUNCIL[id].name}</span>
              </Link>
            ))}
          </div>

          {thread.messages.length === 0 && (
            <div className="av-card" style={{ textAlign: 'center' }}>
              <Emblem id={poet} size="lg" />
              <h1 className="av-h2" style={{ marginTop: '0.6rem' }}>
                {member.name}
              </h1>
              <p className="av-small" style={{ margin: 0 }}>
                {member.role}
              </p>
              <p className="av-lead" style={{ marginTop: '0.6rem' }}>
                {T.empty(member.name)}
              </p>
              {starters.length > 0 && (
                <>
                  <p className="av-small">{T.tryThese}</p>
                  {starters.map((s) => (
                    <button key={s.text} type="button" className="av-topic" onClick={() => setDraft(s.text)}>
                      {s.text}
                    </button>
                  ))}
                </>
              )}
            </div>
          )}

          <div className="av-thread" aria-live="polite">
            {thread.messages.map((m) =>
              m.from === 'user' ? (
                <div key={m.id} className="av-msg" data-from="user">
                  <div className="av-bubble">{m.text}</div>
                </div>
              ) : (
                <div key={m.id} className="av-msg" data-from="poet">
                  <Emblem id={m.pulavar} muted={m.fallback} />
                  <div className="av-bubble" data-muted={m.fallback || m.abstained ? 'true' : undefined}>
                    <div className="av-bubble-head">
                      <span className="av-bubble-name">{councilMember(m.pulavar).name}</span>
                      {m.abstained && <span className="av-small">{T.abstained}</span>}
                    </div>
                    <Markdown text={m.text} />
                    <MuppalVerdict verdict={m.verdict} />
                    <VerseChips ids={m.citations} />
                  </div>
                </div>
              ),
            )}
            {busy && (
              <div className="av-msg" data-from="poet">
                <Emblem id={poet} />
                <div className="av-bubble">
                  <span className="av-small">{T.thinking(member.name)}</span> <Typing />
                </div>
              </div>
            )}
          </div>

          {thread.messages.length > 0 && !busy && (
            <div className="av-row" style={{ marginTop: '1rem' }}>
              {hasRecord && (
                <Link to={`/avai/records/${encodeURIComponent(thread.sessionId)}`} className="av-chip">
                  <BookMarked size={16} aria-hidden="true" />
                  {T.toRecord}
                </Link>
              )}
              <button
                type="button"
                className="av-chip"
                onClick={() => {
                  update({ sessionId: null, messages: [] })
                  navigate(`/avai/ask/${poet}`, { replace: true })
                }}
              >
                <RotateCcw size={16} aria-hidden="true" />
                {T.newThread}
              </button>
            </div>
          )}
          <div ref={endRef} />
        </div>
      </div>
      <Composer
        value={draft}
        onChange={setDraft}
        onSubmit={send}
        placeholder={T.placeholder}
        sendLabel={T.send}
        disabled={busy}
        autoFocus={Boolean(draft)}
      />
    </>
  )
}

export default function AskView({ onJournalChange }) {
  const { poetId } = useParams()
  if (!poetId || !COUNCIL[poetId]) return <PoetChooser />
  // key: a fresh thread state for each poet
  return <Thread key={poetId} poet={poetId} onJournalChange={onJournalChange} />
}

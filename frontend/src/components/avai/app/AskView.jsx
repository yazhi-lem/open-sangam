/**
 * AskView — the chat-first surface of சங்க அவை (`/avai`, `/avai/ask`,
 * `/avai/ask/:poetId`).
 *
 * The chat is a close-up of one bubble (BubbleRoom.jsx). Empty, the text box sits
 * in the middle of it; once talk begins, the box settles at the bottom. The அகம்
 * bubble floats inside and leads to a second room with its own thread. Targets:
 *   - `avai` (default): sends `pulavar: null` so the backend routes the
 *     question to whichever Sangam poet best answers it, and displays the
 *     responding poet on each turn.
 *   - `<poetId>`: posts to POST /avai/ask with `pulavar=<id>` so that poet's
 *     runner answers directly.
 *
 * Each target keeps one thread and session id per room on this device, and every
 * answered turn is added to the journal so it shows under பதிவுகள்.
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import { BookMarked, RotateCcw } from 'lucide-react'
import Markdown from '../../ui/Markdown'
import { askAvaiAgent } from '../../../services/avaiService'
import { COPY, COUNCIL, COUNCIL_IDS, TOPIC_GROUPS, councilMember } from '../../../data/avaiCouncil'
import { topicGroupForMode } from '../../../data/avaiMode'
import { recordAskTurn } from '../../../data/avaiJournal'
import { useAvaiMode } from '../../../hooks/useAvaiMode'
import { muppalSummary } from '../muppalGates'
import { AgamBubble, BubbleSky } from './BubbleRoom'
import './bubble-chat.css'
import { AvaiMark, Composer, Emblem, MuppalVerdict, Typing, VerseChips } from './parts'

const T = COPY.ask
const ASSEMBLY_TARGET = 'avai'
const THREAD_KEY = 'open_sangam_avai_app_thread:'

/** புறம் keeps the original key, so threads saved before the rooms parted stay there. */
const threadKey = (target, room) => `${THREAD_KEY}${target}${room === 'agam' ? ':agam' : ''}`

function loadThread(target, room) {
  try {
    const parsed = JSON.parse(localStorage.getItem(threadKey(target, room)) || 'null')
    if (parsed && Array.isArray(parsed.messages)) return parsed
  } catch {
    // fall through to an empty thread
  }
  return { sessionId: null, messages: [] }
}

function saveThread(target, room, thread) {
  try {
    localStorage.setItem(threadKey(target, room), JSON.stringify({ ...thread, messages: thread.messages.slice(-40) }))
  } catch {
    // storage full or blocked: the thread still works for this visit
  }
}

let seq = 0
const nextId = () => `m${Date.now().toString(36)}${(seq += 1)}`

function ChatPicker({ target, withBubble }) {
  return (
    <div className="av-chat-bar" lang="ta">
      <div className="av-chat-pills" role="navigation" aria-label={COPY.homeView.council}>
        <Link
          to="/avai"
          className="av-chat-pill"
          aria-current={target === ASSEMBLY_TARGET ? 'page' : undefined}
        >
          <span className="av-chat-pill-mark" aria-hidden="true">
            <AvaiMark width={16} />
          </span>
          <span>{COPY.appShort}</span>
        </Link>
        {COUNCIL_IDS.map((id) => (
          <Link
            key={id}
            to={`/avai/ask/${id}`}
            className="av-chat-pill"
            aria-current={target === id ? 'page' : undefined}
          >
            <Emblem id={id} size="sm" />
            <span>{COUNCIL[id].name}</span>
          </Link>
        ))}
      </div>
      {withBubble && <AgamBubble size="sm" />}
    </div>
  )
}

function ChatThread({ target, onJournalChange }) {
  const navigate = useNavigate()
  const { mode } = useAvaiMode()
  const [params, setParams] = useSearchParams()
  const [threads, setThreads] = useState(() => ({ puram: loadThread(target, 'puram'), agam: loadThread(target, 'agam') }))
  const [draft, setDraft] = useState(() => params.get('q') || '')
  const [waiting, setWaiting] = useState({ puram: false, agam: false })
  const thread = threads[mode]
  const busy = waiting[mode]
  const isEmpty = thread.messages.length === 0
  const [pickedGroup, setPickedGroup] = useState(null)
  const endRef = useRef(null)
  const mounted = useRef(true)

  const isAssembly = target === ASSEMBLY_TARGET
  const member = councilMember(target)
  const groupId = pickedGroup && pickedGroup.mode === mode ? pickedGroup.id : topicGroupForMode(mode, TOPIC_GROUPS)
  const activeGroup = TOPIC_GROUPS.find((g) => g.id === groupId) || TOPIC_GROUPS[0]
  const starters = isAssembly
    ? activeGroup.topics.slice(0, 3)
    : TOPIC_GROUPS.flatMap((g) => g.topics)
        .filter((t) => t.poet === target)
        .slice(0, 3)

  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])

  // Drop ?q= once it is in the box, so a reload does not refill it.
  useEffect(() => {
    if (params.get('q')) setParams({}, { replace: true })
  }, [params, setParams])

  useEffect(() => {
    if (thread.messages.length > 0 || busy) {
      endRef.current?.scrollIntoView({ block: 'end' })
    }
  }, [mode, thread.messages.length, busy])

  const update = useCallback(
    (room, next) => {
      setThreads((all) => ({ ...all, [room]: next }))
      saveThread(target, room, next)
    },
    [target],
  )

  const send = async (text) => {
    const clean = text.trim()
    if (!clean || busy) return
    const room = mode // the answer returns to this room even if the reader has left it
    const userMsg = { id: nextId(), from: 'user', text: clean }
    const withUser = { ...thread, messages: [...thread.messages, userMsg] }
    update(room, withUser)
    setDraft('')
    setWaiting((w) => ({ ...w, [room]: true }))
    const response = await askAvaiAgent({
      pulavar: isAssembly ? null : target,
      message: clean,
      sessionFocus: room,
      sessionId: thread.sessionId,
    })
    const answeredBy = response.pulavar || (isAssembly ? ASSEMBLY_TARGET : target)
    const reply = {
      id: nextId(),
      from: 'poet',
      pulavar: answeredBy,
      text: response.isFallback ? T.offline : response.response_text,
      citations: (response.citations || []).map((c) => c.verse_id).filter(Boolean),
      abstained: Boolean(response.is_abstained),
      fallback: Boolean(response.isFallback),
      // Only the gate states are kept, never the harness `evidence`: the thread
      // is written to localStorage on every turn.
      verdict: muppalSummary(response),
    }
    const sessionId = response.isFallback ? withUser.sessionId : response.session_id || withUser.sessionId
    const nextThread = { sessionId, messages: [...withUser.messages, reply] }
    saveThread(target, room, nextThread)
    // A helpline reply is never kept as a research record.
    if (!response.care_notice && recordAskTurn(localStorage, { sessionId, poet: answeredBy, question: clean, response })) {
      onJournalChange()
    }
    if (!mounted.current) return
    setWaiting((w) => ({ ...w, [room]: false }))
    setThreads((all) => ({ ...all, [room]: nextThread }))
  }

  const hasRecord = thread.sessionId && thread.messages.some((m) => m.from === 'poet' && !m.fallback)

  const composer = (
    <Composer
      value={draft}
      onChange={setDraft}
      onSubmit={send}
      placeholder={T.placeholder}
      sendLabel={T.send}
      disabled={busy}
      autoFocus={Boolean(draft) || busy}
    />
  )

  return (
    <div className="av-chat">
      <BubbleSky />
      <ChatPicker target={target} withBubble={!isEmpty} />

      <div className="av-scroll">
        <div className="av-column av-chat-column" lang="ta">
          {isEmpty ? (
            <section className="av-chat-welcome" aria-labelledby="av-chat-heading">
              <AgamBubble size="lg" />
              <h1 id="av-chat-heading" className="av-h1 av-chat-heading">
                {isAssembly ? COPY.homeView.greeting : member.name}
              </h1>
              <p className="av-lead av-chat-sub">
                {isAssembly ? COPY.homeView.lead : `${member.role} · ${T.empty(member.name)}`}
              </p>
              {composer}

              {isAssembly && (
                <div className="av-group-tabs av-chat-groups" role="group" aria-label={COPY.homeView.topics}>
                  {TOPIC_GROUPS.map((g) => (
                    <button
                      key={g.id}
                      type="button"
                      className="av-chip"
                      aria-pressed={g.id === groupId}
                      onClick={() => setPickedGroup({ mode, id: g.id })}
                    >
                      {g.title}
                    </button>
                  ))}
                </div>
              )}

              {starters.length > 0 && (
                <div className="av-chat-prompts" role="group" aria-label={T.tryThese}>
                  {starters.map((s) => (
                    <button
                      key={s.text}
                      type="button"
                      className="av-prompt-chip"
                      disabled={busy}
                      onClick={() => send(s.text)}
                    >
                      <Emblem id={s.poet} size="sm" />
                      <span className="av-prompt-text">{s.text}</span>
                    </button>
                  ))}
                </div>
              )}
            </section>
          ) : (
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
                  <Emblem id={target} />
                  <div className="av-bubble">
                    <span className="av-small">{T.thinking(member.name)}</span> <Typing />
                  </div>
                </div>
              )}
            </div>
          )}

          {!isEmpty && !busy && (
            <div className="av-row av-chat-actions">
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
                  update(mode, { sessionId: null, messages: [] })
                  navigate(isAssembly ? '/avai' : `/avai/ask/${target}`, { replace: true })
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

      {!isEmpty && composer}
    </div>
  )
}

export default function AskView({ onJournalChange }) {
  const { poetId } = useParams()
  const target = poetId && COUNCIL[poetId] ? poetId : ASSEMBLY_TARGET
  // key: a fresh thread state for each target (avai or a single poet)
  return <ChatThread key={target} target={target} onJournalChange={onJournalChange} />
}

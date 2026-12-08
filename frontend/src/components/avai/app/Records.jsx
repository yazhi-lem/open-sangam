/**
 * ஆய்வுப் பதிவுகள் — the reader's research records.
 *
 * The list is the journal on this device (data/avaiJournal.js). Opening an
 * ask session loads its durable record from GET /avai/records/{session_id}
 * (open-sangam#180): citable id, "cite as", cited verses, exports and notes.
 * When the server has no record (an older backend, or no database in the
 * deploy) the device copy is shown and says so. A discussion has no server
 * record yet, so it exports from the device copy.
 */
import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { ArrowLeft, Check, Copy, Download, Trash2 } from 'lucide-react'
import Markdown from '../../ui/Markdown'
import { annotateAvaiRecord, avaiRecordExportUrl, fetchAvaiRecord } from '../../../services/avaiService'
import { COPY, COUNCIL, STAGE_LABELS, councilMember, formatDate, verseLabel } from '../../../data/avaiCouncil'
import { entryToMarkdown, entryVerseIds, getEntry, removeEntry } from '../../../data/avaiJournal'
import { DiscussionTranscript } from './Discussion'
import { Emblem, VerseChips } from './parts'
import RecordCard from './RecordCard'

const T = COPY.records
const NAMES = Object.fromEntries(Object.values(COUNCIL).map((m) => [m.id, m.name]))

export function RecordsList({ entries }) {
  return (
    <div className="av-column" lang="ta">
      <h1 className="av-h1">{T.title}</h1>
      <p className="av-lead">{T.lead}</p>
      {entries.length === 0 ? (
        <p className="av-notice">{T.empty}</p>
      ) : (
        entries.map((entry) => <RecordCard key={entry.id} entry={entry} />)
      )}
      <p className="av-small" style={{ marginTop: '1rem' }}>
        {T.local}
      </p>
    </div>
  )
}

function downloadText(filename, text, type) {
  const url = URL.createObjectURL(new Blob([text], { type }))
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function LocalExports({ entry }) {
  const md = () =>
    entryToMarkdown(entry, {
      names: NAMES,
      stages: STAGE_LABELS,
      labels: { cited: COPY.ask.cited, question: T.question },
    })
  return (
    <div className="av-row">
      <span className="av-small">{T.download}:</span>
      <button type="button" className="av-chip" onClick={() => downloadText(`${entry.id}.md`, md(), 'text/markdown')}>
        <Download size={16} aria-hidden="true" />
        {T.formats.markdown}
      </button>
      <button
        type="button"
        className="av-chip"
        onClick={() => downloadText(`${entry.id}.json`, JSON.stringify(entry, null, 2), 'application/json')}
      >
        <Download size={16} aria-hidden="true" />
        {T.formats.json}
      </button>
    </div>
  )
}

function CopyLine({ text }) {
  const [copied, setCopied] = useState(false)
  return (
    <button
      type="button"
      className="av-chip"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text)
          setCopied(true)
          setTimeout(() => setCopied(false), 1800)
        } catch {
          setCopied(false)
        }
      }}
    >
      {copied ? <Check size={16} aria-hidden="true" /> : <Copy size={16} aria-hidden="true" />}
      {copied ? T.copied : T.copy}
    </button>
  )
}

function AskTurns({ turns }) {
  return (
    <div className="av-thread">
      {turns.map((turn, i) => (
        <div key={i} className="av-thread" style={{ gap: '0.5rem' }}>
          <div className="av-msg" data-from="user">
            <div className="av-bubble">{turn.question}</div>
          </div>
          <div className="av-msg" data-from="poet">
            <Emblem id={turn.pulavar} muted={turn.is_abstained || turn.abstained} />
            <div className="av-bubble" data-muted={turn.is_abstained || turn.abstained ? 'true' : undefined}>
              <div className="av-bubble-head">
                <span className="av-bubble-name">{councilMember(turn.pulavar).name}</span>
              </div>
              <Markdown text={turn.answer} />
              <VerseChips ids={(turn.citations || []).map((c) => c.verse_id).filter(Boolean)} />
            </div>
          </div>
        </div>
      ))}
    </div>
  )
}

function Notes({ sessionId, record, onAdded }) {
  const [note, setNote] = useState('')
  const [author, setAuthor] = useState('')
  const [verseId, setVerseId] = useState('')
  const [state, setState] = useState('idle')
  const verses = (record.cited_verses || []).map((v) => v.verse_id)

  const submit = async (e) => {
    e.preventDefault()
    if (!note.trim()) return
    setState('saving')
    const { data } = await annotateAvaiRecord(sessionId, { note: note.trim(), author: author.trim(), verseId })
    if (data) {
      setNote('')
      setState('idle')
      onAdded(data)
    } else {
      setState('error')
    }
  }

  return (
    <section className="av-card" style={{ marginTop: '1rem' }}>
      <h2 className="av-h2" style={{ marginTop: 0 }}>
        {T.notes}
      </h2>
      {(record.annotations || []).length === 0 ? (
        <p className="av-small">{T.noNotes}</p>
      ) : (
        <ul style={{ listStyle: 'none', padding: 0, margin: '0 0 0.8rem' }}>
          {record.annotations.map((a) => (
            <li key={a.id} style={{ borderBottom: '1px solid var(--av-line)', padding: '0.4rem 0' }}>
              <span className="av-small">
                {a.author} · {formatDate(a.created_at)}
                {a.verse_id ? ` · ${verseLabel(a.verse_id)}` : ''}
              </span>
              <p style={{ margin: '0.2rem 0 0', whiteSpace: 'pre-wrap' }}>{a.note}</p>
            </li>
          ))}
        </ul>
      )}
      <form onSubmit={submit} style={{ display: 'grid', gap: '0.5rem' }}>
        <label className="av-sr" htmlFor="av-note">
          {T.notePlaceholder}
        </label>
        <textarea id="av-note" className="av-field" lang="ta" maxLength={4000} placeholder={T.notePlaceholder} value={note} onChange={(e) => setNote(e.target.value)} />
        <label className="av-sr" htmlFor="av-note-author">
          {T.noteAuthor}
        </label>
        <input id="av-note-author" className="av-field" lang="ta" placeholder={T.noteAuthor} value={author} onChange={(e) => setAuthor(e.target.value)} />
        {verses.length > 0 && (
          <>
            <label className="av-sr" htmlFor="av-note-verse">
              {T.noteVerse}
            </label>
            <select id="av-note-verse" className="av-field" value={verseId} onChange={(e) => setVerseId(e.target.value)}>
              <option value="">{T.noteVerse}</option>
              {verses.map((v) => (
                <option key={v} value={v}>
                  {verseLabel(v)}
                </option>
              ))}
            </select>
          </>
        )}
        {state === 'error' && (
          <p className="av-notice" data-tone="error" role="alert">
            {T.noteFailed}
          </p>
        )}
        <div>
          <button type="submit" className="av-btn" disabled={!note.trim() || state === 'saving'}>
            {T.addNote}
          </button>
        </div>
      </form>
    </section>
  )
}

export function RecordDetail({ onJournalChange }) {
  const { recordId } = useParams()
  const navigate = useNavigate()
  const local = getEntry(localStorage, recordId)
  const isDiscussion = local?.kind === 'discuss'
  const [server, setServer] = useState({ state: isDiscussion ? 'skip' : 'loading', record: null })

  useEffect(() => {
    if (isDiscussion) return undefined
    let live = true
    fetchAvaiRecord(recordId).then(({ data }) => {
      if (live) setServer({ state: data ? 'ok' : 'none', record: data })
    })
    return () => {
      live = false
    }
  }, [recordId, isDiscussion])

  const record = server.record
  const topic = record?.topic || local?.topic || ''
  const remove = () => {
    removeEntry(localStorage, recordId)
    onJournalChange()
    navigate('/avai/records')
  }

  return (
    <div className="av-column" lang="ta">
      <Link to="/avai/records" className="av-chip" style={{ marginBottom: '0.8rem' }}>
        <ArrowLeft size={16} aria-hidden="true" />
        {T.back}
      </Link>

      {server.state === 'loading' && <p className="av-small">…</p>}

      {server.state !== 'loading' && !local && !record && <p className="av-notice">{T.notFound}</p>}

      {(local || record) && (
        <>
          <p className="av-small" style={{ margin: 0 }}>
            {isDiscussion ? T.kindDiscuss : T.kindAsk} · {formatDate(record?.updated_at || local?.updatedAt)}
            {record?.record_id && (
              <>
                {' · '}
                {/* The id is what a citation quotes, so it stays Latin in
                    monospace (docs/LANGUAGE_POLICY.md rule 3); the hidden label
                    keeps it announceable. */}
                <code className="av-id">
                  <span className="av-sr">{T.recordId} </span>
                  {record.record_id}
                </code>
              </>
            )}
          </p>
          <h1 className="av-h1">{topic}</h1>

          {record?.cite_as && (
            <div className="av-card" style={{ marginBottom: '0.8rem' }}>
              <p className="av-small" style={{ margin: 0 }}>
                {T.citeAs}
              </p>
              <p style={{ margin: '0.2rem 0 0.5rem' }}>{record.cite_as}</p>
              <CopyLine text={record.cite_as} />
            </div>
          )}

          {record ? (
            <div className="av-row" style={{ marginBottom: '1rem' }}>
              <span className="av-small">{T.download}:</span>
              {['markdown', 'json', 'bibtex'].map((f) => (
                <a key={f} className="av-chip" href={avaiRecordExportUrl(recordId, f)} download>
                  <Download size={16} aria-hidden="true" />
                  {T.formats[f]}
                </a>
              ))}
            </div>
          ) : (
            <div style={{ marginBottom: '1rem' }}>
              {!isDiscussion && <p className="av-notice">{T.noServerCopy}</p>}
              <div style={{ marginTop: '0.6rem' }}>
                <LocalExports entry={local} />
              </div>
            </div>
          )}

          {isDiscussion ? (
            <DiscussionTranscript discussion={local.discussion} />
          ) : (
            <AskTurns turns={record?.turns || local?.turns || []} />
          )}

          {!isDiscussion && (
            <div className="av-card" style={{ marginTop: '1rem' }}>
              <h2 className="av-h2" style={{ marginTop: 0 }}>
                {COPY.discuss.citedAll}
              </h2>
              <VerseChips ids={record ? (record.cited_verses || []).map((v) => v.verse_id) : entryVerseIds(local)} limit={40} />
            </div>
          )}

          {record && (
            <Notes
              sessionId={recordId}
              record={record}
              onAdded={(a) => setServer((s) => ({ ...s, record: { ...s.record, annotations: [...(s.record.annotations || []), a] } }))}
            />
          )}

          {local && (
            <p style={{ marginTop: '1.4rem' }}>
              <button type="button" className="av-chip" onClick={remove}>
                <Trash2 size={16} aria-hidden="true" />
                {T.remove}
              </button>
            </p>
          )}
        </>
      )}
    </div>
  )
}

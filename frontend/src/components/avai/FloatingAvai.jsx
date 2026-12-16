import { useEffect, useId, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowUpRight, Quote, Send, Sparkles, X } from 'lucide-react'
import { askAvaiAgent } from '../../services/avaiService'
import { askLocalNakkirar } from '../../services/localNakkirar'
import { AVAI_ENABLED } from '../../config/features'
import { PULAVAR_AGENTS } from '../../data/pulavars'
import useAppStore from '../../store/useAppStore'
import LoadingSpinner from '../ui/LoadingSpinner'
import Markdown from '../ui/Markdown'

export default function FloatingAvai() {
  const language = useAppStore((s) => s.language)
  const L = (ta, en) => (language === 'ta' ? ta : en)
  const ta = language === 'ta' ? 'tamil' : ''
  const panelId = useId()

  const [open, setOpen] = useState(false)
  const [pulavarId, setPulavarId] = useState(PULAVAR_AGENTS[0]?.id || 'nakkirar')
  const [question, setQuestion] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const inputRef = useRef(null)
  const scrollRef = useRef(null)

  const activePulavar = PULAVAR_AGENTS.find((a) => a.id === pulavarId) || PULAVAR_AGENTS[0]
  const suggested = activePulavar?.suggestedPrompts || []

  useEffect(() => {
    if (!open) return
    inputRef.current?.focus()
    const onKeyDown = (event) => {
      if (event.key === 'Escape') setOpen(false)
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [open])

  useEffect(() => {
    if (!scrollRef.current) return
    scrollRef.current.scrollTop = scrollRef.current.scrollHeight
  }, [messages, loading])

  async function ask(event) {
    event.preventDefault()
    const text = question.trim()
    if (!text || loading) return

    setQuestion('')
    setError('')
    setLoading(true)
    setMessages((prev) => [...prev, { role: 'user', text }])

    const pulavar = activePulavar
    try {
      if (!AVAI_ENABLED) {
        const local = await askLocalNakkirar({ message: text, language })
        setMessages((prev) => [
          ...prev,
          {
            role: 'avai',
            pulavar,
            text: local.response_text,
            citations: local.citations || [],
            isLocal: true,
          },
        ])
        return
      }

      const response = await askAvaiAgent({
        message: text,
        pulavar: pulavar?.id || 'nakkirar',
        workflow: pulavar?.workflow || 'general',
      })
      const reply = response?.response_text || response?.answer || ''
      if (!reply || response?.isFallback) {
        const local = await askLocalNakkirar({ message: text, language })
        setMessages((prev) => [
          ...prev,
          {
            role: 'avai',
            pulavar,
            text: local.response_text,
            citations: local.citations || [],
            isLocal: true,
          },
        ])
      } else {
        setMessages((prev) => [
          ...prev,
          {
            role: 'avai',
            pulavar,
            text: reply,
            citations: response?.citations || [],
            isLocal: false,
          },
        ])
      }
    } catch (err) {
      try {
        const local = await askLocalNakkirar({ message: text, language })
        setMessages((prev) => [
          ...prev,
          {
            role: 'avai',
            pulavar,
            text: local.response_text,
            citations: local.citations || [],
            isLocal: true,
          },
        ])
      } catch {
        setError(err?.message || L('அவையை அணுக முடியவில்லை.', 'Could not reach Avai.'))
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="fixed bottom-4 right-4 z-40 sm:bottom-5 sm:right-5">
      {open && (
        <section
          id={panelId}
          aria-label={L('சங்க அவை', 'Sangam Avai')}
          className="mb-3 flex max-h-[min(75vh,600px)] w-[calc(100vw-2rem)] flex-col overflow-hidden rounded-2xl border border-line bg-surface shadow-2xl sm:w-[400px]"
        >
          {/* Header */}
          <div className="flex items-center justify-between gap-2 border-b border-line bg-surface-alt/70 px-4 py-3">
            <div className="flex items-center gap-2.5 min-w-0">
              <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-accent/15 text-base" aria-hidden="true">
                {activePulavar?.avatarEmoji || '✨'}
              </span>
              <div className="min-w-0">
                <p className={`truncate text-sm font-bold text-primary ${ta}`}>
                  {L('சங்க அவை', 'Sangam Avai')}
                </p>
                <p className={`truncate text-[11px] text-faint ${ta}`}>
                  {L(activePulavar?.nameTa || 'நக்கீரர்', activePulavar?.nameEn || 'Nakkirar')}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-1">
              {AVAI_ENABLED && (
                <Link
                  to={activePulavar?.id ? `/avai/${activePulavar.id}` : '/avai'}
                  onClick={() => setOpen(false)}
                  className="inline-flex h-8 items-center gap-1 rounded-lg px-2 text-xs font-medium text-muted hover:bg-surface hover:text-accent focus-ring"
                  title={L('முழு அவையைத் திறக்க', 'Open full Avai')}
                >
                  <span className={ta}>{L('முழு அவை', 'Full')}</span>
                  <ArrowUpRight size={13} aria-hidden="true" />
                </Link>
              )}
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="flex h-8 w-8 items-center justify-center rounded-lg text-muted hover:bg-surface hover:text-primary focus-ring"
                aria-label={L('அவையை மூடுக', 'Close Avai')}
              >
                <X size={16} aria-hidden="true" />
              </button>
            </div>
          </div>

          {/* Pulavar selector */}
          <div className="flex gap-1.5 overflow-x-auto border-b border-line/70 px-3 py-2">
            {PULAVAR_AGENTS.map((agent) => {
              const active = agent.id === activePulavar?.id
              return (
                <button
                  key={agent.id}
                  type="button"
                  aria-pressed={active}
                  onClick={() => setPulavarId(agent.id)}
                  className={`inline-flex shrink-0 items-center gap-1 rounded-full border px-2.5 py-1 text-xs transition-colors focus-ring ${
                    active
                      ? 'border-accent bg-accent/15 font-semibold text-accent'
                      : 'border-line text-muted hover:border-line-strong hover:text-primary'
                  }`}
                >
                  <span aria-hidden="true">{agent.avatarEmoji}</span>
                  <span className={ta}>{L(agent.nameTa, agent.nameEn)}</span>
                </button>
              )
            })}
          </div>

          {/* Messages / empty state */}
          <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto px-4 py-3">
            {messages.length === 0 ? (
              <div className="space-y-3">
                <p className={`text-xs leading-relaxed text-muted ${ta}`}>
                  {L(
                    'புலவர், பாடல், திணை, சொற்பொருள், சான்று — சங்க அவையில் கேளுங்கள்.',
                    'Ask the Sangam Avai about poets, poems, tiṇai, word meanings or evidence.'
                  )}
                </p>
                {suggested.length > 0 && (
                  <div className="flex flex-col gap-1.5">
                    {suggested.slice(0, 3).map((prompt) => (
                      <button
                        key={prompt.en}
                        type="button"
                        onClick={() => {
                          setQuestion(L(prompt.ta, prompt.en))
                          inputRef.current?.focus()
                        }}
                        className={`rounded-xl border border-line bg-surface-alt/40 px-3 py-2 text-left text-xs text-muted transition-colors hover:border-accent hover:text-accent focus-ring ${ta}`}
                      >
                        {L(prompt.ta, prompt.en)}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ) : (
              messages.map((msg, idx) =>
                msg.role === 'user' ? (
                  <div key={idx} className="flex justify-end">
                    <div className={`max-w-[85%] rounded-2xl rounded-br-sm bg-accent px-3.5 py-2 text-xs text-on-accent ${ta}`}>
                      {msg.text}
                    </div>
                  </div>
                ) : (
                  <div key={idx} className="rounded-xl border border-accent/25 bg-surface-alt/40 p-3">
                    <div className="mb-1.5 flex items-center gap-2 border-b border-line/60 pb-1.5">
                      <span className="text-sm" aria-hidden="true">{msg.pulavar?.avatarEmoji || '✨'}</span>
                      <span className={`text-xs font-bold text-primary ${ta}`}>
                        {L(msg.pulavar?.nameTa || 'சங்க அவை', msg.pulavar?.nameEn || 'Sangam Avai')}
                      </span>
                      <span className="ml-auto text-[10px] text-faint">
                        {msg.isLocal ? L('உள்ளூர் சான்று', 'Local corpus') : L('அவை', 'Avai')}
                      </span>
                    </div>
                    <Markdown text={msg.text} className="text-xs leading-relaxed" />
                    {msg.citations?.length > 0 && (
                      <div className="mt-2 border-t border-line/60 pt-1.5">
                        <p className="mb-1 flex items-center gap-1 text-[10px] font-semibold text-faint">
                          <Quote size={10} aria-hidden="true" /> {L('சான்றுகள்', 'Citations')}
                        </p>
                        <ul className="space-y-0.5 text-[11px] text-muted">
                          {msg.citations.slice(0, 4).map((cite, cIdx) => (
                            <li key={cIdx}>
                              {typeof cite === 'string' ? cite : cite.text || cite.verse || JSON.stringify(cite)}
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                )
              )
            )}
            {loading && (
              <div className="flex items-center gap-2 text-xs text-muted">
                <LoadingSpinner size="sm" />
                <span className={ta}>{L('அவை சிந்திக்கிறது...', 'Avai is thinking...')}</span>
              </div>
            )}
            {error && <p className="text-xs text-danger">{error}</p>}
          </div>

          {/* Input */}
          <form onSubmit={ask} className="flex items-center gap-2 border-t border-line bg-surface p-3">
            <input
              ref={inputRef}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder={L('அவையில் கேளுங்கள்...', 'Ask Avai...')}
              className={`min-h-[40px] flex-1 rounded-xl border border-line bg-surface-alt/60 px-3 text-xs text-primary placeholder:text-faint focus:border-accent focus:outline-none ${ta}`}
              aria-label={L('அவைக்கு கேள்வி', 'Ask Avai')}
            />
            <button
              type="submit"
              disabled={loading || !question.trim()}
              className="inline-flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-accent text-on-accent transition-colors hover:bg-accent-strong disabled:opacity-50 focus-ring"
              aria-label={L('கேள்', 'Ask')}
            >
              <Send size={15} aria-hidden="true" />
            </button>
          </form>
        </section>
      )}

      {/* Floating trigger */}
      <div className="flex justify-end">
        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          aria-expanded={open}
          aria-controls={panelId}
          className="inline-flex h-12 items-center gap-2 rounded-full bg-accent px-4 text-sm font-semibold text-on-accent shadow-lg shadow-accent/25 transition-transform hover:scale-[1.03] hover:bg-accent-strong active:scale-[0.98] focus-ring"
        >
          {open ? <X size={17} aria-hidden="true" /> : <Sparkles size={17} aria-hidden="true" />}
          <span className={ta}>{L('சங்க அவை', 'Avai')}</span>
        </button>
      </div>
    </div>
  )
}

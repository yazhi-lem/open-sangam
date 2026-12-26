/**
 * FloatingAvai — the floating சங்க அவை council: five specialist Pulavars in
 * one launcher that follows the reader across the app.
 *
 * The bubble shows the AVAI emblem from the brand kit
 * (`public/brand/avai/avai-mark-bronze.svg`): Bronze sits only on Ink, so the
 * disc behind it is near-ink (#0d0b09). The emblem is scaled uniformly
 * (object-contain), never stretched, recoloured or redrawn. The lavender
 * glow lives outside the disc as a shadow, so it cannot alter the artwork.
 *
 * Routing is the backend's, never a frontend guess:
 *   - picking a Pulavar sends `pulavar=<id>` to POST /avai/ask, so the request
 *     runs on that poet's ADK runner (agents/avai/api/app.py);
 *   - picking அவை sends no pulavar at all, so the backend classifies the
 *     message itself (`classify_message`) and answers as whichever specialist
 *     it routes to. The panel then reports the poet the backend actually used.
 * Both paths share `askAvaiAgent`, the same client and prompt contract the
 * /avai page uses, and keep one session id per council mode.
 */
import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import {
  ArrowUpRight,
  BookOpen,
  Check,
  Compass,
  Crown,
  Landmark,
  Palette,
  Quote,
  ScrollText,
  Send,
  Trash2,
  X,
} from 'lucide-react'
import { AVAI_MARK_BRONZE } from '../../data/avaiBrand'
import useAppStore from '../../store/useAppStore'
import LanguageText from '../ui/LanguageText'
import Markdown from '../ui/Markdown'
// One verse-link builder for the whole app (handles zero-padded corpus ids).
import { verseLink } from '../../data/avaiCouncil'
import { tamilNumeral } from '../../data/olaiSuvadi'
import { POEM_TA_NAME } from '../../data/poemNames'
import MuppalVerdict from './MuppalVerdict'
import { muppalSummary } from './muppalGates.js'
import useAvaiRoster from '../../hooks/useAvaiRoster'
import { rosterStateCopy } from '../../i18n/avaiRosterStrings'
import { ASSEMBLY_ID, assemblyEntry } from '../../data/pulavarRoster'
import {
  askAvaiAgent,
  clearSavedChat,
  getSavedChat,
  saveChat,
} from '../../services/avaiService'

const LOGO_SRC = AVAI_MARK_BRONZE
const NAKKIRAR_AVATAR = '/brand/avai/avatars/nakkirar.png'

/** Decorative carved-stone Sangam Mandapam backdrop behind the floating chamber. */
function MandapamBackdrop() {
  return (
    <div className="avai-mandapam-bg" aria-hidden="true">
      <svg viewBox="0 0 420 620" preserveAspectRatio="xMidYMin slice" className="avai-mandapam-arch">
        {/* Stepped lotus cornice and inner carved mandapam arch */}
        <path d="M0 44 H420 M0 52 H420" stroke="currentColor" strokeWidth="1" opacity="0.28" />
        <path
          d="M42 52 Q210 18 378 52"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.4"
          opacity="0.34"
        />
        <path
          d="M58 64 Q210 34 362 64"
          fill="none"
          stroke="currentColor"
          strokeWidth="0.9"
          opacity="0.22"
        />
        {/* Left & right fluted stone mandapam pillars with corbel capitals */}
        <g stroke="currentColor" fill="none" opacity="0.22">
          <rect x="10" y="52" width="24" height="568" strokeWidth="1" />
          <line x1="16" y1="68" x2="16" y2="600" strokeWidth="0.7" />
          <line x1="28" y1="68" x2="28" y2="600" strokeWidth="0.7" />
          <path d="M4 52 H40 L34 66 H10 Z" strokeWidth="1" />

          <rect x="386" y="52" width="24" height="568" strokeWidth="1" />
          <line x1="392" y1="68" x2="392" y2="600" strokeWidth="0.7" />
          <line x1="404" y1="68" x2="404" y2="600" strokeWidth="0.7" />
          <path d="M380 52 H416 L410 66 H386 Z" strokeWidth="1" />
        </g>
        {/* Subtle hanging brass sanctuary lamps */}
        <g stroke="currentColor" fill="currentColor" opacity="0.26">
          <line x1="88" y1="50" x2="88" y2="86" strokeWidth="0.8" />
          <path d="M81 86 Q88 94 95 86 Z" />
          <line x1="332" y1="50" x2="332" y2="86" strokeWidth="0.8" />
          <path d="M325 86 Q332 94 339 86 Z" />
        </g>
      </svg>
    </div>
  )
}

/** 32-bit pixel-art portrait avatar for a Pulavar, or the bronze AVAI emblem for the assembly. */
function PulavarPortrait({ agent, sizeClass = 'h-7 w-7', fallbackIcon: FallbackIcon = Landmark }) {
  const isAssembly = !agent || agent.id === ASSEMBLY_ID
  if (isAssembly) {
    return (
      <span className={`avai-mark-disc flex ${sizeClass} shrink-0 items-center justify-center overflow-hidden rounded-full`}>
        <img src={LOGO_SRC} alt="" draggable="false" className="h-[72%] w-[72%] object-contain" />
      </span>
    )
  }
  if (agent.imageUrl) {
    return (
      <span className={`avai-pixel-frame flex ${sizeClass} shrink-0 overflow-hidden rounded-lg`}>
        <img
          src={agent.imageUrl}
          alt=""
          draggable="false"
          className="avai-pixel-avatar h-full w-full object-cover"
        />
      </span>
    )
  }
  return (
    <span className={`avai-mark-disc flex ${sizeClass} shrink-0 items-center justify-center rounded-lg text-accent`}>
      <FallbackIcon size={14} aria-hidden="true" />
    </span>
  )
}

/** History lives beside the /avai page's, never on top of it. */
const STORE_SCOPE = 'float'

/**
 * The council roster is read from GET /avai/capabilities (useAvaiRoster), not
 * listed here: `assemblyEntry()` is the அவை mode and the poets arrive in the
 * order the backend serves them. Adding a poet in agents/avai/health.py adds a
 * card here with no JS edit.
 */

/**
 * Emblems are icons, so they cannot come from data. Keyed by poet id with a
 * neutral fallback: a poet the backend adds still gets a card.
 */
const EMBLEMS = {
  nakkirar: Crown,
  avvaiyar: BookOpen,
  kapilar: Compass,
  tholkappiyar: ScrollText,
  paranar: Palette,
  [ASSEMBLY_ID]: Landmark,
}

const DEFAULT_EMBLEM = Quote

/** Backend `routing_reason` codes (agents/avai/api/app.py) → readable labels. */
const ROUTE_LABELS = {
  explicit_pulavar_selected: { ta: 'நேரடித் தேர்வு', en: 'Direct selection' },
  explicit_workflow_selected: { ta: 'தேர்ந்த பணிப்பாதை', en: 'Chosen workflow' },
  greeting_or_meta: { ta: 'வாழ்த்து / தகவல்', en: 'Greeting or meta' },
  verse_search_intent: { ta: 'பாடல் தேடல்', en: 'Verse search' },
  imagery_intent: { ta: 'காட்சி உருவகம்', en: 'Imagery' },
  grammar_scenario_intent: { ta: 'இலக்கணம்', en: 'Grammar' },
  qa_commentary_intent: { ta: 'விளக்க உரை', en: 'Commentary' },
  default_convener: { ta: 'தலைமைப் புலவர்', en: 'Convener default' },
}

const COPY = {
  ta: {
    label: 'சங்க அவையுடன் உரையாடு',
    close: 'உரையாடலை மூடு',
    title: 'அவை – சங்க இலக்கிய AI',
    subtitle: 'ஐந்து புலவர்கள் • ஒரே அவை',
    fullPage: 'முழுப் பக்கத்தைத் திற',
    council: 'புலவரைத் தேர்ந்தெடுங்கள்',

    assemblyHint: 'அவை — வினாவுக்கு ஏற்ற புலவரை இயங்குதளம் தானே தேர்ந்தெடுக்கும்',
    placeholder: 'உங்கள் வினாவை எழுதுங்கள்…',
    send: 'வினவு',
    thinking: 'புலவர் சிந்திக்கிறார்…',
    offline: 'சங்க அவை இப்போது பதிலளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவுங்கள்.',
    newChat: 'புதிய உரையாடல்',
    answeredBy: 'விடையளித்தவர்',
    cited: 'சான்றுகள்',
    empty: 'இந்த அவையில் உங்கள் வினாவைத் தொடங்குங்கள்.',
    hint: 'Enter — வினவு · Shift + Enter — புதிய வரி',
    abstained: 'சான்று போதாததால் புலவர் விடை தவிர்த்தார்',
    locallyAnswered: 'உள்ளூர் நூலகச் சான்று',
    nakkirarBadge: 'நக்கீரரின் வரவேற்பு',
    nakkirarName: 'நக்கீரர் · அவைத் தலைவர்',
    welcomeHome: 'அவை மண்டபத்திற்கு வருக! சங்கப் புலவர் அவையில் உங்களை வரவேற்கிறேன்.',
    welcomeBook: 'நூலகப் பாடலை வாசிக்கும் உங்களை அவை மண்டபத்திற்கு வரவேற்கிறேன்.',
    welcomeWorld: 'ஐந்திணை உலகிலிருந்து வந்த உங்களை அவை மண்டபத்திற்கு வரவேற்கிறேன்.',
    welcomeArticles: 'ஆய்வுக் கட்டுரைகள் வழி வந்த உங்களை அவை மண்டபத்திற்கு வரவேற்கிறேன்.',
    briefAssembly: 'ஐந்து புலவர்களும் ஓரணியில் கூடியுள்ளோம். தொடங்கிடக் கீழுள்ள மூன்று ஓலைச் சுவடிகளில் ஒன்றைத் தொடுங்கள்.',
    briefPoet: 'இப்போது நீங்கள் தேர்ந்த புலவர் உங்களோடு உரையாடக் காத்திருக்கிறார். கீழுள்ள மூன்று ஓலைச் சுவடிகளில் ஒன்றைத் தொட்டுத் தொடங்குங்கள்.',
    suvadisTitle: 'தொடங்கிட மூன்று ஓலைச் சுவடிகள்',
  },
  en: {
    label: 'Chat with the Sangam Avai',
    close: 'Close the chat',
    title: 'Avai – Sangam Literary AI',
    subtitle: 'Five Pulavars • One Assembly',
    fullPage: 'Open the full page',
    council: 'Choose a Pulavar',

    assemblyHint: 'Assembly — the platform picks the poet your question needs',
    placeholder: 'Write your question…',
    send: 'Ask',
    thinking: 'The Pulavar is thinking…',
    offline: 'Sangam Avai could not answer just now. Please try again in a minute.',
    newChat: 'New conversation',
    answeredBy: 'Answered by',
    cited: 'Citations',
    empty: 'Start a question with this council.',
    hint: 'Enter — ask · Shift + Enter — new line',
    abstained: 'The Pulavar abstained — not enough evidence',
    locallyAnswered: 'Local corpus evidence',
    nakkirarBadge: 'Nakkirar’s Welcome',
    nakkirarName: 'Nakkirar · Assembly Convener',
    welcomeHome: 'Welcome to the Sangam Mandapam! I greet you on behalf of the council.',
    welcomeBook: 'Welcome to the Mandapam from the Sangam library.',
    welcomeWorld: 'Welcome to the Mandapam from the five-tiṇai world.',
    welcomeArticles: 'Welcome to the Mandapam from the research essays.',
    briefAssembly: 'All five Pulavars sit ready in counsel. Pick one of the three palm-leaf suvadis below to begin.',
    briefPoet: 'Your chosen Pulavar awaits your question. Pick one of the three palm-leaf suvadis below to begin.',
    suvadisTitle: 'Three palm-leaf suvadis to begin',
  },
}

let messageSeq = 0
function nextMessageId(prefix) {
  messageSeq += 1
  return `${prefix}_${messageSeq}`
}

function storageKey(agentId) {
  return `${STORE_SCOPE}:${agentId}`
}

/** One saved thread per council mode, read for whichever ids the roster names. */
function loadThreads(ids) {
  const loaded = {}
  for (const id of ids) {
    const saved = getSavedChat(storageKey(id))
    loaded[id] = Array.isArray(saved.messages) ? saved.messages : []
  }
  return loaded
}

export default function FloatingAvai() {
  const { pathname } = useLocation()
  const language = useAppStore((s) => s.language)
  const isTa = language === 'ta'
  const copy = isTa ? COPY.ta : COPY.en

  const { status: rosterStatus, poets } = useAvaiRoster()
  // Loading / offline / empty copy is shared with /avai and the research desk.
  const rosterState = rosterStateCopy(rosterStatus)

  /** Backend order, then the அவை mode. Never a literal list of ids. */
  const councilIds = useMemo(
    () => [...poets.map((poet) => poet.id), ASSEMBLY_ID],
    [poets],
  )

  const agentById = useMemo(
    () => Object.fromEntries([...poets, assemblyEntry()].map((agent) => [agent.id, agent])),
    [poets],
  )

  const [open, setOpen] = useState(false)
  const [activeId, setActiveId] = useState(ASSEMBLY_ID)
  const [liveThreads, setLiveThreads] = useState({})
  const [sessions, setSessions] = useState({})
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)

  const fabRef = useRef(null)
  const inputRef = useRef(null)
  const logRef = useRef(null)
  const cardRefs = useRef({})

  // Saved threads for the council the backend describes, with this session's
  // turns layered on top — no effect has to synchronise the two.
  const savedThreads = useMemo(() => loadThreads(councilIds), [councilIds])
  const threads = useMemo(
    () => ({ ...savedThreads, ...liveThreads }),
    [savedThreads, liveThreads],
  )

  const messages = threads[activeId] || []
  const activeAgent = agentById[activeId]
  const ActiveIcon = EMBLEMS[activeId] || DEFAULT_EMBLEM
  const isAssembly = activeId === ASSEMBLY_ID

  const closePanel = useCallback(() => {
    setOpen(false)
    fabRef.current?.focus()
  }, [])

  // Escape closes the panel and hands focus back to the bubble it came from.
  useEffect(() => {
    if (!open) return undefined
    const onKeyDown = (event) => {
      if (event.key !== 'Escape') return
      event.stopPropagation()
      closePanel()
    }
    window.addEventListener('keydown', onKeyDown)
    const focusId = window.setTimeout(() => inputRef.current?.focus(), 0)
    return () => {
      window.removeEventListener('keydown', onKeyDown)
      window.clearTimeout(focusId)
    }
  }, [open, closePanel])

  // Keep the newest turn in view without scrolling the page behind the panel.
  // Empty threads stay pinned to the top so Nakkirar's welcome brief is visible.
  useEffect(() => {
    const log = logRef.current
    if (!log) return
    log.scrollTop = messages.length > 0 || isLoading ? log.scrollHeight : 0
  }, [messages.length, isLoading, activeId])

  const send = useCallback(
    async (rawText) => {
      const text = (rawText ?? input).trim()
      if (!text || isLoading) return

      const targetId = activeId
      const targetKey = storageKey(targetId)
      const userMessage = { id: nextMessageId('user'), role: 'user', text, pulavarId: targetId }
      const withUser = [...(threads[targetId] || []), userMessage]

      setLiveThreads((prev) => ({ ...prev, [targetId]: withUser }))
      saveChat(targetKey, withUser)
      setInput('')
      setIsLoading(true)

      const appendAgent = (agentMessage) => {
        const withAgent = [...withUser, agentMessage]
        setLiveThreads((prev) => ({ ...prev, [targetId]: withAgent }))
        saveChat(targetKey, withAgent)
      }

      try {
        // Assembly mode sends no pulavar: the backend's classifier picks the
        // poet. A named mode sends the pulavar, so that poet's runner answers.
        const response = await askAvaiAgent({
          pulavar: targetId === ASSEMBLY_ID ? null : targetId,
          message: text,
          sessionId: sessions[targetId] || null,
          context: {},
        })

        if (response?.session_id) {
          setSessions((prev) => ({ ...prev, [targetId]: response.session_id }))
        }

        appendAgent({
          id: nextMessageId('avai'),
          role: 'agent',
          // Who answered: the backend's own field, never a frontend assumption.
          pulavarId: response?.pulavar || response?.poet || targetId,
          routingReason: targetId === ASSEMBLY_ID
            ? response?.routing_reason || response?.metadata?.routing_reason || null
            : response?.routing_reason || null,
          text: response?.response_text || copy.offline,
          citations: response?.citations || [],
          isAbstained: Boolean(response?.is_abstained),
          abstentionReason: response?.abstention_reason || null,
          evidenceStatus: response?.evidence_status || 'unsupported',
          isFallback: Boolean(response?.isFallback),
          // Only the gate states are kept — never the harness `evidence`.
          verdict: muppalSummary(response),
          timestamp: new Date().toISOString(),
        })
      } catch {
        appendAgent({
          id: nextMessageId('avai'),
          role: 'agent',
          pulavarId: targetId,
          text: copy.offline,
          citations: [],
          isAbstained: false,
          evidenceStatus: 'unsupported',
          isFallback: true,
          timestamp: new Date().toISOString(),
        })
      } finally {
        setIsLoading(false)
      }
    },
    [activeId, copy.offline, input, isLoading, sessions, threads],
  )

  const startNewChat = () => {
    clearSavedChat(storageKey(activeId))
    setLiveThreads((prev) => ({ ...prev, [activeId]: [] }))
    setSessions((prev) => ({ ...prev, [activeId]: null }))
    inputRef.current?.focus()
  }

  const onInputKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      send()
    }
  }

  // Arrow keys walk the council from whichever card has focus, as a radio
  // group with a roving tabindex should.
  const onCouncilKeyDown = (event) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[event.key]
    if (!step || councilIds.length === 0) return
    event.preventDefault()
    const focusedId = councilIds.find((id) => cardRefs.current[id] === document.activeElement)
    const index = councilIds.indexOf(focusedId || activeId)
    const nextId = councilIds[(index + step + councilIds.length) % councilIds.length]
    setActiveId(nextId)
    cardRefs.current[nextId]?.focus()
  }

  const routeLabel = (reason) => {
    const label = ROUTE_LABELS[reason]
    if (!label) return null
    return isTa ? label.ta : label.en
  }

  const suggestions = (activeAgent?.suggestedPrompts || []).slice(0, 3)

  // Personalize Nakkirar's welcome line to the page the reader is exploring.
  const pageContext = useMemo(() => {
    const bookMatch = pathname.match(/^\/book\/([^/]+)/)
    if (bookMatch) {
      const workId = decodeURIComponent(bookMatch[1])
      const workTa = POEM_TA_NAME[workId]
      return {
        key: 'welcomeBook',
        badgeTa: workTa || null,
        badgeEn: workId.replace(/[-_]/g, ' '),
      }
    }
    if (pathname.startsWith('/world')) return { key: 'welcomeWorld', badgeTa: null, badgeEn: null }
    if (pathname.startsWith('/articles')) return { key: 'welcomeArticles', badgeTa: null, badgeEn: null }
    return { key: 'welcomeHome', badgeTa: null, badgeEn: null }
  }, [pathname])

  const briefKey = isAssembly ? 'briefAssembly' : 'briefPoet'

  return (
    <div className="avai-assistant fixed right-4 bottom-4 z-40 flex flex-col items-end gap-3 sm:right-6 sm:bottom-6">
      {open && (
        <section
          role="dialog"
          aria-label={copy.title}
          className="avai-panel avai-mandapam-panel glass-panel relative flex w-[min(27rem,calc(100vw-2rem))] flex-col overflow-hidden rounded-2xl border border-line-strong"
        >
          <MandapamBackdrop />
          <header className="relative z-10 flex items-center gap-2.5 border-b border-line bg-surface/70 px-3 py-2.5 backdrop-blur-[2px]">
            <span className="avai-mark-disc flex h-9 w-9 shrink-0 items-center justify-center overflow-hidden rounded-full">
              <img src={LOGO_SRC} alt="" width="28" height="28" draggable="false" className="h-7 w-7 object-contain" />
            </span>
            <div className="min-w-0 flex-1">
              <LanguageText
                as="h2"
                ta={COPY.ta.title}
                en={COPY.en.title}
                className="truncate text-sm font-semibold text-primary"
              />
              <LanguageText
                as="p"
                ta={COPY.ta.subtitle}
                en={COPY.en.subtitle}
                className="truncate text-[11px] text-faint"
              />
            </div>
            {messages.length > 0 && (
              <button
                type="button"
                onClick={startNewChat}
                aria-label={copy.newChat}
                title={copy.newChat}
                className="rounded-lg p-1.5 text-muted hover:bg-surface-alt hover:text-accent-strong focus-ring"
              >
                <Trash2 size={15} aria-hidden="true" />
              </button>
            )}
            <Link
              to="/avai"
              onClick={closePanel}
              aria-label={copy.fullPage}
              title={copy.fullPage}
              className="rounded-lg p-1.5 text-muted hover:bg-surface-alt hover:text-accent-strong focus-ring"
            >
              <ArrowUpRight size={16} aria-hidden="true" />
            </Link>
            <button
              type="button"
              onClick={closePanel}
              aria-label={copy.close}
              className="rounded-lg p-1.5 text-muted hover:bg-surface-alt hover:text-primary focus-ring"
            >
              <X size={16} aria-hidden="true" />
            </button>
          </header>

          <div
            role="radiogroup"
            aria-label={copy.council}
            onKeyDown={onCouncilKeyDown}
            className="relative z-10 grid shrink-0 grid-cols-2 gap-1.5 border-b border-line bg-surface/55 px-2.5 py-2 backdrop-blur-[2px] sm:grid-cols-3"
          >
            {councilIds.map((id) => {
              const agent = agentById[id]
              const Icon = EMBLEMS[id] || DEFAULT_EMBLEM
              const selected = id === activeId
              return (
                <button
                  key={id}
                  ref={(node) => {
                    cardRefs.current[id] = node
                  }}
                  type="button"
                  role="radio"
                  aria-checked={selected}
                  tabIndex={selected ? 0 : -1}
                  onClick={() => setActiveId(id)}
                  title={`${agent?.nameEn} — ${agent?.roleEn}`}
                  aria-label={`${agent?.nameTa}, ${agent?.nameEn} — ${isTa ? agent?.roleTa : agent?.roleEn}`}
                  className="avai-agent-card flex min-w-0 items-center gap-2 rounded-xl border px-2 py-1.5 text-left focus-ring"
                >
                  <PulavarPortrait agent={agent} sizeClass="h-8 w-8" fallbackIcon={Icon} />
                  {/* Proper names stay in their own script, like the /avai page's
                      poet list; only UI copy follows the language switch. */}
                  <span className="min-w-0 flex-1">
                    <span className="flex w-full items-center gap-1">
                      <span lang="ta" className="tamil truncate text-[11px] font-semibold leading-tight text-primary">
                        {agent?.nameTa}
                      </span>
                      {selected && (
                        <Check size={11} className="ml-auto shrink-0 text-accent" aria-hidden="true" />
                      )}
                    </span>
                    <span className="block w-full truncate text-[9px] leading-tight text-muted">
                      {agent?.nameEn}
                    </span>
                    <LanguageText
                      ta={agent?.roleTa}
                      en={agent?.roleEn}
                      className="line-clamp-1 w-full text-[9px] leading-snug text-faint"
                    />
                  </span>
                </button>
              )
            })}
          </div>

          {rosterState && (
            <p className="relative z-10 shrink-0 border-b border-line bg-surface/65 px-3 py-1.5 text-[10px] leading-snug text-faint">
              <LanguageText ta={rosterState.ta} en={rosterState.en} />
            </p>
          )}

          <div
            ref={logRef}
            role="log"
            aria-live="polite"
            aria-label={copy.title}
            className="avai-thread relative z-10 flex min-h-0 flex-1 flex-col gap-3 overflow-y-auto px-3 py-3"
          >
            {isAssembly && (
              <p className="rounded-lg border border-line/70 bg-surface-alt/55 px-2.5 py-1.5 text-[10px] leading-snug text-faint backdrop-blur-[2px]">
                <LanguageText ta={COPY.ta.assemblyHint} en={COPY.en.assemblyHint} />
              </p>
            )}

            {messages.length === 0 ? (
              <div className="space-y-3">
                {/* Nakkirar's personalized Mandapam welcome brief */}
                <section className="avai-nakkirar-brief rounded-xl border border-line-strong/70 p-2.5">
                  <div className="flex items-start gap-2.5">
                    <span className="avai-pixel-frame avai-nakkirar-seal flex h-12 w-12 shrink-0 overflow-hidden rounded-xl">
                      <img
                        src={NAKKIRAR_AVATAR}
                        alt=""
                        draggable="false"
                        className="avai-pixel-avatar h-full w-full object-cover"
                      />
                    </span>
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="rounded-full border border-accent/40 bg-accent/15 px-1.5 py-0.5 text-[9px] font-semibold text-accent-strong">
                          <LanguageText ta={COPY.ta.nakkirarBadge} en={COPY.en.nakkirarBadge} />
                        </span>
                        {pageContext.badgeTa && (
                          <span className="rounded-full border border-line bg-surface px-1.5 py-0.5 text-[9px] text-muted">
                            <LanguageText ta={pageContext.badgeTa} en={pageContext.badgeEn} />
                          </span>
                        )}
                      </div>
                      <p className="mt-1 text-[11px] font-semibold text-primary">
                        <LanguageText ta={COPY.ta.nakkirarName} en={COPY.en.nakkirarName} />
                      </p>
                      <p className="mt-0.5 text-[11px] leading-relaxed text-primary/95">
                        <LanguageText ta={COPY.ta[pageContext.key]} en={COPY.en[pageContext.key]} />
                      </p>
                      <p className="mt-1 text-[10.5px] leading-relaxed text-muted">
                        {!isAssembly && activeAgent && (
                          <strong className="font-semibold text-accent-strong">
                            <LanguageText ta={activeAgent.nameTa} en={activeAgent.nameEn} />
                            {' — '}
                          </strong>
                        )}
                        <LanguageText ta={COPY.ta[briefKey]} en={COPY.en[briefKey]} />
                      </p>
                    </div>
                  </div>
                </section>

                {/* Three palm-leaf ஓலைச் சுவடிகள் to proceed */}
                <div>
                  <p className="mb-1.5 flex items-center gap-1.5 px-0.5 text-[10px] font-semibold text-accent-strong">
                    <ScrollText size={11} aria-hidden="true" />
                    <LanguageText ta={COPY.ta.suvadisTitle} en={COPY.en.suvadisTitle} />
                  </p>
                  <ul className="avai-suvadi-list space-y-2">
                    {suggestions.map((suggestion, index) => (
                      <li key={suggestion.en}>
                        <button
                          type="button"
                          onClick={() => send(isTa ? suggestion.ta : suggestion.en)}
                          className="avai-suvadi-leaf focus-ring"
                        >
                          <span className="avai-suvadi-margin" aria-hidden="true">
                            <span className="avai-suvadi-hole" />
                            <span className="avai-suvadi-num">
                              {isTa ? tamilNumeral(index + 1) : index + 1}
                            </span>
                          </span>
                          <span className="avai-suvadi-text">
                            <LanguageText ta={suggestion.ta} en={suggestion.en} />
                          </span>
                          <span className="avai-suvadi-margin" aria-hidden="true">
                            <span className="avai-suvadi-hole" />
                          </span>
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>
            ) : (
              messages.map((message) => {
                if (message.role === 'user') {
                  return (
                    <p
                      key={message.id}
                      className="ml-auto max-w-[85%] rounded-2xl rounded-br-sm bg-accent px-3 py-2 text-xs leading-relaxed text-on-accent"
                    >
                      <span className="whitespace-pre-wrap break-words">{message.text}</span>
                    </p>
                  )
                }

                const answeredBy = agentById[message.pulavarId]
                const reason = message.routingReason ? routeLabel(message.routingReason) : null
                const citations = message.citations || []

                return (
                  <article key={message.id} className="flex max-w-[94%] gap-2">
                    <span className="mt-0.5 shrink-0">
                      <PulavarPortrait
                        agent={answeredBy}
                        sizeClass="h-7 w-7"
                        fallbackIcon={EMBLEMS[message.pulavarId] || DEFAULT_EMBLEM}
                      />
                    </span>
                    <div className="min-w-0 flex-1 rounded-2xl rounded-tl-sm border border-line bg-surface/90 px-3 py-2 backdrop-blur-[2px]">
                      <div className="mb-1 flex flex-wrap items-baseline gap-x-1.5 gap-y-0.5">
                        <LanguageText
                          ta={answeredBy?.nameTa}
                          en={answeredBy?.nameEn}
                          className="text-[11px] font-bold text-accent"
                        />
                        {reason && (
                          <span className="rounded-full border border-line px-1.5 py-px text-[9px] text-faint">
                            {reason}
                          </span>
                        )}
                      </div>

                      {message.isAbstained && (
                        <p className="mb-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-2 py-1 text-[10px] font-medium text-amber-300">
                          ⚠️ <LanguageText ta={COPY.ta.abstained} en={COPY.en.abstained} />
                        </p>
                      )}

                      <Markdown text={message.text} className="text-xs leading-relaxed" />

                      <MuppalVerdict verdict={message.verdict} className="mt-2" />

                      {citations.length > 0 && (
                        <div className="mt-2 border-t border-line pt-1.5">
                          <p className="mb-1 flex items-center gap-1 text-[10px] font-semibold text-faint">
                            <Quote size={10} aria-hidden="true" />
                            <LanguageText ta={COPY.ta.cited} en={COPY.en.cited} />({citations.length})
                          </p>
                          <ul className="flex flex-wrap gap-1">
                            {citations.slice(0, 6).map((citation, index) => (
                              <li key={`${message.id}_${index}`}>
                                <Link
                                  to={verseLink(citation.verse_id)}
                                  title={citation.quote ? `“${citation.quote}”` : citation.verse_id}
                                  className="inline-flex items-center gap-1 rounded-md border border-accent/40 bg-surface-alt/60 px-1.5 py-0.5 font-mono text-[10px] text-accent hover:bg-accent hover:text-on-accent focus-ring"
                                >
                                  {citation.verse_id || citation.citation_id}
                                </Link>
                              </li>
                            ))}
                          </ul>
                        </div>
                      )}
                    </div>
                  </article>
                )
              })
            )}

            {isLoading && (
              <p className="flex items-center gap-1.5 text-[10px] text-faint">
                <span className="avai-typing-dot" aria-hidden="true" />
                <span className="avai-typing-dot" aria-hidden="true" />
                <span className="avai-typing-dot" aria-hidden="true" />
                <LanguageText ta={COPY.ta.thinking} en={COPY.en.thinking} className="ml-1" />
              </p>
            )}
          </div>

          <div className="relative z-10 border-t border-line bg-surface/75 px-3 py-2.5 backdrop-blur-[2px]">
            <p className="mb-1.5 flex items-center gap-1.5 text-[10px] font-semibold text-faint">
              <PulavarPortrait agent={activeAgent} sizeClass="h-4 w-4" fallbackIcon={ActiveIcon} />
              <LanguageText ta={activeAgent?.nameTa} en={activeAgent?.nameEn} />
              <span className="text-faint/70">·</span>
              <LanguageText ta={activeAgent?.roleTa} en={activeAgent?.roleEn} className="font-normal" />
            </p>
            <div className="flex items-end gap-2">
              <textarea
                ref={inputRef}
                rows={1}
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={onInputKeyDown}
                placeholder={copy.placeholder}
                aria-label={copy.placeholder}
                className="max-h-24 min-h-9 flex-1 resize-none rounded-xl border border-line bg-surface px-2.5 py-2 text-xs leading-relaxed text-primary placeholder:text-faint focus-ring"
              />
              <button
                type="button"
                onClick={() => send()}
                disabled={isLoading || !input.trim()}
                aria-label={copy.send}
                className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-accent text-on-accent transition-opacity hover:opacity-90 disabled:cursor-not-allowed disabled:opacity-40 focus-ring"
              >
                <Send size={15} aria-hidden="true" />
              </button>
            </div>
            <p className="mt-1.5 text-[10px] text-faint">{copy.hint}</p>
          </div>
        </section>
      )}

      <button
        ref={fabRef}
        type="button"
        onClick={() => setOpen((prev) => !prev)}
        aria-expanded={open}
        aria-label={open ? copy.close : copy.label}
        title={copy.label}
        className="avai-fab avai-fab-disc flex h-14 w-14 items-center justify-center rounded-full focus-ring"
      >
        {/* The AVAI emblem at its own aspect ratio: never recoloured,
            redrawn, cropped or stretched. */}
        <img
          src={LOGO_SRC}
          alt=""
          width="38"
          height="38"
          draggable="false"
          className="h-[38px] w-[38px] select-none object-contain"
        />
      </button>
    </div>
  )
}

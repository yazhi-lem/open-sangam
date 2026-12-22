/**
 * Avai.jsx — சங்க அவை, the chat-first app at /avai.
 *
 * A full-screen shell of its own (no site navbar or 3D background): header,
 * one view, a bottom tab bar, and a carved-stone Yazhi switch in the
 * bottom-left corner that toggles between Chat and the 3D அவை மண்டபம்.
 * Views:
 *   /avai                    கேள் — chat-first stream (அவை auto-route + poets)
 *   /avai/ask[/:poetId]      கேள் — direct chat with one poet, POST /avai/ask
 *   /avai/discuss            அவை — convene the council, POST /avai/discuss
 *   /avai/home               முகப்பு — mandapam preview, library, topics, records
 *   /avai/records[/:id]      பதிவுகள் — journal + GET /avai/records/{id}
 *   /avai/mandapam           மண்டப நிலை — the அவை மண்டபம் in 3D, full screen
 *   /avai/read[/:slug]       சங்க நூலகம் — pre-reads, one every three days
 * The header's அகம் | புறம் switch is the theme: அகம் dark, புறம் light.
 * `/avai/<poetId>` (the old per-poet URL) redirects to `/avai/ask/<poetId>`.
 *
 * First visit shows a three-step guide. The first visit to /avai/discuss plays
 * the 30-second introduction (Tamil, the Sangam era, the அவை's rules) before
 * the reader convenes anything; home and the discuss view can replay it. The page also swaps in the AVAI web
 * manifest and icon, so "add to home screen" installs the அவை as its own app.
 * Brand: AVAI brand kit (public/brand/avai/, components/avai/app/avai.css).
 */
import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, NavLink, Navigate, Route, Routes, useLocation, useNavigate, useParams } from 'react-router-dom'
import { BookMarked, House, Library, MessageCircle, Users } from 'lucide-react'
import '@fontsource/baloo-thambi-2/400.css'
import '@fontsource/baloo-thambi-2/600.css'
import '../components/avai/app/avai.css'
import { fetchAvaiHealth } from '../services/avaiService'
import { COPY, COUNCIL } from '../data/avaiCouncil'
import { listEntries } from '../data/avaiJournal'
import { hasComposerRoute, isChatRoute, isMandapamSurface, nextSwitchTarget } from '../data/avaiSwitch'
import { AvaiMark } from '../components/avai/app/parts'
import Onboarding from '../components/avai/app/Onboarding'
import AvaiIntro from '../components/avai/app/AvaiIntro'
import HomeView from '../components/avai/app/HomeView'
import MandapamView from '../components/avai/app/MandapamView'
import { LibraryList, PrereadView } from '../components/avai/app/Library'
import ModeSwitch from '../components/avai/app/ModeSwitch'
import AskView from '../components/avai/app/AskView'
import DiscussView from '../components/avai/app/Discussion'
import StoneSwitch from '../components/avai/app/StoneSwitch'
import { RecordDetail, RecordsList } from '../components/avai/app/Records'

const ONBOARDED_KEY = 'open_sangam_avai_onboarded_v1'
const INTRO_SEEN_KEY = 'open_sangam_avai_intro_seen_v1'

/** A seen-once flag; without storage, count it as seen so nothing nags. */
function readFlag(key) {
  try {
    return localStorage.getItem(key) === '1'
  } catch {
    return true
  }
}

function writeFlag(key) {
  try {
    localStorage.setItem(key, '1')
  } catch {
    // private mode: it shows again next visit, which is harmless
  }
}

/** Point the document's manifest, icon and title at the அவை while it is open. */
function useAppIdentity() {
  useEffect(() => {
    const swaps = [
      ['link[rel="manifest"]', 'href', '/avai.webmanifest'],
      ['link[rel="apple-touch-icon"]', 'href', '/brand/avai/apple-touch-icon.png'],
      ['link[rel="icon"][type="image/svg+xml"]', 'href', '/brand/avai/favicon.svg'],
    ]
    const restore = swaps.map(([sel, attr, value]) => {
      const el = document.querySelector(sel)
      if (!el) return null
      const prev = el.getAttribute(attr)
      el.setAttribute(attr, value)
      return () => el.setAttribute(attr, prev)
    })
    const prevTitle = document.title
    document.title = `${COPY.appName} · திறந்த சங்கம்`
    return () => {
      restore.forEach((fn) => fn && fn())
      document.title = prevTitle
    }
  }, [])
}

function StatusPill() {
  const [state, setState] = useState('checking')
  useEffect(() => {
    let live = true
    fetchAvaiHealth().then((h) => live && setState(h.isLive ? 'live' : 'offline'))
    return () => {
      live = false
    }
  }, [])
  return (
    <span className="av-status" data-state={state} role="status">
      <span className="av-status-dot" aria-hidden="true" />
      <span>{COPY.status[state]}</span>
    </span>
  )
}

function Header() {
  return (
    <header className="av-header" lang="ta">
      <Link to="/avai" className="av-brand" aria-label={COPY.appName}>
        <AvaiMark width={26} />
        <span style={{ display: 'flex', flexDirection: 'column', gap: '0.2rem' }}>
          <span className="av-brand-ta">{COPY.appName}</span>
          <StatusPill />
        </span>
      </Link>
      <span className="av-header-spacer" />
      <ModeSwitch />
      <Link to="/" className="av-icon-btn" aria-label={COPY.home} title={COPY.home}>
        <Library size={18} aria-hidden="true" />
      </Link>
    </header>
  )
}

const TABS = [
  { to: '/avai', label: COPY.tabs.ask, Icon: MessageCircle, match: isChatRoute },
  { to: '/avai/discuss', label: COPY.tabs.discuss, Icon: Users },
  { to: '/avai/home', label: COPY.tabs.home, Icon: House, match: isMandapamSurface },
  { to: '/avai/records', label: COPY.tabs.records, Icon: BookMarked },
]

function TabBar() {
  const { pathname } = useLocation()
  return (
    <nav className="av-tabbar" aria-label={COPY.appName} lang="ta">
      {TABS.map(({ to, label, Icon, match }) =>
        match ? (
          <Link key={to} to={to} className="av-tab" aria-current={match(pathname) ? 'page' : undefined}>
            <span className="av-tab-pill">
              <Icon aria-hidden="true" />
            </span>
            {label}
          </Link>
        ) : (
          <NavLink key={to} to={to} className="av-tab">
            <span className="av-tab-pill">
              <Icon aria-hidden="true" />
            </span>
            {label}
          </NavLink>
        ),
      )}
    </nav>
  )
}

/** `/avai/<poetId>` from the old page → the poet's thread; anything else → home. */
function LegacyPoet() {
  const { legacyId } = useParams()
  return <Navigate to={COUNCIL[legacyId] ? `/avai/ask/${legacyId}` : '/avai'} replace />
}

export default function Avai() {
  useAppIdentity()
  const navigate = useNavigate()
  const { pathname } = useLocation()
  const [entries, setEntries] = useState(() => listEntries(localStorage))
  const [guideOpen, setGuideOpen] = useState(() => !readFlag(ONBOARDED_KEY))
  const [introSeen, setIntroSeen] = useState(() => readFlag(INTRO_SEEN_KEY))
  const [introReplay, setIntroReplay] = useState(false)
  const lastChatPathRef = useRef('/avai')
  const refresh = useCallback(() => setEntries(listEntries(localStorage)), [])

  const inMandapam = isMandapamSurface(pathname)
  const hasComposer = hasComposerRoute(pathname)

  useEffect(() => {
    if (!inMandapam) lastChatPathRef.current = pathname
  }, [inMandapam, pathname])

  const toggleStoneSwitch = useCallback(() => {
    navigate(nextSwitchTarget(pathname, lastChatPathRef.current))
  }, [navigate, pathname])

  const finishGuide = useCallback(
    (to) => {
      writeFlag(ONBOARDED_KEY)
      setGuideOpen(false)
      if (to) navigate(to)
    },
    [navigate],
  )

  // The introduction plays by itself once, on the way into a first discussion.
  const onDiscuss = pathname.replace(/\/+$/, '').endsWith('/avai/discuss')
  const introOpen = introReplay || (onDiscuss && !introSeen && !guideOpen)
  const playIntro = useCallback(() => setIntroReplay(true), [])
  const closeIntro = useCallback(() => {
    writeFlag(INTRO_SEEN_KEY)
    setIntroSeen(true)
    setIntroReplay(false)
  }, [])
  const startFromIntro = useCallback(() => {
    closeIntro()
    navigate('/avai/discuss')
  }, [closeIntro, navigate])

  return (
    <div className="avai-app">
      <Header />
      <div style={{ flex: 1, minHeight: 0, display: 'flex', flexDirection: 'column' }}>
        <Routes>
          <Route index element={<AskView onJournalChange={refresh} />} />
          <Route path="ask" element={<AskView onJournalChange={refresh} />} />
          <Route path="ask/:poetId" element={<AskView onJournalChange={refresh} />} />
          <Route
            path="home"
            element={
              <div className="av-scroll">
                <HomeView entries={entries} onReplayGuide={() => setGuideOpen(true)} onPlayIntro={playIntro} />
              </div>
            }
          />
          <Route path="discuss" element={<DiscussView onJournalChange={refresh} onPlayIntro={playIntro} />} />
          <Route
            path="records"
            element={
              <div className="av-scroll">
                <RecordsList entries={entries} />
              </div>
            }
          />
          <Route
            path="records/:recordId"
            element={
              <div className="av-scroll">
                <RecordDetail onJournalChange={refresh} />
              </div>
            }
          />
          <Route path="mandapam" element={<MandapamView />} />
          <Route
            path="read"
            element={
              <div className="av-scroll">
                <LibraryList />
              </div>
            }
          />
          <Route
            path="read/:slug"
            element={
              <div className="av-scroll">
                <PrereadView />
              </div>
            }
          />
          <Route path=":legacyId" element={<LegacyPoet />} />
        </Routes>
      </div>
      {!guideOpen && !introOpen && (
        <StoneSwitch inMandapam={inMandapam} hasComposer={hasComposer} onToggle={toggleStoneSwitch} />
      )}
      <TabBar />
      {guideOpen && <Onboarding onDone={finishGuide} />}
      {introOpen && !guideOpen && <AvaiIntro onClose={closeIntro} onStart={startFromIntro} />}
    </div>
  )
}

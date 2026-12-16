import { lazy, Suspense } from 'react'
import { BrowserRouter, Routes, Route, Navigate, useLocation } from 'react-router-dom'
import Navbar from './components/navigation/Navbar'
import Footer from './components/navigation/Footer'
import ScrollToTop from './components/navigation/ScrollToTop'
import CommandPalette from './components/search/CommandPalette'
import BackgroundScene from './components/background/BackgroundScene'
import Home from './pages/Home'
import Scholars from './pages/Scholars'
import SangamWorldPage from './pages/SangamWorldPage'
import Book from './pages/Book'
import ArtifactReader from './pages/ArtifactReader'
import ArticlesList from './pages/ArticlesList'
import ArticleReader from './pages/ArticleReader'
import NotFound from './pages/NotFound'
import { AVAI_ENABLED } from './config/features'
import { avaiFallbackPath, isAvaiPath } from './config/avaiRoute'

// Avai is behind a flag (see config/features.js): its code is only fetched when enabled.
const Avai = AVAI_ENABLED ? lazy(() => import('./pages/Avai')) : null
// The floating launcher reuses the same Avai client, so it ships (and loads)
// only when the backend is actually configured.
const FloatingAvai = AVAI_ENABLED ? lazy(() => import('./components/avai/FloatingAvai')) : null

function AppContent() {
  const location = useLocation()
  const isAvaiPage = AVAI_ENABLED && isAvaiPath(location.pathname)
  // The Android shell always opens at /avai (capacitor server.appStartPath); an
  // unsigned build has the flag off, so that path is not routed. Send it to the
  // library home rather than letting the APK land on Not Found (#230).
  const avaiFallback = avaiFallbackPath(location.pathname, AVAI_ENABLED)

  if (avaiFallback) {
    return <Navigate to={avaiFallback} replace />
  }

  // The அவை is a full-screen app of its own: no site navbar, footer or 3D
  // background, so it reads as one clean place on a phone.
  if (isAvaiPage) {
    return (
      <Routes>
        <Route path="/avai/*" element={<Suspense fallback={null}><Avai /></Suspense>} />
      </Routes>
    )
  }

  return (
    <div className="relative isolate flex flex-col min-h-screen bg-page text-primary selection:bg-accent/20 selection:text-accent">
      <ScrollToTop />
      <BackgroundScene />
      <div className="relative z-10 flex flex-col flex-1 min-h-screen">
        <Navbar />
        <CommandPalette />
        <main className="flex-1 flex flex-col">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/book/:poemId?/:sectionId?" element={<Book />} />
            <Route path="/reader/:poemId?" element={<Navigate to="/book" replace />} />
            <Route path="/world" element={<SangamWorldPage />} />
            <Route path="/knowledge" element={<Navigate to="/world" replace />} />
            <Route path="/graph" element={<Navigate to="/world" replace />} />
            <Route path="/articles" element={<ArticlesList />} />
            <Route path="/articles/:slug" element={<ArticleReader />} />
            <Route path="/artifacts/:artifactId" element={<ArtifactReader />} />
            <Route path="/scholars" element={<Scholars />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </main>
        <Footer />
        {FloatingAvai && (
          <Suspense fallback={null}>
            <FloatingAvai />
          </Suspense>
        )}
      </div>
    </div>
  )
}

export default function App() {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  )
}

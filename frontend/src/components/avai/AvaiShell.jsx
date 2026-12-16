/**
 * AvaiShell.jsx — the whole route tree of the Android shell (#215).
 *
 * The shell opens at `/avai` (Capacitor `server.appStartPath`) and carries no
 * site pages, so this mounts the அவை app at that path and nothing else. It is
 * what `src/avai-main.jsx` renders; the site build never imports it.
 *
 * The review gate is the same one the site uses (`config/features.js`): while
 * `docs/avai/TAMIL_REVIEW.md` is unsigned the build resolves `AVAI_ENABLED` to
 * `false`, the page is never mounted, and the shell shows the English notice
 * below — no unreviewed Tamil copy is rendered in the APK.
 */
import { Suspense, lazy } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AVAI_ENABLED } from '../../config/features'

const Avai = AVAI_ENABLED ? lazy(() => import('../../pages/Avai.jsx')) : null

/**
 * What an unsigned build opens on. English on purpose: the Tamil copy is the
 * thing awaiting review, so the one screen a reviewer sees instead of the app
 * carries none of it.
 */
function SwitchedOff() {
  return (
    <main
      style={{
        minHeight: '100vh',
        margin: 0,
        padding: '2rem 1.5rem',
        fontFamily: 'system-ui, sans-serif',
        lineHeight: 1.5,
      }}
    >
      <h1 style={{ fontSize: '1.25rem' }}>Avai is switched off in this build</h1>
      <p>
        The Tamil copy review in <code>docs/avai/TAMIL_REVIEW.md</code> is unsigned, so the app
        is not shipped. A named native reviewer signs that worksheet with a real{' '}
        <code>YYYY-MM-DD</code> date; no code and no environment variable can do it for them.
      </p>
    </main>
  )
}

export default function AvaiShell() {
  if (!Avai) return <SwitchedOff />
  return (
    <BrowserRouter>
      <Routes>
        {/* The shell opens at /avai; every view lives under it. */}
        <Route
          path="/avai/*"
          element={
            <Suspense fallback={null}>
              <Avai />
            </Suspense>
          }
        />
        <Route path="*" element={<Navigate to="/avai" replace />} />
      </Routes>
    </BrowserRouter>
  )
}

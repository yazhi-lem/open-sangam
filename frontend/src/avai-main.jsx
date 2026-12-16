/**
 * avai-main.jsx — the entry of the Android shell: the சங்க அவை app and nothing else.
 *
 * The site's `index.html` mounts `App.jsx`: the reader, the 3D world, the
 * articles and every poem chunk. The Capacitor shell opens `/avai` and never
 * touches any of it, so `mobile/scripts/build-web.mjs` builds `avai.html` with
 * `AVAI_ONLY=1` instead (#215). The site build does not import this file, and
 * `src/config/avaiEntry.test.js` fails if the import graph here ever reaches the
 * reader, the poem loaders or three.js again.
 */
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
// The same self-hosted fonts and Tailwind base the site loads (src/main.jsx).
import '@fontsource/noto-sans-tamil/400.css'
import '@fontsource/noto-sans-tamil/500.css'
import '@fontsource/noto-sans-tamil/600.css'
import '@fontsource/noto-sans-tamil/700.css'
import '@fontsource/noto-serif-tamil/400.css'
import '@fontsource/noto-serif-tamil/600.css'
import '@fontsource/noto-serif-tamil/700.css'
import '@fontsource/inter/400.css'
import '@fontsource/inter/500.css'
import '@fontsource/inter/600.css'
import '@fontsource/inter/700.css'
import './index.css'
import AvaiShell from './components/avai/AvaiShell.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <AvaiShell />
  </StrictMode>,
)

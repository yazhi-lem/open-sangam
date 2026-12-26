import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import process from 'node:process'
import { fileURLToPath } from 'node:url'
import { resolve } from 'node:path'
import poemSlices from './scripts/poem-slices.js'
import avaiEntry from './scripts/avai-entry.js'

const dataDir = resolve(fileURLToPath(import.meta.url), '../../data')
const root = fileURLToPath(new URL('.', import.meta.url))
// Local dev keeps the historical 127.0.0.1:8080 target; containers set
// AVAI_API_PROXY_TARGET=http://api:8080 so the Vite proxy reaches the API
// service by its compose name instead of its own loopback.
const avaiApiTarget = process.env.AVAI_API_PROXY_TARGET || 'http://127.0.0.1:8080'

// `AVAI_ONLY=1` is the Android shell's build (#215): only the /avai entry, no
// reader/poem chunks and none of the site's public files. The site build (the
// variable unset) is unchanged — same entry, same plugin list, same output.
const avaiOnly = process.env.AVAI_ONLY === '1'

// Only the API endpoints go to the local Avai backend. A bare '/avai' prefix
// also swallowed the /avai page route itself, so reloading /avai in dev or
// preview hit uvicorn (502) instead of the SPA and rendered a blank page.
// /avai/records/{id} is both an API path and the app's record page (the
// backend's record `url` points at the page), so a browser navigation
// (Accept: text/html) stays with the SPA and only fetches are proxied.
// Every other entry below is data only: opening /avai/openapi.json, /docs or
// /avai/metrics in a browser tab sends Accept: text/html too, and must still
// return JSON/Swagger instead of the SPA shell — so those rules must not
// share the `records` bypass.
const avaiRecordsProxy = {
  '^/avai/records(/|$|\\?)': {
    target: avaiApiTarget,
    changeOrigin: true,
    bypass: (req) => ((req.headers.accept || '').includes('text/html') ? req.url : undefined),
  },
}

const avaiDataProxy = {
  '^/avai/(ask|discuss|health|dataset|capabilities|metrics|openapi\\.json|postman-collection\\.json)(/|$|\\?)': {
    target: avaiApiTarget,
    changeOrigin: true,
  },
  '^/(docs|redoc|openapi\\.json)(/|$|\\?)': {
    target: avaiApiTarget,
    changeOrigin: true,
  },
}

const avaiApiProxy = { ...avaiRecordsProxy, ...avaiDataProxy }

export default defineConfig({
  plugins: avaiOnly
    ? [react(), tailwindcss(), avaiEntry({ root })]
    : [react(), tailwindcss(), poemSlices({ dataDir })],
  resolve: {
    alias: { '@data': dataDir },
  },
  server: {
    fs: { allow: [resolve(fileURLToPath(import.meta.url), '..'), dataDir] },
    proxy: avaiApiProxy,
  },
  // Same rules for `vite preview`, which also forwards /avai/metrics, /docs and
  // /redoc. Local dev stays loopback-only: never pass --host with either
  // command, or the internal telemetry and API docs become reachable from the
  // LAN. The Docker e2e stack is the deliberate exception: its dev container
  // passes --host for the published VM port (see docs/avai/docker-e2e-vm.md).
  preview: {
    proxy: avaiApiProxy,
  },
})

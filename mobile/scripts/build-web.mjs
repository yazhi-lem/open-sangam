// Build frontend/dist with the அவை switched on, for the Android shell.
// The site build keeps VITE_ENABLE_AVAI off until the launch sign-off; the
// APK turns it on for itself only, and needs the API URL to talk to.
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

// With AVAI_ALLOW_OFFLINE=1 and no URL, the build still succeeds but points at
// an address that never resolves, so the app runs on its offline fallbacks.
// That is only for reviewing the UI; CI says so in the job summary.
const OFFLINE_URL = 'https://avai-api.invalid'
let apiUrl = process.env.VITE_AVAI_API_URL
if (!apiUrl) {
  if (process.env.AVAI_ALLOW_OFFLINE !== '1') {
    console.error('VITE_AVAI_API_URL is not set: the app would open in offline mode only.')
    console.error('Set it to the deployed Avai API (the Cloud Run URL), or set AVAI_ALLOW_OFFLINE=1.')
    process.exit(1)
  }
  console.warn(`VITE_AVAI_API_URL is not set: building an offline-only app (${OFFLINE_URL}).`)
  apiUrl = OFFLINE_URL
}

const frontend = fileURLToPath(new URL('../../frontend', import.meta.url))
const result = spawnSync('npm', ['run', 'build'], {
  cwd: frontend,
  stdio: 'inherit',
  env: { ...process.env, VITE_ENABLE_AVAI: 'true', VITE_AVAI_API_URL: apiUrl },
})
process.exit(result.status ?? 1)

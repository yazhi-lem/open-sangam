// Build frontend/dist for the Android shell.
//
// Whether the shell carries அவை is not decided here: avaiReviewGate.mjs reads the
// native Tamil sign-off from docs/avai/TAMIL_REVIEW.md, the same worksheet the
// Cloudflare Pages deploy is gated on. Unsigned means the APK is built with
// அவை switched off and says why; a reviewer signs the worksheet, not this file.
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

import { reportNotes, resolveBuildConfig } from './avaiReviewGate.mjs'

const config = resolveBuildConfig({ env: process.env })
reportNotes(config.notes)

if (config.fatal) process.exit(1)

const frontend = fileURLToPath(new URL('../../frontend', import.meta.url))
const result = spawnSync('npm', ['run', 'build'], {
  cwd: frontend,
  stdio: 'inherit',
  // config.viteEnv last: the derived flag wins over anything inherited.
  env: { ...process.env, ...config.viteEnv },
})
process.exit(result.status ?? 1)

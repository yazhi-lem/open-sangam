// Build frontend/dist for the Android shell.
//
// Whether the shell carries அவை is not decided here: avaiReviewGate.mjs reads the
// native Tamil sign-off from docs/avai/TAMIL_REVIEW.md, the same worksheet the
// Cloudflare Pages deploy is gated on. Unsigned means the APK is built with
// அவை switched off and says why; a reviewer signs the worksheet, not this file.
//
// AVAI_ONLY=1 is what keeps the APK small (#215): the build mounts only the
// /avai entry instead of the reader, the 3D world and every poem chunk. The
// gate still applies inside it — an unsigned build resolves AVAI_ENABLED to
// false, never mounts the app, and shows the English switched-off notice.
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
  env: { ...process.env, AVAI_ONLY: '1', ...config.viteEnv },
})
process.exit(result.status ?? 1)

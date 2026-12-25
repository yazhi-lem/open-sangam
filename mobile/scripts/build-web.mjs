// Build frontend/dist for the Android shell.
//
// Whether the shell carries அவை is not decided here: avaiReviewGate.mjs reads the
// native Tamil sign-off from docs/avai/TAMIL_REVIEW.md, the same worksheet the
// Cloudflare Pages deploy is gated on. Unsigned means the APK is built with
// அவை switched off and says why; a reviewer signs the worksheet, not this file.
//
// AVAI_ONLY=1 is what keeps the APK small (#215): the build mounts only the
// /avai entry instead of the reader, every poem chunk and the site's public
// files. The அவை 3D மண்டபம் is part of the app, so its chunk and its .glb stay.
// The gate still applies inside it — an unsigned build resolves AVAI_ENABLED to
// false, never mounts the app, and shows the English switched-off notice.
//
// After the build succeeds the `.woff` font fallbacks are dropped from the dist
// tree (#329): the WebView on minSdk 26 always resolves the `.woff2` source
// listed first, so those files are weight the APK can never download. The site
// build never runs this — Cloudflare Pages serves browsers that need the
// fallback.
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

import { reportNotes, resolveBuildConfig } from './avaiReviewGate.mjs'
import { formatTrimReport, trimWebAssets } from './trimWebAssets.mjs'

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
const status = result.status ?? 1
if (status !== 0) process.exit(status)

// frontend/dist is the shell's `webDir` (mobile/capacitor.config.json), so the
// trim has to happen before `cap sync` copies it into the APK.
const dist = fileURLToPath(new URL('../../frontend/dist', import.meta.url))
console.log(formatTrimReport(trimWebAssets(dist)))

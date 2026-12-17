// Vite plugin for the Android shell (#215): build only the /avai entry.
//
// The site's index.html mounts App.jsx — the reader, the 3D world, the articles
// and every poem chunk. The Capacitor shell opens /avai and never touches any
// of it, so that build uses `avai.html` (src/avai-main.jsx) instead, and this
// plugin makes the output the shell can actually serve:
//
//   - the entry is `avai.html` (and `poem-slices` is not registered: a
//     `virtual:poem-slice` import creeping into the graph fails the build
//     instead of quietly shipping poem data again);
//   - the site's public/ files are not copied wholesale — only AVAI_PUBLIC,
//     the brand kit and the அவை manifest;
//   - the entry html is emitted as `index.html`: Capacitor answers `/avai`
//     (server.appStartPath) from the bundled web root's index.html, so the
//     file name is what makes the app open on its own route.
import { cpSync, existsSync, renameSync } from 'node:fs'
import { resolve } from 'node:path'

export const AVAI_ENTRY_HTML = 'avai.html'
export const AVAI_PUBLIC = ['avai.webmanifest', 'brand/avai']

export default function avaiEntry({ root, outDir = 'dist' } = {}) {
  if (!root) throw new Error('avai-entry: root is required')
  const out = resolve(root, outDir)
  return {
    name: 'avai-entry',
    apply: 'build',
    config() {
      return {
        build: {
          rollupOptions: { input: resolve(root, AVAI_ENTRY_HTML) },
          copyPublicDir: false,
        },
      }
    },
    writeBundle() {
      const emitted = resolve(out, AVAI_ENTRY_HTML)
      if (!existsSync(emitted)) {
        throw new Error(`avai-entry: ${AVAI_ENTRY_HTML} was not emitted into ${out}`)
      }
      renameSync(emitted, resolve(out, 'index.html'))
      for (const entry of AVAI_PUBLIC) {
        const from = resolve(root, 'public', entry)
        if (!existsSync(from)) {
          throw new Error(`avai-entry: public/${entry} is missing`)
        }
        cpSync(from, resolve(out, entry), { recursive: true })
      }
    },
  }
}

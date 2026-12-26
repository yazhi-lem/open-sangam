# அவை Android app (`mobile/`)

The Android app is the `/avai` page of `frontend/`, wrapped with
[Capacitor](https://capacitorjs.com) 9. The web build is bundled inside the APK
and the app opens straight at `/avai` (`server.appStartPath`). Questions still
go to the Avai API over the network.

The APK carries only the Avai shell (#215): `scripts/build-web.mjs` builds
`frontend/avai.html` (`AVAI_ONLY=1`), so the reader and the poem chunks stay out
of the package (~3.3 MB of web assets instead of ~100 MB; the அவை 3D world is
part of the app, so its chunk stays). The build output is `index.html` +
`assets/` + the Avai brand kit, which is what `cap sync` copies into
`android/app/src/main/assets/public`.

The size is measured on every build and checked against a budget in
`scripts/apkBudget.mjs`. There are two budgets, because there are two artifacts
(#240):

- **debug** — 9 MB download / 18 MB payload / 4.5 MB web assets, set from the
  7.0 MB / 14.3 MB build of 2026-12-16. Measured on every PR and push.
- **release** — the signed, minified APK a reader downloads from a store. Its
  limits are currently the debug ones, used as an upper bound: release sets
  `minifyEnabled true` and both build types package the same `assets/public/`
  tree, so the release artifact is expected to be smaller than the debug build
  those limits were recorded from — expected, not guaranteed byte-for-byte,
  because both are signed and the signing metadata is not identical. The debug
  measurement leaves 2.0 MB of headroom on download and 3.7 MB on payload, so
  the signature cannot decide the gate. No signed release build has been
  measured yet, so no release reference is written down — inventing one would be
  a claim without a source. The release step prints its measurement in the job
  summary; the first real build should be recorded and `RELEASE_LIMITS`
  tightened to it.

**The copied tree is trimmed first** (#329). `scripts/build-web.mjs` runs
`scripts/trimWebAssets.mjs` on `frontend/dist` after Vite finishes and before
`cap sync` copies it in. It removes the `.woff` font fallbacks: every
`@fontsource` stylesheet lists `woff2` first and `woff` second as a fallback for
browsers without woff2, and this shell is a WebView on `minSdkVersion = 26` where
woff2 has been available since Chrome 36. On the 2026-12-25 APK that was 57 files
and **958,636 bytes** of the 4,451,548-byte web-asset total — web assets go to
**3,492,912** (22.4 % headroom instead of 1.1 %). The site build is untouched.

The rule is not "delete every `.woff`", and it is not a file-name match either:
Vite hashes each asset separately, so one face is `…-C38fXH4l.woff2` beside
`…-CyCys3Eg.woff`. The trim reads each `@font-face` block and removes a `.woff`
only when the same block lists a `.woff2` **earlier** in its `src`, i.e. only the
file no engine on this target would ever request. A face that lists `.woff`
first, lists it alone, or is not referenced by a stylesheet keeps every file it
has, and the build log names how many were kept.

The trim is verified on CI, not only estimated: run 51783769622 measured
57 files / 958,636 bytes and `webAssetsBytes` **3,492,912** (was 4,451,548).
`LIMITS.webAssetsBytes` stays at 4,500,000 — that is 1.29x the measured build and
38 % above the 2026-12-16 reference, i.e. inside the ~25-40 % band this module
was set in. The trim restored that band rather than buying room to raise it, so
there is nothing to tighten and nothing to justify.

It edits `frontend/dist` **in place**, so a local run leaves that tree without its
`.woff` fallbacks. That is what CI wants — it builds, trims, `cap sync`s and stops
— but if you run `npm run web` and then serve `frontend/dist` as a site, rebuild
with `cd frontend && npm run build` to get the fallbacks back. The Cloudflare
Pages build never runs this script.

Both checks are enforced, not reported: `android-apk.yml` measures the APK with
`scripts/measure_apk.py`, then runs `scripts/apkBudget.mjs … --budget debug|
release`, which exits 1 on a breach **before** the artifact is uploaded. Raising
a limit is a deliberate commit that says why. A measurement that reads 0 for any
field fails the check instead of passing it: the web-asset count drops to 0 if
`cap sync` ever stops writing the build under `assets/public/`, and a budget that
can read 0 is not measuring anything. A misspelled `--budget` name is an error
rather than the debug default, so the release job cannot silently check the
wrong limits.

Nothing here deploys the site. Both builds are gated on the same native sign-off:
the site keeps `VITE_ENABLE_AVAI` off while `docs/avai/TAMIL_REVIEW.md` has no
`Reviewer`, and `scripts/avaiReviewGate.mjs` builds the APK with அவை switched
off until that field is filled with a reviewer's name and a real `YYYY-MM-DD`
date. Signing the worksheet is what turns it on — no
environment variable and no code change can (see `docs/avai/native-review.md`).

Because the shell always opens at `/avai` (`server.appStartPath`) and that
route only exists when அவை is on, an unsigned build lands on the library home
(`frontend/src/config/avaiRoute.js`) instead of Not Found.

## Get an APK

Every PR or push that touches `mobile/` or `frontend/` runs
`.github/workflows/android-apk.yml`. Open the run, download the
`avai-debug-…` artifact, unzip it and install `app-debug.apk` on the phone
(allow "install unknown apps"). Run it by hand from the Actions tab with
**Run workflow**, optionally giving a different API URL.

An artifact whose name ends in `-offline` was built without
`VITE_AVAI_API_URL`: the app opens and the UI works, but it only shows its
offline fallbacks.

A build that compiled is not a build that installs. Before an APK is attached to
a release or handed to a tester, run
[`DEVICE_CHECKLIST.md`](DEVICE_CHECKLIST.md) on a real low-cost phone, and write
the release note from [`RELEASE_NOTES.md`](RELEASE_NOTES.md) — the checklist and
the note are what turn an artifact into a release.

## What the app needs from the API

- The `VITE_AVAI_API_URL` secret set to the deployed Cloud Run URL.
- The API must allow the app's origin. Inside the APK the page runs at
  `https://localhost`, so add it to the repository variable
  `AVAI_ALLOWED_ORIGINS` (used by `deploy-avai.yml`), for example
  `https://sangam.yazhi.dev,https://yazhi.dev,https://chat.yazhi.dev,https://localhost`,
  and redeploy the API.

## Signed release build

A debug APK is signed with a throwaway debug key; it installs for testing but
cannot go on Play and cannot be updated by a release build. For a release:

1. Create an upload keystore once, on a trusted machine, and keep it and its
   passwords somewhere safe (losing it means a new app listing):
   `keytool -genkeypair -v -keystore avai-release.jks -alias avai -keyalg RSA -keysize 4096 -validity 10000`
2. Add the repository secrets `AVAI_KEYSTORE_BASE64` (`base64 -w0 avai-release.jks`),
   `AVAI_KEYSTORE_PASSWORD`, `AVAI_KEY_ALIAS`, `AVAI_KEY_PASSWORD`.
3. Runs on `main` and manual runs then also upload `avai-release-…` with a
   signed `app-release.apk` and `app-release.aab` (the bundle is what Play
   takes). Pull request runs never see the keystore and build debug only.

The keystore is read from the environment only (`android/app/build.gradle`);
never commit it.

## Local build

Needs Node 24, JDK 21 and the Android SDK (`ANDROID_HOME`).

```bash
npm ci --prefix frontend && npm ci --prefix mobile
cd mobile
VITE_AVAI_API_URL=https://<avai-api> npm run apk:debug
# → android/app/build/outputs/apk/debug/app-debug.apk
```

## Files

- `capacitor.config.json`: app id `dev.yazhi.avai`, name அவை, start path `/avai`.
- `android/`: the generated Capacitor project (committed; `assets/public` is
  regenerated by `cap sync` and ignored).
- `scripts/build-web.mjs`: builds `frontend/dist` with `AVAI_ONLY=1` — only the
  `avai.html` entry (`frontend/src/avai-main.jsx`) — and the Avai switch follows
  the native sign-off through `scripts/avaiReviewGate.mjs`.
- `scripts/avaiReviewGate.mjs`: reads the sign-off and refuses to enable அவை
  without it. `npm test` covers it.
- `scripts/make_icons.py`: regenerates launcher icons and splash from
  `frontend/public/brand/avai/icon-maskable-512.png`.
- [`DEVICE_CHECKLIST.md`](DEVICE_CHECKLIST.md): the 15-step on-device run and
  the run record it fills in. It decides whether an artifact is installable, so
  run it before an APK is attached to a release or handed to a tester.
- [`RELEASE_NOTES.md`](RELEASE_NOTES.md): the questions every release note must
  answer, the fill-in template, and the rule that a note follows a completed
  checklist.

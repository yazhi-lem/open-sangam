# Contributing to Open Sangam

Thank you for helping. This guide has the setup, test and CI commands for each part of the repository. Each block starts from the repository root (and changes directory where needed).

To add a work to the library catalog, read [`docs/CONTRIBUTING_LIBRARY.md`](./docs/CONTRIBUTING_LIBRARY.md) instead.

You need Node.js 24 for the frontend and Python 3.10 or newer for the Python parts. CI runs the data pipeline on Python 3.11 and Avai on 3.12.

The commands are for Linux and macOS. On Windows, use WSL or Git Bash, and write `.venv/Scripts/` where a command has `.venv/bin/`.

## Frontend

```bash
cd frontend
npm ci
npm run dev
```

Before you open a pull request:

```bash
cd frontend
npm run lint
npm test
npm run build
```

## Mobile (Avai Android APK)

The Capacitor Android app needs Node 24, JDK 21 and the Android SDK (`ANDROID_HOME`). From the repository root, install both sets of dependencies and build the debug APK:

```bash
npm ci --prefix frontend && npm ci --prefix mobile
cd mobile
VITE_AVAI_API_URL="https://<avai-api>" npm run apk:debug
```

Replace `<avai-api>` with your deployed Avai API host. The debug APK is written to `mobile/android/app/build/outputs/apk/debug/app-debug.apk` (relative to the repository root).

See [`mobile/README.md`](./mobile/README.md) for signed releases and APK size budgets, [`mobile/DEVICE_CHECKLIST.md`](./mobile/DEVICE_CHECKLIST.md) for on-device verification before release, and [`docs/avai/native-review.md`](./docs/avai/native-review.md) for the native Tamil sign-off gate. Never commit a keystore.

## Data pipeline

No API key is needed.

```bash
cd backend/python
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest tests
```

If you change corpus files, also check them against the schema:

```bash
cd backend/python
.venv/bin/python -m normalizer.validate_corpus
```

A corpus change also needs a refreshed manifest. See [`docs/data/pipeline-scripts.md`](./docs/data/pipeline-scripts.md).

## Agents (Avai)

```bash
cd agents/avai
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Add a provider key to `.env`, then start Avai from `agents/`, not from `agents/avai/`:

```bash
cd agents
. avai/.venv/bin/activate
adk run avai
```

The tests need no key:

```bash
cd agents
. avai/.venv/bin/activate
python -m pytest avai/tests -q
```

The full guide is in [`agents/avai/README.md`](./agents/avai/README.md).

## Run CI on your machine

This runs the frontend, corpus and Avai checks:

```bash
scripts/ci_local.sh
```

To run only some of them:

```bash
scripts/ci_local.sh --only frontend
scripts/ci_local.sh --skip avai
scripts/ci_local.sh --help
```

`--only` and `--skip` take `frontend`, `corpus` and `avai`, separated by commas.

## Tamil text

- Process Tamil by grapheme cluster, not by code point. One visible letter, such as கி, can be several code points, so cutting or counting by code point breaks letters.
- Write Tamil natively. Do not translate word for word from English.
- Never letter-space Tamil. `npm run lint` checks for this.
- Show one interface language at a time. See [`docs/LANGUAGE_POLICY.md`](./docs/LANGUAGE_POLICY.md).
- A change to Tamil copy needs sign-off from a native reviewer. [`docs/avai/native-review.md`](./docs/avai/native-review.md) lists what is waiting for review in Avai. Do not fill in a reviewer's sign-off yourself.

## Pull requests

- Make one change per pull request.
- Link the issue, for example `Closes #123`.
- Run the checks for the parts you changed before you ask for review.
- Say what you could not run, and why.

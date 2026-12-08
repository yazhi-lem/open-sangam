# Open Sangam — Frontend

This is the frontend for **Open Sangam**, a platform for exploring classical Tamil Sangam literature through layered Tamil, Urai, and English views.

## Tech Stack
- React
- Vite
- Tailwind CSS
- Firebase / Firestore

## Getting Started

Install dependencies:
Run the development server:
Build for production:
## Environment Variables

This project connects to several backend services and APIs. To run it fully, you'll need a `.env` file in the `frontend/` directory (e.g., `.env.local` for local development).

Key environment variables include:

*   `VITE_AVAI_API_URL`: The base URL for the `avai/agents` backend (e.g., `http://localhost:8080`). This is crucial for connecting the frontend chat interface to the AI Pulavar agents.
*   `VITE_FIREBASE_API_KEY`, `VITE_FIREBASE_AUTH_DOMAIN`, etc.: Firebase configuration details.
*   `VITE_GEMINI_API_KEY`: API key for direct Gemini AI calls (if any, beyond the `avai/agents` service).

Example `.env.local` file content:

```dotenv
VITE_AVAI_API_URL="http://localhost:8080"
VITE_FIREBASE_API_KEY="YOUR_FIREBASE_API_KEY"
VITE_FIREBASE_AUTH_DOMAIN="YOUR_FIREBASE_AUTH_DOMAIN"
VITE_FIREBASE_PROJECT_ID="YOUR_FIREBASE_PROJECT_ID"
VITE_FIREBASE_STORAGE_BUCKET="YOUR_FIREBASE_STORAGE_BUCKET"
VITE_FIREBASE_MESSAGING_SENDER_ID="YOUR_FIREBASE_MESSAGING_SENDER_ID"
VITE_FIREBASE_APP_ID="YOUR_FIREBASE_APP_ID"
VITE_GEMINI_API_KEY="YOUR_GEMINI_API_KEY"
```

Ensure your `avai/agents` backend is running and accessible at the configured `VITE_AVAI_API_URL`.

## Avai floating council

`src/components/avai/FloatingAvai.jsx` is the launcher bubble that follows the
reader across every page except `/avai`, where the full chat already lives. It
opens a six-mode council: the five Pulavars — நக்கீரர், ஔவையார், கபிலர்,
தொல்காப்பியர், பரணர் — plus அவை (all of them). It posts to the same
`/avai/ask` endpoint through `src/services/avaiService.js`; there is no second
transport and no second prompt contract. Like the full page it is gated behind
`AVAI_ENABLED` and lazy-loaded, so its code is never shipped when the backend is
not configured.

Routing is real, not decorative. Picking a Pulavar sends `pulavar=<id>`, so the
request runs on that poet's ADK runner. Picking அவை sends **no** `pulavar`,
which makes `POST /avai/ask` classify the message itself (`classify_message` in
`agents/avai/api/app.py`) and answer as the specialist it routes to; the panel
then prints the poet the backend actually used, not one the frontend guessed.
Per-mode history is stored under `open_sangam_avai_chat_float:<id>` so it never
overwrites the /avai page's conversations. Names, roles, workflows and suggested
prompts come from `src/data/pulavars.js`; the panel adds only emblems (no
portraits, no emoji faces) and short role labels.

The bubble shows the AVAI emblem from the brand kit,
`public/brand/avai/avai-mark-bronze.svg`. Bronze sits only on Ink, so the disc
behind it is near-ink (`#0d0b09`, set in `index.css`). Scale the emblem
uniformly (`object-contain`); never recolour, redraw, stretch or crop it. The
lavender glow is a box-shadow outside the artwork, so it never tints the mark.

The panel stays dark in both app themes (an olai leaf against lamplight). It
re-declares the theme tokens on its own scope, and repeats Tailwind's `@theme`
aliases there too — those are substituted at `:root`, so without the repetition
the page's ink colour would land on the dark chamber.

## சங்க அவை app (/avai)

`/avai` is a full-screen, mobile-first app of its own: no site navbar, footer or
3D background. `src/pages/Avai.jsx` is the shell (header, bottom tab bar, routes);
the views live in `src/components/avai/app/`:

| Route | View | Backend |
|---|---|---|
| `/avai` | முகப்பு: greeting, the five poets, grouped topics, latest records | — |
| `/avai/ask/:poetId` | கேள்: one poet, one thread | `POST /avai/ask` |
| `/avai/discuss` | அவை: convene the council, read the transcript | `POST /avai/discuss` (open-sangam#182) |
| `/avai/records[/:id]` | பதிவுகள்: research records, exports, notes | `GET/POST /avai/records/*` (open-sangam#180) |

- **Guided.** The first visit shows a three-step guide (`Onboarding.jsx`) that ends
  on a choice of ask, convene or records. A topic opens a sheet: convene the அவை
  or ask the poet it suits.
- **Pure Tamil.** All of the app's own copy is in `src/data/avaiCouncil.js`, and
  `avaiCouncil.test.js` fails on any Latin letter in it. `avaiVisibleText.test.js`
  also walks this app's own screens (`pages/Avai.jsx`, `components/avai/app/*.jsx`)
  and fails on Latin drawn as text, or on a raw verse/record id drawn outside
  `<code>`; the bilingual `FloatingAvai.jsx` launcher on the rest of the site is
  out of scope, since `docs/LANGUAGE_POLICY.md` rule 3 keeps technical ids in
  monospace. Dates are digits (month names would be loans). The wording is a
  draft: `docs/avai/TAMIL_REVIEW.md` lists every string for a native reviewer,
  and the deploy keeps `/avai` off until that review is signed.
- **Honest states.** A 404 from `/avai/discuss` says the council is not open yet
  and offers asking one poet. A turn the validator or முப்பால் harness set aside
  stays in the transcript, dimmed, with its reason.
- **Records.** Every answered ask turn and every discussion goes into a journal
  on the device (`src/data/avaiJournal.js`). An ask session's record page loads
  the durable server record when it exists (cite-as, md/json/bib export, notes)
  and otherwise shows the device copy. A discussion exports from the device copy.
- **Installable.** While `/avai` is open, the page points the manifest at
  `public/avai.webmanifest` and the icons at `public/brand/avai/`, so "add to
  home screen" installs the அவை as its own app.
- **Brand.** AVAI brand kit: Ink `#0a0a0a`, Cream `#f8f5ef`, Bronze `#c49a38`
  (only on Ink), Deep Bronze `#5C422D` (on Cream), Gold `#d3b36a` focus. Tokens
  are scoped to `.avai-app` in `avai.css`. Body in Baloo Thambi 2, headings in
  Noto Serif Tamil.

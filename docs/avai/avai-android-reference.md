# அவை — FOSS-native Android reference

**சங்கத் தமிழ் உரையாடல் முற்றம் & கவிதைப் பயிலகம்**

Status: draft · Owner: valav-lem · Verified: 2026-12-15 against `a9ec20a`

A reference architecture for a **FOSS-native, offline-first** அவை app: pure-Tamil dialogue
courtyard, tiṇai-guided poetry studio, yaappu/grammar workbench, all grounded in the bundled
corpus. This is a design document, not a plan of record — nothing here is implemented, and
nothing here changes what ships today (§1).

## 1. What ships today (and what this is not)

The app that exists is the **Capacitor shell** in [`mobile/`](../../mobile/README.md): it wraps
the `/avai` page of `frontend/`, opens straight at `/avai`, and sends questions to the Avai API
over the network. It is gated on native Tamil sign-off (see §9). Nothing in this document
replaces it, and no issue is created by writing it down.

This document exists because that shell cannot meet the FOSS posture below — it is a web
bundle that needs the network to answer at all. A native build is the only route to:

| Rule | Today's shell | Native target |
|---|---|---|
| No Google-hosted inference (no Firebase AI Logic, no App Check) | Already true — the shell talks to `avai-api`, not Firebase | On-device or user-configured endpoint |
| Works with no network | ✗ — no corpus, no answers offline | ✓ bundled corpus + bundled model |
| No account, no sync | ✓ | ✓ (Room only) |
| No Play Services dependency | ✓ (Capacitor) | ✓ |
| Distribution outside Play | ✓ (APK artifact) | F-Droid + reproducible APK |

So: **the FOSS parts of today's posture are already met; the offline part is not.** That is the
only gap this document is arguing about.

## 2. Scope

**In scope**

- The five-pulavar bench, the four screens (முற்றம் · அவை அறைகள் · பாடல் பயிலகம் · ஓலைச்சுவடி),
  streaming debate rounds, tiṇai composer, yaappu critique, local archive.
- On-device inference and the deterministic citation validator that must run beside it.

**Out of scope**

- Replacing the web `/avai` page or the `avai-api` service. The native app is a peer client of
  the same corpus and the same answer contract.
- Account, sync, push, analytics, crash reporting, ads.
- Any Firebase service. `firebase.json`, Cloud Functions and the dead Firestore path are
  already tracked as separate retirement decisions ([`../architecture.md`](../architecture.md)
  "Decisions still open"); this document assumes they stay retired.

## 3. Bench and roster

The canonical roster is **not** a frontend constant: `GET /avai/capabilities` owns which poets
exist (`agents/avai/health.py` → `AGENT_CATALOG`), and
`frontend/src/data/pulavarRoster.js` merges that onto display extras. A native app must consume
the same contract or ship a frozen snapshot of it — never a hand-written list.

Today's served bench is `nakkirar · avvaiyar · kapilar · tholkappiyar · paranar`, plus the
assembly (`swarm`). The app spec that prompted this document wants
**கணியன் பூங்குன்றனார்** (`kaniyan`) in Paranar's seat — a philosophy voice rather than an
imagery voice. That is a **backend roster change** (`health.py`, routing, prompts), not an
app-side substitution; the app must not diverge from `capabilities`.

Two findings to carry into that decision:

1. **Attribution bug, still present.** `frontend/src/data/pulavars.js` gives Avvaiyar the
   starter prompt *"புறநானூறு 192 (யாதும் ஊரே யாவரும் கேளிர்)"*. Puṟanāṉūṟu 192 is
   **கணியன் பூங்குன்றனார்** — `data/texts/purananooru/normalized/purananooru_192.json` and
   `frontend/src/data/knowledge.js` both say so. The citation validator would reject that
   prompt's answer as `incorrect_attribution`. Filed here rather than patched, because it is
   roster data and needs the same native review as the rest of the copy (§9).
2. **`paranar` has no offline future.** Imagery generation (`imagen`, any hosted image model)
   is exactly what a FOSS-native build cannot ship. If the offline bench keeps a visual role,
   it must be prompt-*text* output that the user takes elsewhere.

## 4. Screens

```
Bottom bar (compact) / NavigationRail (expanded, ≥ medium window class)
[முற்றம்]        [அவை அறைகள்]         [பாடல் பயிலகம்]      [ஓலைச்சுவடி]
    │                 │                     │                  │
Daily courtyard   Debate rooms         Poetry studio       Saved archive
- இன்றைய சங்கப்    - அகம் / புறம் /      - 5 tiṇai + புறம்   - கவிதைகள்
  பேழை (artifact)   மொழி rooms          - பா வடிவம்         - யாப்பு ஆய்வு
- சிந்தனைப் பதிவு  - 2–4 pulavars       - முதல்/கரு/உரி    - சிந்தனைக் குறிப்பு
- அவையில் விவாதி   - streaming round     guidance cards     - கடந்த அறைகள்
```

**முற்றம்** — opens on today's artifact: one verse (குறுந்தொகை / புறநானூறு / நற்றிணை /
திருக்குறள்) with tiṇai–turai, a plain-Tamil பொழிப்புரை, and today's reflection question.
Reflection saves in place; "அவையில் விவாதி" seeds a room from that verse.

**அவை அறைகள்** — prebuilt rooms per division (அகம் · புறம் · மொழி) plus user-created rooms. A
round streams each seated pulavar in turn, each seeing the previous turns as context; the user
may tap "தொடர் சுற்று" to let the bench continue among themselves, or single out one pulavar.
Cited verses render as distinct சுவடி citation pills, never inline prose.

**பாடல் பயிலகம்** — pick a tiṇai → muthal/karu/uri guidance → pick a form (குறள் வெண்பா ·
ஆசிரியப்பா · புதுக்கவிதை) and an emotional key → generate with a பொருளுரை, then submit the
verse (own or generated) for structured critique cards from தொல்காப்பியர் and நக்கீரர்.

**ஓலைச்சுவடி** — everything local: poems, critiques, reflections, past rooms; grouped,
reopenable, exportable.

## 5. Inference without a Google account

```
Compose UI ── ViewModel ── PulavarEngine
                            ├── LocalLlamaEngine    llama.cpp + GGUF (default, offline)
                            └── RemoteOpenAiEngine  user-supplied base URL (yazhi-api,
                                                    Ollama, vLLM), opt-in
         └── CitationValidator  Kotlin port of agents/avai/citation_validator.py
```

- **Engine:** llama.cpp (MIT) via JNI. No `mediapipe`, no vendor SDK, no App Check.
- **Primary model:** a Yazhi-owned GGUF of the `adhan`/Kutty line (Qwen3-1.7B-Base fine-tune,
  Apache-2.0), Q4_K_M, ~1.0–1.2 GB — a **downloadable model pack**, not inside the base APK, so
  the F-Droid artefact stays small and model choice stays visible to the user.
- **Small tier:** `adhan-nano` for low-RAM devices, with an in-app warning that critique
  quality degrades (see the small-model notes in `repos/adhan`).
- **No model installed?** The app is still useful: corpus, tiṇai catalog, artifact,
  reflection, and a **deterministic yaappu checker** (pure Kotlin: அசை–சீர்–தளை, எதுகை, மோனை).
  Debate rooms degrade to a Tamil "model pack required" state with a download CTA — an
  accurate message, not a spinner.
- **Structured output:** GBNF grammars constrain the poem/critique responses to JSON; parse
  into Kotlin data classes. No hosted `ResponseSchema`.
- **Secrets:** never bundle a provider key. The remote engine takes a user-entered endpoint
  stored in `EncryptedSharedPreferences`.

## 6. Grounding

- Source: `data/texts/*/normalized/*.json` (5,912 verse files, ~85 MB raw). Bundle a trimmed
  projection per verse — `id, poem, number, poet, tinai, turai, sangamTamil, urai, gloss,
  lines` — dropping `english`, `audioUrl`, `culturalNotes`. Target ≤ 25 MB compressed in a
  prepopulated Room DB.
- Poems are public domain; the **urai and gloss editions are not automatically so** — audit
  provenance before bundling, per [`../data/data-governance.md`](../data/data-governance.md).
  Noto Serif/Sans Tamil are OFL; vendor them and keep an in-app credits screen.
- **Validator parity is the contract.** Port the rules in
  [`../../agents/avai/citation_validator.py`](../../agents/avai/citation_validator.py) —
  Unicode/injection screen, source existence, poet attribution via normalized Tamil stems,
  verbatim line match, per-claim coverage — and reuse the exact abstention strings from
  [`pulavar-verifiable-citations.md`](pulavar-verifiable-citations.md) §4, so web and app never
  disagree about why they refused to answer.

## 7. Design system — வெயிலொளி ஓலைச்சுவடி & சுடுமண்

| Token | Value |
|---|---|
| Background — வெயிலொளி ஓலை | `#F9F3E6` |
| Surface / Surface container — வறுத்த ஓலை | `#F2E6D0` / `#E8D8BC` |
| Primary — செஞ்சுடுமண் | `#B5442A` |
| Secondary — குறிஞ்சி வேம்புப் பச்சை | `#4A6741` |
| Tertiary — கோயில் பித்தளைப் பொன் | `#C28824` |
| On-surface ink — கரும்பனை மை | `#291C14` · muted `#635143` |
| Dark mode — எண்ணெய் விளக்கு இரவு | bg `#1B1410`, lamp gold `#E6B86A` |

Noto Serif Tamil for headings and verse, Noto Sans Tamil for dialogue and glosses; never
letter-space Tamil. Streaming replies fade in per-card (spring, `AnimatedVisibility`); adaptive
layout with `NavigationRail` + two panes on tablets; friendly empty states with palm-leaf line
art; errors state the real cause plus "மீண்டும் முயற்சி". Accessibility: 48 dp targets, verse
≥ 18 sp at 1.6 line height, Tamil TalkBack labels.

## 8. Local data model (Room)

```text
PulavarProfile      id, nameTa, niche, voicePromptTa, citationPolicy, avatarRes   (snapshot of capabilities)
ThinaiCatalog       tinai, muthal, karu, uri, sampleArtifactId
SangamArtifact      id, poem, number, poet, tinai, turai, verseTa, glossTa, debateSeedTa
CourtyardRoom       roomId, title, division(akam|puram|mozhi), pulavarIds, seedArtifactId, lastActiveAt
CourtyardMessage    roomId, speakerId (user|pulavar id), textTa, citationRef, createdAt
SavedPoem           poemId, title, tinai, form, linesTa, glossTa, critiqueJson, createdAt
ArtifactReflection  artifactId, noteTa, bookmarked, date
YaappuAudit         auditId, poemRef, metricsJson, suggestionsTa, reviewerId
```

A round writes each finished turn before the next pulavar starts, and that saved turn is
re-injected as context — so a killed process resumes mid-round instead of losing the argument.
Failures surface as an explicit Tamil `UiState.Error` with retry, never a silent empty bubble.

## 9. The Tamil review gate applies to this app too

Any native build ships Tamil copy, so it inherits the same gate as the site and the shell: every
new visible string is listed in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md) and
[`native-review.md`](native-review.md), and nothing is published while `Reviewer` / `Signed`
are empty. A native rewrite does not get a fresh worksheet — it adds rows to the existing one,
and the pure-Tamil lexicon review (`data/knowledge/tani_tamil_lexicon.json`) covers any new
loan-free terminology the composer and critique screens introduce.

## 10. Open questions

1. **Model pack size vs. F-Droid norms.** 1.2 GB is a large download: separate model APK repo
   (F-Droid-friendly) vs. in-app download from `yazhi.dev` with checksums.
2. **Who owns the yaappu rule tables.** Asai/seer/talai ground truth must come from a citable
   edition, or "grammar feedback" is model opinion — which the abstention contract forbids.
3. **Corpus bundle licensing.** Poems are public domain; confirm the urai/gloss editions before
   shipping a prepopulated DB.
4. **Kaniyan.** If the bench changes (`health.py`), the app, the web roster, the avatars and the
   review worksheet all change together — and Puṟanāṉūṟu 192 needs re-attributing in the display
   extras (§3).
5. **Avatars.** `/avatars/<id>.png` is referenced by the display extras but no file exists yet;
   see [`../../frontend/public/avatars/README.md`](../../frontend/public/avatars/README.md).

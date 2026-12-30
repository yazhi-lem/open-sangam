# அவை — batch B Tamil copy decisions (rows 198–217)

**Status: decisions recorded; the sign-off fields are in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md)** · **Issue: #262** · **Rows: 198–217 (20)** · **Recorded: 2026-12-29**
**Scope:** pass 1, "when nothing works" part 2 — the முப்பால் verdict labels (198–202), the fallback notices (203–213), the roster states (214–216) and the page title (217). Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md); batch A's four rules apply.

## What the batch settles

1. **The fallback notices stay bilingual.** `avaiFallbackStrings.js` says so in its header: the paired `• Backend Error` / `Error Details` / `The poets are resting` line is the English half of the same notice, not an English gloss inside a Tamil sentence. The production rows (203–205, 212–213) keep the English half; the developer-only rows (206–211) keep the technical path text in Latin script.
2. **One answer verb and one imperative.** Row 213 was the last screen still saying `பதிலளிக்க` / `வினவவும்`. It now matches row 81 exactly: `விடையளிக்க` / `வினவுங்கள்` (batch A rule 2).
3. **Row 203–217 placeholders are copy, not text.** `{status}`, `{detail}` and `${COPY.appName}` are preserved exactly.

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 198 | `UNKNOWN_LABEL.ta` | தெரியவில்லை | ok | A gate with no boolean is "unknown", never "pass"; the word says that plainly. |
| 199 | `MUPPAL_LABELS_TA.label` | முப்பால் தேர்வு | ok | House name for the three-gate check. |
| 200 | `MUPPAL_LABELS_TA.failedBanner` | இந்த விடை முப்பால் தேர்வில் தேரவில்லை | ok | Passive-free and names what failed; same verb as 201/202. |
| 201 | `MUPPAL_LABELS_TA.pass` | தேர்ந்தது | ok | Pairs with 202. |
| 202 | `MUPPAL_LABELS_TA.fail` | தேரவில்லை | ok | Pairs with 201. |
| 203 | `AVAI_FALLBACK_STRINGS.backendError.title` | ⚠️ **சேவையகப் பிழை • Backend Error (HTTP {status})** | ok | Deliberate bilingual notice (file header); `{status}` preserved. |
| 204 | `AVAI_FALLBACK_STRINGS.backendError.body` | மன்னிக்கவும், சங்க அவை சேவையகம் கோரிக்கையைச் செயலாக்கும்போது பிழையைத் தந்துள்ளது (HTTP {status}). | ok | Long name on a visitor notice; `{status}` preserved; actionable. |
| 205 | `AVAI_FALLBACK_STRINGS.backendError.detail` | **பிழை விளக்கம் / Error Details:** `{detail}` | ok | Bilingual label; `{detail}` preserved. |
| 206 | `AVAI_FALLBACK_STRINGS.backendUnreachable.title` | ⚠️ **அவை சேவையகம் இணைப்பிலில்லை • Avai Backend Unreachable** | ok | Developer-only bilingual title. |
| 207 | `AVAI_FALLBACK_STRINGS.backendUnreachable.body` | மன்னிக்கவும், சங்க அவை முகவர் சேவையகத்துடன் தொடர்புகொள்ள முடியவில்லை. நேரலைப் புலவர் உரையாடலைப் பெற, சேவையகம் இயங்குவதை உறுதிசெய்யவும். | ok | Says what is down and what to do. |
| 208 | `AVAI_FALLBACK_STRINGS.backendUnreachable.howToTitle` | **சேவையகத்தை இயக்கும் முறை / How to start the backend:** | ok | Developer-only bilingual heading. |
| 209 | `AVAI_FALLBACK_STRINGS.backendUnreachable.step1` | 1. `agents/` அடைவிலிருந்து சேவையகத்தை இயக்கவும்: | ok | Developer-only; the path stays in Latin script (code, not prose). |
| 210 | `AVAI_FALLBACK_STRINGS.backendUnreachable.step1Alternative` | (அல்லது `./start_open_sangam.sh` கோப்பை இயக்கவும்) | ok | Developer-only shell path, as 209. |
| 211 | `AVAI_FALLBACK_STRINGS.backendUnreachable.step2` | 2. சேவையகம் இயங்கத் தொடங்கிய பிறகு, உங்கள் வினாவை **மீண்டும் வினவவும்**. | replace: `2. சேவையகம் இயங்கத் தொடங்கிய பிறகு, உங்கள் வினாவை **மீண்டும் எழுப்புங்கள்**.` | Developer-only; Kaappiyan review (2026-12-29, #214): removes `வினாவை ... வினவவும்` redundancy and matches `-உங்கள்` imperative register. |
| 212 | `AVAI_FALLBACK_STRINGS.poetsResting.title` | ⚠️ **புலவர்கள் இப்போது ஓய்வில் உள்ளனர் • The poets are resting** | ok | Deliberate bilingual notice. |
| 213 | `AVAI_FALLBACK_STRINGS.poetsResting.body` | மன்னிக்கவும், சங்க அவை இப்போது பதிலளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவவும். | replace: `மன்னிக்கவும், அவையால் இப்போது விடையளிக்க இயலவில்லை. சிறிது நேரம் கழித்து மீண்டும் வினவுங்கள்.` | Two words for answering (`பதிலளிக்க` here, `விடையளிக்க` in row 81) and two imperatives (`வினவவும்` vs `வினவுங்கள்`); Kaappiyan review (2026-12-29, #214): instrumental `அவையால்` with `இயலவில்லை`. The replacement is row 81's sentence with `மன்னிக்கவும்,` in front. |
| 214 | `ROSTER_STATE_COPY.loading.ta` | புலவர்களை ஏற்றுகிறது… | ok | Says what is loading. |
| 215 | `ROSTER_STATE_COPY.offline.ta` | புலவர் விவரங்கள் காட்சிக்கு மட்டும் — அவைச் சேவையகம் இணைப்பில் இல்லை | ok | Says the roster is display-only, never that it is current. |
| 216 | `ROSTER_STATE_COPY.empty.ta` | அவைச் சேவையகம் இணைப்பில் உள்ளது, ஆனால் புலவர் பட்டியல் காலியாக வந்தது | ok | Distinguishes "reachable but empty" from 215's "unreachable". |
| 217 | `document.title` | ${COPY.appName} · திறந்த சங்கம் | ok | `${COPY.appName}` preserved; long name in the window title. |

Totals: **18 ok · 2 replace.**

## Replacements in code

| Row | File | Symbol |
|---:|---|---|
| 211 | `frontend/src/i18n/avaiFallbackStrings.js` | `AVAI_FALLBACK_STRINGS.backendUnreachable.step2` |
| 213 | `frontend/src/i18n/avaiFallbackStrings.js` | `AVAI_FALLBACK_STRINGS.poetsResting.body` |

## Acceptance criteria for #262

- [x] Every row in 198–217 has a recorded decision.
- [x] Interpolation placeholders preserved (`{status}` 203/204, `{detail}` 205, `${COPY.appName}` 217).
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It records the batch's row decisions. The sign-off itself is the `Reviewer: Preethi` / `Signed: 2026-12-29` pair in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).

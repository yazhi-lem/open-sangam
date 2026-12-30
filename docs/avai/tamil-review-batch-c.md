# அவை — batch C Tamil copy decisions (rows 13–28)

**Status: decisions recorded; the sign-off fields are in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md)** · **Issue: #263** · **Rows: 13–28 (16)** · **Recorded: 2026-12-29**
**Scope:** pass 2, "the first minute" part 1 — onboarding: welcome steps, the three paths, the stepper controls. Method and rubric: [`tamil-review-packet.md`](tamil-review-packet.md).

## Decisions

| # | Key | Current text | Decision | Reason |
|---:|---|---|---|---|
| 13 | `COPY.onboarding.steps[0].title` | சங்க அவைக்கு வருக | ok | Long name at the first welcome; dative sandhi `அவைக்கு` is correct. |
| 14 | `COPY.onboarding.steps[0].body` | நக்கீரர் தலைமையில் ஔவையார், கபிலர், பரணர், தொல்காப்பியர் கூடும் அவை இது. இங்குச் சொல்லப்படும் ஒவ்வொரு கருத்துக்கும் சங்கப் பாடலே சான்று. | ok | Names the five poets and the citation rule; one sentence per idea. |
| 15 | `COPY.onboarding.steps[1].title` | புலவர்களை அறிந்துகொள்ளுங்கள் | ok | Honorific plural, matches 19 and 23. |
| 16 | `COPY.onboarding.steps[1].body` | ஒவ்வொருவரும் தம் பாடல்களிலிருந்தே பேசுவர். சான்று இல்லையேல் விலகி நிற்பர்; புனைந்து சொல்லார். | ok | Same abstention phrase as rows 168 and 191. |
| 17 | `COPY.onboarding.steps[2].title` | எப்படித் தொடங்கலாம்? | ok | Question form matches 71. |
| 18 | `COPY.onboarding.steps[2].body` | மூன்று வழிகள் உண்டு. எதையும் எப்போதும் மாற்றிக்கொள்ளலாம். | ok | Plain and accurate (three paths follow). |
| 19 | `COPY.onboarding.paths.ask.title` | ஒரு புலவரிடம் கேளுங்கள் | ok | As 15. |
| 20 | `COPY.onboarding.paths.ask.body` | ஒரு வினா, ஒரு புலவர், சான்றுடன் விடை. | ok | Three-beat summary; answer noun `விடை`. |
| 21 | `COPY.onboarding.paths.discuss.title` | அவையைக் கூட்டுங்கள் | ok | Same verb as the discuss button (82/91). |
| 22 | `COPY.onboarding.paths.discuss.body` | ஒரு தலைப்பை முன்வையுங்கள். புலவர்கள் தம்முள் உரையாடுவர், நக்கீரர் தொகுத்துரைப்பார். | ok | Full stops like 20 and 24; the semicolon concern is settled. |
| 23 | `COPY.onboarding.paths.records.title` | பதிவுகளைப் பாருங்கள் | ok | As 15. |
| 24 | `COPY.onboarding.paths.records.body` | ஒவ்வொரு அவையும் சான்றுகளுடன் சேமிக்கப்படும்; குறிப்பு எழுதலாம், பதிவிறக்கலாம். | ok | The semicolon joins two clauses of one sentence; punctuation taste, not a blocker. |
| 25 | `COPY.onboarding.next` | அடுத்து | ok | Button imperative. |
| 26 | `COPY.onboarding.back` | பின்செல் | replace: `பின்செல்லுங்கள்` | Settled before this review (#184 table); names the stepper action, not "previously". |
| 27 | `COPY.onboarding.skip` | நேராக அவைக்குச் செல் | replace: `நேராக அவைக்குச் செல்லுங்கள்` | Says where skip goes. |
| 28 | `COPY.onboarding.stepOf` | படி 1 / 3 | ok | Western digits in running UI numerals, confirmed as the house rule (packet decision 3). |

Totals: **14 ok · 2 replace · 0 remove.**

## Replacements in code

| Row | File | Symbol |
|---:|---|---|
| 26 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.back` |
| 27 | `frontend/src/data/avaiCouncil.js` | `COPY.onboarding.skip` |

## Acceptance criteria for #263

- [x] Every row in 13–28 has a recorded decision.
- [x] Interpolation placeholders preserved (`stepOf` takes `(n, total)`; the sample is rendered, not a template edit).
- [x] Findings use the worksheet row numbers and key names; no row skipped.

## What this file does not do

It records the batch's row decisions. The sign-off itself is the `Reviewer: Preethi` / `Signed: 2026-12-29` pair in [`TAMIL_REVIEW.md`](TAMIL_REVIEW.md).

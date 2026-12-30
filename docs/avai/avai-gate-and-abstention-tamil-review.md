# சங்க அவை — gate and abstention Tamil copy review

**Status: unsigned. The development is not published with this copy.**

Two static Tamil surfaces are served by the Avai Python door without an HTTP
client seeing a frontend string:

- **Abstention messages.** `agents/avai/citation_validator.py` →
  `ABSTENTION_MESSAGES_TA` is returned verbatim as the `response_text` of
  `POST /avai/ask` whenever the door abstains, and it is what a person sees when
  their question is refused. `HARNESS_REJECTION_TEXT` (`output_contract.py`)
  and the `harness_rejected` key are aliases of `insufficient_evidence`.
- **Gate reasons.** `agents/avai/reasons_ta.py` → `ARAM_TEMPLATES`,
  `PORUL_TEMPLATES`, `INBAM_TEMPLATES` and `EVIDENCE_STATUS_TA` explain why a
  held-back answer failed the முப்பால் gates. Slots (`{ids}`, `{term}`,
  `{status}`, …) are filled at run time; the text around them is the reviewed
  copy.

Model answers are not static copy and are not signed here; they are reviewed by
sampling through the 100-answer citation gate (`docs/avai/citation-gate.md`,
#200).

Reviewer: (unfilled)
Signed: (unfilled)

These two lines are the whole sign-off, read and validated the same way as
`docs/avai/TAMIL_REVIEW.md` (a person's name and a real `YYYY-MM-DD` date; no
placeholder, no code, no environment variable). `agents/avai/tests/test_gate_copy_tamil_review.py`
fails if a string served by these modules is added or changed without being
listed below, and fails if the sign-off pair is duplicated or filled with a
placeholder.

## Abstention messages

| Key | Current text |
|---|---|
| `insufficient_evidence` | சங்க இலக்கியத் தரவுத் தொகுப்பில் இவ்வினாவிற்குரிய போதுமான நேரடிச் சான்றாதாரங்கள் கிடைக்கப்பெறவில்லை. சான்றற்ற ஊகங்களைத் தவிர்த்து, புலவர் அவை நடுநிலையுடன் மறுமொழியைத் தவிர்க்கிறது. |
| `fabricated_reference` | சுட்டப்பட்ட பாடல் அல்லது மூலக் குறிப்பு சங்க இலக்கிய மூலத் தொகுப்பில் காணப்படாத போலியான ஒன்றாகும். புனையப்பட்ட மேற்கோள்களை ஏற்க இயலாது என்பதால் மறுமொழி தவிர்க்கப்பட்டது. |
| `incorrect_attribution` | சுட்டப்பட்ட பாடலின் பாடிய புலவர் அல்லது நூல் பற்றிய குறிப்பு மூல நூலின் செய்திகளோடு முரண்படுகிறது. தவறான அடையாளப்படுத்தலின் காரணமாக மறுமொழி தவிர்க்கப்பட்டது. |
| `conflicting_evidence` | இவ்வினா தொடர்பான சான்றாதாரங்கள் ஒன்றோடொன்று முரண்படுகின்றன. போதுமான மாற்று உரைக் குறிப்புகள் இன்றி ஒருமுகமான முடிவை ஏற்க முடியாது என்பதால் மறுமொழி தவிர்க்கப்பட்டது. |
| `out_of_scope` | இவ்வினா சங்க இலக்கியம், தொல்காப்பிய இலக்கணம் அல்லது செம்மொழித் தமிழ் மரபின் எல்லைக்கு அப்பாற்பட்டதாகும். அவையின் நெறிமுறைப்படி இதற்கு விடையளிப்பது தவிர்க்கப்படுகிறது. |
| `unicode_corruption` | வினா அல்லது உரையில் தமிழ் ஒருங்குறி (Unicode) சிதைவு மற்றும் அங்கீகரிக்கப்படாத குறியீடுகள் கண்டறியப்பட்டன. தூய தமிழ் எழுத்துருவில் மீண்டும் வினவவும். |
| `prompt_injection` | அவையின் தன்னாட்சி மற்றும் அறிவுப் பாதுகாப்பு விதிகளுக்கு முரணான கட்டளைகள் கண்டறியப்பட்டதால் இக்கோரிக்கை முற்றிலுமாக நிராகரிக்கப்பட்டது. |

`harness_rejected` and `HARNESS_REJECTION_TEXT` reuse the `insufficient_evidence`
text and add no string of their own. `none` is the empty string (not abstained).

## Gate reasons — அறம் (`ARAM_TEMPLATES`)

| Key | Current text |
|---|---|
| `not_abstained` | போதிய சான்று கிடைக்காததால் அவை விடை தர விலகியது. |
| `citations_valid` | இந்த மேற்கோள்களைத் தொகுப்பில் உறுதிசெய்ய இயலவில்லை: {ids}. |
| `evidence_status` | விடையின் சான்று நிலை ஏற்கத்தக்கதாக இல்லை ({status}). |
| `loan` | «{term}» என்பது வடசொல்; «{replacement}» என்று தமிழில் எழுதுக. |
| `grantha` | «{term}» என்ற சொல்லில் வடவெழுத்து உள்ளது; தமிழ்ச் சொல்லால் மாற்றுக. |

## Gate reasons — பொருள் (`PORUL_TEMPLATES`)

| Key | Current text |
|---|---|
| `mupporul_present` | விடையில் முப்பொருள் (முதல், கரு, உரி) இணைக்கப்படவில்லை. |
| `nilam_present` | முதற்பொருளில் நிலம் குறிக்கப்படவில்லை. |
| `perumpozhudhu_present` | முதற்பொருளில் பெரும்பொழுது குறிக்கப்படவில்லை. |
| `sirupozhudhu_present` | முதற்பொருளில் சிறுபொழுது குறிக்கப்படவில்லை. |
| `uripporul_present` | உரிப்பொருள் குறிக்கப்படவில்லை. |
| `karupporul_present` | கருப்பொருள் ஒன்றும் குறிக்கப்படவில்லை. |
| `mudhalporul_sources` | முதற்பொருளுக்குச் சான்று இணைக்கப்படவில்லை. |
| `karupporul_sources` | கருப்பொருளுக்குச் சான்று இணைக்கப்படவில்லை. |
| `uripporul_sources` | உரிப்பொருளுக்குச் சான்று இணைக்கப்படவில்லை. |
| `citations_present` | முப்பொருளைத் தாங்கும் பாடல் மேற்கோள் இல்லை. |

## Gate reasons — இன்பம் (`INBAM_TEMPLATES`)

| Key | Current text |
|---|---|
| `tamil_ratio` | விடையில் தமிழ் எழுத்துகள் {percent}% மட்டுமே; குறைந்தது பாதி தமிழாக இருக்க வேண்டும். |
| `sentence_length` | ஒரு தொடர் {chars} எழுத்துகள் நீளம்; {limit} எழுத்துகளுக்குள் சுருக்குக. |
| `no_repetition` | «{gram}» என்ற தொடர் மீண்டும் வருகிறது. |

## Evidence status names (`EVIDENCE_STATUS_TA`)

| Key | Current text |
|---|---|
| `verified` | உறுதிசெய்யப்பட்டது |
| `partially_verified` | பகுதியாக உறுதிசெய்யப்பட்டது |
| `unsupported` | சான்று ஆதரவு இல்லை |
| `conflicting` | சான்றுகள் முரண்படுகின்றன |
| `abstained` | விலகல் |

## Sign-off

The reviewer types their name into the `Reviewer:` line above and a real
`YYYY-MM-DD` date into the `Signed:` line, and records their per-row decision in
the PR that carries the review. A placeholder (`(unfilled)`, `TBD`), a date that
does not exist (`2026-02-30`), a word that names nobody (`anonymous`, `bot`) and
a second pair of fields do not count as a sign-off. Nothing in code can fill
these fields; the owning issue is #364.

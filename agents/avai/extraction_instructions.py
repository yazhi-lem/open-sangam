"""Per-layer extraction instructions, in Tamil, for the Open Sangam corpus.

One instruction per reader layer the corpus can *derive* from the source verse.
Two of the seven reader layers are deliberately absent:

- `original` — that is the source text itself; generating it would be a forgery.
- `context`  — read from the tiṇai world data (`frontend/src/data/tinaiWorld.js`),
  not from a model, so a model instruction for it would invent a second,
  conflicting source of truth.

Every instruction shares one contract: JSON only, source verse only, and
abstain instead of guessing (மெய்ப்பொருள் — no claim without a source).

DRAFT Tamil (AI-written): needs native-reviewer sign-off before launch.

Consumers:
  - agents/avai/scripts/extract_layers.py
"""

from __future__ import annotations

from dataclasses import dataclass

# Bump whenever an instruction below changes meaning; stored on every drafted
# layer so a reviewer can tell which wording produced a given draft.
PROMPT_VERSION = "2026-11-30.2"

EXTRACTION_CONTRACT = """\
பொது ஒப்பந்தம் (EXTRACTION CONTRACT):
1. உங்கள் பதில் செல்லுபடியாகும் JSON பொருளாக மட்டுமே இருக்க வேண்டும். JSON-ஐச் சுற்றி விளக்கம், தலைப்பு, அல்லது ``` குறியீட்டுத் தொகுதிக் குறி எதையும் சேர்க்கக் கூடாது.
2. கொடுக்கப்பட்ட பாடல் வரிகளை மட்டுமே ஆதாரமாகக் கொள்ள வேண்டும். பாடலில் இல்லாத செய்தியையோ, வரலாற்றுத் தகவலையோ, ஆய்வுக் கருத்தையோ ஊகித்துச் சேர்க்கக் கூடாது.
3. போதிய சான்று இல்லையெனில் ஊகிக்காமல் விலக வேண்டும்: {"abstain": true, "reason": "<தமிழில் காரணம்>"}.
4. தமிழ் அடுக்குகளுக்கு (உரை, சொல்லகராதி, குறிப்புகள், யாப்பியல்) தமிழில் மட்டுமே எழுத வேண்டும்; தேவையற்ற ஆங்கிலக் கலப்பு கூடாது.
5. பாடல் வரிகளை மாற்றவோ, சுருக்கவோ, திருத்தவோ கூடாது. மேற்கோள் காட்ட வேண்டிய இடத்தில் அப்படியே எடுத்தாள வேண்டும்.
6. தெரியாத செய்திக்கு "தெரியவில்லை" என்று கூற வேண்டும்; நம்பத்தகுந்ததாகத் தோன்றும் ஒரு வாக்கியத்தைப் புனையக் கூடாது.
"""


@dataclass(frozen=True)
class LayerSpec:
    """One extractable layer: what to ask for, and where the answer belongs."""

    id: str
    tamil_name: str
    instruction: str
    output_keys: tuple[str, ...]
    # Schema-v2 destination for a future merge. `None` means the reader has a
    # panel for it but the corpus schema has no field yet — merging needs a
    # schema change and a reviewer, not a silent write.
    verse_field: str | None
    tamil_output: bool


URAI = LayerSpec(
    id="urai",
    tamil_name="உரை",
    instruction="""\
உரை (MODERN TAMIL PROSE):
- இப்பாடலின் பொருளை இன்றைய தமிழில், எளிய நடையில், 2 முதல் 4 வாக்கியங்களில் விளக்க வேண்டும்.
- யார் யாரிடம் சொல்கிறார், என்ன சொல்கிறார், எந்த உணர்வு — இவற்றை மட்டும் கூற வேண்டும்.
- அரிய சொல்லுக்கு அடைப்புக்குறிக்குள் பொருள் தரலாம்.
- பாடலில் இல்லாத கதையையோ வரலாற்று நிகழ்வையோ சேர்க்கக் கூடாது.
வெளியீடு: {"urai": "<தமிழ் உரை>"}""",
    output_keys=("urai",),
    verse_field="urai",
    tamil_output=True,
)

ENGLISH = LayerSpec(
    id="english",
    tamil_name="ஆங்கிலம்",
    instruction="""\
ஆங்கில மொழிபெயர்ப்பு (ENGLISH TRANSLATION):
- பாடலின் பொருளை நேர்மையாக ஆங்கிலத்தில் மொழிபெயர்க்க வேண்டும்; விளக்கமோ விரிவாக்கமோ கூடாது.
- சங்கத் தமிழ்ச் சொல்லுக்கு ஏற்ற ஆங்கிலச் சொல்லைத் தேர்ந்தெடுக்க வேண்டும்; ஐயம் இருந்தால் அடைப்புக்குறிக்குள் மாற்றுப் பொருள் தரலாம்.
- அறிமுகம், தலைப்பு, குறிப்பு எதையும் சேர்க்கக் கூடாது.
வெளியீடு: {"english": "<English translation>"}""",
    output_keys=("english",),
    verse_field="english",
    tamil_output=False,
)

GLOSSARY = LayerSpec(
    id="glossary",
    tamil_name="சொல்லகராதி",
    instruction="""\
சொல்லகராதி (WORD GLOSSARY):
- பாடலில் உள்ள சொற்களில் மட்டுமே தேர்ந்தெடுக்க வேண்டும்; புதுச் சொல்லைச் சேர்க்கக் கூடாது.
- ஒவ்வொரு சொல்லுக்கும்: form (பாடலில் உள்ள அப்படியேயான வடிவம்), root (வேர்ச்சொல்), urichol (உரிச்சொல் வகை, உறுதியாகத் தெரிந்தால் மட்டும்), etymology (சொற்பிறப்பு, உறுதியாகத் தெரிந்தால் மட்டும்), gloss (இங்கு அது தரும் பொருள்).
- உறுதியாகத் தெரியாத புலத்தை வெற்றுச் சரமாக ("") விட வேண்டும்; ஊகம் கூடாது.
வெளியீடு: {"words": [{"form": "...", "root": "...", "urichol": "...", "etymology": "...", "gloss": "..."}]}""",
    output_keys=("words",),
    verse_field="lines[].words[]",
    tamil_output=True,
)

NOTES = LayerSpec(
    id="notes",
    tamil_name="குறிப்புகள்",
    instruction="""\
குறிப்புகள் (CULTURAL NOTES):
- பாடலில் நேரடியாகத் தெரியும் பண்பாட்டுச் செய்திகளை மட்டும் 1 முதல் 3 குறிப்புகளாக எழுத வேண்டும் (எ.கா: சொல்லப்பட்ட பொருள், வழக்கம், நிலம், தொழில், உறவு).
- ஒவ்வொரு குறிப்பும் பாடலின் ஏதேனும் ஒரு சொல் அல்லது தொடருடன் தொடர்புடையதாக இருக்க வேண்டும்.
- வெளி ஆய்வு மேற்கோள் தேவைப்படும் செய்தியைச் சேர்க்கக் கூடாது; தேவைப்பட்டால் விலக வேண்டும்.
வெளியீடு: {"culturalNotes": [{"title": "<சிறு தலைப்பு>", "description": "<இரண்டு வாக்கியங்களுக்கு மிகாத விளக்கம்>"}]}""",
    output_keys=("culturalNotes",),
    verse_field="culturalNotes",
    tamil_output=True,
)

POETICS = LayerSpec(
    id="poetics",
    tamil_name="யாப்பியல்",
    instruction="""\
யாப்பியல் (POETICS):
- பாடலின் யாப்பு அமைப்பை மட்டும் விவரிக்க வேண்டும்: அடி எண்ணிக்கை, சீர்/தளை அமைப்பு (தெரிந்த அளவில்), திணை, கருப்பொருள், அணி.
- அடி, சீர் போன்ற எண்ணிக்கைகளைப் பாடல் வரிகளில் இருந்து எண்ணி உறுதி செய்ய வேண்டும்; ஐயம் இருந்தால் "தெரியவில்லை" என்று குறிப்பிட வேண்டும்.
- பொருள் விளக்கமோ மொழிபெயர்ப்போ இங்கே தேவையில்லை.
வெளியீடு: {"poetics": "<தமிழ் விவரணை>"}""",
    output_keys=("poetics",),
    verse_field=None,
    tamil_output=True,
)

SOURCE_EDITION_NOTE = """\
மூல உரை நிலை (SOURCE EDITION NOTE):
- இந்தப் பதிப்பு சொற்களை ஒட்டி எழுதியுள்ளது: "வனப்பின்னா" என்பது "வனப்பு என்னா" என்பதன் ஒட்டு வடிவம்; "…ன்னா" என்பது "…என்னா" என்ற வினா.
- சில இடங்களில் சொல் நடுவே இடைவெளி விழுந்துள்ளது (எ.கா. "பந்தமில் லாத" = "பந்தமில்லாத"); பொருள் கொள்ளும்போது சரிசெய்து படிக்க வேண்டும்.
- "@" மூலப் பதிப்பின் குறியீடு; அதற்குப் பொருள் கற்பிக்கக் கூடாது.
- சொல் எல்லையோ பொருளோ உறுதியாகத் தெரியாத பகுதி இருந்தால், ஊகிக்காமல் விலக வேண்டும்: {"abstain": true, "reason": "மூல உரையின் சொல் எல்லை தெளிவில்லை"}.
"""

LAYER_SPECS: dict[str, LayerSpec] = {
    spec.id: spec for spec in (URAI, ENGLISH, GLOSSARY, NOTES, POETICS)
}

EXTRACTABLE_LAYERS: tuple[str, ...] = tuple(LAYER_SPECS)

# Reader layers with no extraction instruction, and why. Kept next to the specs
# so a reader-layer change is a visible mismatch here rather than a silent gap.
NON_EXTRACTABLE_LAYERS: dict[str, str] = {
    "original": "மூலப் பாடல் — மூலாதாரத்திலிருந்து மட்டுமே வர வேண்டும்; உருவாக்கக் கூடாது.",
    "context": "சூழல் — திணை உலகத் தரவிலிருந்து (tinaiWorld.js) வருவது; மாதிரி உருவாக்கக் கூடாது.",
}


def get_spec(layer_id: str) -> LayerSpec:
    """Return the spec for `layer_id`, or raise with the reason it has none."""
    if layer_id in LAYER_SPECS:
        return LAYER_SPECS[layer_id]
    if layer_id in NON_EXTRACTABLE_LAYERS:
        raise KeyError(
            f"layer {layer_id!r} is not extractable: {NON_EXTRACTABLE_LAYERS[layer_id]}"
        )
    raise KeyError(
        f"unknown layer {layer_id!r}; extractable layers are {', '.join(EXTRACTABLE_LAYERS)}"
    )


def verse_lines(verse: dict) -> list[str]:
    """The verse text as numbered lines, preferring `lines[]` over one blob."""
    lines = verse.get("lines") or []
    texts = [str(line.get("text", "")).strip() for line in lines if line.get("text")]
    if texts:
        return texts
    text = str(verse.get("sangamTamil") or "").strip()
    return [text] if text else []


def build_extraction_prompt(
    layer_id: str, verse: dict, *, edition_note: bool = False
) -> tuple[str, str]:
    """Return `(system, user)` prompts for extracting `layer_id` from `verse`.

    `edition_note=True` adds `SOURCE_EDITION_NOTE`, which tells the model that
    the source edition joins and splits words its own way. Without it, models
    gloss fragments such as "வனப்பின்னா" as if they were single words.
    """
    spec = get_spec(layer_id)
    lines = verse_lines(verse)
    if not lines:
        raise ValueError(f"verse {verse.get('id')!r} has no source text to extract from")

    parts = [
        "நீங்கள் சங்க இலக்கியப் பாடல்களுக்கான ஆய்வுத் தரவு பிரிப்பாளர் (corpus layer extractor).",
        EXTRACTION_CONTRACT,
    ]
    if edition_note:
        parts.append(SOURCE_EDITION_NOTE)
    parts.append(spec.instruction)
    system = "\n\n".join(parts)

    header = [
        f"பாடல்: {verse.get('poem') or 'தெரியவில்லை'}",
        f"எண்: {verse.get('number') or verse.get('sectionNumber') or 'தெரியவில்லை'}",
    ]
    if verse.get("poet"):
        header.append(f"புலவர்: {verse['poet']}")
    if verse.get("tinai") and verse["tinai"] != "unknown":
        header.append(f"திணை: {verse['tinai']}")

    numbered = "\n".join(f"{i}. {text}" for i, text in enumerate(lines, start=1))
    user = "\n".join(
        header
        + [
            "",
            "மூலப் பாடல் வரிகள்:",
            numbered,
            "",
            f"இப்பாடலுக்கான '{spec.tamil_name}' அடுக்கை மட்டும் மேலே உள்ள வெளியீட்டு வடிவில் தருக.",
        ]
    )
    return system, user

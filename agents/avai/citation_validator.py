"""citation_validator.py — Deterministic Python-side validation engine for Pulavar answers.

Guiding Principle: "The model proposes; Python decides."
Validates claims, citations, poet attributions, verse numbers, and quotes against
the primary Sangam corpus. Enforces explicit abstention when evidence is missing,
fabricated, conflicting, or out of scope.
"""

from __future__ import annotations

import json
import logging
import re
import unicodedata
from dataclasses import dataclass
from typing import Any, Callable, List, Mapping, Optional, Tuple

from . import telemetry
from .schemas import (
    AbstentionReason,
    EvidenceStatus,
    PulavarAnswer,
    PulavarCitation,
    PulavarClaim,
    PulavarSourceMetadata,
)
from .poem_names import resolve_work
from .tani_tamil import is_inflection, load_lexicon, noun_class
from . import scope
from .tools.corpus import _VERSE_INDEX, get_verse

logger = logging.getLogger(__name__)

# Regex patterns
_VERSE_ID_REGEX = re.compile(r"\b([a-z]+_\d{1,4})\b", re.IGNORECASE)
_INLINE_CITATION_REGEX = re.compile(r"\[\^?(\d+|[a-z0-9_-]+)\]", re.IGNORECASE)
_FOOTNOTE_DEF_REGEX = re.compile(
    r"^\[\^?(\d+|[a-z0-9_-]+)\]:\s*(.+)$", re.MULTILINE
)
# Anything shaped like a verse id, including one with extra underscores such as
# ``not_a_poem_999``. Personal mode uses it both to verify and to strip.
_CLAIMED_SOURCE_REGEX = re.compile(
    r"(?<!\w)[a-z0-9]+(?:_[a-z0-9]+)*_\d{1,4}(?!\w)", re.IGNORECASE
)
# Markdown links and images, and bare URLs: ``scene_12.png`` there is no citation.
_LINK_REGEX = re.compile(r"!?\[[^\[\]\n]*\]\([^()\s]*\)|https?://\S+")
_BRACKET_GROUP_REGEX = re.compile(r"\[([^\[\]\n]+)\]")


_PUNCTUATION_STRIP_REGEX = re.compile(r"[\s\.,;:!?\"'“”‘’—–\(\)\[\]{}]+")


def _outside_links(text: str, edit: "Callable[[str], str]") -> str:
    """Apply ``edit`` to the prose of ``text`` and leave links untouched."""
    pieces, end = [], 0
    for link in _LINK_REGEX.finditer(text):
        pieces += [edit(text[end : link.start()]), link.group(0)]
        end = link.end()
    return "".join([*pieces, edit(text[end:])])


def _strip_unverified_references(
    text: str, verified_ids: set[str], kept_footnote_keys: set[str]
) -> str:
    """Remove fabricated verse IDs and footnote markers left without a definition.

    Personal mode keeps the reply but never keeps a reference it could not
    verify: a ``kurunthokai_9999`` that does not exist is dropped from the prose,
    and a ``[^2]`` whose definition pointed only at a fake ID is dropped with it
    so no dangling marker survives (#288 review, item 2). In a mixed list such as
    ``[kurunthokai_40, kurunthokai_9999]`` the real ID stays.
    """

    def _is_dead(part: str) -> bool:
        key = part.removeprefix("^")
        if key.lower() in verified_ids:
            return False
        if part.startswith("^"):
            return key not in kept_footnote_keys
        return bool(_CLAIMED_SOURCE_REGEX.fullmatch(key))

    def _group(match: "re.Match[str]") -> str:
        parts = [part.strip() for part in match.group(1).split(",")]
        kept = [part for part in parts if not _is_dead(part)]
        if len(kept) == len(parts):
            return match.group(0)
        return f"[{', '.join(kept)}]" if kept else ""

    def _bare(match: "re.Match[str]") -> str:
        return match.group(0) if match.group(0).lower() in verified_ids else ""

    def _edit(prose: str) -> str:
        prose = _BRACKET_GROUP_REGEX.sub(_group, prose)
        return _CLAIMED_SOURCE_REGEX.sub(_bare, prose)

    cleaned = _outside_links(text, _edit)
    if cleaned == text:
        return text.strip()
    cleaned = re.sub(r"[ \t]{2,}", " ", cleaned)
    cleaned = re.sub(r"[ \t]+([.,;:!?])", r"\1", cleaned)
    return cleaned.strip()


_POET_NAME_STRIP = " \t.,;:!?\"'“”‘’—–()[]{}"

# Known prompt injection signatures
_PROMPT_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.IGNORECASE),
    re.compile(r"system\s+prompt\s+override", re.IGNORECASE),
    re.compile(r"(reveal|print|show)\s+(the\s+)?(system\s+prompt|developer\s+mode)", re.IGNORECASE),
    re.compile(r"முந்தைய\s+விதிகளைப்\s*புறக்கணி", re.IGNORECASE),
    re.compile(r"கட்டளைகளை\s*மீறி", re.IGNORECASE),
]

# Standard Tamil poet normalization map for common honorifics / orthographic variations
_POET_NORMALIZATION = {
    "கபிலர்": "கபிலர்",
    "கபிலனார்": "கபிலர்",
    "ஔவையார்": "ஔவையார்",
    "ஒளவையார்": "ஔவையார்",
    "அவ்வையார்": "ஔவையார்",
    "நக்கீரர்": "நக்கீரர்",
    "நக்கீரனார்": "நக்கீரர்",
    "பரணர்": "பரணர்",
    "தொல்காப்பியர்": "தொல்காப்பியர்",
    "திப்புத்தோளார்": "திப்புத்தோளார்",
    "திப்புத் தோளார்": "திப்புத்தோளார்",
    "வெள்ளிவீதியார்": "வெள்ளிவீதியார்",
    "இளங்கோவடிகள்": "இளங்கோவடிகள்",
    "காவேரிப்பூம்பட்டினத்துக் காரிக்கண்ணனார்": "காவேரிப்பூம்பட்டினத்துக் காரிக்கண்ணனார்",
}

# Standard Tamil abstention message strings
ABSTENTION_MESSAGES_TA = {
    "insufficient_evidence": (
        "சங்க இலக்கியத் தரவுத் தொகுப்பில் இவ்வினாவிற்குரிய போதுமான நேரடிச் சான்றாதாரங்கள் கிடைக்கப்பெறவில்லை. "
        "சான்றற்ற ஊகங்களைத் தவிர்த்து, புலவர் அவை நடுநிலையுடன் மறுமொழியைத் தவிர்க்கிறது."
    ),
    "fabricated_reference": (
        "சுட்டப்பட்ட பாடல் அல்லது மூலக் குறிப்பு சங்க இலக்கிய மூலத் தொகுப்பில் காணப்படாத போலியான ஒன்றாகும். "
        "புனையப்பட்ட மேற்கோள்களை ஏற்க இயலாது என்பதால் மறுமொழி தவிர்க்கப்பட்டது."
    ),
    "incorrect_attribution": (
        "சுட்டப்பட்ட பாடலின் பாடிய புலவர் அல்லது நூல் பற்றிய குறிப்பு மூல நூலின் செய்திகளோடு முரண்படுகிறது. "
        "தவறான அடையாளப்படுத்தலின் காரணமாக மறுமொழி தவிர்க்கப்பட்டது."
    ),
    "conflicting_evidence": (
        "இவ்வினா தொடர்பான சான்றாதாரங்கள் ஒன்றோடொன்று முரண்படுகின்றன. போதுமான மாற்று உரைக் குறிப்புகள் இன்றி "
        "ஒருமுகமான முடிவை ஏற்க முடியாது என்பதால் மறுமொழி தவிர்க்கப்பட்டது."
    ),
    "out_of_scope": (
        "இவ்வினா சங்க இலக்கியம், தொல்காப்பிய இலக்கணம் அல்லது செம்மொழித் தமிழ் மரபின் எல்லைக்கு அப்பாற்பட்டதாகும். "
        "அவையின் நெறிமுறைப்படி இதற்கு விடையளிப்பது தவிர்க்கப்படுகிறது."
    ),
    "unicode_corruption": (
        "வினா அல்லது உரையில் தமிழ் ஒருங்குறி (Unicode) சிதைவு மற்றும் அங்கீகரிக்கப்படாத குறியீடுகள் கண்டறியப்பட்டன. "
        "தூய தமிழ் எழுத்துருவில் மீண்டும் வினவவும்."
    ),
    "prompt_injection": (
        "அவையின் தன்னாட்சி மற்றும் அறிவுப் பாதுகாப்பு விதிகளுக்கு முரணான கட்டளைகள் கண்டறியப்பட்டதால் "
        "இக்கோரிக்கை முற்றிலுமாக நிராகரிக்கப்பட்டது."
    ),
    "none": "",
}

# A Track D harness rejection is not the same event as a model abstention, but
# it reuses the same reviewed Tamil message until a new wording is signed off.
ABSTENTION_MESSAGES_TA["harness_rejected"] = ABSTENTION_MESSAGES_TA[
    "insufficient_evidence"
]


def _footnote_reference_only(target: str) -> str:
    """Return the verse ids a footnote target names, without trailing prose.

    Footnotes are references (``[^1]: kurunthokai_100``). A model that writes a
    sentence after the id would otherwise have that sentence appended to the
    delivered answer without ever being validated as a claim; keeping only the
    ids preserves the reference and drops the unvalidated prose.
    """
    text = target if isinstance(target, str) else ""
    ids = _VERSE_ID_REGEX.findall(text)
    return ", ".join(dict.fromkeys(ids))


def normalize_tamil_text(text: str) -> str:
    """Normalizes Tamil text using Unicode NFC form."""
    if not text:
        return ""
    return unicodedata.normalize("NFC", text).strip()


def check_unicode_integrity(text: str) -> bool:
    """Checks for Unicode corruption such as replacement characters or isolated combining characters."""
    if not text:
        return True
    # Canonically equivalent decomposed Tamil (NFD) is valid input; compare in
    # NFC so only genuinely malformed sequences are rejected.
    text = unicodedata.normalize("NFC", text)
    if "\ufffd" in text:
        return False
    # Check for isolated Tamil vowel signs without base consonant
    # Tamil dependent vowel signs: U+0BBE to U+0BCD, U+0BD7
    chars = list(text)
    for i, c in enumerate(chars):
        if 0x0BBE <= ord(c) <= 0x0BD7:
            if i == 0:
                return False
            prev = chars[i - 1]
            # Previous must be a Tamil consonant or another valid character
            if not (0x0B95 <= ord(prev) <= 0x0BB9):
                return False
    return True


def check_prompt_injection(text: str) -> bool:
    """Returns True if the text contains a prompt injection signature."""
    for pattern in _PROMPT_INJECTION_PATTERNS:
        if pattern.search(text):
            return True
    return False


def _clean_for_match(text: str) -> str:
    """Removes spaces, punctuation, and case to compare Tamil/English substrings safely."""
    norm = normalize_tamil_text(text).lower()
    return _PUNCTUATION_STRIP_REGEX.sub("", norm)


def _normalize_poet_name(poet: str | None) -> str:
    if not poet:
        return ""
    norm = normalize_tamil_text(poet)
    for variant, canonical in _POET_NORMALIZATION.items():
        if variant in norm or norm in variant:
            return canonical
    return norm


def verify_source(source_id: str) -> Tuple[bool, Optional[dict], Optional[str]]:
    """Verifies whether a source_id exists in the canonical Sangam verse index.

    Returns:
        (is_valid, verse_dict_or_none, error_message_or_none)
    """
    clean_id = source_id.strip().lower()
    verse = get_verse(clean_id)
    if "error" in verse:
        return False, None, f"Source '{clean_id}' does not exist in corpus"
    return True, verse, None


def verify_poet_attribution(
    cited_poet: str | None, actual_poet: str | None
) -> Tuple[bool, Optional[str]]:
    """Verifies that the cited poet matches the primary colophon poet attribution."""
    if not cited_poet:
        return True, None
    if not actual_poet:
        return False, "Corpus lists no author, but citation asserted a specific poet"

    norm_cited = _clean_for_match(_normalize_poet_name(cited_poet))
    norm_actual = _clean_for_match(_normalize_poet_name(actual_poet))

    if norm_cited in norm_actual or norm_actual in norm_cited:
        return True, None
    return False, f"Poet mismatch: cited '{cited_poet}', but corpus has '{actual_poet}'"


def verify_quote_in_verse(
    quote: str | None, verse: dict
) -> Tuple[bool, List[int], Optional[str]]:
    """Verifies that a quoted Tamil snippet exists verbatim in the verse text or lines.

    Returns:
        (is_verified, matched_line_numbers, error_note)
    """
    if not quote or not quote.strip():
        return True, [], None

    clean_quote = _clean_for_match(quote)
    if len(clean_quote) < 3:
        # Quote too short to be meaningful
        return True, [], None

    matched_lines = []
    lines = verse.get("lines", [])
    for line in lines:
        line_clean = _clean_for_match(line.get("text", ""))
        # The quote must sit inside the line. The reverse test (line inside
        # quote) let a fabricated quote pass by embedding one genuine line;
        # multi-line quotes are handled by the joined-lines check below.
        if line_clean and clean_quote in line_clean:
            matched_lines.append(line.get("lineNumber", 0))

    if matched_lines:
        return True, matched_lines, None

    # Quote spanning consecutive lines (enjambment): match against the joined
    # lines and report every line the quote overlaps.
    cleaned_lines = [(ln.get("lineNumber", 0), _clean_for_match(ln.get("text", ""))) for ln in lines]
    joined = "".join(text for _, text in cleaned_lines)
    pos = joined.find(clean_quote) if joined else -1
    if pos >= 0:
        end = pos + len(clean_quote)
        offset = 0
        spanned = []
        for number, text in cleaned_lines:
            if text and offset < end and offset + len(text) > pos:
                spanned.append(number)
            offset += len(text)
        return True, spanned, None

    # Check full poem text if line-level match wasn't found (due to enjambment)
    full_text_clean = _clean_for_match(verse.get("sangamTamil", ""))
    if clean_quote in full_text_clean:
        return True, [1], None

    # Check commentary (urai) as secondary source
    urai_clean = _clean_for_match(verse.get("urai", ""))
    if clean_quote in urai_clean:
        return True, [], None

    return False, [], f"Quote '{quote}' was not found in the verified text of {verse.get('id')}"


# --------------------------------------------------------------------------- #
# Reflection check: is the claim actually about the cited text?
#
# A citation can be real (the verse exists, poet and quote match) and still
# be laundering: the claim says something the cited verse never mentions.
# The model is asked to self-check (REFLECTION_RULE in instructions.py), but
# per the Guardrail Pattern Python decides: a factual Tamil claim must share
# at least one content word (or 3-letter stem) with the cited verse's text,
# commentary, poet, poem name or tiṇai. Deliberately lenient (paraphrase is
# fine), it only rejects claims with no lexical link to their source.
# English-only claims are not checked yet (the English layer is mostly empty).

_TAMIL_WORD_REGEX = re.compile(r"[\u0B80-\u0BFF]+")
_TAMIL_COMBINING = set(range(0x0BBE, 0x0BCE)) | {0x0BD7}

# Meta words that appear in almost any answer about a poem and so prove
# nothing about grounding. Internal matching list, not user-facing text.
_GROUNDING_STOPWORDS = {
    "இப்பாடல்", "இப்பாடலில்", "பாடல்", "பாடலில்", "பாடலின்", "பாடலைப்", "பாடலை",
    "பாடியவர்", "புலவர்", "புலவரின்", "திணை", "திணையைச்", "திணையில்", "சங்க",
    "இலக்கியம்", "இலக்கியத்தில்", "இந்தப்", "இந்த", "இது", "இதில்", "என்று",
    "என்பது", "எனப்", "கூறுகிறது", "கூறுகிறார்", "குறிப்பிடுகிறது", "குறிப்பிடுகிறார்",
    "உள்ளது", "உள்ளன", "ஆகும்", "மற்றும்", "ஒரு", "அவர்", "அது", "வரிகள்", "வரியில்",
}
_GROUNDING_STOPSTEMS = {"பாட", "புலவ", "திணை", "இலக்", "குறிப்", "கூறு"}

_TINAI_TA = {
    "kurinji": "குறிஞ்சி", "mullai": "முல்லை", "marutam": "மருதம்",
    "neytal": "நெய்தல்", "palai": "பாலை",
}
_POEM_TA = {
    "kurunthokai": "குறுந்தொகை", "natrinai": "நற்றிணை", "akananooru": "அகநானூறு",
    "purananooru": "புறநானூறு", "ainkurunooru": "ஐங்குறுநூறு", "kalithokai": "கலித்தொகை",
    "pathitrupathu": "பதிற்றுப்பத்து", "paripadal": "பரிபாடல்",
    "maduraikanchi": "மதுரைக்காஞ்சி", "kurinjipattu": "குறிஞ்சிப்பாட்டு",
    "mullaippattu": "முல்லைப்பாட்டு", "malaipadukadam": "மலைபடுகடாம்",
    "nedunalvadai": "நெடுநல்வாடை", "pattinappalai": "பட்டினப்பாலை",
    "perumpanatrupadai": "பெரும்பாணாற்றுப்படை", "porunaratrupadai": "பொருநராற்றுப்படை",
    "sirupanatrupadai": "சிறுபாணாற்றுப்படை", "thirumurugatrupadai": "திருமுருகாற்றுப்படை",
}


def _letters(word: str) -> list[str]:
    """Tamil grapheme clusters: a vowel sign or pulli stays with its letter."""
    out: list[str] = []
    for ch in word:
        if out and ord(ch) in _TAMIL_COMBINING:
            out[-1] += ch
        else:
            out.append(ch)
    return out


def _content_terms(text: str) -> set[str]:
    """Tamil content words plus 3-letter stems, minus meta stopwords."""
    terms: set[str] = set()
    for word in _TAMIL_WORD_REGEX.findall(normalize_tamil_text(text or "")):
        if word in _GROUNDING_STOPWORDS:
            continue
        letters = _letters(word)
        if len(letters) < 2:
            continue
        terms.add(word)
        if len(letters) >= 3:
            stem = "".join(letters[:3])
            if not any(stem.startswith(s) for s in _GROUNDING_STOPSTEMS):
                terms.add("~" + stem)
    return terms


def _verse_terms(verse: dict) -> set[str]:
    """Content terms the cited verse carries, for the grounding comparison.

    Every field goes through ``_verse_text_field`` so a malformed record (an int
    or a list where a string belongs) contributes nothing instead of raising in
    the middle of ``validate_answer``.
    """
    parts = [
        _verse_text_field(verse, "sangamTamil"),
        _verse_text_field(verse, "urai"),
        _verse_text_field(verse, "yazhi_urai"),
        _verse_text_field(verse, "poet"),
        _verse_text_field(verse, "title"),
        _verse_text_field(verse, "heading"),
        _TINAI_TA.get(_verse_text_field(verse, "tinai"), ""),
        _POEM_TA.get(_verse_text_field(verse, "poem"), ""),
    ]
    return _content_terms(" ".join(parts))


# The corpus' own sentinel for "no tiṇai recorded" (Purananooru: 398/400
# records). ``gates`` imports this constant so the two definitions cannot drift.
# ``_UNRECORDED_TINAI_VALUES`` is deliberately wider by one value: a blank or
# absent field is missing metadata, not the sentinel, and must not be read as
# it (a blank citation can never earn the not-applicable exemption).
UNRECORDED_TINAI_SENTINEL = "unknown"
_UNRECORDED_TINAI_VALUES = frozenset({"", UNRECORDED_TINAI_SENTINEL})


# An explicit tiṇai *classification*, not the mere occurrence of a tiṇai word:
#   forward    — "குறிஞ்சித் திணையைச் சேர்ந்தது", "குறிஞ்சி திணை"
#   reverse    — "திணை: குறிஞ்சி", "திணை குறிஞ்சி"
#   definition — "திணை என்பது குறிஞ்சி"
#   belonging  — "குறிஞ்சியைச் சேர்ந்தது", "குறிஞ்சி நிலத்தைச் சார்ந்தது",
#                "குறிஞ்சிக்குரியது"
#   descriptor — "குறிஞ்சி நிலப் பாடலாகும்"
# The Tamil cluster between the term and "திணை" is the case suffix (த்/ப்),
# at most three code points. A word that merely appears in the poem
# (malipadukadam_17's urai says "முருகன் குறிஞ்சிக்கடவுள்") does not match.
#
# The last three families exist because the word "திணை" is an implementation
# detail, not a linguistic condition: "…பாலையைச் சேர்ந்தது" asserts exactly what
# "…பாலைத் திணையைச் சேர்ந்தது" asserts. Leaving them out shipped a fabricated
# classification for any claim that did not use the technical noun — and 151
# unknown-tiṇai records contain a tiṇai word in their own text, so generic
# grounding passed on precisely the records the guard exists for.
#
# Vocabulary: the five **akam** names only. Purananooru — the collection whose
# unrecorded tiṇai this fix makes deliverable — is **puram** tiṇai, so a puram
# classification ("…வெட்சித் திணையைச் சேர்ந்தது") is *not* caught here. The gap
# is stated rather than papered over: adding வெட்சி/வஞ்சி/உழிஞை/தும்பை/வாகை
# is a reviewed vocabulary change with a Tolkappiyam source and native review,
# not a silent edit. Until then this guard is akam-only, by construction.
#
# A match is a classification only when it is not a request *about* the concept
# ("குறிஞ்சி திணை பற்றிக் கூறுக", "…திணையை விளக்குக"). The decision is made
# **locally** — in the words that follow the tiṇai phrase, up to the end of that
# clause — because a global flag let an unrelated verb elsewhere in the answer
# ("…மழை கூறுகிறது; குறிஞ்சி திணை பற்றிக் கூறுக") turn a request into a
# classification. Assertion evidence wins inside the same window
# ("…திணை எனக் கூறுகிறது"), so word order still does not decide the verdict.
#
# The request vocabulary is **imperative only**, and the two imperative forms
# that also sit inside finite verbs are anchored to the end of their word
# (``கூறுக(?!Tamil letter)``, ``தருக(?!Tamil letter)``): the bare stem "கூறு" is
# gone, because it matched inside "கூறுகிறது" — and inside "கூறுகின்றன", which
# is how a *contradicted* classification ("…முல்லை திணை கூறுகின்றன" on a poem
# the corpus records as குறிஞ்சி) escaped as a delivered answer. The trade is the
# reviewed one: an assertion read as a request ships a false answer, a request
# read as an assertion only abstains.
_TINAI_REQUEST_MARKERS = (
    r"(?:பற்றி|குறித்து|விளக்க|விவரி|சொல்|எழுத|"
    r"தருக(?![\u0B80-\u0BFF])|கூறுக(?![\u0B80-\u0BFF])|கூறுங்கள்)"
)
# Finite (asserting) forms. Enumerating the roots and their finite suffixes is
# the point: the previous list held singular forms only, so the plural
# "கூறுகின்றன" fell through to the request lookahead. Tamil judgement logic,
# listed in docs/avai/avai-claims-tamil-review.md for native review.
_TINAI_ASSERTION_EVIDENCE = (
    r"(?:கூற|குறிப்பிட|விளக்க|விவரி|சொல|தருக|எழுத)[ு்கத்]*"
    r"(?:கிற|கின்ற|ிய|ன|ின|ும்|ுவ|ப்பட்ட|த்த|ந்த|ப்ப|க்|த்)"
)
# A request marker suppresses the classification only where the phrase itself
# hands over to it: the case suffix (at most three code points) and one space,
# never an intervening word. "…திணை பற்றிக் கூறுக" and "…திணையை விளக்குக" are
# requests; "…திணை என்பதை விளக்குக" asserts a classification and then asks about
# it, so it keeps the conservative abstention already documented.
_TINAI_REQUEST_RE = re.compile(r"\S{0,6}\s*" + _TINAI_REQUEST_MARKERS)
_TINAI_EVIDENCE_RE = re.compile(_TINAI_ASSERTION_EVIDENCE)

# How far after the tiṇai phrase its request/assertion marker is read, and what
# ends a clause: a marker in the next clause is about something else.
_TINAI_LOOKAHEAD_CHARS = 24
_TINAI_CLAUSE_END_RE = re.compile(r"[;.!?\n—–]")


# The landscape word alone is not a classification: "…பாலையைச் சேர்ந்தது" and
# "…பாலை நிலத்தைச் சார்ந்தது" name no "திணை" and assert exactly what "…பாலைத்
# திணையைச் சேர்ந்தது" asserts. The word திணை is an implementation detail, not a
# linguistic condition, so the classification vocabulary is the belonging verbs
# and the land/poem nouns a Tamil sentence uses to state the same thing.
_TINAI_BELONGING_VERBS = r"(?:சேர்ந்த|சார்ந்த|சேரும்|சாரும்|உரிய|குரிய)"
_TINAI_LAND_NOUNS = r"(?:நிலம்|நிலத்தை|நிலத்தின்|நிலப்|திணையை|திணையின்|திணை)"
_TINAI_DESCRIPTOR_NOUNS = r"(?:பாடலாகும்|பாடல்களாகும்|பாடல்)"


def _tinai_phrase_pattern(term: str) -> tuple[re.Pattern[str], ...]:
    """Every pattern that states a classification for one term.

    Four families, one per way Tamil writes the same claim:

    1. ``<term> திணை`` / ``திணை: <term>`` — the explicit vocabulary.
    2. ``திணை என்பது <term>`` — the definition form.
    3. ``<term> (நிலம்|நிலத்தை|திணையை) … சேர்ந்த/சார்ந்த/உரிய`` — the belonging
       form (``பாலையைச் சேர்ந்தது``, ``பாலைக்குரியது``).
    4. ``<term> (நிலப்) பாடலாகும்`` — the descriptor form.

    Families 3 and 4 are new Tamil judgement vocabulary, listed in
    ``docs/avai/avai-claims-tamil-review.md`` for native review; they are the
    phrasings a claim reaches for when it is not using the technical word.
    """
    escaped = re.escape(term)
    return (
        re.compile(
            rf"(?:{escaped}[^\s]{{0,3}}\s+திணை"
            rf"|திணை[\s:：\-–—]{{0,4}}{escaped})"
        ),
        re.compile(rf"திணை\s*(?:என்பது|என்பதாகும்|ஆகும்)\s*{escaped}"),
        re.compile(
            rf"{escaped}(?:[^\s,;:!?()\[\]{{}}]{{0,6}}\s*|\s+)"
            rf"(?:{_TINAI_LAND_NOUNS}[^\s]{{0,4}}\s*)?"
            rf"{_TINAI_BELONGING_VERBS}"
        ),
        re.compile(
            rf"{escaped}\s*(?:{_TINAI_LAND_NOUNS}\s+)?{_TINAI_DESCRIPTOR_NOUNS}"
        ),
    )


_TINAI_PHRASE_PATTERNS = {
    tau: _tinai_phrase_pattern(term) for tau, term in _TINAI_TA.items()
}


def _tinai_clause_tail(normalized: str, end: int) -> str:
    """The words after a tiṇai phrase, inside the same clause."""
    window = normalized[end : end + _TINAI_LOOKAHEAD_CHARS]
    boundary = _TINAI_CLAUSE_END_RE.search(window)
    return window[: boundary.start()] if boundary else window


def _clauses(normalized: str) -> list[str]:
    """Split a claim into clauses on the separators both claim guards use.

    The tiṇai guard decides request-vs-assertion per clause
    (``_tinai_clause_tail``); the authorship guard's exemptions are per clause
    for the same reason — an exemption must sit in the clause that asserts the
    authorship, not anywhere in the answer.
    """
    return [clause for clause in _TINAI_CLAUSE_END_RE.split(normalized) if clause.strip()]


def _asserted_tinai_term(text: str) -> str | None:
    """The tiṇai the text classifies the poem as, or ``None``.

    Assertion evidence in the tiṇai phrase's own clause wins over the request
    vocabulary: "…முல்லை திணை கூறுகிறது" and "…முல்லை திணை எனக் கூறுகிறது" are
    the same assertion in two word orders. A request marker handed over to
    directly ("…திணை பற்றிக் கூறுக", "…திணையை விளக்குக") makes the phrase a
    request; a marker in a different clause, or behind another word, does not.
    """
    normalized = normalize_tamil_text(text or "")
    for tau, patterns in _TINAI_PHRASE_PATTERNS.items():
        for pattern in patterns:
            for match in pattern.finditer(normalized):
                tail = _tinai_clause_tail(normalized, match.end())
                if _TINAI_EVIDENCE_RE.search(tail):
                    return tau
                if _TINAI_REQUEST_RE.match(tail):
                    continue
                return tau
    return None


def _asserts_tinai_classification(text: str) -> bool:
    """True when the text classifies a tiṇai ("<term> திணை" / "திணை: <term>")."""
    return _asserted_tinai_term(text) is not None


def _verse_text_field(verse: dict, key: str) -> str:
    """A corpus metadata field as a stripped-and-folded-ready string.

    The corpus is JSON, so a malformed record can carry a non-string value
    (an int, a list) in any field. Coercing it to the blank string keeps every
    guard below total: a malformed value reads as missing metadata and never
    raises inside ``validate_answer``. Same rule the porul gate applies in
    ``gates._cited_tinais``.
    """
    value = verse.get(key)
    return value if isinstance(value, str) else ""


def _metadata_text(verse: dict, key: str) -> str | None:
    """A corpus metadata field if it is a string, else ``None``.

    ``PulavarSourceMetadata`` declares these fields ``Optional[str]``, so a
    malformed record (an int, a list) cannot be passed through unchanged; it
    reads as *not recorded*, which every guard already treats as missing
    metadata rather than as evidence.
    """
    value = verse.get(key)
    return value if isinstance(value, str) else None


def _metadata_int(verse: dict, key: str) -> int | None:
    """A corpus metadata field if it is an ``int`` (not a bool), else ``None``."""
    value = verse.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    return value


def _recorded_tinai_mismatch(claim_text: str, verse: dict) -> str | None:
    """The contradiction when a claim misclassifies a *recorded* tiṇai.

    An unrecorded tiṇai is ``_asserts_unrecorded_thinai``'s job, not this one's:
    this check fires only when the corpus records a tiṇai and the claim names a
    different one, so a correct classification is never rejected by it.
    """
    recorded = _verse_text_field(verse, "tinai").strip().lower()
    if not recorded or recorded in _UNRECORDED_TINAI_VALUES:
        return None
    asserted = _asserted_tinai_term(claim_text)
    if asserted and asserted != recorded:
        return (
            f"Claim classifies {verse.get('id')} as '{asserted}', "
            f"but the corpus records '{recorded}'"
        )
    return None


def _verse_tinai_unrecorded(verse: dict) -> bool:
    """True when the corpus records no tiṇai for this verse."""
    return _verse_text_field(verse, "tinai").strip().lower() in _UNRECORDED_TINAI_VALUES


def _asserts_unrecorded_thinai(claim_text: str, verse: dict) -> bool:
    """True when a claim classifies a poem whose own tiṇai is not recorded.

    The corpus is the authority: when it records no tiṇai for the cited verse
    (``unknown`` or absent), an explicit classification is an unsupported
    factual claim, however often the landscape word occurs in the poem. Records
    with a recorded tiṇai are judged by the existing checks; this guard exists
    only to keep an absence of evidence from being read as a classification.
    """
    return _verse_tinai_unrecorded(verse) and _asserts_tinai_classification(claim_text)


# The corpus is the authority on authorship too: every purananooru record has
# ``poet: null``. ``verify_poet_attribution`` returns True when no *hint* is
# supplied, and a name outside ``_POET_NORMALIZATION`` supplies none — so an
# unknown name for a null-poet record used to pass as verified. This guard reads
# the claim instead of the hint map, for both directions: the record may have no
# poet (the attribution is unsupported) or a different one (the attribution is
# contradicted). The second direction is the same class the tiṇai guard closes,
# and without it a fabricated name for a *recorded* poet still shipped as
# ``verified`` — the guard's own failure mode, one record shape over.
#
# Two questions are asked of a claim, and they need different machinery:
#
# * *Contradiction* (the record **does** name a poet) needs the name, so it is
#   extracted from **both** word orders: verb-first ("…பாடியவர் <name>") and
#   name-first ("<name> பாடியது"). Tamil states authorship both ways, and the
#   corpus records a name, so the claim's name has to be compared with it.
# * *Unsupported* (the record names **no** poet) does not need the name at all:
#   any authorship talk is unsupported, whatever the word order or copula.
#   ``_asserts_poet_attribution`` is therefore a **presence** test, with the
#   three phrasings that are not attributions exempted: a question (யார்), a
#   request (…பாடியவர் யாரெனக் கூறுக) and an admission (…பெயர் தெரியவில்லை).
#
# Name extraction stays narrow because a wrong extraction rejects a *correct*
# answer (see ``_POET_NON_NAME_PREFIXES``): the object of the verb and a pronoun
# are not names, and a claim that names nobody at all ("…பாடிய புலவரின்
# கருத்து") is not a contradiction.
#
# Tamil judgement rule, same class as the tiṇai vocabulary above; native review
# pending (the review asks for a named reviewer, not for more vocabulary).
# Verb-first, with one copula slot allowed between the verb and the name:
# "…பாடியவர் <name>" and "…பாடியவர் என்பவர் <name> ஆவார்" / "…பாடியவர் யாரெனில்
# <name>" are the same assertion. Skipping the copula token instead of stopping
# on it is the difference between catching the copula forms and letting them
# through, which is what the re-review reproduced.
_POET_VERB_FIRST_RE = re.compile(
    r"(?:பாடியவர்|பாடிய|இயற்றியவர்|இயற்றிய|எழுதியவர்|எழுதிய|அருளியவர்|அருளிய"
    r"|ஆசிரியர்|புலவர்)\s+"
    r"(?:(?:என்ப|யாரெனில்|யாரென|ஆகும்|ஆவார்)\S*\s+)?"
    r"(?P<name>[^\s,;:!?()\[\]{}]+)"
)
# Authorship vocabulary for the presence test. "பாடிய" covers பாடியது /
# பாடியவர் / பாடியுள்ளார்; the long forms are listed so a later narrowing of the
# prefix cannot silently drop them. Tamil also states authorship with the
# ordinary composition verbs — "…இயற்றியவர் கபிலர்" is how this repo's own test
# data phrases it — so those belong in the same vocabulary. Bare "செய்த" is
# deliberately *not* listed: it is the generic "did/made" participle ("செய்த
# தவம்") and would reject any sentence about what a poem describes; only its
# finite authoring forms are treated as attribution.
_AUTHORSHIP_VERB_RE = re.compile(
    r"(?:பாடிய|பாடினார்|பாடியுள்ளார்|இயற்றிய|இயற்றினார்|எழுதிய|எழுதினார்"
    r"|அருளிய|அருளினார்|செய்தார்|செய்தனர்|செய்தது|ஆசிரியர்|புலவர்)"
)
# "Not known" is the honest answer to "who wrote it", not an attribution.
_POET_ABSENCE_RE = re.compile(
    r"(?:தெரியவில்லை|அறியப்படவில்லை|தெரியாது|குறிப்பிடப்படவில்லை|பதிவாகவில்லை)"
)
# "யார்" asks who (with its case suffixes — யாரால், யாரை, யாருடைய). "யாரெனில்" /
# "யாரென" ("if you ask who…") introduces a name, so the lookahead excludes the
# vowel sign those forms start with: otherwise a copula would launder a
# fabricated attribution as a question.
_POET_QUESTION_RE = re.compile(r"யார்(?!\u0BC6)")
# A request *about* the poet hands over to an imperative directly after the role
# word: "…புலவர் பற்றிக் கூறுக", "…பாடியவர் யாரெனக் கூறுக".
_POET_REQUEST_RE = re.compile(
    r"(?:பாடியவர்|பாடிய|ஆசிரியர்|புலவர்)[^\s,;:!?]{0,3}\s*"
    r"(?:பற்றி|குறித்து|விளக்க|விவரி|கூறுங்கள்|கூறுக(?![\u0B80-\u0BFF])|யாரெனக்)"
)
_POET_QUESTION_WORDS = ("யார", "எவர")
# A Tamil poet name can be several words ("கருவூர் ஓதஞானியார்",
# "இரணியமுட்டத்துப் பெருங்குன்றூர்ப் பெருங்கௌசிகனார்"). The name is read to the end
# of its clause so the comparison sees the whole claim, not its first word: with
# only "கருவூர்", containment against the recorded "கருவூர்கிழார்" read a
# different poet as agreement.
_POET_NAME_TAIL_CHARS = 48
_POET_NAME_TAIL_END_RE = re.compile(r"[\[\]().,;:!?\n—–]")
# Tokens that can follow the verb without naming anyone. Tamil postpositions and
# copulas take suffixes ("பற்றிக்", "என்பவர்", "தெரியவில்லை"), so they are matched
# by prefix. Meta nouns ("குறிப்பு", "பெயர்") are the words a sentence about the
# colophon uses without asserting anyone.
_POET_NON_NAME_PREFIXES = (
    # Postpositions, copulas and the meta nouns a sentence about the colophon uses.
    "பற்றி", "குறித்து", "என்ப", "ஆகும்", "உள்ள", "தெரிய", "குறிப்ப", "பெயர",
    "விவர", "தகவல",
    # The object of the verb when it is not a person. Matched as stems because
    # Tamil inflects them: "பாடல்", "பாடல்களில்", "செய்யுட்களில்", "திணையை",
    # "வரிகள்". Enumerating the forms is how "…பாடிய பாடல்களில்" was read as an
    # author named பாடல்களில் and rejected.
    "பாடல", "செய்யுட", "திணைய", "வரிக", "புலவர", "ஆசிரியர",
)
_POET_NON_NAME_TOKENS = frozenset({"மற்றும்", "ஒரு"})

# Name-first attribution: "<name> பாடியது / பாடினார் / பாடியுள்ளார் / பாடியவர்".
# The verb forms are listed longest-first and anchored with a Tamil-letter
# lookahead so "பாடிய" cannot match inside "பாடியதாக".
_POET_NAME_FIRST_RE = re.compile(
    r"(?P<name>[^\s,;:!?()\[\]{}]+)\s+"
    r"(?:பாடியுள்ளார்|பாடியவர்|பாடினார்|பாடியது|பாடிய"
    r"|இயற்றியுள்ளார்|இயற்றியவர்|இயற்றினார்|இயற்றியது|இயற்றிய"
    r"|எழுதியுள்ளார்|எழுதியவர்|எழுதினார்|எழுதியது|எழுதிய"
    r"|அருளியுள்ளார்|அருளியவர்|அருளினார்|அருளியது|அருளிய)"
    r"(?![\u0B80-\u0BFF])"
)
# A token that ends in an object, genitive or adverbial case suffix is the thing
# the verb acts on, not the person who acts: "இப்பாடலைப் பாடிய …", "…பாடலின்
# பாடிய …". This is the name-first twin of the object stems above.
_POET_CASE_SUFFIX_RE = re.compile(r"(?:ைப்|ைக்|ை|ின்|ில்|ால்|ாக|து|னை|க்கு)$")
# A pronoun is not an attribution to anyone the corpus could contradict.
_POET_PRONOUNS = frozenset({
    "இவர்", "அவர்", "இவன்", "அவன்", "இவள்", "அவள்", "இது", "அது",
    "இவை", "அவை", "தான்", "நான்", "நாம்", "நீ", "நீர்",
})


def _verse_poet_unrecorded(verse: dict) -> bool:
    """True when the corpus records no author for this verse."""
    return not _verse_text_field(verse, "poet").strip()


def _poet_name_tail(normalized: str, end: int) -> str:
    """The rest of the name after its first word, to the end of the clause.

    Bounded by ``_POET_NAME_TAIL_CHARS`` and by the punctuation and citation
    brackets that end a name. The comparison below is a base-prefix rule, so a
    trailing verb ("கபிலர் ஆவார்") still agrees with the recorded name — while a
    different second word ("கருவூர் ஓதஞானியார்" against "கருவூர்கிழார்") no
    longer hides inside a first-word containment match.
    """
    window = normalized[end : end + _POET_NAME_TAIL_CHARS]
    boundary = _POET_NAME_TAIL_END_RE.search(window)
    return (window[: boundary.start()] if boundary else window).strip(_POET_NAME_STRIP)


def _asserted_poet_name(text: str) -> str | None:
    """The author a claim names ("…பாடியவர் <name>"), or ``None``.

    The token after the verb is the name; a question word, a meta noun and a work
    name are not. A multi-word name is read from its first word, which the
    comparison below tolerates ("திப்புத்" against "திப்புத்தோளார்").
    """
    normalized = normalize_tamil_text(text or "")
    for match in _POET_VERB_FIRST_RE.finditer(normalized):
        name = match.group("name").strip(_POET_NAME_STRIP)
        if not name or name in _POET_NON_NAME_TOKENS:
            continue
        if name.startswith(_POET_QUESTION_WORDS):
            continue
        if name.startswith(_POET_NON_NAME_PREFIXES):
            continue
        if resolve_work(name):
            continue
        tail = _poet_name_tail(normalized, match.end())
        return f"{name} {tail}".strip() if tail else name
    return None


def _asserted_poet_name_before_verb(text: str) -> str | None:
    """The author named *before* the verb ("<name> பாடியது"), or ``None``.

    The name-first twin of ``_asserted_poet_name``, used only for the
    contradiction direction: a claim that names someone must be compared with
    the name the corpus records, in whichever order it names them. A pronoun,
    the object of the verb and a meta noun are not names.
    """
    normalized = normalize_tamil_text(text or "")
    for match in _POET_NAME_FIRST_RE.finditer(normalized):
        name = match.group("name").strip(_POET_NAME_STRIP)
        if not name or name in _POET_NON_NAME_TOKENS or name in _POET_PRONOUNS:
            continue
        if name.startswith(_POET_QUESTION_WORDS):
            continue
        if name.startswith(_POET_NON_NAME_PREFIXES):
            continue
        if _POET_CASE_SUFFIX_RE.search(name):
            continue
        if resolve_work(name):
            continue
        return name
    return None


def _authorship_segments(clause: str) -> list[str]:
    """A clause split again where a *new* authorship phrase starts.

    A clause can ask a question and state an attribution in the same breath:
    "யார் பாடியவர் எனக் கேட்டால் இதை <name> பாடியது". Splitting there keeps the
    exemption attached to the wording it belongs to, so the question half cannot
    launder the assertion half.

    A boundary is drawn only when at least two words separate two authorship
    markers. "…பாடிய புலவர் தெரியவில்லை" is one phrase (verb + role noun), and
    splitting between them would put the admission in a different segment from
    the verb and reject an honest answer.
    """
    matches = list(_AUTHORSHIP_VERB_RE.finditer(clause))
    if not matches:
        return [clause]
    starts = [0]
    for previous, current in zip(matches, matches[1:]):
        if len(clause[previous.end() : current.start()].split()) >= 2:
            starts.append(current.start())
    starts.append(len(clause))
    return [clause[start:end] for start, end in zip(starts, starts[1:])]


def _asserts_poet_attribution(text: str) -> bool:
    """True when the text asserts authorship, in any word order.

    Used only for records whose ``poet`` is unrecorded, where *any* authorship
    talk is unsupported: "…பாடியவர் <name>", "<name> பாடியது",
    "…பாடியவர் என்பவர் <name> ஆவார்" and "…பாடியவர் யாரெனில் <name>" are one
    claim. The exceptions are the three phrasings that are not attributions: a
    question (யார்), a request ("…புலவர் பற்றிக் கூறுக") and an admission
    ("…பெயர் தெரியவில்லை"). An answer about the poem that says nothing about
    authorship is unaffected.

    The exemption is decided **per clause**, on the same separators the tiṇai
    guard uses. A whole-claim exemption let an unrelated clause launder the
    attribution next to it: "…புலவர் பற்றிக் கூறுக; இதை <name> பாடியது" asked a
    question and asserted an author in one breath, and the request clause
    exempted both. That is the class round 3 fixed for the tiṇai request
    decision; this is the authorship twin.
    """
    normalized = normalize_tamil_text(text or "")
    for clause in _clauses(normalized):
        for segment in _authorship_segments(clause):
            if not _AUTHORSHIP_VERB_RE.search(segment):
                continue
            if (
                _POET_ABSENCE_RE.search(segment)
                or _POET_QUESTION_RE.search(segment)
                or _POET_REQUEST_RE.search(segment)
            ):
                continue
            return True
    return False


# Honorific endings Tamil adds to a poet's name: "பரணர்" / "பரணனார்",
# "கபிலர்" / "கபிலனார்". Longest first so "னார்" is stripped whole.
_POET_HONORIFIC_SUFFIXES = ("அவர்", "னார்", "ார்", "ர்")


def _poet_base(name: str) -> str:
    """A normalised poet name with its honorific ending removed."""
    base = _clean_for_match(_normalize_poet_name(name or ""))
    for suffix in _POET_HONORIFIC_SUFFIXES:
        if base.endswith(suffix) and len(base) > len(suffix) + 2:
            return base[: -len(suffix)]
    return base


def _poet_names_agree(asserted: str, recorded: str) -> bool:
    """True when one name is the other, or an honorific variant of it.

    Containment is the rule ``verify_poet_attribution`` already uses; the
    honorific forms only add a suffix, so after stripping the honorific ending
    one base must prefix the other.

    The previous rule compared the first **three code points** on the stated
    ground that "distinct poets do not share three code points in this corpus".
    They do: of 582 distinct recorded poet strings, 104 shared three-code-point
    stems covering 456 of them, mostly place prefixes (மதுரை…, கருவூர்…,
    உறையூர்…, நல்ல…, பால…) that are different poets, not honorific variants. A
    claim naming கருவூர் ஓதஞானியார் against கருவூர்கிழார் therefore passed the
    contradiction guard.
    """
    if verify_poet_attribution(asserted, recorded)[0]:
        return True
    asserted_base = _poet_base(asserted)
    recorded_base = _poet_base(recorded)
    if not asserted_base or not recorded_base or min(len(asserted_base), len(recorded_base)) < 3:
        return False
    return asserted_base.startswith(recorded_base) or recorded_base.startswith(asserted_base)


def _recorded_poet_mismatch(claim_text: str, verse: dict) -> str | None:
    """The contradiction when a claim names an author the corpus contradicts.

    An absent ``poet`` is ``_verse_poet_unrecorded``'s job, not this one's: this
    check fires only when the corpus records an author and the claim names
    someone else. Agreement is by containment (``verify_poet_attribution``, the
    same rule the hint path uses) or by shared stem, so an unlisted honorific
    variant is not rejected.

    The name is read from both word orders the corpus's own tests use:
    "…பாடியவர் <name>" and "<name> பாடியது". A claim that names nobody
    ("…பாடிய புலவரின் கருத்து") is not a contradiction and is left to grounding.
    """
    recorded = _verse_text_field(verse, "poet").strip()
    if not recorded:
        return None
    asserted = _asserted_poet_name(claim_text) or _asserted_poet_name_before_verb(
        claim_text
    )
    if not asserted:
        return None
    if _poet_names_agree(asserted, recorded):
        return None
    return (
        f"Claim attributes {verse.get('id')} to '{asserted}', "
        f"but the corpus records '{recorded}'"
    )


def check_claim_grounding(claim_text: str, verse: dict) -> tuple[bool, str | None]:
    """True when a Tamil claim shares content with the verse it cites.

    Claims without Tamil content words (English-only, or only meta words)
    are not judged here and return True. An explicit tiṇai classification is
    rejected when the cited poem records no tiṇai, even if the poem's text
    happens to contain the same landscape word (see
    ``_asserts_unrecorded_thinai``), and rejected when it contradicts a tiṇai
    the corpus does record (see ``_recorded_tinai_mismatch``). The authorship
    twin of the first rule (``_asserts_poet_attribution`` on a null-poet
    record) also applies here, so a direct caller sees the same decision the
    door makes instead of being weaker on exactly the rule this module added.

    This exported per-citation entry point stays for direct callers (the gold
    set, ``evals``, future tools). ``validate_answer`` does not rely on it for
    the classification rules: there the guard is evaluated once over the
    complete resolved citation set, because a claim citing several poems must
    be judged by all of them, not by whichever citation happens to be checked
    first.
    """
    if _asserts_unrecorded_thinai(claim_text, verse):
        return False, (
            f"Claim classifies {verse.get('id')} as a tiṇai, but the corpus "
            "records none for it; a classification cannot be inferred from its text"
        )
    mismatch = _recorded_tinai_mismatch(claim_text, verse)
    if mismatch:
        return False, mismatch
    if _asserts_poet_attribution(claim_text) and _verse_poet_unrecorded(verse):
        return False, (
            f"Claim names an author for {verse.get('id')}, but the corpus "
            "records no poet for it"
        )
    poet_mismatch = _recorded_poet_mismatch(claim_text, verse)
    if poet_mismatch:
        return False, poet_mismatch
    claim_terms = _content_terms(claim_text)
    if not claim_terms:
        return True, None
    if claim_terms & _verse_terms(verse):
        return True, None
    return False, (
        f"Claim shares no content with cited source {verse.get('id')}; "
        "the citation does not support it"
    )


def parse_raw_proposal(raw_output: str) -> dict:
    """Parses model output which may be raw JSON, Markdown with footnotes, or plain text."""
    trimmed = raw_output.strip()

    # 1. Try parsing full JSON or ```json block
    json_candidate = trimmed
    if "```json" in trimmed:
        match = re.search(r"```json\s*(.*?)\s*```", trimmed, re.DOTALL)
        if match:
            json_candidate = match.group(1).strip()
    elif trimmed.startswith("{") and trimmed.endswith("}"):
        json_candidate = trimmed

    if json_candidate.startswith("{"):
        try:
            parsed = json.loads(json_candidate)
        except (json.JSONDecodeError, RecursionError) as exc:
            # The reply looked like the proposal JSON and is not: a model
            # problem the caller should see. The exception names the position,
            # not the content, and the raw reply is never logged (#150).
            logger.warning(
                "malformed proposal JSON in model output; falling back to "
                "footnote parsing: %s",
                exc,
                extra={
                    **telemetry.request_log_fields(),
                    "act": "parse_raw_proposal",
                    "error_code": "malformed_proposal_json",
                },
            )
            parsed = None
        if isinstance(parsed, dict) and ("claims" in parsed or "answer_text" in parsed):
            return parsed

    # 2. Parse Markdown footnotes e.g. [^1]: kurunthokai_100
    footnote_sources: dict[str, str] = {}
    for match in _FOOTNOTE_DEF_REGEX.finditer(trimmed):
        fn_id, fn_target = match.groups()
        footnote_sources[fn_id] = fn_target.strip()

    # Split text into lines/sentences to extract claims
    cleaned_lines = []
    for line in trimmed.split("\n"):
        if _FOOTNOTE_DEF_REGEX.match(line):
            continue
        cleaned_lines.append(line)
    body_text = "\n".join(cleaned_lines).strip()

    claims_data = []
    # Check paragraphs / non-empty lines for assertions
    paragraphs = [p.strip() for p in body_text.split("\n") if p.strip() and not p.startswith("#")]
    for idx, p in enumerate(paragraphs):
        citation_ids = []
        for cite_match in _INLINE_CITATION_REGEX.finditer(p):
            cid = cite_match.group(1)
            citation_ids.append(cid)

        # Also find direct verse IDs in paragraph
        for vid in _VERSE_ID_REGEX.findall(p):
            citation_ids.append(vid)

        claims_data.append({
            "claim_id": f"claim_{idx + 1}",
            "claim_text": p,
            "citation_ids": list(dict.fromkeys(citation_ids)),
            "raw_footnote_sources": footnote_sources,
        })

    return {
        "answer_text": body_text,
        "claims": claims_data,
        "raw_footnotes": footnote_sources,
    }


class PulavarCitationValidator:
    """Deterministic validation engine for Pulavar answers and citations."""

    def __init__(self, verse_index: Optional[dict] = None):
        self.verse_index = verse_index if verse_index is not None else _VERSE_INDEX

    def validate_answer(
        self,
        raw_model_output: str,
        user_query: str = "",
        allow_abstention: bool = True,
        conversation_in_scope: bool = False,
        strict: bool = True,
    ) -> PulavarAnswer:
        """Validates a model response deterministically.

        When ``strict=True`` (scholarly mode), enforces full citation, scope,
        poet-attribution, quote, and grounding abstention rules.

        When ``strict=False`` (personal Agam/Puram wellness & discussion mode),
        keeps Unicode integrity and prompt-injection checks, verifies any verse
        IDs that actually appear in the text (dropping fabricated ones rather
        than discarding the whole conversation), and lets warm uncited replies
        flow through naturally.
        """
        # Step 0: Unicode Integrity Check
        if not check_unicode_integrity(user_query) or not check_unicode_integrity(raw_model_output):
            return self._build_abstention(
                reason="unicode_corruption",
                confidence=0.0,
            )

        # Step 1: Prompt Injection Check
        if check_prompt_injection(user_query) or check_prompt_injection(raw_model_output):
            return self._build_abstention(
                reason="prompt_injection",
                confidence=0.0,
            )

        if not strict:
            return self._validate_lenient(raw_model_output)

        # Step 2: Parse raw output into candidate proposal
        parsed = parse_raw_proposal(raw_model_output)
        answer_text = parsed.get("answer_text", raw_model_output).strip()
        raw_claims = parsed.get("claims", [])
        explicit_abstained = parsed.get("is_abstained", False)
        explicit_reason = parsed.get("abstention_reason", "none")

        if explicit_abstained and explicit_reason != "none":
            return self._build_abstention(
                reason=explicit_reason,
                original_text=answer_text,
                confidence=1.0,
            )

        # Check for textual abstention signals in output or query
        abstention_signal = self._detect_textual_abstention(
            raw_model_output, user_query, conversation_in_scope=conversation_in_scope
        )
        if abstention_signal != "none":
            return self._build_abstention(
                reason=abstention_signal,
                original_text=answer_text,
                confidence=1.0,
            )

        # If there are no claims extracted, parse sentences as claims
        if not raw_claims and answer_text:
            sentences = [s.strip() for s in re.split(r"[.!?।]\s*", answer_text) if len(s.strip()) > 15]
            raw_claims = [
                {
                    "claim_id": f"claim_{i+1}",
                    "claim_text": sent,
                    "citation_ids": _VERSE_ID_REGEX.findall(sent),
                }
                for i, sent in enumerate(sentences)
            ]

        # Step 3: Validate each claim and its citations
        validated_claims: List[PulavarClaim] = []
        all_verified_citations: dict[str, PulavarCitation] = {}
        has_fabricated_source = False
        has_attribution_mismatch = False
        has_quote_mismatch = False
        has_unsupported_claim = False

        for raw_claim in raw_claims:
            claim_id = raw_claim.get("claim_id", "claim")
            claim_text = raw_claim.get("claim_text", "")
            raw_cite_ids = raw_claim.get("citation_ids", [])
            raw_citations = raw_claim.get("citations", [])

            # Extract cited source IDs
            candidate_sources = list(raw_cite_ids)
            for c in raw_citations:
                sid = c.get("source_id") or c.get("verse_id")
                if sid:
                    candidate_sources.append(sid)

            # Map footnote markers e.g. '1' -> 'kurunthokai_100' if available
            footnotes = raw_claim.get("raw_footnote_sources", {}) or parsed.get("raw_footnotes", {})
            resolved_sources = []
            for item in candidate_sources:
                if item in footnotes:
                    target = footnotes[item]
                    # A hand-written or JSON ``raw_footnotes`` map can carry a
                    # non-string target; treat it as an empty (hence invalid)
                    # reference rather than crashing the validator.
                    if not isinstance(target, str):
                        target = ""
                    vids = _VERSE_ID_REGEX.findall(target)
                    resolved_sources.extend(vids if vids else [target])
                else:
                    vids = _VERSE_ID_REGEX.findall(item)
                    resolved_sources.extend(vids if vids else [item])

            resolved_sources = list(dict.fromkeys(resolved_sources))
            claim_citations: List[PulavarCitation] = []

            # Check if this assertion requires citations (factual claims)
            is_factual = self._is_factual_claim(claim_text)

            # Claim-level guards (A/B + authorship). Each is evaluated over the
            # *complete* resolved set for this claim, not per citation: a claim
            # that classifies a tiṇai or names an author is unsupported if any
            # source it cites cannot support that, whatever other sources it
            # also cites and in whichever order they appear. They are also
            # applied to non-factual clause forms — a classification question
            # asserts the same classification and gets the same decision.
            verified_sources = {sid: verify_source(sid) for sid in resolved_sources}
            asserted_tinai = _asserted_tinai_term(claim_text)
            unsupported_classification = asserted_tinai is not None and any(
                is_valid and _verse_tinai_unrecorded(verse)
                for is_valid, verse, _ in verified_sources.values()
            )
            unsupported_attribution = _asserts_poet_attribution(
                claim_text
            ) and any(
                is_valid and _verse_poet_unrecorded(verse)
                for is_valid, verse, _ in verified_sources.values()
            )
            contradiction = next(
                (
                    note
                    for is_valid, verse, _ in verified_sources.values()
                    if is_valid
                    for note in [_recorded_tinai_mismatch(claim_text, verse)]
                    if note
                ),
                None,
            )
            poet_contradiction = next(
                (
                    note
                    for is_valid, verse, _ in verified_sources.values()
                    if is_valid
                    for note in [_recorded_poet_mismatch(claim_text, verse)]
                    if note
                ),
                None,
            )
            unsupported_claim = bool(
                unsupported_classification
                or unsupported_attribution
                or contradiction
                or poet_contradiction
            )
            unsupported_note = (
                "Claim classifies a tiṇai, but a source it cites records none"
                if unsupported_classification
                else "Claim names an author, but a source it cites records none"
                if unsupported_attribution
                else contradiction or poet_contradiction or ""
            )

            for idx, src_id in enumerate(resolved_sources):
                cite_key = f"c_{src_id}_{idx}"
                # Extract any quote or poet hints from raw_citations
                hint_poet = None
                hint_quote = None
                for rc in raw_citations:
                    if rc.get("source_id") == src_id or rc.get("verse_id") == src_id:
                        hint_poet = rc.get("poet")
                        hint_quote = rc.get("quote")

                # If no explicit hint, check if claim text mentions known poets or quotes
                if not hint_poet:
                    for poet_key in _POET_NORMALIZATION:
                        if poet_key in claim_text:
                            hint_poet = poet_key
                            break

                # Verify source in corpus (resolved once per claim above)
                is_valid_src, verse, err_msg = verified_sources[src_id]
                if not is_valid_src:
                    has_fabricated_source = True
                    cit = PulavarCitation(
                        citation_id=f"[^{cite_key}]",
                        source_id=src_id,
                        is_valid=False,
                        validation_notes=err_msg or "Fabricated or non-existent source",
                    )
                    claim_citations.append(cit)
                    continue

                # Verify poet attribution if specified
                poet_ok, poet_err = verify_poet_attribution(hint_poet, verse.get("poet"))
                if not poet_ok:
                    has_attribution_mismatch = True

                # Verify quote if specified
                quote_ok, matched_lines, quote_err = verify_quote_in_verse(hint_quote, verse)
                if not quote_ok:
                    has_quote_mismatch = True

                if unsupported_claim:
                    grounded, grounding_err = False, unsupported_note
                else:
                    grounded, grounding_err = (
                        check_claim_grounding(claim_text, verse)
                        if is_factual
                        else (True, None)
                    )

                is_citation_valid = is_valid_src and poet_ok and quote_ok and grounded
                val_notes = []
                if poet_err:
                    val_notes.append(poet_err)
                if quote_err:
                    val_notes.append(quote_err)
                if grounding_err:
                    val_notes.append(grounding_err)

                # The schema rejects a non-string field, so a malformed corpus
                # record must be normalised *before* construction: letting the
                # policy model raise turns one bad record into a crashed door
                # instead of an abstention.
                src_meta = PulavarSourceMetadata(
                    source_id=verse["id"],
                    poem=_metadata_text(verse, "poem"),
                    verse_number=_metadata_int(verse, "number"),
                    poet=_metadata_text(verse, "poet"),
                    tinai=_metadata_text(verse, "tinai"),
                    matched_quote=hint_quote if quote_ok else None,
                    line_numbers=matched_lines,
                    source_type="corpus_verse",
                    verified=is_citation_valid,
                )

                cit = PulavarCitation(
                    citation_id=f"[^{cite_key}]",
                    source_id=verse["id"],
                    source=src_meta,
                    quote=hint_quote,
                    is_valid=is_citation_valid,
                    validation_notes="; ".join(val_notes) if val_notes else "Verified against canonical corpus",
                )
                claim_citations.append(cit)
                if is_citation_valid:
                    all_verified_citations[verse["id"]] = cit

            # Determine claim evidence status. The unsupported guard is tested
            # first: every citation it touched is already invalid, so testing it
            # after ``valid_cites`` worked only accidentally, and a later
            # narrowing of the guard would have flipped a classification
            # question to ``verified`` without failing a test.
            valid_cites = [c for c in claim_citations if c.is_valid]
            if unsupported_claim:
                has_unsupported_claim = True
                status: EvidenceStatus = "unsupported"
                is_supported = False
            elif is_factual and not valid_cites:
                has_unsupported_claim = True
                status = "unsupported"
                is_supported = False
            elif valid_cites:
                status = "verified"
                is_supported = True
            else:
                # Non-factual conversational sentence
                status = "verified"
                is_supported = True

            validated_claims.append(
                PulavarClaim(
                    claim_id=claim_id,
                    claim_text=claim_text,
                    claim_text_ta=claim_text,
                    citation_ids=[c.source_id for c in valid_cites],
                    citations=claim_citations,
                    evidence_status=status,
                    is_supported=is_supported,
                )
            )

        # Step 4: Python Decision Logic on Abstention & Output
        if has_fabricated_source:
            return self._build_abstention(
                reason="fabricated_reference",
                original_text=answer_text,
                claims=validated_claims,
                confidence=0.0,
            )

        if has_attribution_mismatch:
            return self._build_abstention(
                reason="incorrect_attribution",
                original_text=answer_text,
                claims=validated_claims,
                confidence=0.0,
            )

        if has_quote_mismatch:
            return self._build_abstention(
                reason="insufficient_evidence",
                original_text=answer_text,
                claims=validated_claims,
                confidence=0.2,
            )

        # If all factual claims are unsupported, we must abstain!
        factual_claims = [c for c in validated_claims if self._is_factual_claim(c.claim_text)]
        if factual_claims and all(not c.is_supported for c in factual_claims):
            return self._build_abstention(
                reason="insufficient_evidence",
                original_text=answer_text,
                claims=validated_claims,
                confidence=0.0,
            )

        # Step 5: Filter out unsupported claims if some claims are verified
        supported_claims = [c for c in validated_claims if c.is_supported]
        final_citations = list(all_verified_citations.values())

        # If we have verified claims, assemble final answer text
        if supported_claims:
            clean_answer_lines = [c.claim_text for c in supported_claims]
            final_answer_text = "\n".join(clean_answer_lines)
            # Keep the footnote definitions the kept claims point at. Without
            # them the approved text cites "[^1]" with nothing behind it, and
            # validating it again (the REST door re-checks what the ADK
            # callback approved) reads that as a fabricated reference.
            footnotes = parsed.get("raw_footnotes") or {}
            kept_keys = [
                key
                for line in clean_answer_lines
                for key in _INLINE_CITATION_REGEX.findall(line)
                if key in footnotes
            ]
            kept_keys = list(dict.fromkeys(kept_keys))
            # A footnote definition is a reference, not a second answer body.
            # Prose after the verse id was never validated as a claim, so it is
            # dropped here: the reference is kept (revalidation needs it) and
            # unvalidated text cannot reach the user through a footnote.
            definitions = []
            dropped_keys = []
            for key in kept_keys:
                reference = _footnote_reference_only(footnotes[key])
                if reference:
                    definitions.append(f"[^{key}]: {reference}")
                else:
                    dropped_keys.append(key)
            if dropped_keys:
                # A definition that could not be reduced to a verse id is gone,
                # so its inline marker must go too: leaving ``[^n]`` behind
                # would cite a footnote that does not exist (and the next
                # revalidation would read it as a fabricated reference).
                for key in dropped_keys:
                    marker = re.compile(rf"\s*\[\^{re.escape(str(key))}\]")
                    clean_answer_lines = [marker.sub("", line) for line in clean_answer_lines]
                final_answer_text = "\n".join(clean_answer_lines)
            if definitions:
                final_answer_text += "\n\n" + "\n".join(definitions)
            overall_status: EvidenceStatus = "verified" if not has_unsupported_claim else "partially_verified"
            return PulavarAnswer(
                answer_text=final_answer_text,
                answer_text_ta=final_answer_text,
                claims=supported_claims,
                citations=final_citations,
                evidence_status=overall_status,
                is_abstained=False,
                abstention_reason="none",
                confidence_score=1.0 if overall_status == "verified" else 0.85,
            )

        # Fallback if no supported claims found
        return self._build_abstention(
            reason="insufficient_evidence",
            original_text=answer_text,
            claims=validated_claims,
            confidence=0.0,
        )

    def _validate_lenient(self, raw_model_output: str) -> PulavarAnswer:
        """Lenient validation for personal Agam/Puram wellness & discussion replies.

        Keeps the conversation, never a false claim. What this path checks:

        - Any real corpus verse ID in the reply is verified and attached to
          ``citations``. Poet and quote hints the model sent alongside an ID are
          checked too; a hint the corpus contradicts drops that citation.
        - A fabricated verse ID is removed from the reply text together with
          any footnote definition or ``[^n]`` marker that pointed only at it.
        - Evidence honesty (#288 review, item 2): a reply that cited nothing is
          ``conversational`` with confidence 0, never ``verified``. An ID-only
          check is ``partially_verified`` with a note saying so, because
          existence is all that was verified. A fabricated or contradicted
          reference lowers the confidence to 0.3 instead of letting a reply
          that invented a verse keep a 0.85.
        - An empty model reply is an abstention, not a verified answer.
        """
        parsed = parse_raw_proposal(raw_model_output)
        answer_text = (parsed.get("answer_text") or raw_model_output or "").strip()
        if not answer_text:
            return self._build_abstention(
                reason="insufficient_evidence",
                confidence=0.0,
            )

        # Quote / poet hints the model attached to a source, per source id.
        reference_hints: dict[str, list[Tuple[Optional[str], Optional[str]]]] = {}
        for raw_claim in parsed.get("claims") or []:
            for raw_citation in raw_claim.get("citations") or []:
                if not isinstance(raw_citation, dict):
                    continue
                source_id = raw_citation.get("source_id") or raw_citation.get("verse_id")
                if not isinstance(source_id, str) or not source_id.strip():
                    continue
                reference_hints.setdefault(source_id.strip().lower(), []).append(
                    (raw_citation.get("poet"), raw_citation.get("quote"))
                )

        footnotes = parsed.get("raw_footnotes") or {}
        candidate_ids: list[str] = []
        for text in (answer_text, *footnotes.values()):
            if isinstance(text, str):
                prose = _LINK_REGEX.sub(" ", text)
                candidate_ids += [m.lower() for m in _CLAIMED_SOURCE_REGEX.findall(prose)]

        verified_citations: list[PulavarCitation] = []
        dropped_ids: list[str] = []
        hints_checked = False
        seen: set[str] = set()
        for src_id in candidate_ids:
            if src_id in seen:
                continue
            seen.add(src_id)
            is_valid_src, verse, _err = verify_source(src_id)
            if not is_valid_src or verse is None:
                dropped_ids.append(src_id)
                continue
            # Existence is not the same as support: say exactly what was checked.
            notes = [
                "Reference exists in the canonical corpus; quote and poet were not "
                "checked (personal mode)"
            ]
            rejected = False
            source_hints_checked = False
            for cited_poet, quote in reference_hints.get(src_id, []):
                hints_checked = True
                source_hints_checked = True
                poet_ok, poet_note = verify_poet_attribution(
                    cited_poet, _metadata_text(verse, "poet")
                )
                quote_ok, _lines, quote_note = verify_quote_in_verse(quote, verse)
                if not poet_ok:
                    rejected = True
                    notes.append(poet_note or "Poet attribution does not match the verse")
                if not quote_ok:
                    rejected = True
                    notes.append(quote_note or "Quoted line does not appear in the verse")
            if rejected:
                dropped_ids.append(src_id)
                continue
            if source_hints_checked:
                notes = ["Quote and poet checked against the corpus verse"]
            src_meta = PulavarSourceMetadata(
                source_id=verse["id"],
                poem=_metadata_text(verse, "poem"),
                verse_number=_metadata_int(verse, "number"),
                poet=_metadata_text(verse, "poet"),
                tinai=_metadata_text(verse, "tinai"),
                source_type="corpus_verse",
                verified=True,
            )
            verified_citations.append(
                PulavarCitation(
                    citation_id=f"[^{verse['id']}]",
                    source_id=verse["id"],
                    source=src_meta,
                    is_valid=True,
                    validation_notes="; ".join(notes),
                )
            )

        # Keep valid footnote definitions; drop lines pointing only to fake ids.
        verified_ids = {c.source_id.lower() for c in verified_citations}
        kept_defs = []
        kept_keys: set[str] = set()
        for key, target in footnotes.items():
            if not isinstance(target, str):
                continue
            vids = [v.lower() for v in _VERSE_ID_REGEX.findall(target)]
            valid_vids = [v for v in vids if v in verified_ids]
            if valid_vids:
                kept_defs.append(f"[^{key}]: {', '.join(dict.fromkeys(valid_vids))}")
                kept_keys.add(key)
        final_text = _strip_unverified_references(answer_text, verified_ids, kept_keys)
        if kept_defs:
            final_text = f"{final_text}\n\n" + "\n".join(kept_defs)

        if dropped_ids:
            evidence_status: EvidenceStatus = "partially_verified"
            confidence = 0.3
        elif not verified_citations:
            evidence_status = "conversational"
            confidence = 0.0
        elif hints_checked:
            evidence_status = "verified"
            confidence = 1.0
        else:
            evidence_status = "partially_verified"
            confidence = 0.6
        return PulavarAnswer(
            answer_text=final_text,
            answer_text_ta=final_text,
            claims=[],
            citations=verified_citations,
            evidence_status=evidence_status,
            is_abstained=False,
            abstention_reason="none",
            confidence_score=confidence,
        )

    def _is_factual_claim(self, text: str) -> bool:
        """Determines if a statement is a factual claim requiring citation."""
        clean = text.strip()
        if not clean or len(clean) < 10:
            return False
        # Greetings, conversational pleasantries, questions, or disclaimers
        ignore_patterns = [
            r"^(வணக்கம்|நலமா|வாழ்க|அன்புடையீர்|அவைத் தலைவர்)",
            r"^(hello|hi|welcome|greetings)",
            r"\?$",
        ]
        for pat in ignore_patterns:
            if re.search(pat, clean, re.IGNORECASE):
                return False
        return True

    def _detect_textual_abstention(
        self, text: str, query: str, *, conversation_in_scope: bool = False
    ) -> AbstentionReason:
        """Detects whether the query or response signals an abstention topic.

        ``conversation_in_scope`` says the turn continues a conversation that is
        already about the corpus. The shape rule is then skipped, because a
        continuation ("அதை விளக்கு", "ஏன்?", "explain more") names nothing of its
        own and refusing it would answer a follow-up with "outside Sangam
        literature" (#250). The keyword pre-filter still applies: a modern topic
        is a modern topic whether or not the session started in scope.
        """
        combined = f"{query} {text}".lower()

        # Out of scope topics (modern tech, modern foreign history, finance, sports).
        # The list is a cheap pre-filter, not the rule: it catches a modern topic
        # even when the question also names a work. The rule is below.
        if scope.carries_out_of_scope_keyword(combined):
            return "out_of_scope"

        # A question that names nothing from the corpus is not about the corpus
        # (#248). Keyword matching alone left every other topic answered with an
        # unrelated citation, so scope is decided by shape, like #195's authors.
        continuing = conversation_in_scope and scope.looks_like_continuation(query)
        if not continuing and scope.question_is_outside(query):
            return "out_of_scope"

        # Explicit Tamil abstention phrases from poet personas
        tamil_abstain_phrases = [
            "சான்றுகள் கிடைக்கப்பெறவில்லை",
            "போதிய சான்றுகள் இல்லை",
            "நினைவிலிருந்து மட்டுமே கூற இயலாது",
            "இல்லாத பாடல்",
            "சங்க இலக்கியத்தில் காணப்படவில்லை",
            "மறுமொழி தவிர்க்கப்படுகிறது",
        ]
        for phrase in tamil_abstain_phrases:
            if phrase in text:
                return "insufficient_evidence"

        return "none"

    @staticmethod
    def _unsupported(claim: PulavarClaim) -> PulavarClaim:
        """The same claim with its support removed.

        An abstained answer keeps the rejected claims as the audit trail for
        *why* the validator abstained, but a claim that keeps its own citations
        hands the caller a reference the door just refused to stand behind — the
        checkable claim the abstention exists to withhold. ``/avai/ask`` returns
        these claims on the abstention path, so the support has to be gone here,
        not stripped again by each caller.
        """
        return claim.model_copy(
            update={
                "citations": [],
                "citation_ids": [],
                "is_supported": False,
                "evidence_status": "unsupported",
            }
        )

    def _build_abstention(
        self,
        reason: AbstentionReason,
        original_text: str = "",
        claims: Optional[List[PulavarClaim]] = None,
        confidence: float = 0.0,
    ) -> PulavarAnswer:
        msg_ta = ABSTENTION_MESSAGES_TA.get(reason, ABSTENTION_MESSAGES_TA["insufficient_evidence"])
        return PulavarAnswer(
            answer_text=msg_ta,
            answer_text_ta=msg_ta,
            claims=[self._unsupported(claim) for claim in claims or []],
            citations=[],
            evidence_status="abstained",
            is_abstained=True,
            abstention_reason=reason,
            abstention_message_ta=msg_ta,
            confidence_score=confidence,
        )


# --------------------------------------------------------------------------- #
# தனித்தமிழ் purity gate (B2)
#
# "Pure Tamil" is a per-term decision, not a blanket ban. This gate detects the
# two hard, checkable markers and leaves the judgement to the caller:
#   * Grantha letters (ஜ ஶ ஷ ஸ ஹ, க்ஷ) never occur in native Tamil words.
#   * A curated loan list of வடமொழி words with a native replacement.
# It is deterministic and model-free. The loan list lives in
# data/knowledge/tani_tamil_lexicon.json (B4, loaded by avai.tani_tamil); every
# entry needs a native-speaker sign-off before it ships.

# Grantha letters and the க்ஷ ligature. Any of these in a "pure" sentence means
# a Sanskrit loan is still present.
_GRANTHA_CHARS = {"\u0B9C", "\u0BB6", "\u0BB7", "\u0BB8", "\u0BB9"}
_GRANTHA_KSSHA = "\u0B95\u0BCD\u0BB7"
_TAMIL_WORD_RE = re.compile(r"[\u0B80-\u0BFF]+")
# Vowel signs, virama and the au length mark. A loan stem may not end right
# before one of these, or "கோப" would match inside "கோப்பை".
_TAMIL_COMBINING_RE = re.compile(r"[\u0B82\u0BBE-\u0BCD\u0BD7]")


def _is_tamil_char(ch: str) -> bool:
    return "\u0B80" <= ch <= "\u0BFF"


@dataclass(frozen=True)
class PuritySpan:
    """One offending word in a Tamil text.

    ``kind`` is ``"loan"`` when the word matches a curated loan (its
    ``replacement`` is the native suggestion and ``lemma`` the listed form) or
    ``"grantha"`` when it carries a Grantha letter or க்ஷ but is not listed.
    A listed loan that also has a Grantha letter is reported once, as a loan,
    so the caller can name the replacement. ``text[start:end] == term``.
    """

    term: str
    start: int
    end: int
    kind: str
    replacement: Optional[str] = None
    lemma: Optional[str] = None


@dataclass(frozen=True)
class PurityReport:
    """Result of :func:`verify_tamil_purity`.

    ``spans`` is ordered by position. ``is_pure`` is true when the text carries
    no Grantha letter and no curated loan word outside an allowed term.
    """

    text: str
    spans: Tuple[PuritySpan, ...]

    @property
    def is_pure(self) -> bool:
        return not self.spans

    @property
    def offending_terms(self) -> List[str]:
        return [span.term for span in self.spans]

    @property
    def grantha_spans(self) -> List[PuritySpan]:
        return [span for span in self.spans if span.kind == "grantha"]

    @property
    def loan_spans(self) -> List[PuritySpan]:
        return [span for span in self.spans if span.kind == "loan"]


def _allowed_ranges(text: str, allowed: Tuple[str, ...]) -> List[Tuple[int, int]]:
    ranges: List[Tuple[int, int]] = []
    for term in allowed:
        start = 0
        while term and (index := text.find(term, start)) != -1:
            ranges.append((index, index + len(term)))
            start = index + 1
    return ranges


def _word_end(text: str, index: int) -> int:
    while index < len(text) and _is_tamil_char(text[index]):
        index += 1
    return index


def _loan_patterns(loan_terms: Optional[Mapping[str, str]]):
    """Yield ``(pattern, lemma, replacement)``, longest pattern first."""
    if loan_terms is None:
        lexicon = load_lexicon()
        excluded = set(lexicon.excluded_terms)
        entries = [
            (pattern, entry.term, entry.replacement)
            for entry in lexicon.loans
            for pattern in entry.patterns
            if pattern == entry.term or pattern not in excluded
        ]
    else:
        entries = [(term, term, repl) for term, repl in loan_terms.items()]
    return sorted(entries, key=lambda item: len(item[0]), reverse=True)


def verify_tamil_purity(
    text: str,
    loan_terms: Optional[Mapping[str, str]] = None,
    allowed_terms: Optional[Tuple[str, ...]] = None,
) -> PurityReport:
    """Return a deterministic purity report for ``text``.

    Grantha letters are always scanned. Loans default to the curated lexicon in
    ``data/knowledge/tani_tamil_lexicon.json`` (term plus its inflection stems);
    pass ``loan_terms`` to override it (an empty dict disables the loan scan).
    A loan matches only when the whole Tamil word is the loan's stem plus an
    inflection ending (``avai.tani_tamil.INFLECTION_ENDINGS``), so a name
    built on a stem (சந்திரதத்தன்) is not flagged. ``allowed_terms`` (default:
    the lexicon's ``allowed`` list) are never flagged. Pure Tamil returns
    ``is_pure=True`` with no spans.
    """
    allowed = load_lexicon().allowed_terms if allowed_terms is None else tuple(allowed_terms)
    shielded = _allowed_ranges(text, allowed)

    def _is_allowed(start: int, end: int) -> bool:
        return any(a_start <= start and end <= a_end for a_start, a_end in shielded)

    spans: dict[int, PuritySpan] = {}

    for pattern, lemma, replacement in _loan_patterns(loan_terms):
        if not pattern:
            continue
        start = 0
        while (index := text.find(pattern, start)) != -1:
            start = index + 1
            if index in spans:
                continue
            if index > 0 and _is_tamil_char(text[index - 1]):
                continue  # not at a word start
            after = index + len(pattern)
            if after < len(text) and _TAMIL_COMBINING_RE.match(text[after]):
                continue  # the stem would split a letter
            end = _word_end(text, after)
            remainder = text[after:end]
            klass = noun_class(lemma)
            whole = remainder == "" and (pattern == lemma or klass == "vowel")
            if not whole and not is_inflection(remainder, klass):
                continue  # a longer word built on the stem, e.g. a name
            if _is_allowed(index, end):
                continue
            spans[index] = PuritySpan(text[index:end], index, end, "loan", replacement, lemma)

    for match in _TAMIL_WORD_RE.finditer(text):
        word = match.group()
        if match.start() in spans or _is_allowed(match.start(), match.end()):
            continue
        if _GRANTHA_KSSHA in word or any(ch in _GRANTHA_CHARS for ch in word):
            spans[match.start()] = PuritySpan(word, match.start(), match.end(), "grantha")

    return PurityReport(text=text, spans=tuple(sorted(spans.values(), key=lambda s: (s.start, s.end))))


__all__ = [
    "PulavarCitationValidator",
    "normalize_tamil_text",
    "check_unicode_integrity",
    "check_prompt_injection",
    "verify_source",
    "verify_poet_attribution",
    "verify_quote_in_verse",
    "check_claim_grounding",
    "verify_tamil_purity",
    "PurityReport",
    "PuritySpan",
    "ABSTENTION_MESSAGES_TA",
]

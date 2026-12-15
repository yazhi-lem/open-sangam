"""Bilingual work-name resolution for the Avai collection tools (Phase 2A).

Tools receive a work name written in Tamil, Romanised Tamil, or English. This
module maps those surfaces onto the canonical identifiers the corpus already
uses. The contract is deliberately narrow:

* **Exact normalized alias match only.** There is no prefix, substring, fuzzy or
  transliteration inference. An unknown or ambiguous input stays unresolved, so
  the caller reports it instead of guessing a work.
* **Pure and local.** Standard library plus the pure inflection tables in
  ``tani_tamil``: no I/O, no network, no locale dependence, no model call.
  Resolution is a pure function of its input.

Only ``resolve_work``, ``resolve_work_reference``, ``resolve_reference``,
``is_ambiguous``, ``CANONICAL_WORK_IDS``, ``TAMIL_WORK_ALIASES`` and
``TAMIL_CASE_ALIASES`` are consumed, by ``tools/collection.py``, the retrieval
tools, ``grounding`` and the drift guards in ``tests/test_poem_names.py``. A
helper that no caller reads is not carried here — it lands with the change that
consumes it.

The alias tables are the single source of truth. They are lists of
``(alias, canonical_id)`` pairs rather than dict literals so that a duplicate
row is detectable instead of being silently overwritten. At import time the
tables are inverted into a lookup index; a key that would map to two different
canonical ids is recorded as a collision and resolves to ``None`` — refused,
never guessed.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Iterable, Optional

from .tani_tamil import is_inflection, noun_class

# Tamil digits U+0BE6..U+0BEF -> ASCII. Normalizing them here keeps a single
# rule for every surface a caller may paste in; it never widens what resolves.
_TAMIL_DIGITS = str.maketrans("௦௧௨௩௪௫௬௭௮௯", "0123456789")

# --------------------------------------------------------------------------- #
# Work aliases
#
# CANONICAL_WORK_IDS mirrors the directories under data/texts/*/normalized.
# tests/test_poem_names.py compares it against the filesystem, so a work added or
# removed without updating this table fails CI.
# --------------------------------------------------------------------------- #

CANONICAL_WORK_IDS: tuple[str, ...] = (
    "acharakkovai",
    "ainkurunooru",
    "ainthinai-aimpathu",
    "ainthinai-ezhupathu",
    "akananooru",
    "elathi",
    "iniyavai-narpathu",
    "inna-narpathu",
    "kaar-narpathu",
    "kainnilai",
    "kalavazhi-narpathu",
    "kalithokai",
    "kurinjipattu",
    "kurunthokai",
    "maduraikanchi",
    "malaipadukadam",
    "manimekalai",
    "mullaippattu",
    "muthumozhikkanchi",
    "naladiyar",
    "nanmanikkadikai",
    "natrinai",
    "nedunalvadai",
    "paripadal",
    "pathitrupathu",
    "pattinappalai",
    "pazhamozhi-nanuru",
    "perumpanatrupadai",
    "perunkathai",
    "porunaratrupadai",
    "purananooru",
    "ramavataram",
    "sirupanatrupadai",
    "sirupanjamulam",
    "thinaimalai-nurraimpathu",
    "thinaimozhi-aimpathu",
    "thirikadugam",
    "thirukkural",
    "thirumurugatrupadai",
)

# Tamil display names, curated for the 18 Sangam works only. Grounding and the
# retrieval tools resolve through this table (``resolve_work`` /
# ``resolve_work_reference``); only agents/avai/citation_validator.py _POEM_TA
# (id -> Tamil) carries the same spellings in the other direction.
# tests/test_poem_names.py asserts the agreement, so the two directions cannot
# drift and grounding has no second table to drift from.
TAMIL_WORK_ALIASES: tuple[tuple[str, str], ...] = (
    ("குறுந்தொகை", "kurunthokai"),
    ("புறநானூறு", "purananooru"),
    ("நற்றிணை", "natrinai"),
    ("அகநானூறு", "akananooru"),
    ("கலித்தொகை", "kalithokai"),
    ("பதிற்றுப்பத்து", "pathitrupathu"),
    ("பரிபாடல்", "paripadal"),
    ("ஐங்குறுநூறு", "ainkurunooru"),
    ("மதுரைக்காஞ்சி", "maduraikanchi"),
    ("முல்லைப்பாட்டு", "mullaippattu"),
    ("நெடுநல்வாடை", "nedunalvadai"),
    ("பட்டினப்பாலை", "pattinappalai"),
    ("பொருநராற்றுப்படை", "porunaratrupadai"),
    ("சிறுபாணாற்றுப்படை", "sirupanatrupadai"),
    ("பெரும்பாணாற்றுப்படை", "perumpanatrupadai"),
    ("திருமுருகாற்றுப்படை", "thirumurugatrupadai"),
    ("குறிஞ்சிப்பாட்டு", "kurinjipattu"),
    ("மலைபடுகடாம்", "malaipadukadam"),
)

# Common romanised spellings that differ from the canonical id. Deliberately
# small and curated; anything not listed here stays unresolved rather than
# guessed by an edit-distance rule. Read by ``resolve_work`` only.
ROMANISED_WORK_ALIASES: tuple[tuple[str, str], ...] = (
    ("kurunthogai", "kurunthokai"),
    ("agananuru", "akananooru"),
    ("purananuru", "purananooru"),
    ("ainkurunuru", "ainkurunooru"),
    ("aingurunuru", "ainkurunooru"),
    ("kalithogai", "kalithokai"),
    ("kalitthogai", "kalithokai"),
    ("pathirrupathu", "pathitrupathu"),
    ("paripaadal", "paripadal"),
    ("malaipadukatam", "malaipadukadam"),
    ("maduraikanci", "maduraikanchi"),
    ("perumpanatruppadai", "perumpanatrupadai"),
    ("sirupanatruppadai", "sirupanatrupadai"),
    ("thirumurugatruppadai", "thirumurugatrupadai"),
    ("porunaratruppadai", "porunaratrupadai"),
    ("kurinchipattu", "kurinjipattu"),
)

# --------------------------------------------------------------------------- #
# Tamil case-marked spellings
#
# A Tamil question attaches a case ending to the work name: "குறுந்தொகையில் 100
# ஆம் பாடல்" (in poem 100 of Kuṟuntokai), "புறநானூற்றில் 1-ஆம் பாடல்". The
# nominative alias alone does not match those, so the reference resolver — and
# ``resolve_work`` generally — would miss the work in the most idiomatic
# phrasing. Two sources, both auditable:
#
# * the *gliding* forms are generated for ை/ி-final names, where Tamil inserts
#   the ய் glide before a vowel-initial case ending (குறுந்தொகை + யில்). The
#   endings come from ``tani_tamil.INFLECTION_ENDINGS`` and each generated form
#   is re-checked with ``is_inflection``, so this module carries no ending list
#   of its own;
# * the *consonant-final* forms are written out, because after a final உ the
#   ending either replaces that vowel or doubles a consonant
#   (புறநானூறு -> புறநானூற்றில், பதிற்றுப்பத்து -> பதிற்றுப்பத்தில்,
#   பரிபாடல் -> பரிபாடலில்). No table in this repo encodes that sandhi.
#
# Both are exact spellings, never a rule applied to arbitrary input: an ending
# this table has not been taught stays unresolved instead of being guessed. The
# dative, sociative and ablative forms of final-உ names
# ("புறநானூற்றுக்கு", "புறநானூற்றோடு", "புறநானூற்றிலிருந்து") are therefore
# deliberately unsupported until a native reviewer supplies the spellings. The
# consonant-final spellings below are awaiting native-speaker sign-off (#213).
# --------------------------------------------------------------------------- #

# ை/ி-final stems take the ய் glide; ு/உ-final stems do not.
_GLIDING_FINALS = ("ை", "ி")

# Case endings a gliding stem takes: locative, genitive, accusative,
# instrumental and dative — the ones a verse reference uses. Every one is in
# ``tani_tamil.INFLECTION_ENDINGS["vowel"]``; the generation below is filtered
# through ``is_inflection`` and tests/test_poem_names.py re-asserts the subset, so
# no form is produced that the shared table does not sanction.
_GLIDING_CASE_ENDINGS = ("யில்", "யின்", "யை", "யால்", "க்கு")

_GENERATED_CASE_ALIASES: tuple[tuple[str, str], ...] = tuple(
    (tamil + ending, work_id)
    for tamil, work_id in TAMIL_WORK_ALIASES
    for ending in _GLIDING_CASE_ENDINGS
    if tamil.endswith(_GLIDING_FINALS)
    and is_inflection(ending, noun_class(tamil))
)

_CONSONANT_FINAL_CASE_ALIASES: tuple[tuple[str, str], ...] = (
    # புறநானூறு, அகநானூறு, ஐங்குறுநூறு: final உ -> ற்ற் before a vowel-initial ending.
    ("புறநானூற்றில்", "purananooru"),
    ("புறநானூற்றை", "purananooru"),
    ("புறநானூற்றின்", "purananooru"),
    ("புறநானூற்றால்", "purananooru"),
    ("அகநானூற்றில்", "akananooru"),
    ("அகநானூற்றை", "akananooru"),
    ("அகநானூற்றின்", "akananooru"),
    ("ஐங்குறுநூற்றில்", "ainkurunooru"),
    ("ஐங்குறுநூற்றை", "ainkurunooru"),
    ("ஐங்குறுநூற்றின்", "ainkurunooru"),
    # Final உ simply drops before the ending.
    ("பதிற்றுப்பத்தில்", "pathitrupathu"),
    ("பதிற்றுப்பத்தை", "pathitrupathu"),
    ("முல்லைப்பாட்டில்", "mullaippattu"),
    ("முல்லைப்பாட்டை", "mullaippattu"),
    ("குறிஞ்சிப்பாட்டில்", "kurinjipattu"),
    ("குறிஞ்சிப்பாட்டை", "kurinjipattu"),
    # Consonant-final stems take the ending as-is (ல்) or with the -ம் -> -த்த் link.
    ("பரிபாடலில்", "paripadal"),
    ("பரிபாடலை", "paripadal"),
    ("மலைபடுகடாத்தில்", "malaipadukadam"),
    ("மலைபடுகடாத்தை", "malaipadukadam"),
)

TAMIL_CASE_ALIASES: tuple[tuple[str, str], ...] = (
    _GENERATED_CASE_ALIASES + _CONSONANT_FINAL_CASE_ALIASES
)

WORK_ALIASES: list[tuple[str, str]] = (
    [(work_id, work_id) for work_id in CANONICAL_WORK_IDS]
    + list(TAMIL_WORK_ALIASES)
    + list(TAMIL_CASE_ALIASES)
    + list(ROMANISED_WORK_ALIASES)
)


# --------------------------------------------------------------------------- #
# Normalizer
# --------------------------------------------------------------------------- #

def normalize_name(value: Optional[str]) -> str:
    """Normalize a work *name* for exact alias lookup.

    NFC → Tamil digits to ASCII → strip edge punctuation → casefold → fold
    internal ``_``/``-`` to spaces → collapse whitespace. Folding the separators
    is required, because the corpus ids use hyphens (``inna-narpathu``) while
    users type spaces (``inna narpathu``).
    """
    if not value:
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = text.translate(_TAMIL_DIGITS)
    text = text.strip().strip(":-_ ")
    text = text.casefold()
    text = text.replace("_", " ").replace("-", " ")
    return " ".join(text.split())


# --------------------------------------------------------------------------- #
# Index construction (shared by the module and by the collision test)
# --------------------------------------------------------------------------- #

def _build_alias_index(
    rows: Iterable[tuple[str, str]],
) -> tuple[dict[str, Optional[str]], dict[str, tuple[str, ...]]]:
    """Invert ``(alias, canonical_id)`` rows into an exact-match index.

    Returns ``(index, collisions)``. A key that maps to exactly one canonical id
    resolves to it. A key that maps to two or more resolves to ``None`` and is
    reported in ``collisions`` — an ambiguous alias is refused, never guessed.
    """
    grouped: dict[str, set[str]] = {}
    for alias, canonical_id in rows:
        key = normalize_name(alias)
        if not key:
            continue
        grouped.setdefault(key, set()).add(canonical_id)

    index: dict[str, Optional[str]] = {}
    collisions: dict[str, tuple[str, ...]] = {}
    for key, ids in grouped.items():
        if len(ids) == 1:
            index[key] = next(iter(ids))
        else:
            index[key] = None
            collisions[key] = tuple(sorted(ids))
    return index, collisions


_WORK_INDEX, WORK_COLLISIONS = _build_alias_index(WORK_ALIASES)


# --------------------------------------------------------------------------- #
# Resolution
# --------------------------------------------------------------------------- #

def resolve_work(value: Optional[str]) -> Optional[str]:
    """Return the canonical work id for an exact alias, else ``None``."""
    key = normalize_name(value)
    if not key:
        return None
    return _WORK_INDEX.get(key)


def is_ambiguous(value: Optional[str]) -> bool:
    """True when ``value`` is a known work alias that maps to more than one id.

    Ambiguity is *refused*, not resolved: the caller reports it so a tool answer
    never silently picks one of the candidate works.
    """
    key = normalize_name(value)
    return bool(key) and key in WORK_COLLISIONS


# --------------------------------------------------------------------------- #
# "<work> <number>" references
#
# A retrieval query can name a verse ("புறநானூறு 1-ஆம் பாடல்", "Purananuru 1",
# "purananooru_001"). This resolver turns that into a canonical reference using
# the same alias table as ``resolve_work``: no second name map, no fuzzy
# matching, no I/O. It never claims a verse exists — the caller checks that with
# the corpus. It refuses collection totals ("400 பாடல்கள்"), ambiguous aliases
# and queries with more than one distinct reference.
#
# The result is tri-state, because a caller has to tell three different things
# apart: the text names no verse, the text names one verse, or the text names
# more than one and is therefore refused. Collapsing "refused" into "none" is
# how a one-sided grounding hint gets injected for a two-verse question.
# --------------------------------------------------------------------------- #

# ``state`` values of a ``ReferenceResolution``.
REFERENCE_NONE = "none"
REFERENCE_RESOLVED = "resolved"
REFERENCE_REFUSED = "refused"


@dataclass(frozen=True)
class WorkReference:
    """One resolved "<work> <number>" reference.

    ``scheme`` stays ``None`` for the ordinary locator precedence (the work's own
    verse number, then its section number, then a line inside a section). It is
    ``"line_range"`` when the text named the unit explicitly — "முல்லைப்பாட்டு
    5-ஆம் வரி", "Kurunthipattu line 5" — because a line request must never be
    answered with the section that happens to carry the same number.
    """

    work_id: str
    number: int
    scheme: Optional[str] = None


@dataclass(frozen=True)
class ReferenceResolution:
    """Tri-state outcome of reading "<work> <number>" out of free text.

    ``state`` is ``REFERENCE_NONE``, ``REFERENCE_RESOLVED`` or
    ``REFERENCE_REFUSED``. ``references`` holds every *distinct* reference the
    text names, sorted, so a caller can apply its own existence rule (grounding
    drops an absent verse before deciding) without re-parsing the text. A refusal
    caused by an ambiguous *alias* carries no references: the text named a work
    that cannot be identified at all, so no candidate is trustworthy.
    """

    state: str = REFERENCE_NONE
    references: tuple[WorkReference, ...] = ()

    @property
    def reference(self) -> Optional[WorkReference]:
        """The single resolved reference, or ``None`` when refused or absent."""
        if self.state != REFERENCE_RESOLVED:
            return None
        return self.references[0] if self.references else None


# A number is a *complete* digit run: digits, optionally with grouping commas
# ("1,000", "1,00,000"). The whole run is matched and never a prefix, because a
# prefix is how "1,00,000 பாடல்கள்" became verse 1: the pattern used to accept
# only 3-digit groups, stopped after the leading "1", and the rest of the number
# was then scanned (and discarded) as a separate match. ``_parse_reference_number``
# decides whether a run is a well-formed number at all.
_REFERENCE_NUMBER_RE = re.compile(r"(?<![\d,])\d[\d,]*(?![\d,])")

# A verse/section/line number is written plainly, so a plain run longer than four
# digits is not a locator — refused rather than truncated to its first digits.
_MAX_PLAIN_NUMBER_DIGITS = 4

# How much text before a number is read for its work name, and how much after it
# is read for the line unit or the count. Both windows make ``resolve_reference``
# linear: slicing the whole prefix per number made it quadratic in the number of
# digit tokens (60 KB of "1 " took ~12 s). The prefix only has to hold the
# longest work phrase plus its fillers, and the tail only the ordinal and unit.
_REFERENCE_PREFIX_WINDOW = 200
_REFERENCE_TAIL_WINDOW = 40

# Grouping styles a number may use. Western: 1,000 / 1,000,000. Indian:
# 1,00,000 / 12,34,567 — the final group is always three digits, which is what
# keeps a malformed "4,00" out instead of reading it as 4.
_WESTERN_GROUPING_RE = re.compile(r"^\d{1,3}(?:,\d{3})+$")
_INDIAN_GROUPING_RE = re.compile(r"^\d{1,2}(?:,\d{2})*,\d{3}$")


def _parse_reference_number(raw: str) -> Optional[int]:
    """The integer a digit run names, or ``None`` when it is not a number.

    A grouped run must be complete and internally consistent — Western 3-digit
    groups or Indian groups closed by a 3-digit group. A malformed run ("4,00",
    "1,,000", "12,345,67") returns ``None``, so the caller contributes no
    reference from it rather than reading a misleading prefix out of it.
    """
    if "," not in raw:
        return int(raw) if len(raw) <= _MAX_PLAIN_NUMBER_DIGITS else None
    if not (_WESTERN_GROUPING_RE.match(raw) or _INDIAN_GROUPING_RE.match(raw)):
        return None
    return int(raw.replace(",", ""))


# Words that sit between the work name and its number ("Purananuru poem 1",
# "குறுந்தொகை பாடல் 100"). Only trailing tokens are removed, so a name is never
# invented from a distant part of the sentence.
_REFERENCE_FILLERS = frozenset(
    {
        "பாடல்", "பாடலை", "பாடலைப்", "பாடலின்", "பாடல்கள்", "ஆம்", "ஆவது",
        "வது", "எண்", "poem", "poems", "verse", "verses", "song", "songs",
        "number", "no",
    }
)

# Returned by ``_match_work_phrase`` when a trailing phrase is a known alias that
# maps to more than one work. Distinct from ``None`` (no alias at all).
_AMBIGUOUS = object()


def _match_work_phrase(tokens: list[str]):
    """Longest work alias among the trailing ``tokens``.

    Returns the canonical id, ``_AMBIGUOUS`` when a candidate spelling is known to
    mean two works, or ``None`` when the tokens name no work. Only *suffixes* are
    tried, so a work is never invented from a distant part of the sentence, and
    the longest spelling wins so a multiword id is preferred over its last word.
    Exact spelling only: a case ending has to be in ``TAMIL_CASE_ALIASES``, it is
    never stripped by a rule. One layer of surrounding quote/bracket punctuation
    is removed from the candidate phrase ("(குறுந்தொகை", "‘குறுந்தொகை”"); the
    characters are a fixed list, so no interior character is ever touched.
    """
    for size in range(min(4, len(tokens)), 0, -1):
        spelling = _strip_reference_edges(" ".join(tokens[-size:]))
        if not spelling:
            continue
        if is_ambiguous(spelling):
            return _AMBIGUOUS
        work_id = resolve_work(spelling)
        if work_id:
            return work_id
    return None


# A number followed by one of these means the *collection* total, not a verse
# number. Tamil marks the plural before any case ending, so the plural *stem* is
# matched rather than a list of complete forms: "பாடல்கள்", "பாடல்களைக்
# கொண்டது", "பாடல்களின்" and "பாடல்களாக" all begin with "பாடல்கள". Enumerating
# complete forms is how "புறநானூறு 400 பாடல்களைக் கொண்டது" slipped through as
# verse 400. The singular "பாடல்" is deliberately absent: plural marking is
# obligatory for a count, so "400 பாடல்" is not a count phrasing (see the
# docstring limitation in ``resolve_work_reference``).
_COLLECTION_TOTAL_STEMS = (
    "பாடல்கள",  # பாடல்கள் / பாடல்களை / பாடல்களின் / பாடல்களில் / பாடல்களாக
    "பாக்கள",  # பாக்கள் / பாக்களை
    "செய்யுட்கள",  # செய்யுட்கள் / செய்யுட்களை
    "வரிகள",  # வரிகள் / வரிகளை (a line count, not a line reference)
    "அடிகள",  # அடிகள் / அடிகளை
    "poem",  # poem / poems
    "verse",  # verse / verses
    "song",  # song / songs
    "lines",  # lines (an English line count; the singular "line" is a locator)
)

# An *explicit singular line unit* next to the number means a line reference,
# not a section. "முல்லைப்பாட்டு 5-ஆம் வரி" asks for line 5, and line 5 is in a
# different record from section 5 in every one of the ten idylls that store line
# ranges. The plural counts ("வரிகள்", "அடிகள்", "lines") are handled by
# ``_COLLECTION_TOTAL_STEMS`` above, so a singular unit is required here.
# A tuple, not a set: the scan below iterates it, and a set's order is not stable
# across hash seeds.
_LINE_UNIT_TOKENS = ("வரி", "அடி", "line")

# The ordinal sits between the number and the unit ("5-ஆம் வரி", "5th line").
# Only these markers are skipped, and only immediately after the number, so a
# distant word can never turn a bare number into a line request.
_LINE_ORDINALS = ("ஆவது", "ஆம்", "வது", "எண்", "th", "st", "nd", "rd")

# Punctuation that may sit between a number and its unit, or wrap a reference:
# "(குறுந்தொகை 100)", "‘குறுந்தொகை 100’", "குறுந்தொகை 100.". Only the *outer*
# edges of one candidate phrase are removed, so interior punctuation
# ("inna-narpathu") is untouched and no alias is manufactured by joining words.
# The wrapper characters are the same ones ``_LEADING_/``_TRAILING_REFERENCE_PUNCT``
# strip from a work phrase: a closing "»" between the number and its unit/total
# must not hide the unit ("மதுரைக்காஞ்சி 5» வரி") or the count
# ("புறநானூறு 400» பாடல்கள்"), or the number would be read as a section/verse.
_AFTER_NUMBER_PUNCT = " \t.,;:!?()[]{}<>«»‹›\"'“”‘’-–—_"
_LEADING_REFERENCE_PUNCT = frozenset("(<[{\"'“‘«‹")
_TRAILING_REFERENCE_PUNCT = frozenset(")>]}\"'”’»›.,;:!?")


_WORD_CHAR_RE = re.compile(r"(?:[\u0B80-\u0BFF]|[0-9A-Za-z])*")


def _word_tail(text: str) -> str:
    """The word-shaped run at the start of ``text`` (Tamil letters or ASCII).

    Tamil dependent signs and the pulli are in the Tamil block, so a tail keeps
    them attached: "வரியில்" is read as one run rather than stopping at its first
    combining mark.
    """
    match = _WORD_CHAR_RE.match(text or "")
    return match.group() if match else ""


def _number_tail(text: str, pos: int) -> str:
    """The casefolded words right after the number ending at ``pos``.

    One normalization point for the two rules that read what follows a number.
    The English unit and count words must match whatever case they are written in
    ("Line", "LINES", "POEMS"), which is what the rest of the resolver already
    does through ``normalize_name``; Tamil has no case, so casefolding is a no-op
    there and both rules share this one tail.

    The tail is bounded to ``_REFERENCE_TAIL_WINDOW`` characters: the ordinal, the
    unit and one case ending fit many times over, and slicing the whole remainder
    per number made the scan quadratic.
    """
    return (
        text[pos : pos + _REFERENCE_TAIL_WINDOW]
        .lstrip(_AFTER_NUMBER_PUNCT)
        .casefold()
    )


def _prefix_window(text: str, pos: int) -> str:
    """The bounded text before the number at ``pos``, starting on a word boundary.

    A work phrase plus its fillers is a few words, so the window is generous. It
    is advanced past the first whitespace when it does not start at the beginning
    of the text, because a token cut in half could be read as a different
    spelling than the one written.
    """
    start = max(0, pos - _REFERENCE_PREFIX_WINDOW)
    window = text[start:pos]
    if start and window:
        separator = re.search(r"\s", window)
        window = window[separator.end() :] if separator else ""
    return window


# A number followed by one of these dates the work or the book, it does not
# locate a record: "நற்றிணை 2019 பதிப்பு" asks about the 2019 edition, and
# "12-ஆம் ஆண்டு" counts years. Matched as *stems*, the same way the plural count
# rule is: Tamil inflects the noun, not the stem ("பதிப்பு", "பதிப்பின்",
# "பதிப்பாக"; "ஆண்டு", "ஆண்டில்", "ஆண்டின்"). "ஆண்ட" is deliberately the stem and
# not "ஆண்டு": a bare "2019 ஆண்டு" is a date, while the stem also covers the
# inflected forms a sentence actually uses.
_EDITION_YEAR_STEMS = (
    "பதிப்ப",  # பதிப்பு / பதிப்புகள் / பதிப்பின் / பதிப்பாக
    "ஆண்ட",  # ஆண்டு / ஆண்டில் / ஆண்டின்
    "edition",  # edition / editions
    "year",  # year / years
)


def _is_edition_year(text: str, pos: int) -> bool:
    """True when the number ending at ``pos`` names a year or an edition.

    The ordinal between the number and its unit is skipped, because that is how
    Tamil writes a year: "2019-ஆம் ஆண்டு", "2019 ஆம் ஆண்டு". Without the skip the
    most idiomatic phrasing still resolved as verse 2019 of the named work.
    """
    rest = _number_tail(text, pos)
    for ordinal in _LINE_ORDINALS:
        if rest.startswith(ordinal):
            rest = rest[len(ordinal) :].lstrip(_AFTER_NUMBER_PUNCT)
            break
    return rest.startswith(_EDITION_YEAR_STEMS)


def _is_collection_total(text: str, pos: int) -> bool:
    """True when the number ending at ``pos`` is followed by a plural count."""
    return _number_tail(text, pos).startswith(_COLLECTION_TOTAL_STEMS)


# What the words after a number say about it. ``_LINE_LOCATOR`` — the number is
# an explicit line reference. ``_UNSUPPORTED_LINE_UNIT`` — a line unit is present
# but its ending is not one this module accepts, so the whole reference is
# refused (never silently re-read as a section). ``None`` — no line unit.
_LINE_LOCATOR = "line_locator"
_UNSUPPORTED_LINE_UNIT = "unsupported_line_unit"

# Case endings a *line* unit may take when it is a locator: locative, genitive,
# accusative, instrumental and dative. These are exactly the cases
# ``_GLIDING_CASE_ENDINGS`` already sanctions for work names, and every accepted
# ending is still re-checked against ``tani_tamil.is_inflection`` below, so no
# ending list is invented here. Deliberately absent, though the shared vowel table
# also contains them: ``யான`` ("consisting of") and ``யாக`` ("as"), which describe
# a *count* — "5 வரியான பாடல்" is a five-line poem, not line five — and ``யிடம்``
# ("near"), which is not idiomatic for a line. Clitics (``யும்``/``யே``) and the
# sociative (``யோடு``/``யொடு``) stay out until a native reviewer rules on them.
_LINE_UNIT_CASE_ENDINGS = _GLIDING_CASE_ENDINGS


def _names_a_line(text: str, pos: int):
    """Classify what the words after the number at ``pos`` say about it.

    Returns ``_LINE_LOCATOR`` for an explicit singular line unit ("5-ஆம் வரி",
    "5th Line", "5 வரியில்"), ``_UNSUPPORTED_LINE_UNIT`` when a line unit carries
    an ending this module does not accept, and ``None`` when no line unit follows
    the number.

    The ordinal in between is skipped ("5-ஆம் வரி", "5th line"), and case is
    folded so an English unit matches however it is written. The plural counts
    ("வரிகள்", "அடிகள்", "lines") are *not* line locators: they are quantities,
    and ``None`` lets ``_is_collection_total`` refuse them. An ending outside
    ``_LINE_UNIT_CASE_ENDINGS`` returns ``_UNSUPPORTED_LINE_UNIT`` so the caller
    refuses the number outright — "5 வரியான பாடல்" (a poem of five lines) must
    name no line, not section 5.

    A unit only counts when a work name sits immediately before the number, so a
    measure in ordinary prose ("சுவர் 5 அடி", where அடி is a foot) names no
    reference at all rather than a line.
    """
    rest = _number_tail(text, pos)
    for ordinal in _LINE_ORDINALS:
        if rest.startswith(ordinal):
            rest = rest[len(ordinal):].lstrip(_AFTER_NUMBER_PUNCT)
            break
    for unit in _LINE_UNIT_TOKENS:
        if not rest.startswith(unit):
            continue
        tail = _word_tail(rest[len(unit):])
        if not tail:
            return _LINE_LOCATOR
        if tail.startswith("கள"):  # வரிகள் / அடிகள் — a count, not a line
            return None
        if unit.isascii():
            return None  # "lines", "linearly": not a line locator
        if tail in _LINE_UNIT_CASE_ENDINGS and is_inflection(tail, noun_class(unit)):
            return _LINE_LOCATOR
        return _UNSUPPORTED_LINE_UNIT
    return None


def _strip_reference_edges(spelling: str) -> str:
    """Remove one layer of surrounding quote/bracket punctuation from a phrase."""
    text = spelling.strip()
    while text and text[0] in _LEADING_REFERENCE_PUNCT:
        text = text[1:]
    while text and text[-1] in _TRAILING_REFERENCE_PUNCT:
        text = text[:-1]
    return text.strip()


def resolve_reference(text: Optional[str]) -> ReferenceResolution:
    """Read every explicit "<work> <number>" reference in ``text``.

    Returns a ``ReferenceResolution``: one resolved reference, a refusal (two
    distinct references, or an ambiguous work alias), or none. The refusal is a
    state of its own on purpose — a caller that cannot tell "no reference" from
    "refused" will inject a one-sided hint for a two-verse question.

    A number is the work's own locator by default (verse number, then section
    number, then a line inside a section). An explicit singular line unit next
    to the number — "வரி", "அடி", "line" (matched in any case), including an
    ordinal or a curated case ending — makes it a ``line_range`` reference
    instead, so section-number precedence can never answer a line request with a
    different section. A line unit carrying an ending outside that curated set
    ("5 வரியான பாடல்", a poem of five lines) refuses the number rather than
    falling back to the section.

    Grouped numbers are read whole: Western "1,000" and Indian "1,00,000" are one
    number each, and a malformed run is refused rather than truncated.

    Pure: no corpus read, no I/O, no network. The caller decides whether the
    reference exists.
    """
    if not text:
        return ReferenceResolution()
    normalized = unicodedata.normalize("NFC", str(text)).translate(_TAMIL_DIGITS)
    found: set[WorkReference] = set()
    last_work: Optional[str] = None
    for match in _REFERENCE_NUMBER_RE.finditer(normalized):
        # A trailing comma separates two numbers ("புறநானூறு 100, 200"); it never
        # groups digits, so it is trimmed before the run is parsed.
        number = _parse_reference_number(match.group().rstrip(","))
        if number is None:
            # Malformed grouping or an over-long run: refuse this number rather
            # than reading a prefix out of it.
            continue
        if _is_edition_year(normalized, match.end()):
            # "நற்றிணை 2019 பதிப்பு", "2019 edition": the number dates the work,
            # it does not locate a verse. Contributing no reference leaves the
            # ask to ordinary search, instead of resolving a year as a locator
            # that does not exist and emptying the tool.
            continue
        line_unit = _names_a_line(normalized, match.end())
        if line_unit is _UNSUPPORTED_LINE_UNIT:
            # A line unit with an ending this module does not accept. The number
            # is refused entirely: re-reading it as a section would answer a
            # line/measure question with a different record (the N1 failure).
            continue
        names_a_line = line_unit is _LINE_LOCATOR
        if not names_a_line and _is_collection_total(normalized, match.end()):
            continue
        tokens = normalize_name(
            _prefix_window(normalized, match.start())
        ).split()
        unit_before = False
        while tokens and (
            tokens[-1] in _REFERENCE_FILLERS or tokens[-1] in _LINE_UNIT_TOKENS
        ):
            if tokens[-1] in _LINE_UNIT_TOKENS:
                unit_before = True
            tokens.pop()
        work_id = _match_work_phrase(tokens)
        if work_id is _AMBIGUOUS:
            return ReferenceResolution(REFERENCE_REFUSED)
        scheme = "line_range" if (unit_before or names_a_line) else None
        if work_id:
            last_work = work_id
            found.add(WorkReference(work_id, number, scheme))
        elif last_work is not None:
            # A bare number after a resolved reference is the same work's next
            # verse ("புறநானூறு 100 மற்றும் 200"); it must count as a second
            # reference so a two-verse query is refused, not silently reduced to
            # the first verse.
            found.add(WorkReference(last_work, number, scheme))
    references = tuple(
        sorted(found, key=lambda ref: (ref.work_id, ref.number, ref.scheme or ""))
    )
    if len(references) > 1:
        return ReferenceResolution(REFERENCE_REFUSED, references)
    if references:
        return ReferenceResolution(REFERENCE_RESOLVED, references)
    return ReferenceResolution()


def resolve_work_reference(text: Optional[str]) -> Optional[tuple[str, int]]:
    """Resolve an explicit "<work> <number>" reference, or return ``None``.

    Accepts curated Tamil, romanised/English and canonical work names, ASCII and
    Tamil digits, ordinal expressions (the ordinal follows the number, so it is
    ignored), and multiword aliases. It refuses rather than guesses:

    * an ambiguous alias;
    * a *plural* collection-total phrasing such as "புறநானூறு 400 பாடல்கள்"
      (400 poems, not verse 400) — including the inflected forms a sentence
      uses, "பாடல்களை", "பாடல்களின்", "பாடல்களாக" and the plural line counts
      "வரிகள்"/"அடிகள்";
    * more than one distinct reference. This includes a bare second number after
      a resolved reference ("புறநானூறு 100 மற்றும் 200"), which is read as the
      same work's verse 200 and therefore refused. Identical repeated references
      ("புறநானூறு 1 மற்றும் புறநானூறு 1") still resolve.
    * a digit-grouped quantity ("குறுந்தொகை 1,000 பாடல்கள்", "குறுந்தொகை 2,000
      poems", "குறுந்தொகை 1,00,000 பாடல்கள்") — one grouped number, Western or
      Indian, followed by a count, never verse 1 or 2. A malformed run
      ("புறநானூறு 4,00 பாடல்கள்") is refused instead of being read as its prefix.
    * a line unit whose ending is outside the curated locator cases ("மதுரைக்காஞ்சி
      5 வரியான பாடல்", a five-line poem) — refused rather than answered with the
      section that carries the same number.

    This compatibility wrapper returns the pair only; ``resolve_reference`` is the
    full result, including whether the number names a line (``"line_range"``)
    and whether the text was refused rather than reference-free.

    Known limitation: a *singular* plural-looking phrase ("புறநானூறு 400 பாடல்")
    is not refused, because plural marking is obligatory for a count in Tamil,
    so "400 பாடல்" is not a count phrasing and the singular is left alone.

    The work name may carry a case ending ("குறுந்தொகையில் 100-ஆம் பாடல்",
    "புறநானூற்றில் 1-ஆம் பாடல்"); ``TAMIL_CASE_ALIASES`` lists exactly which
    spellings resolve. An ending that is not listed stays unresolved rather
    than being guessed.

    Pure: no corpus read, no I/O, no network. The caller decides whether the
    verse exists.
    """
    reference = resolve_reference(text).reference
    if reference is None:
        return None
    return (reference.work_id, reference.number)


# The declared public surface: what production code and the drift tests import.
# ``ROMANISED_WORK_ALIASES`` and ``WORK_ALIASES`` stay module-level data feeding
# the resolver, but are not declared: ``resolve_work`` is the promise that a
# romanised spelling resolves, not the table it happens to use.
__all__ = [
    "CANONICAL_WORK_IDS",
    "TAMIL_WORK_ALIASES",
    "TAMIL_CASE_ALIASES",
    "WORK_COLLISIONS",
    "REFERENCE_NONE",
    "REFERENCE_RESOLVED",
    "REFERENCE_REFUSED",
    "ReferenceResolution",
    "WorkReference",
    "normalize_name",
    "resolve_work",
    "resolve_reference",
    "resolve_work_reference",
    "is_ambiguous",
]

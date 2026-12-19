"""scope.py — is this question inside the corpus's subject at all? (#248)

The validator used to answer that with one hardcoded keyword list (`bitcoin`,
`பங்குச் சந்தை`, …), so a question in the same domain phrased with any other word
fell through to claim validation: `crypto wallet-ல பணம் வைக்கலாமா?` was delivered
with a valid — and irrelevant — Sangam citation, and nothing in the output looked
wrong. A finite list of topics cannot close that; the space of out-of-scope
questions is open.

So scope is decided by **shape**, the way #195 does unknown authors: a question
that names no entity from the corpus is not a question about the corpus. The
vocabulary is read from the data, not written by hand:

  * works — `data/texts/<work>/datapackage.json` `title`, plus `ta` in
    `data/library/catalog.json` for works with no verses yet, plus the romanised
    work id (English questions use `kurunthokai_100`, not குறுந்தொகை)
  * poets — the `poet` labels in `data/knowledge/graph.json`
  * themes — the `entity` labels in the same graph (`காதல் · love`), both halves,
    which is what keeps "அன்பு" thematic rather than out of scope
  * tiṇai — the `ta` names in `data/knowledge/tinai_context.json` (the graph's
    tiṇai labels are romanised, so they are not enough on their own)
  * verse ids — `kurunthokai_100`

One hand-maintained list remains: `GENERAL_TERMS`, the literary vocabulary a
legitimate question can be phrased in without naming a work or a poet
("சங்க இலக்கியத்தில் அறம்", "யாப்பிலக்கணம்"). It is short on purpose and is the
only part of this module that is a judgement rather than a read.

The keyword list is kept in front of the shape rule, unchanged: it is cheap, it
already matches the gold set's `out_of_scope` cases, and it lets a modern topic
be refused even when the question also names a work ("குறுந்தொகை 100 vs bitcoin").

The trade-off is deliberate and worth stating: a bare thematic question that
names nothing ("கற்பனையில் அன்பு எப்படி?") is now refused rather than guessed at,
because a refusal the reader can rephrase beats an answer they cannot check. That
is the same direction as every other abstention here.
"""

from __future__ import annotations

import io
import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Iterable

from .tani_tamil import is_inflection, noun_class

REPO_ROOT = Path(__file__).resolve().parents[2]
TEXTS_DIR = REPO_ROOT / "data" / "texts"
CATALOG_PATH = REPO_ROOT / "data" / "library" / "catalog.json"
POET_ALIASES_PATH = REPO_ROOT / "data" / "library" / "poet-aliases.json"
TINAI_PATH = REPO_ROOT / "data" / "knowledge" / "tinai_context.json"
GRAPH_PATH = REPO_ROOT / "data" / "knowledge" / "graph.json"

TAMIL = re.compile(r"[\u0B80-\u0BFF]")
VERSE_ID = re.compile(r"\b[a-z]+_\d+\b")

# Modern topics that are out of scope whatever else the question names. The
# original list from the validator, unchanged.
OUT_OF_SCOPE_KEYWORDS = (
    "bitcoin",
    "cryptocurrency",
    "stock market",
    "javascript",
    "python programming",
    "விண்வெளி ஓடம்",
    "வேற்றுக்கிரக",
    "பங்குச் சந்தை",
    "மின்னணு நாணயம்",
    "spacecraft",
    "aeroplane",
    "quantum physics",
)

# Collections the corpus's own works belong to. Names, so they are matched like
# works (through a case suffix); குறுந்தொகை is not the only way to ask about the
# Eight Anthologies.
COLLECTION_TERMS = (
    "எட்டுத்தொகை",
    "பத்துப்பாட்டு",
    "பதினெண்மேல்கணக்கு",
    "பதினெண்கீழ்க்கணக்கு",
)

# The literary vocabulary a question can be asked in without naming a work, a
# poet or a tiṇai. Hand-maintained: the one judgement in this module, and the one
# set matched with a right boundary — see _names_general. Bare "தமிழ்" and
# "மொழி" are deliberately absent: as standalone words they made "தமிழ்
# சினிமாவில் சிறந்த படம் எது" look in scope.
GENERAL_TERMS = (
    "சங்கம்",
    "சங்க இலக்கியம்",
    "இலக்கியம்",
    "இலக்கணம்",
    "பாடல்",
    "பாடல்கள்",
    "செய்யுள்",
    "கவிதை",
    "புலவர்",
    "அகம்",
    "புறம்",
    "அறம்",
    "பொருள்",
    "இன்பம்",
    "திணை",
    "யாப்பு",
    "அணி",
    "உரை",
    "மொழி",
    "தமிழ் மொழி",
    # The Tolkappiyam divisions, and case inflection as a topic. They have to be
    # listed whole: "இலக்கணம்" never starts a word inside these compounds, so the
    # word-start boundary rejects them by construction, and "யாப்பு"/"அணி" are
    # prefixes there rather than words.
    "யாப்பிலக்கணம்",
    "அணியிலக்கணம்",
    "எழுத்திலக்கணம்",
    "சொல்லிலக்கணம்",
    "பொருளிலக்கணம்",
    "வேற்றுமை",
    "poem",
    "verse",
    "poet",
    "tinai",
    "thinai",
    "sangam",
    "tamil",
    "literature",
    "grammar",
)

# Greetings, courtesies and bare acknowledgements carry no subject, so they are
# never out of scope. Tamil greetings are matched as a prefix (Tamil has no word
# boundary for a trailing \b to find); the English ones need one, or "hi" would
# match "history".
CONVERSATIONAL_TA = re.compile(
    r"^(?:வணக்கம்|நலமா|நலம்|வாழ்க|அன்புடையீர்|நன்றி|மிக்க நன்றி|சரி|ஆம்|ஓம்|இல்லை|மன்னிக்கவும்)"
)
CONVERSATIONAL_EN = re.compile(
    r"^(?:hello|hi|hey|thanks|thank you|ok|okay|yes|no|sorry)\b", re.IGNORECASE
)


def _load(path: Path) -> dict:
    with io.open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _work_names() -> Iterable[str]:
    """Tamil titles from the texts, plus the catalog's and the romanised ids."""
    for datapackage in sorted(TEXTS_DIR.glob("*/datapackage.json")):
        try:
            title = (_load(datapackage).get("title") or "").strip()
        except (OSError, ValueError):
            # A title that will not parse only drops a work from the vocabulary,
            # so the rule gets stricter, never more permissive.
            continue  # reason: stricter scope, never more permissive
        # "குறுந்தொகை — Kurunthokai" -> the Tamil half.
        name = title.split("—")[0].strip()
        if name and TAMIL.search(name):
            yield name
        yield datapackage.parent.name  # the romanised id, used in English questions
    for work in _load(CATALOG_PATH).get("works", []):
        if work.get("ta"):
            yield work["ta"].strip()
        if work.get("id"):
            yield work["id"]


def _graph_labels(*kinds: str) -> Iterable[str]:
    """Labels of the given node kinds, split on the `` · `` the graph uses."""
    for node in _load(GRAPH_PATH).get("nodes", []):
        if node.get("type") not in kinds:
            continue
        for half in str(node.get("label") or "").split(" · "):
            for part in half.split(" / "):
                part = part.strip()
                if part:
                    yield part
        if node.get("id"):
            # `poem:kurunthokai` carries the romanised work id too.
            yield str(node["id"]).split(":", 1)[-1]


def _poet_names() -> Iterable[str]:
    yield from _graph_labels("poet")
    for alias, canonical in _load(POET_ALIASES_PATH).get("aliases", {}).items():
        for name in (alias, canonical):
            if name and TAMIL.search(name):
                yield name.strip()


def _tinai_names() -> Iterable[str]:
    for context in _load(TINAI_PATH).values():
        if isinstance(context, dict) and context.get("ta"):
            yield context["ta"].strip()
        if isinstance(context, dict) and context.get("name_ta"):
            yield context["name_ta"].strip()


@lru_cache(maxsize=1)
def _entity_terms() -> tuple[str, ...]:
    """Names read from the data: works, poets, tiṇai, themes, collections."""
    seen: dict[str, None] = {}
    labels = (
        *_work_names(),
        *_poet_names(),
        *_tinai_names(),
        *_graph_labels("entity"),
        *COLLECTION_TERMS,
    )
    for term in labels:
        if term:
            seen.setdefault(term, None)
    return tuple(seen)


@lru_cache(maxsize=1)
def in_scope_terms() -> tuple[str, ...]:
    """Every term whose presence means "this question is about the corpus"."""
    seen: dict[str, None] = {}
    for term in (*_entity_terms(), *GENERAL_TERMS):
        if term:
            seen.setdefault(term, None)
    return tuple(seen)


@lru_cache(maxsize=1)
def out_of_scope_keywords() -> tuple[str, ...]:
    return tuple(keyword.lower() for keyword in OUT_OF_SCOPE_KEYWORDS)


def _word_char(char: str) -> bool:
    """A character that can continue the word a term sits inside.

    The whole Tamil block counts, not only its letters: a virama after the last
    consonant ("நினைக்கிறீர்கள்") is a separate code point, and the regex word
    class does not
    always cover it, which let a two-character term like "கள்" match the end of
    an unrelated word.
    """
    return bool(TAMIL.match(char)) or char.isalnum() or char == "_"


# Dependent vowel signs and the virama: the marks a case suffix replaces.
TRAILING_MARKS = "".join(chr(code) for code in range(0x0BBE, 0x0BCD + 1))
MIN_STEM = 4


def _stems(term: str, min_len: int = MIN_STEM) -> tuple[str, ...]:
    """The term and the forms a Tamil case suffix can attach to.

    A work name loses its final vowel before a suffix — புறநானூறு appears as
    புறநானூற்றின், சங்க இலக்கியம் as சங்க இலக்கியத்தில் — so a literal substring
    search misses the commonest phrasing. Trimming the trailing vowel sign or
    the final consonant with its virama gives a stem that matches both, and it
    is still required to start a word, so the trim cannot wander into a
    compound.
    """
    if len(term) < min_len:
        return (term,)
    stems = [term]
    trimmed = term.rstrip(TRAILING_MARKS)
    if trimmed and trimmed != term:
        stems.append(trimmed)
        # Only when a virama was removed: that is the consonant-final shape a
        # suffix rewrites into -த்த்- (சங்க இலக்கியம் -> சங்க இலக்கியத்தில்).
        # Trimming past a vowel sign instead would shorten a two-letter word
        # into a syllable that matches unrelated longer words ("நிலா" -> "நி"
        # inside "நினைக்கிறீர்கள்"), which is how a topic question comes back
        # looking in scope.
        if term.endswith("\u0bcd") and len(trimmed) > 2:
            stems.append(trimmed[:-1])
    # A trimmed stem is only trusted when it is still long enough to be a word
    # in its own right: "உரை" -> "உர" would match "உருவாக்க" (build), and
    # "மான்" -> "மா" would match "மாதிரி" (model), which is how a question about
    # building an AI model came back looking in scope.
    return tuple(stem for stem in stems if len(stem) >= min_len)


def _names(text: str, term: str) -> bool:
    """True when ``term`` occurs in ``text`` starting at a word.

    Tamil is agglutinative, so a work name has to match through its case
    suffixes ("குறுந்தொகையில்" carries குறுந்தொகை). Requiring a word start is
    what keeps a short theme word from matching inside a longer compound:
    "அறிவு" sits inside "செயற்கை நுண்ணறிவு", which is a question about AI, not
    about the corpus. Trailing letters are free; a leading one is not.
    """
    for stem in _stems(term):
        index = text.find(stem)
        while index != -1:
            if index == 0 or not _word_char(text[index - 1]):
                return True
            index = text.find(stem, index + 1)
    return False


# Case endings that follow a consonant-final stem directly. is_inflection holds
# whole-word endings (சபை + யில்), so after the stem பொருள it does not know the
# bare suffix in பொருளை - those are these.
BARE_SUFFIXES = frozenset(
    {
        "ை", "ைப்", "ைக்", "ைத்", "ைச்",
        "ில்", "ின்", "ால்", "ுக்கு", "ிற்கு", "ோடு", "ொடு", "ும்", "ே", "து",
    }
)


def _is_boundary(tail: str, klass: str) -> bool:
    """True when ``tail`` may follow the term: nothing, an inflection, or a bare case suffix."""
    return not tail or is_inflection(tail, klass) or tail in BARE_SUFFIXES


def _names_general(text: str, term: str) -> bool:
    """True when ``term`` is a whole word of ``text``, or carries only a case suffix.

    The hand list is short and semantic, so the trailing side cannot be left
    open: "தமிழ்" would match "தமிழ்நாட்டில்" and "பொருள்" would match
    "பொருளாதாரம்", which is how a current-affairs question comes back looking in
    scope. The suffix check is the same one the loan gate uses.
    """
    klass = noun_class(term)
    # The same stems a case suffix attaches to: சங்க இலக்கியம் appears as
    # சங்க இலக்கியத்தில், and the suffix belongs to the full term's noun class.
    # The stem floor is 2 here, not MIN_STEM: the boundary below is what guards
    # this matcher, and a four-character term like அறம் needs its consonant-final
    # stem (அறம) to reach அறத்தை.
    for stem in _stems(term, min_len=2):
        index = text.find(stem)
        while index != -1:
            start_ok = index == 0 or not _word_char(text[index - 1])
            rest = text[index + len(stem):]
            # Only the run of word characters that follows: the suffix test is
            # about this word, not about the rest of the sentence.
            end = 0
            while end < len(rest) and _word_char(rest[end]):
                end += 1
            tail = rest[:end]
            if start_ok and _is_boundary(tail, klass):
                return True
            index = text.find(stem, index + 1)
    return False


def question_is_outside(query: str) -> bool:
    """True when a question names nothing from the corpus.

    Deliberately conservative: unknown phrasings get refused, not guessed.
    """
    text = (query or "").strip()
    if not text or CONVERSATIONAL_TA.match(text) or CONVERSATIONAL_EN.match(text):
        return False
    lowered = text.lower()
    if VERSE_ID.search(lowered):
        return False
    if any(_names(lowered, term.lower()) for term in _entity_terms()):
        return False
    return not any(_names_general(lowered, term.lower()) for term in GENERAL_TERMS)


def carries_out_of_scope_keyword(text: str) -> bool:
    lowered = (text or "").lower()
    return any(keyword in lowered for keyword in out_of_scope_keywords())


__all__ = [
    "COLLECTION_TERMS",
    "GENERAL_TERMS",
    "OUT_OF_SCOPE_KEYWORDS",
    "carries_out_of_scope_keyword",
    "in_scope_terms",
    "question_is_outside",
]

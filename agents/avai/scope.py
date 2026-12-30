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
  * poets — the `poet` labels in `data/knowledge/graph.json`, plus the tiṇai
    context's `topPoets` and `attested` Tamil names
  * themes — the **Tamil half** of the `entity` labels (`காதல் · love`), which is
    what keeps "அன்பு" thematic rather than out of scope. The English half is not
    a scope signal: it is a bare common noun (`love`, `friend`, `honey`), and an
    ordinary English word must not carry a current-affairs question into scope
    (the #250 review). An English question is judged by work ids and the English
    words of the hand list
  * tiṇai — Tamil names from the graph's `karu`/`entity` labels and the context's
    `attested` motifs; the graph's own tiṇai labels are romanised
  * verse ids — `kurunthokai_100`, matched only when the prefix is a work id the
    corpus actually has, so `test_123` is not a citation

Two hand-maintained lists remain, and they are the only judgements here:
`GENERAL_TERMS`, the literary vocabulary a question can be phrased in without
naming a work or a poet ("சங்க இலக்கியத்தில் அறம்"), and `LITERARY_TERMS`, the
hand-listed Tamil literary vocabulary — the பா, பொருள், tiṇai and poetics words, Tolkappiyam's அணியியல் figures and the eight புறத்திணை names this list could source ("அகப்பொருள்",
"வெண்பா", "மெய்ப்பாடு"). A closed historical set is defensible by hand in a way
an open topic space is not.

A greeting is not a subject: a question that opens with one is judged on the
rest ("நன்றி! எனக்கு ஒரு வங்கிக் கடன் வேண்டும்" asks about a bank loan, and a bank
loan is not Sangam literature), while a bare greeting stays in scope because
refusing it would be noise.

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

from .poem_names import ROMANISED_WORK_ALIASES
from .tani_tamil import is_inflection, noun_class

REPO_ROOT = Path(__file__).resolve().parents[2]
TEXTS_DIR = REPO_ROOT / "data" / "texts"
CATALOG_PATH = REPO_ROOT / "data" / "library" / "catalog.json"
POET_ALIASES_PATH = REPO_ROOT / "data" / "library" / "poet-aliases.json"
TINAI_PATH = REPO_ROOT / "data" / "knowledge" / "tinai_context.json"
GRAPH_PATH = REPO_ROOT / "data" / "knowledge" / "graph.json"

TAMIL = re.compile(r"[\u0B80-\u0BFF]")
VERSE_ID = re.compile(r"\b([a-z][a-z-]*)_\d+\b", re.IGNORECASE)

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
# poet or a tiṇai. Hand-maintained: the judgement in this module, and matched
# with a right boundary — see _names_general. Bare "தமிழ்" and "மொழி" are
# deliberately absent: as standalone words they made "தமிழ் சினிமாவில் சிறந்த
# படம் எது" look in scope, and the English twin "tamil" was removed for the same
# reason ("What are the Tamil Nadu election results?").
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
    "poems",
    "verse",
    "verses",
    "poet",
    "poets",
    "tinai",
    "thinai",
    "sangam",
    "literature",
    "grammar",
)

# The literary vocabulary, hand-listed: the four பா, the பொருள் divisions, the
# tiṇai aspects, the poetics words, Tolkappiyam's அணியியல் figures, the eight
# புறத்திணை names, and the anthologies' grammar. Unlike modern topics this is a
# historical vocabulary with an edge, so listing it by hand is defensible — and
# necessary, because "Xபொருள்", "Xத்திணை", "Xப்பா" never start a word, so a
# word-start boundary on "பொருள்"/"திணை" rejects them by construction. The #250
# review found 15 literary questions refused with a message claiming they were
# outside Sangam literature.
#
# This list is **not complete**, and the doc no longer says it is: it holds what
# reviewers named, not the whole of Tolkappiyam. The authoritative mapping of
# every value to a sutra is #155's, and when that lands these should be read
# from it rather than enumerated here. A question phrased in a term the list
# still lacks is refused with the out-of-scope message, which is the wrong
# reason — the cost of an incomplete list, not a silent pass.
#
# Two of these are ordinary words as well: "காஞ்சி" is a city and "வாகை" a tree,
# so a question about either is now in scope. That is the permissive direction,
# and a wrong in-scope does not publish a false refusal.
#
# "துறை" is deliberately absent: it is also the ordinary word for "department",
# so as a standalone term it would make "வேலைவாய்ப்புத் துறை பற்றி சொல்" look in
# scope — the same container-word defect this list exists to close. The literary
# sense arrives through the compounds below; a Tamil reader asking about
# "துறை" alone gets a refusal they can rephrase.
LITERARY_TERMS = (
    "செம்மொழித் தமிழ்",
    "அகப்பொருள்",
    "புறப்பொருள்",
    "முப்பொருள்",
    "முதற்பொருள்",
    "கருப்பொருள்",
    "உரிப்பொருள்",
    "அகத்திணை",
    "புறத்திணை",
    "மெய்ப்பாடு",
    "கூற்று",
    "தொகைநூல்",
    "தொகைநூல்கள்",
    # Tolkappiyam அணியியல்
    "உவமை",
    "உருவகம்",
    "உலக வழக்கு",
    # Topic-scope recognition only (no definitions or verse classification):
    # - தொல்காப்பியம் (புறத்திணையியல்) enumerates 7 Puram tiṇais (வெட்சி, வஞ்சி,
    #   உழிஞை, தும்பை, வாகை, காஞ்சி, பாடாண்); it subsumes கரந்தை/நொச்சி under
    #   வெட்சி/உழிஞை and treats கைக்கிளை/பெருந்திணை under அகத்திணையியல்.
    # - புறப்பொருள் வெண்பாமாலை lists 12 புறத்திணைs by adding கரந்தை, நொச்சி,
    #   பொதுவியல், கைக்கிளை, and பெருந்திணை.
    # Printed-edition and native Tamil scholarly confirmation are still pending
    # for the added four terms; see #155.
    "வெட்சி",
    "கரந்தை",
    "வஞ்சி",
    "காஞ்சி",
    "நொச்சி",
    "உழிஞை",
    "தும்பை",
    "வாகை",
    "பாடாண்",
    "பொதுவியல்",
    "கைக்கிளை",
    "பெருந்திணை",
    "ஆசிரியப்பா",
    "கலிப்பா",
    "வஞ்சிப்பா",
    "வெண்பா",
    "சந்தம்",
)

# The short names of Tolkappiyam's முப்பொருள்: முதல், கரு, உரி. Each one is also an
# everyday Tamil word (முதல் = first / "from", கரு = core, foetus; உரி = peel),
# so none of them is a scope signal on its own — "காலை முதல் மாலை வரை" must stay
# out of scope. Two of the three can still collide in everyday Tamil ("முதல் மாதம்
# கரு வளர்ச்சி" = first-month fetal growth), so the rule requires all three.
# The full compounds (முதற்பொருள், கருப்பொருள், உரிப்பொருள்) stay in
# LITERARY_TERMS as single terms.
MUPPORUL_SHORT_TERMS = ("முதல்", "கரு", "உரி")
MUPPORUL_SHORT_QUORUM = 3

# Every hand-maintained term, matched with the right boundary.
HAND_TERMS = (*GENERAL_TERMS, *LITERARY_TERMS)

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


def _load_optional(path: Path) -> dict:
    """A vocabulary source, or ``{}`` when it is missing or unreadable.

    A partial deploy, or a graph regeneration in progress, must not turn the
    scope rule into an error inside the answer path: a source that will not load
    only drops terms, so the rule gets stricter, never more permissive.
    """
    try:
        return _load(path)
    except (OSError, ValueError):
        # reason: a missing vocabulary source only makes scope stricter
        return {}


def _work_names() -> Iterable[str]:
    """Tamil titles from the texts, plus curated aliases, English titles and romanised ids."""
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
    for alias, _work_id in ROMANISED_WORK_ALIASES:
        yield alias
    for work in _load_optional(CATALOG_PATH).get("works", []):
        if work.get("ta"):
            yield work["ta"].strip()
        if work.get("en"):
            yield str(work["en"]).strip()
        if work.get("id"):
            yield work["id"]


def _graph_labels(*kinds: str, english: bool = True) -> Iterable[str]:
    """Labels of the given node kinds, split on the `` · `` the graph uses.

    ``english=False`` keeps only the Tamil half. The graph's English halves are
    bare common nouns on the entity and motif nodes (``காதல் · love``,
    ``வண்டு · beetle / bee``, ``அருவி · Waterfall``), so treating them as scope
    vocabulary let any English question containing "friend", "day" or "honey" be
    answered with a Sangam citation (the #250 review). An English question is
    judged by work ids and the English hand list instead.
    """
    for node in _load_optional(GRAPH_PATH).get("nodes", []):
        if node.get("type") not in kinds:
            continue
        halves = str(node.get("label") or "").split(" · ")
        parts = halves if english else halves[:1]
        for half in parts:
            for part in half.split(" / "):
                part = part.strip()
                if part:
                    yield part
        if node.get("id"):
            # `poem:kurunthokai` carries the romanised work id too.
            yield str(node["id"]).split(":", 1)[-1]


def _poet_names() -> Iterable[str]:
    yield from _graph_labels("poet")
    aliases = _load_optional(POET_ALIASES_PATH).get("aliases", {})
    for alias, canonical in aliases.items():
        for name in (alias, canonical):
            if name and TAMIL.search(name):
                yield name.strip()


def _tinai_names() -> Iterable[str]:
    """The Tamil names the tiṇai context holds: its poets and attested motifs.

    The context has no ``ta``/``name_ta`` field — it carries ``topPoets`` and an
    ``attested`` map of ``{cat: [{ta, en, count, samples}]}`` — so this reads
    those, and tiṇai Tamil names themselves arrive from the graph's
    ``karu``/``entity`` labels.
    """
    for context in _load_optional(TINAI_PATH).values():
        if not isinstance(context, dict):
            continue
        for poet in context.get("topPoets") or ():
            if isinstance(poet, dict) and poet.get("poet"):
                yield str(poet["poet"]).strip()
        for motifs in (context.get("attested") or {}).values():
            for motif in motifs or ():
                if isinstance(motif, dict) and motif.get("ta"):
                    yield str(motif["ta"]).strip()


def _id_key(value: str) -> str:
    """A work id as the verse ids spell it: ``ainthinai-aimpathu`` -> flattened."""
    return value.replace("-", "").replace("_", "")


@lru_cache(maxsize=1)
def _work_ids() -> frozenset[str]:
    """Romanised work ids, flattened.

    A verse id only means something if the work is one the corpus has, so
    ``how do I parse test_123 field?`` is not a citation.
    """
    ids = {_id_key(path.parent.name) for path in TEXTS_DIR.glob("*/datapackage.json")}
    for work in _load_optional(CATALOG_PATH).get("works", []):
        identifier = str(work.get("id") or "").strip()
        if identifier:
            ids.add(_id_key(identifier))
    return frozenset(ids)


@lru_cache(maxsize=1)
def _entity_terms() -> tuple[str, ...]:
    """Names read from the data: works, poets, tiṇai, themes, collections."""
    seen: dict[str, None] = {}
    labels = (
        *_work_names(),
        *_poet_names(),
        *_tinai_names(),
        *_graph_labels("entity", "karu", english=False),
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
    for term in (*_entity_terms(), *HAND_TERMS):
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


COURTESY_TRIM = " \t\n,.!?;:\u2013\u2014-"


def _without_courtesy(text: str) -> str:
    """The question after a leading greeting or acknowledgement.

    A courtesy says nothing about the subject: ``நன்றி! எனக்கு ஒரு வங்கிக்
    கடன் வேண்டும்`` asks about a bank loan, and treating the greeting itself as
    the scope signal served that question a Sangam citation (the #250 review).
    A bare greeting trims to ``""`` and stays in scope, because refusing
    "வணக்கம்" would be noise.
    """
    stripped = text
    while stripped:
        for pattern in (CONVERSATIONAL_TA, CONVERSATIONAL_EN):
            match = pattern.match(stripped)
            if match is not None:
                stripped = stripped[match.end():].strip(COURTESY_TRIM)
                break
        else:
            break
    return stripped


# A follow-up in an in-scope conversation names nothing of its own ("அதை விளக்கு",
# "ஏன்?", "explain more"). Discourse openers explicitly request continuation or
# elaboration of the preceding turn, so up to four words starting with one are
# accepted. Anaphoric interrogatives, demonstratives, and pronouns ("ஏன்",
# "அதை", "this", "that", "it", "they", "why") are ambiguous when paired with an
# arbitrary noun or verb ("that stock?", "ஏன் inflation?", "it crashed"), so
# they count as continuations only when sent alone or paired with a discourse
# marker ("அதை விளக்கு", "இதை விளக்கவும்"). Ambiguous English openers such as
# "how" and "and" are deliberately absent, and short messages with no
# continuation signal ("UPI என்ன?", "how to invest") are still judged.
_DISCOURSE_MARKERS = frozenset((
    "மேலும்", "இன்னும்", "தொடர்ந்து", "விளக்கு", "விளக்கவும்",
    "உதாரணம்", "சுருக்கமாக", "புரியவில்லை",
    "more", "explain", "continue", "example", "again",
))
_ANAPHORIC_OPENERS = frozenset((
    "அதை", "அதன்", "அதில்", "அந்த", "இதை", "இதன்", "இதில்", "இந்த",
    "அவர்", "அவர்கள்", "அது", "இது", "அவை",
    "ஏன்", "எப்படி", "எப்போது", "எத்தனை", "எவை",
    "it", "that", "this", "they", "why",
))
CONTINUATION_OPENERS = tuple(dict.fromkeys((*_ANAPHORIC_OPENERS, *_DISCOURSE_MARKERS)))
CONTINUATION_MAX_WORDS = 4
FRAGMENT_MAX_WORDS = 2


def looks_like_continuation(query: str) -> bool:
    """True when a message reads as a follow-up rather than a new subject."""
    words = [w.strip(",.;:?!").lower() for w in (query or "").split()]
    words = [w for w in words if w]
    if not words or len(words) > CONTINUATION_MAX_WORDS:
        return False
    opener = words[0]
    if opener in _DISCOURSE_MARKERS:
        return True
    if opener in _ANAPHORIC_OPENERS:
        return len(words) == 1 or any(w in _DISCOURSE_MARKERS for w in words[1:])
    return False


def _names_mupporul_short(text: str) -> bool:
    """True when ``text`` names all three of the முப்பொருள் short terms.

    The quorum keeps everyday uses (including two-word collisions such as
    "முதல் மாதம் கரு வளர்ச்சி") from carrying a modern question into scope, the
    same way the hand list's right boundary keeps தமிழ் out of தமிழ்நாட்டில்.
    """
    hits = sum(
        1 for term in MUPPORUL_SHORT_TERMS if _names_general(text, term.lower())
    )
    return hits >= MUPPORUL_SHORT_QUORUM


def question_is_outside(query: str) -> bool:
    """True when a question names nothing from the corpus.

    Deliberately conservative: unknown phrasings get refused, not guessed.
    """
    text = _without_courtesy((query or "").strip())
    if not text:
        return False
    lowered = text.lower()
    if any(_id_key(match.group(1)) in _work_ids() for match in VERSE_ID.finditer(lowered)):
        return False
    if any(_names(lowered, term.lower()) for term in _entity_terms()):
        return False
    if any(_names_general(lowered, term.lower()) for term in HAND_TERMS):
        return False
    return not _names_mupporul_short(lowered)


# Words from HAND_TERMS that everyday talk uses in another sense: money (பொருள்),
# a language, a difference, a union, a place name. On their own they do not make
# a message a question about literature.
_EVERYDAY_TERMS = frozenset(
    (
        "சங்கம்", "அகம்", "புறம்", "அறம்", "பொருள்", "இன்பம்", "அணி", "உரை",
        "மொழி", "தமிழ் மொழி", "வேற்றுமை", "கூற்று", "காஞ்சி", "வாகை", "தும்பை",
        "வஞ்சி", "சந்தம்",
    )
)
_TINAI_TERMS = ("குறிஞ்சி", "முல்லை", "மருதம்", "நெய்தல்", "பாலை")
_QUESTION_WORDS = re.compile(
    r"யார்|எது|எவை|என்ன|எந்த|எப்போது|எங்கே|எப்படி|\b(?:who|what|which|where|when)\b",
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def _literature_names() -> tuple[str, ...]:
    return tuple(
        dict.fromkeys(
            t for t in (*_work_names(), *_poet_names(), *COLLECTION_TERMS) if t
        )
    )


def is_literature_question(query: str) -> bool:
    """True when a message asks about the corpus, so its answer needs a source.

    Narrower than ``not question_is_outside(query)``. That rule counts every
    theme and motif the graph knows (காதல், மழை), which is right for refusing
    unrelated topics but would treat "என் காதல் முறிந்துவிட்டது" as a question
    about poetry. This one needs a work, a poet, a verse id, a tiṇai or a
    literary term.
    """
    text = _without_courtesy((query or "").strip()).lower()
    if not text:
        return False
    if any(_id_key(m.group(1)) in _work_ids() for m in VERSE_ID.finditer(text)):
        return True
    if any(_names(text, name.lower()) for name in _literature_names()):
        return True
    if _names_mupporul_short(text):
        return True
    return any(
        _names_general(text, term.lower())
        for term in (*HAND_TERMS, *_TINAI_TERMS)
        if term not in _EVERYDAY_TERMS
    )


def continues_literature(query: str) -> bool:
    """True when a short message asks more about the literature turn before it.

    Unlike :func:`looks_like_continuation`, this also accepts up-to-two-word
    questions carrying ``_QUESTION_WORDS`` so literature strict mode stays on
    for terse questions (it does not bypass the scope gate, which uses
    :func:`looks_like_continuation`). Statements such as "தனிமையா இருக்கு"
    after a question about a poem still return ``False``.
    """
    words = _without_courtesy((query or "").strip()).split()
    if not words or len(words) > CONTINUATION_MAX_WORDS:
        return False
    if words[0].strip(",.;:?!").lower() in CONTINUATION_OPENERS:
        return True
    return len(words) <= FRAGMENT_MAX_WORDS and bool(_QUESTION_WORDS.search(" ".join(words)))


def last_turn_is_literature(messages: Iterable[str]) -> bool:
    """Judge the newest message of a conversation, given its user turns in order."""
    literature = False
    for message in messages:
        literature = is_literature_question(message) or (
            literature and continues_literature(message)
        )
    return literature


def carries_out_of_scope_keyword(text: str) -> bool:
    lowered = (text or "").lower()
    return any(keyword in lowered for keyword in out_of_scope_keywords())


__all__ = [
    "COLLECTION_TERMS",
    "looks_like_continuation",
    "GENERAL_TERMS",
    "LITERARY_TERMS",
    "MUPPORUL_SHORT_QUORUM",
    "MUPPORUL_SHORT_TERMS",
    "OUT_OF_SCOPE_KEYWORDS",
    "carries_out_of_scope_keyword",
    "in_scope_terms",
    "is_literature_question",
    "last_turn_is_literature",
    "question_is_outside",
]

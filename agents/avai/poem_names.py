"""Bilingual name resolution for Avai tools (Phase 1).

Tools receive names written in Tamil, Romanised Tamil, or English. This module
maps those surfaces onto the canonical identifiers the corpus and the knowledge
graph already use. The contract is deliberately narrow:

* **Exact normalized alias match only.** There is no prefix, substring, fuzzy or
  transliteration inference. An unknown or ambiguous input stays unresolved, so
  the caller reports it instead of guessing a work or a tiṇai.
* **Pure and local.** Standard library only: no I/O, no network, no locale
  dependence, no model call. Resolution is a pure function of its input.

Two normalizers are required and must never be merged:

``normalize_name``
    Folds internal ``_``/``-`` to spaces, because the corpus ids use hyphens
    (``inna-narpathu``) while users type spaces (``inna narpathu``).

``normalize_ref``
    Preserves ``:``/``_``/``-``, because a reference such as
    ``kurunthokai_100`` or ``poem:kurunthokai`` needs its separators to be
    parsed.

The alias tables are the single source of truth for this module. They are lists
of ``(alias, canonical_id)`` pairs rather than dict literals so that a duplicate
row is detectable instead of being silently overwritten. At import time the
tables are inverted into lookup indexes; a key that would map to two different
canonical ids is recorded as a collision and resolves to ``None`` — refused,
never guessed.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Iterable, Optional

# Tamil digits U+0BE6..U+0BEF -> ASCII. The corpus stores verse numbers as
# ASCII, but users and the grounding plugin both write Tamil numerals.
_TAMIL_DIGITS = str.maketrans("௦௧௨௩௪௫௬௭௮௯", "0123456789")

# Separators accepted between a work name and its verse number.
_REF_SEPARATORS = " \t_\\-\u2013\u2014"
_VERSE_REF_RE = re.compile(
    r"^(?P<work>.+?)[\s_\-–—]+(?P<number>\d{1,4})$"
)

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

# Tamil display names, curated for the 18 Sangam works only. They agree with
# both existing maps (agents/avai/grounding.py POEM_NAMES, Tamil -> id, and
# agents/avai/citation_validator.py _POEM_TA, id -> Tamil);
# tests/test_poem_names.py::test_the_three_tamil_work_maps_agree asserts that
# agreement, so the three sources cannot drift.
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
# guessed by an edit-distance rule.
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

WORK_ALIASES: list[tuple[str, str]] = (
    [(work_id, work_id) for work_id in CANONICAL_WORK_IDS]
    + list(TAMIL_WORK_ALIASES)
    + list(ROMANISED_WORK_ALIASES)
)

# --------------------------------------------------------------------------- #
# Tiṇai aliases — the canonical keys of data/knowledge/tinai_context.json
# --------------------------------------------------------------------------- #

TINAI_ALIASES: list[tuple[str, str]] = [
    ("kurinji", "kurinji"),
    ("mullai", "mullai"),
    ("marutam", "marutam"),
    ("neytal", "neytal"),
    ("palai", "palai"),
    ("குறிஞ்சி", "kurinji"),
    ("முல்லை", "mullai"),
    ("மருதம்", "marutam"),
    ("நெய்தல்", "neytal"),
    ("பாலை", "palai"),
    ("marudam", "marutam"),
    ("neythal", "neytal"),
    ("paalai", "palai"),
]

# --------------------------------------------------------------------------- #
# Knowledge-graph node types (data/knowledge/graph.json)
# --------------------------------------------------------------------------- #

NODE_TYPE_ALIASES: list[tuple[str, str]] = [
    ("tinai", "tinai"),
    ("poem", "poem"),
    ("poet", "poet"),
    ("karu", "karu"),
    ("artifact", "artifact"),
    ("entity", "entity"),
    ("திணை", "tinai"),
    ("நூல்", "poem"),
    ("பாடல்", "poem"),
    ("புலவர்", "poet"),
    ("கருப்பொருள்", "karu"),
    ("கலைப்பொருள்", "artifact"),
    ("பொருள்", "entity"),
]


# --------------------------------------------------------------------------- #
# Normalizers
# --------------------------------------------------------------------------- #

def normalize_name(value: Optional[str]) -> str:
    """Normalize a work or tiṇai *name* for exact alias lookup.

    NFC → Tamil digits to ASCII → strip edge punctuation → casefold → fold
    internal ``_``/``-`` to spaces → collapse whitespace.
    """
    if not value:
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = text.translate(_TAMIL_DIGITS)
    text = text.strip().strip(":-_ ")
    text = text.casefold()
    text = text.replace("_", " ").replace("-", " ")
    return " ".join(text.split())


def normalize_ref(value: Optional[str]) -> str:
    """Normalize a *reference* (verse id or graph node id) preserving structure.

    NFC → Tamil digits to ASCII → trim → casefold. ``:``, ``_`` and ``-`` are
    kept because they separate a work from its verse number or a node domain
    from its name.
    """
    if not value:
        return ""
    text = unicodedata.normalize("NFC", str(value))
    text = text.translate(_TAMIL_DIGITS)
    return text.strip().casefold()


# --------------------------------------------------------------------------- #
# Index construction (shared by the module and by the collision test)
# --------------------------------------------------------------------------- #

def build_alias_index(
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


def duplicate_alias_rows(
    rows: Iterable[tuple[str, str]],
) -> list[tuple[str, str]]:
    """Return ``(normalized_alias, canonical_id)`` pairs that appear twice."""
    seen: dict[tuple[str, str], int] = {}
    for alias, canonical_id in rows:
        key = (normalize_name(alias), canonical_id)
        seen[key] = seen.get(key, 0) + 1
    return sorted(key for key, count in seen.items() if count > 1)


_WORK_INDEX, WORK_COLLISIONS = build_alias_index(WORK_ALIASES)
_TINAI_INDEX, TINAI_COLLISIONS = build_alias_index(TINAI_ALIASES)
_NODE_TYPE_INDEX, NODE_TYPE_COLLISIONS = build_alias_index(NODE_TYPE_ALIASES)


# --------------------------------------------------------------------------- #
# Resolution
# --------------------------------------------------------------------------- #

def resolve_work(value: Optional[str]) -> Optional[str]:
    """Return the canonical work id for an exact alias, else ``None``."""
    key = normalize_name(value)
    if not key:
        return None
    return _WORK_INDEX.get(key)


def resolve_tinai(value: Optional[str]) -> Optional[str]:
    """Return the canonical tiṇai key for an exact alias, else ``None``."""
    key = normalize_name(value)
    if not key:
        return None
    return _TINAI_INDEX.get(key)


def resolve_node_type(value: Optional[str]) -> Optional[str]:
    """Return the canonical graph node type for an exact alias, else ``None``."""
    key = normalize_name(value)
    if not key:
        return None
    return _NODE_TYPE_INDEX.get(key)


def is_ambiguous(domain: str, value: Optional[str]) -> bool:
    """True when ``value`` is a known alias that maps to more than one id.

    ``domain`` is one of ``"work"``, ``"tinai"`` or ``"node_type"``.
    """
    table = {
        "work": WORK_COLLISIONS,
        "tinai": TINAI_COLLISIONS,
        "node_type": NODE_TYPE_COLLISIONS,
    }.get(domain, {})
    key = normalize_name(value)
    return bool(key) and key in table


def parse_verse_ref(value: Optional[str]) -> Optional[tuple[str, int]]:
    """Split ``<work><separator><number>`` into ``(canonical work id, number)``.

    Accepts ``kurunthokai_100``, ``kurunthokai 100``, ``kurunthokai-100``,
    ``குறுந்தொகை_100``, ``குறுந்தொகை 100`` and Tamil digits. A bare number, or
    an unknown/ambiguous work name, returns ``None``.
    """
    ref = normalize_ref(value)
    if not ref:
        return None
    match = _VERSE_REF_RE.match(ref)
    if match is None:
        return None
    work = resolve_work(match.group("work"))
    if work is None:
        return None
    return work, int(match.group("number"))


def graph_node_id(value: Optional[str]) -> Optional[str]:
    """Resolve a graph node reference to its canonical ``<domain>:<name>`` id.

    ``poem:குறுந்தொகை`` and ``குறுந்தொகை`` both resolve to
    ``poem:kurunthokai``; ``திணை`` and ``tinai:குறிஞ்சி`` resolve within the
    tiṇai domain. A bare name that exists in both the work and tiṇai domains is
    ambiguous and returns ``None``.
    """
    ref = normalize_ref(value)
    if not ref:
        return None

    if ":" in ref:
        domain, _, name = ref.partition(":")
        domain = domain.strip()
        if not name:
            return None
        if domain == "poem":
            work = resolve_work(name)
            return f"poem:{work}" if work else None
        if domain == "tinai":
            tinai = resolve_tinai(name)
            return f"tinai:{tinai}" if tinai else None
        # poet / karu / artifact / entity ids are used verbatim by the graph.
        return f"{domain}:{name}"

    work = resolve_work(ref)
    tinai = resolve_tinai(ref)
    if work and tinai:
        return None
    if work:
        return f"poem:{work}"
    if tinai:
        return f"tinai:{tinai}"
    return None


__all__ = [
    "CANONICAL_WORK_IDS",
    "TAMIL_WORK_ALIASES",
    "ROMANISED_WORK_ALIASES",
    "WORK_ALIASES",
    "TINAI_ALIASES",
    "NODE_TYPE_ALIASES",
    "WORK_COLLISIONS",
    "TINAI_COLLISIONS",
    "NODE_TYPE_COLLISIONS",
    "normalize_name",
    "normalize_ref",
    "build_alias_index",
    "duplicate_alias_rows",
    "resolve_work",
    "resolve_tinai",
    "resolve_node_type",
    "is_ambiguous",
    "parse_verse_ref",
    "graph_node_id",
]

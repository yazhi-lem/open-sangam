"""Bilingual work-name resolution for the Avai collection tools (Phase 2A).

Tools receive a work name written in Tamil, Romanised Tamil, or English. This
module maps those surfaces onto the canonical identifiers the corpus already
uses. The contract is deliberately narrow:

* **Exact normalized alias match only.** There is no prefix, substring, fuzzy or
  transliteration inference. An unknown or ambiguous input stays unresolved, so
  the caller reports it instead of guessing a work.
* **Pure and local.** Standard library only: no I/O, no network, no locale
  dependence, no model call. Resolution is a pure function of its input.

Only ``resolve_work``, ``is_ambiguous``, ``CANONICAL_WORK_IDS`` and
``TAMIL_WORK_ALIASES`` are consumed, by ``tools/collection.py`` and the drift
guards in ``tests/test_poem_names.py``. A helper that no caller reads is not
carried here — it lands with the change that consumes it.

The alias tables are the single source of truth. They are lists of
``(alias, canonical_id)`` pairs rather than dict literals so that a duplicate
row is detectable instead of being silently overwritten. At import time the
tables are inverted into a lookup index; a key that would map to two different
canonical ids is recorded as a collision and resolves to ``None`` — refused,
never guessed.
"""

from __future__ import annotations

import unicodedata
from typing import Iterable, Optional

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

WORK_ALIASES: list[tuple[str, str]] = (
    [(work_id, work_id) for work_id in CANONICAL_WORK_IDS]
    + list(TAMIL_WORK_ALIASES)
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


# The declared public surface: what production code and the drift tests import.
# ``ROMANISED_WORK_ALIASES`` and ``WORK_ALIASES`` stay module-level data feeding
# the resolver, but are not declared: ``resolve_work`` is the promise that a
# romanised spelling resolves, not the table it happens to use.
__all__ = [
    "CANONICAL_WORK_IDS",
    "TAMIL_WORK_ALIASES",
    "WORK_COLLISIONS",
    "normalize_name",
    "resolve_work",
    "is_ambiguous",
]

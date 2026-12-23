"""தனித்தமிழ் lexicon — the curated loan list and allowed terms (Track B, B4).

The data lives in ``data/knowledge/tani_tamil_lexicon.json`` so a reviewer can
edit it without touching code. This module only loads and shapes it:

* ``loans`` — a வடமொழி (or English) word, its native replacement, and optional
  inflection stems (``forms``) so ``தர்மத்தை`` is caught as well as ``தர்மம்``.
* ``excluded`` — words or stems a corpus scan showed to be native in the
  Sangam texts; they are never used as a match pattern.
* ``allowed`` — terms the purity gate must not flag even when they carry a
  Grantha letter or look like a loan: names in the tradition itself (வருணன்),
  titles of works in the corpus, and scholars a citation may name.

Every entry carries ``reviewed``. The list ships as an AI draft; a native
speaker flips ``reviewed`` per entry (#156). The gate uses all entries either
way — an unreviewed entry still blocks, it just is not yet signed off.

Pure stdlib; importing this must not pull in a model client.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Mapping, Tuple

LEXICON_FILE = (
    Path(__file__).resolve().parents[2] / "data" / "knowledge" / "tani_tamil_lexicon.json"
)


# What may follow a loan's stem for the word to still be that loan: case
# endings, plural, clitics, and the -ம்/-ன் noun links (தர்ம + த்தை). A word is a
# loan only when it is the stem plus one of these, optionally closed by a sandhi
# consonant; anything longer is a different word, usually a name built on the
# stem (சந்திரதத்தன், ஆகாயகங்கை), and is left alone.
_AM_ENDINGS = frozenset(
    {
        # -ம் nouns, after the stem: தர்ம + ம், மும், த்தை, த்தின், ங்கள் …
        "ம்", "மும்", "மே", "மோ", "மா", "மாக", "மான", "மாகும்", "மாகிய", "மாய்", "மென்று",
        "த்தை", "த்தையும்", "த்தின்", "த்தினால்", "த்தினாலும்", "த்தில்", "த்திலும்", "த்தால்",
        "த்தாலும்", "த்துக்கு", "த்துக்கும்", "த்திற்கு", "த்திற்கும்", "த்து", "த்தும்",
        "த்தோடு", "த்தோடும்", "த்தொடு", "த்தே",
        "ங்கள்", "ங்களை", "ங்களின்", "ங்களில்", "ங்களுக்கு", "ங்களும்",
    }
)
_AN_ENDINGS = frozenset(
    {
        # -ன் nouns, after the stem: சூரிய + ன், னை, னின், னுக்கு …
        "ன்", "னை", "னால்", "னோடு", "னொடு", "னுக்கு", "னுக்கும்", "னின்", "னில்", "னிடம்", "னும்",
        "னே", "னோ", "னது", "னுடைய", "ர்", "ர்கள்",
    }
)
_VOWEL_ENDINGS = frozenset(
    {
        # vowel-final nouns, after the whole word: சபை + யில், க்கு, கள் …
        "யை", "யின்", "யில்", "யால்", "யோடு", "யொடு", "க்கு", "யும்", "யே", "யிடம்", "யான", "யாக",
        "கள்", "களை", "களின்", "களில்", "களுக்கு", "களும்", "களால்",
    }
)
INFLECTION_ENDINGS: Mapping[str, frozenset[str]] = {
    "am": _AM_ENDINGS,
    "an": _AN_ENDINGS,
    "vowel": _VOWEL_ENDINGS,
}
_SANDHI = ("க்", "ச்", "த்", "ப்")


def noun_class(term: str) -> str:
    """``am`` for -ம் nouns, ``an`` for -ன் nouns, ``vowel`` otherwise."""
    if term.endswith("ம்"):
        return "am"
    if term.endswith("ன்"):
        return "an"
    return "vowel"


def is_inflection(remainder: str, klass: str) -> bool:
    """True when ``remainder`` may follow a stem of noun class ``klass``,
    optionally closed by a sandhi consonant (தர்மத்தைக்)."""
    endings = INFLECTION_ENDINGS[klass]
    if remainder in endings:
        return True
    return any(
        remainder.endswith(tail) and remainder[: -len(tail)] in endings for tail in _SANDHI
    )


@dataclass(frozen=True)
class LoanEntry:
    term: str
    replacement: str
    forms: Tuple[str, ...] = ()
    source: str = ""
    reviewed: bool = False

    @property
    def patterns(self) -> Tuple[str, ...]:
        """The term, its listed stems, and the bare stem of a -ம்/-ன் noun,
        longest first so the widest match wins."""
        stems = {self.term, *self.forms}
        if self.term.endswith(("ம்", "ன்")) and len(self.term) > 4:
            stems.add(self.term[:-2])
        return tuple(sorted(stems, key=len, reverse=True))


@dataclass(frozen=True)
class AllowedEntry:
    term: str
    reason_ta: str = ""
    reviewed: bool = False


@dataclass(frozen=True)
class Lexicon:
    loans: Tuple[LoanEntry, ...]
    allowed: Tuple[AllowedEntry, ...]
    native_review: str = "pending"
    excluded_terms: Tuple[str, ...] = ()

    @property
    def loan_terms(self) -> dict[str, str]:
        """``{term: replacement}`` — the shape ``verify_tamil_purity`` accepts."""
        return {entry.term: entry.replacement for entry in self.loans}

    @property
    def allowed_terms(self) -> Tuple[str, ...]:
        return tuple(entry.term for entry in self.allowed)

    @property
    def unreviewed_count(self) -> int:
        return sum(1 for entry in (*self.loans, *self.allowed) if not entry.reviewed)


def _parse(raw: dict) -> Lexicon:
    loans = tuple(
        LoanEntry(
            term=item["term"],
            replacement=item["replacement"],
            forms=tuple(item.get("forms", ())),
            source=item.get("source", ""),
            # `is True`, not `bool(...)`: the lexicon is hand-edited JSON, and a
            # `"reviewed": "false"` typo would otherwise count as a sign-off.
            reviewed=item.get("reviewed") is True,
        )
        for item in raw.get("loans", ())
    )
    allowed = tuple(
        AllowedEntry(
            term=item["term"],
            reason_ta=item.get("reason_ta", ""),
            reviewed=item.get("reviewed") is True,
        )
        for item in raw.get("allowed", ())
    )
    for entry in loans:
        if not entry.term or not entry.replacement:
            raise ValueError(f"loan entry needs a term and a replacement: {entry!r}")
    review = raw.get("review", {}) or {}
    native_review = review.get("native_review", "pending")
    # The header cannot claim more than the entries hold, in either direction.
    # `signed` is a statement about the whole list, so it waits for the last
    # entry: a file reviewed in passes stays `pending` and reports its remainder
    # through `unreviewed_count`. The other direction is the one that matters
    # more — a header saying `signed` over unreviewed entries is a claim with
    # nothing behind it, and it is refused here rather than left to a test.
    entries = (*loans, *allowed)
    unreviewed = sum(1 for entry in entries if not entry.reviewed)
    if unreviewed:
        if native_review != "pending":
            raise ValueError(
                f"review.native_review is {native_review!r} but {unreviewed} of "
                f"{len(entries)} entries are still unreviewed"
            )
    else:
        if native_review != "signed":
            raise ValueError(
                f"every entry is reviewed but review.native_review is {native_review!r}; "
                "flip it in the same commit"
            )
        if not review.get("reviewer"):
            raise ValueError("a signed lexicon must name its reviewer")
        signed_off = review.get("signed_off")
        if not signed_off:
            raise ValueError("a signed lexicon must name the date it was signed")
        # The date is half the audit trail, so it is a date: "whenever" is not a
        # sign-off, and neither is a well-shaped day that does not exist.
        try:
            date.fromisoformat(str(signed_off))
        except ValueError as exc:
            raise ValueError(
                f"signed_off must be a YYYY-MM-DD date, got {signed_off!r}"
            ) from exc
    excluded = tuple(item["term"] for item in raw.get("excluded", ()))
    return Lexicon(
        loans=loans,
        allowed=allowed,
        native_review=native_review,
        excluded_terms=excluded,
    )


# Cached per path, so a caller that rewrites a file and reloads the same path
# gets the first parse. Tests that assert on a rejected file must write a fresh
# path, or call `_parse` directly.
@lru_cache(maxsize=1)
def load_lexicon(path: Path = LEXICON_FILE) -> Lexicon:
    """Load and validate the lexicon. Raises if the file is missing or malformed:
    a purity gate with no list must fail loudly, not pass everything."""
    return _parse(json.loads(Path(path).read_text(encoding="utf-8")))


def substitution_lines(limit: int = 24) -> str:
    """A compact ``வடசொல் → தமிழ்ச்சொல்`` table for the instruction (B1).

    Only entries whose term has no Grantha letter are listed: Grantha words are
    already banned by rule, so the table spends its space on the loans a model
    would otherwise not notice.
    """
    grantha = set("ஜஶஷஸஹ")
    rows = [
        f"{entry.term} → {entry.replacement}"
        for entry in load_lexicon().loans
        if not grantha.intersection(entry.term)
    ]
    return "; ".join(rows[:limit])


__all__ = [
    "INFLECTION_ENDINGS",
    "is_inflection",
    "noun_class",
    "LEXICON_FILE",
    "LoanEntry",
    "AllowedEntry",
    "Lexicon",
    "load_lexicon",
    "substitution_lines",
]

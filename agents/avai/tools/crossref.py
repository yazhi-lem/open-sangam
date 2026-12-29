"""Parallel verse discovery and intertextuality tools for Sangam Avai."""

from functools import lru_cache
import re
import unicodedata
from .analysis import _strip_trailing_colophon
from .corpus import _VERSE_INDEX, get_verse


_ZERO_WIDTH_RE = re.compile(r"[\u200b\u200c\u200d\ufeff\u2060\u00ad]")
_WHITESPACE_RE = re.compile(r"\s+")
_TAMIL_ONLY_RE = re.compile(r"[^\u0b80-\u0bff ]")
_EDGE_PUNCTUATION = ".。,;:·-"

_UNKNOWN_POET_MARKERS = {
    "unknown",
    "unknown author",
    "author unknown",
    "unknown poet",
    "ஆசிரியர் அறியப்படவில்லை",
    "ஆசிரியர் பெயர் தெரியவில்லை",
    "பாடியவர் பெயர் தெரியவில்லை",
    "பாடியவர் பெயர் கிடைக்கவில்லை",
}


def _usable_tinai(value) -> str | None:
    if not isinstance(value, str):
        return None
    value = value.strip()
    if not value or value.casefold() == "unknown":
        return None
    return value


@lru_cache(maxsize=4096)
def _poet_match_key(value: str | None) -> str:
    """Return a punctuation- and whitespace-insensitive match key for a poet.

    Mirrors the Tamil path of ``backend/python/normalizer/poet_alias.py:name_key``
    and tightens the Latin fallback (strips edge punctuation and uses ``casefold()``),
    without adding a runtime dependency on ``backend/python/`` or ``data/library/``.
    """
    if not isinstance(value, str):
        return ""
    text = unicodedata.normalize("NFC", _ZERO_WIDTH_RE.sub("", value))
    tamil = _WHITESPACE_RE.sub("", _TAMIL_ONLY_RE.sub("", text))
    if tamil:
        return tamil
    cleaned = _WHITESPACE_RE.sub(" ", text).strip(_EDGE_PUNCTUATION + " ")
    return _WHITESPACE_RE.sub("", cleaned).casefold()


def _usable_poet(value) -> str | None:
    if not isinstance(value, str):
        return None
    cleaned = unicodedata.normalize("NFC", _ZERO_WIDTH_RE.sub("", value))
    cleaned = _WHITESPACE_RE.sub(" ", cleaned).strip()
    cleaned = cleaned.strip(_EDGE_PUNCTUATION + " ")
    if not cleaned:
        return None
    folded = cleaned.casefold()
    if any(marker in folded or marker in cleaned for marker in _UNKNOWN_POET_MARKERS):
        return None
    return cleaned


def _body_text(verse: dict) -> str:
    """Return ``sangamTamil`` with any trailing poet colophon removed."""
    lines = [
        line.strip()
        for line in (verse.get("sangamTamil") or "").splitlines()
        if line.strip()
    ]
    return "\n".join(_strip_trailing_colophon(lines))


def find_parallel_verses(verse_id: str, limit: int = 5) -> list[dict]:
    """Find parallel verses sharing the same tiṇai, poet, or thematic keywords.

    Args:
        verse_id: Target verse identifier (e.g. 'kurunthokai_001').
        limit: Maximum number of parallel verses to return (default 5).

    Returns:
        list of dicts containing parallel verse metadata and match reason.
        When the target has neither usable tiṇai nor poet evidence, returns an
        explicit insufficient-evidence result instead of unsupported
        keyword-only matches.
    """
    limit = int(limit)
    if limit <= 0:
        return []

    target = get_verse(verse_id)
    if "error" in target:
        return [target]

    target_tinai = _usable_tinai(target.get("tinai"))
    target_poet = _usable_poet(target.get("poet"))
    target_poet_key = _poet_match_key(target_poet) if target_poet else ""
    target_text = _body_text(target).lower()

    # Extract deduplicated candidate keywords (words longer than 3 chars),
    # preserving original verse order.
    words = list(
        dict.fromkeys(
            w.strip(",.-! ")
            for w in target_text.split()
            if len(w.strip(",.-! ")) > 3
        )
    )

    if target_tinai is None and not target_poet_key:
        return [{
            "verseId": verse_id,
            "insufficientEvidence": True,
            "reason": (
                "No usable tinai or poet evidence for this verse; "
                "keyword-only cross-collection matches are not reported as parallels."
            ),
        }]

    parallels = []
    for vid, verse in _VERSE_INDEX.items():
        if vid == verse_id:
            continue

        score = 0
        reasons = []

        # Tiṇai match
        if target_tinai and _usable_tinai(verse.get("tinai")) == target_tinai:
            score += 3
            reasons.append(f"Matching tiṇai: {target_tinai}")

        # Poet match
        if target_poet_key:
            candidate_poet = _usable_poet(verse.get("poet"))
            if candidate_poet and _poet_match_key(candidate_poet) == target_poet_key:
                score += 4
                reasons.append(f"Same poet: {target_poet}")

        # Only evidence-backed parallels are surfaced; keyword overlap is a
        # secondary signal on tinai/poet-supported matches.
        if score == 0:
            continue

        v_text = _body_text(verse).lower()
        matched_words = [w for w in words if w in v_text]
        if matched_words:
            score += len(matched_words) * 2
            reasons.append(f"Shared words: {', '.join(matched_words[:3])}")

        parallels.append({
            "verseId": vid,
            "poem": verse.get("poem"),
            "number": verse.get("number"),
            "tinai": verse.get("tinai"),
            "poet": verse.get("poet"),
            "score": score,
            "reasons": reasons,
            "sangamTamilSnippet": (verse.get("sangamTamil") or "")[:100]
        })

    # Sort by relevance score descending, then verseId for deterministic ties.
    parallels.sort(key=lambda x: (-x["score"], x["verseId"]))
    return parallels[:limit]

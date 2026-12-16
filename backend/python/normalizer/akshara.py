"""
akshara.py
----------
Grapheme-cluster helpers for Tamil and other Indic text.

The corpus rule is that no tool may slice Tamil text by byte or UTF-16 code
unit. This module gives every pipeline and the annotation platform one shared
definition of an akshara cluster so that annotation spans are stable:

    >>> graphemes("கொன்ற")
    ['கொ', 'ன்', 'ற']

A cluster is one base character plus any following combining marks
(Unicode categories Mn/Mc), with one special case: after a virama (pulli,
U+0BCD) the cluster ends before the next base character, so "க்" is one
akshara and "க்த" is two.

Pure standard library: no external dependency, no network.
"""

from __future__ import annotations

import unicodedata

VIRAMA = "\u0bcd"  # தமிழ் புள்ளி
ZWJ = "\u200d"
ZWNJ = "\u200c"
_JOINERS = {ZWJ, ZWNJ}


def _is_combining(ch: str) -> bool:
    """True for marks that attach to the preceding base character."""
    return unicodedata.category(ch) in ("Mn", "Mc")


def graphemes(text: str) -> list[str]:
    """Split text into akshara/grapheme clusters.

    Tamil syllables such as கொ (ka + e-sign + aa-sign) stay whole; spaces,
    punctuation and Latin characters each become their own cluster.
    """
    clusters: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        start = i
        # The base character: whatever is first, including whitespace.
        i += 1
        # Absorb trailing marks. A virama is itself a combining mark, so it
        # closes a cluster; the next base character starts a new one.
        while i < n:
            ch = text[i]
            if ch in _JOINERS:
                i += 1
                continue
            if ch == VIRAMA or _is_combining(ch):
                i += 1
                continue
            break
        clusters.append(text[start:i])
    return clusters


def grapheme_count(text: str) -> int:
    return len(graphemes(text))


def slice_graphemes(text: str, start: int, end: int) -> str:
    """Return the substring covering grapheme indices [start, end)."""
    if start < 0 or end < start:
        raise ValueError(f"invalid grapheme range [{start}, {end})")
    clusters = graphemes(text)
    if end > len(clusters):
        raise ValueError(
            f"grapheme range [{start}, {end}) exceeds text length {len(clusters)}"
        )
    return "".join(clusters[start:end])


def validate_span(text: str, start: int, end: int, unit: str = "grapheme") -> str:
    """Validate a span and return the covered text.

    Raises ValueError when the range is reversed, out of bounds, or (for
    codepoint spans) cuts through a combining sequence.
    """
    if unit == "grapheme":
        return slice_graphemes(text, start, end)
    if unit == "codepoint":
        if start < 0 or end < start or end > len(text):
            raise ValueError(f"invalid codepoint range [{start}, {end})")
        covered = text[start:end]
        # A codepoint span must not begin inside a combining cluster.
        if start > 0 and _is_combining(text[start]):
            raise ValueError(f"codepoint span starts inside a cluster at {start}")
        if end < len(text) and _is_combining(text[end]):
            raise ValueError(f"codepoint span ends inside a cluster at {end}")
        return covered
    raise ValueError(f"unknown span unit {unit!r}")


def word_spans(line_text: str, words: list[str]) -> list[tuple[int, int]]:
    """Locate each surface word in a line as grapheme offsets.

    The words are matched in order so repeated words get distinct spans. If a
    word cannot be found (source tokenisation drift) the span is (0, 0) rather
    than a guess, and the caller can flag it.
    """
    clusters = graphemes(line_text)
    spans: list[tuple[int, int]] = []
    cursor = 0
    for word in words:
        word_clusters = graphemes(word)
        width = len(word_clusters)
        found = -1
        for i in range(cursor, len(clusters) - width + 1):
            if clusters[i : i + width] == word_clusters:
                found = i
                break
        if found < 0:
            spans.append((0, 0))
            continue
        spans.append((found, found + width))
        cursor = found + width
    return spans

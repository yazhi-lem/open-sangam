"""Word etymology and prosody analysis tools for Sangam Avai."""

import re
import unicodedata
from typing import Optional

from .corpus import _VERSE_INDEX, get_verse
from .retrieval import graphemes

# Tamil base letters (vowels, consonants, aytham) and ASCII letters; used to
# distinguish real poet colophon lines from hyphen dividers and to keep only
# letter grapheme clusters during prosody matching (excluding punctuation,
# whitespace, and ZWNJ/ZWJ).
_LETTER_RE = re.compile(r"[\u0B83\u0B85-\u0BB9a-zA-Z]")
# Keep letters, Tamil combining marks (vowel signs, pulli, au length mark),
# and whitespace before NFC/grapheme extraction so ZWNJ/ZWJ or punctuation
# neither block Tamil NFC composition nor absorb combining marks that
# graphemes() would later attach and discard. Whitespace is preserved so marks
# cannot attach across word boundaries.
_NON_LETTER_OR_TAMIL_MARK_RE = re.compile(
    r"[^\u0B83\u0B85-\u0BB9\u0BBE-\u0BCD\u0BD7a-zA-Z\s]"
)


def _strip_trailing_colophon(line_texts: list[str]) -> list[str]:
    """Exclude a trailing poet colophon line ('- கபிலர்.'), preserving dividers."""
    if line_texts and line_texts[-1].startswith("-") and _LETTER_RE.search(line_texts[-1]):
        return line_texts[:-1]
    return line_texts


def _line_graphemes(line: str) -> list[str]:
    """Return NFC-normalized letter grapheme clusters for prosody matching."""
    cleaned = _NON_LETTER_OR_TAMIL_MARK_RE.sub("", line)
    normalized = unicodedata.normalize("NFC", cleaned)
    return [cluster for cluster in graphemes(normalized) if _LETTER_RE.match(cluster)]


def analyze_word_etymology(word: str) -> dict:
    """Analyze a Sangam Tamil word across the corpus to extract occurrences, meanings, and roots.

    Args:
        word: The Tamil word or root to analyze (e.g. 'காந்தள்' or 'சேஎய்').

    Returns:
        dict containing total occurrences, matched forms, verse instances, and glosses.
    """
    word_clean = word.strip().lower()
    occurrences = []
    
    for verse_id, verse in _VERSE_INDEX.items():
        matched_lines = []
        for line in verse.get("lines", []):
            line_text = line.get("text", "")
            if word_clean in line_text.lower():
                matched_words = [
                    w for w in line.get("words", [])
                    if word_clean in w.get("form", "").lower() or (w.get("root") and word_clean in w.get("root").lower())
                ]
                matched_lines.append({
                    "lineNumber": line.get("lineNumber"),
                    "text": line_text,
                    "matchedWords": matched_words
                })
        if matched_lines:
            occurrences.append({
                "verseId": verse_id,
                "poem": verse.get("poem"),
                "tinai": verse.get("tinai"),
                "poet": verse.get("poet"),
                "matchedLines": matched_lines,
                "uraiSnippet": (verse.get("urai") or "")[:150]
            })

    return {
        "queryWord": word,
        "totalOccurrences": len(occurrences),
        "verses": occurrences[:10]  # Cap at top 10 relevant verses
    }


# Explicit exact-match allowlists for the 18 canonical Sangam works.
# Work-level defaults only (not verse scansion); unsupported or non-Sangam
# works return meter=None with meterStatus="unrecorded" rather than guessing.
_KALIPPA_WORKS = frozenset({"kalithokai"})
_PARIPADAL_WORKS = frozenset({"paripadal"})
_AKAVAL_SANGAM_WORKS = frozenset(
    {
        "natrinai",
        "kurunthokai",
        "ainkurunooru",
        "pathitrupathu",
        "akananooru",
        "purananooru",
        "thirumurugatrupadai",
        "porunaratrupadai",
        "sirupanatrupadai",
        "perumpanatrupadai",
        "mullaippattu",
        "maduraikanchi",
        "nedunalvadai",
        "kurinjipattu",
        "pattinappalai",
        "malaipadukadam",
    }
)


def _work_default_meter(poem_name: str) -> tuple[Optional[str], str]:
    """Return ``(meter_label, meter_status)`` for an exact Sangam work id."""
    if poem_name in _KALIPPA_WORKS:
        return "கலிப்பா (Kalippa)", "work_default"
    if poem_name in _PARIPADAL_WORKS:
        return "பரிபாடல் (Paripadal Meter)", "work_default"
    if poem_name in _AKAVAL_SANGAM_WORKS:
        return "ஆசிரியப்பா / அகவற்பா (Akavartpa - Standard Sangam Meter)", "work_default"
    return None, "unrecorded"


def analyze_prosody(verse_id: str) -> dict:
    """Analyze basic prosody (யாப்பிலக்கணம்) metadata for a verse.

    Returns a work-level default meter classification for the 18 canonical
    Sangam works (``meterStatus="work_default"``), or ``meter=None`` with
    ``meterStatus="unrecorded"`` for non-Sangam or unknown works, alongside
    line count, initial alliteration (மோனை), and second-letter rhyme (எதுகை).

    Args:
        verse_id: Verse identifier (e.g. 'kurunthokai_001').

    Returns:
        dict with meter, meterStatus, rhyming analysis (எதுகை/மோனை), and line structure.
    """
    verse = get_verse(verse_id)
    if "error" in verse:
        return verse

    lines = verse.get("lines", [])
    line_texts = _strip_trailing_colophon(
        [l.get("text", "").strip() for l in lines if l.get("text", "").strip()]
    )
    poem_name = (verse.get("poem") or "").strip().lower()

    meter, meter_status = _work_default_meter(poem_name)

    # Analyze Monai (1st grapheme cluster) and Etukai (2nd grapheme cluster).
    monai_pairs = []
    etukai_pairs = []

    for i in range(len(line_texts) - 1):
        line1 = line_texts[i]
        line2 = line_texts[i + 1]

        clusters1 = _line_graphemes(line1)
        clusters2 = _line_graphemes(line2)
        if clusters1 and clusters2:
            char1_1 = clusters1[0]
            char2_1 = clusters2[0]
            char1_2 = clusters1[1] if len(clusters1) > 1 else ""
            char2_2 = clusters2[1] if len(clusters2) > 1 else ""

            if char1_1 == char2_1:
                monai_pairs.append(f"Lines {i+1}-{i+2}: '{char1_1}' ({line1[:10]}... / {line2[:10]}...)")
            if char1_2 == char2_2 and char1_2:
                etukai_pairs.append(f"Lines {i+1}-{i+2}: '{char1_2}' ({line1[:10]}... / {line2[:10]}...)")

    return {
        "verseId": verse_id,
        "poem": verse.get("poem"),
        "lineCount": len(line_texts),
        "meter": meter,
        "meterStatus": meter_status,
        "prosodicElements": {
            "monai": monai_pairs if monai_pairs else ["No direct adjacent monai detected"],
            "etukai": etukai_pairs if etukai_pairs else ["No direct adjacent etukai detected"]
        },
        "lines": line_texts
    }

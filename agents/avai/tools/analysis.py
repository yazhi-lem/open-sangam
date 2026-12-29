"""Word etymology and prosody analysis tools for Sangam Avai."""

import re
import unicodedata
from typing import Optional

from .corpus import _VERSE_INDEX, get_verse, normalize_tamil_text
from .retrieval import graphemes

# Assigned Tamil base letters (independent vowels, consonants, the aytham, and
# the OM sign) plus ASCII letters. The unassigned holes inside U+0B85-U+0BB9
# (e.g. U+0BA2, U+0BA6) are deliberately excluded: they are OCR damage in
# naladiyar_152 and thirukkural_0599, so they must not occupy a prosody
# position as if they were letters.
_TAMIL_BASE = (
    "\u0B83"
    "\u0B85-\u0B8A\u0B8E-\u0B90\u0B92-\u0B95"
    "\u0B99-\u0B9A\u0B9C\u0B9E-\u0B9F"
    "\u0BA3-\u0BA4\u0BA8-\u0BAA\u0BAE-\u0BB9"
    "\u0BD0"
)
_LETTER_RE = re.compile(rf"[{_TAMIL_BASE}a-zA-Z]")
# Tamil dependent vowel signs, pulli (U+0BCD), and the au length mark (U+0BD7).
_TAMIL_MARK = "\u0BBE-\u0BCD\u0BD7"
# Removed before NFC so a mark can still compose with, or attach to, its own
# letter: ZWNJ/ZWJ anywhere, and a stray intra-word apostrophe standing
# directly before a mark (the synthetic ம-apostrophe-pulli case in the tests).
# Nothing else is removed. Digits, commas, symbols, and emoji are visible
# characters, so deleting them would fuse a mark across something the reader
# sees and invent a letter that does not exist; instead the mark strands onto
# the visible character, and the grapheme filter below drops that cluster.
# Whitespace is likewise kept, so a mark cannot attach across a word boundary.
# ZWSP (U+200B) and BOM (U+FEFF) are intentionally not listed here yet (zero
# corpus occurrences today; only U+200C occurs on 17 lines).
_STRIP_BEFORE_NFC_RE = re.compile(rf"[\u200c\u200d]|['\u2018\u2019](?=[{_TAMIL_MARK}])")
# A line made only of hyphens and spaces is a structural divider, not a poet
# colophon: pattinappalai_29 and sirupanatrupadai_22 use them mid-poem.
_HYPHEN_DIVIDER_RE = re.compile(r"^[-\s]+$")


def _strip_trailing_colophon(line_texts: list[str]) -> list[str]:
    """Exclude a trailing poet colophon line ('- கபிலர்.'), preserving dividers.

    Any other last line opening with '-' is a colophon, including the empty
    placeholder '- .' that kurunthokai_322 and kurunthokai_368 carry where the
    poet's name is missing; a placeholder is still not verse.
    """
    if not line_texts:
        return line_texts
    last = line_texts[-1]
    if last.startswith("-") and not _HYPHEN_DIVIDER_RE.match(last):
        return line_texts[:-1]
    return line_texts


def _line_graphemes(line: str) -> list[str]:
    """Return NFC-normalized letter grapheme clusters for prosody matching."""
    cleaned = _STRIP_BEFORE_NFC_RE.sub("", line)
    normalized = unicodedata.normalize("NFC", cleaned)
    return [cluster for cluster in graphemes(normalized) if _LETTER_RE.match(cluster)]


def analyze_word_etymology(word: str) -> dict:
    """Analyze a Sangam Tamil word across the corpus to extract occurrences, meanings, and roots.

    Args:
        word: The Tamil word or root to analyze (e.g. 'காந்தள்' or 'சேஎய்').

    Returns:
        dict containing total occurrences, matched forms, verse instances, and glosses.
    """
    word_clean = normalize_tamil_text(word).strip().lower()
    if not word_clean:
        return {"queryWord": word, "totalOccurrences": 0, "verses": []}

    occurrences = []

    for verse_id in sorted(_VERSE_INDEX):
        verse = _VERSE_INDEX[verse_id]
        matched_lines = []
        raw_lines = [
            line for line in verse.get("lines", []) if (line.get("text") or "").strip()
        ]
        kept_count = len(
            _strip_trailing_colophon([line.get("text", "").strip() for line in raw_lines])
        )
        for line in raw_lines[:kept_count]:
            line_text = line.get("text", "")
            if word_clean in normalize_tamil_text(line_text).lower():
                matched_words = [
                    w for w in line.get("words", [])
                    if word_clean in normalize_tamil_text(w.get("form", "")).lower()
                    or (
                        w.get("root")
                        and word_clean in normalize_tamil_text(w.get("root")).lower()
                    )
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

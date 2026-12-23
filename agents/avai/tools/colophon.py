"""Colophon and historical metadata lookup tools for Sangam Avai."""

from .corpus import get_verse


def get_colophon_metadata(verse_id: str) -> dict:
    """Return available verse metadata for a Sangam verse.

    Surfaces metadata already present on the verse record (poet, poem, tinai,
    cultural notes, source). It does not parse colophon text and does not
    provide patron (பாடப்பட்டோர்) or colophon-field extraction.

    Args:
        verse_id: Verse identifier (e.g. 'kurunthokai_001').

    Returns:
        dict containing verse metadata and source references. ``poet`` is
        ``None`` and ``poetStatus`` is ``"unrecorded"`` when poet metadata is
        missing.
    """
    verse = get_verse(verse_id)
    if "error" in verse:
        return verse

    raw_poet = verse.get("poet")
    if isinstance(raw_poet, str):
        raw_poet = raw_poet.strip() or None
    poet = raw_poet if raw_poet else None
    poem = verse.get("poem") or ""
    tinai = verse.get("tinai") or "unknown"
    cultural_notes = verse.get("culturalNotes") or []
    source = verse.get("source") or ""
    number = verse.get("number")

    return {
        "verseId": verse_id,
        "poem": poem,
        "verseNumber": number,
        "poet": poet,
        "poetStatus": "recorded" if poet is not None else "unrecorded",
        "tinai": tinai,
        "culturalNotes": cultural_notes,
        "source": source,
        "verified": verse.get("verified", False),
        "hasAudio": verse.get("audioUrl") is not None,
    }

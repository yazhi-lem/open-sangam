"""Citation governance: a scholar's `verified` sign-off is bound to the text it covers.

`verified` is a scholar's call, never a scrape's — but the sign-off is only
valid for the source text and line citation that were actually reviewed. When
`raw/` later carries different text, or the verse/section lands on a different
line, the old sign-off no longer applies: it must be reset and the record
flagged with `needs_review: true` for a human, instead of being silently
carried forward.

Pure functions only — no network, no writes to the real corpus.
Run from backend/python/:

    pytest tests/test_citation_governance.py
"""

import json

import pytest

from normalizer import normalize_all as pipeline

ANTHOLOGY = {
    "id": "natrinai",
    "title_ta": "நற்றிணை",
    "title_en": "Natrinai",
    "collection": "8thokai",
    "index_url": "http://example.com/natrinai.html",
    "num_digits": 3,
}

IDYLL = {
    "id": "mullaippattu",
    "title_ta": "முல்லைப்பாட்டு",
    "title_en": "Mullaippattu",
    "collection": "pathinen",
    "index_url": "http://example.com/mullaippattu.html",
    "num_digits": 2,
}

VERSE_TEXT = "செங்களம் படக் கொன்ற"
VERSE_TEXT_EDITED = "செங்களம் படக் கொன்று பாடிய"


def verse_raw(number=1, sangam=VERSE_TEXT):
    return {"number": number, "sangamTamil": sangam, "source": "sangathamizh.com"}


def section_raw(section=1, line_start=1, line_end=2, sangam="முல்லை நிலம்\nதென்றல் வரும்"):
    return {
        "sectionNumber": section,
        "lineStart": line_start,
        "lineEnd": line_end,
        "title": "காடு",
        "sangamTamil": sangam,
        "source": "sangathamizh.com",
    }


def reviewed(record: dict) -> dict:
    """A stored record that a scholar has already signed off."""
    signed = json.loads(json.dumps(record))
    signed["verified"] = True
    return signed


# --------------------------------------------------------------------------- #
# (a) nothing changed — the sign-off still covers the text
# --------------------------------------------------------------------------- #


def test_unchanged_text_and_number_keeps_verified():
    record = pipeline.normalize_record(verse_raw(), ANTHOLOGY)
    existing = reviewed(record)

    merged = pipeline.merge_generated_fields(record, existing)

    assert merged["verified"] is True
    assert not merged.get("needs_review")


def test_unchanged_text_and_line_range_keeps_verified():
    record = pipeline.normalize_record(section_raw(), IDYLL)
    existing = reviewed(record)

    merged = pipeline.merge_generated_fields(record, existing)

    assert merged["verified"] is True
    assert not merged.get("needs_review")


# --------------------------------------------------------------------------- #
# (b) the source text changed — the sign-off must not be carried over
# --------------------------------------------------------------------------- #


def test_changed_text_resets_verified_and_flags_for_review():
    existing = reviewed(pipeline.normalize_record(verse_raw(), ANTHOLOGY))
    record = pipeline.normalize_record(verse_raw(sangam=VERSE_TEXT_EDITED), ANTHOLOGY)

    merged = pipeline.merge_generated_fields(record, existing)

    assert merged["verified"] is False
    assert merged["needs_review"] is True
    assert merged["sangamTamil"] == VERSE_TEXT_EDITED


def test_changed_section_text_resets_verified_and_flags_for_review():
    existing = reviewed(pipeline.normalize_record(section_raw(), IDYLL))
    record = pipeline.normalize_record(
        section_raw(sangam="முல்லை நிலம்\nதென்றல் வரும் இனிது"), IDYLL
    )

    merged = pipeline.merge_generated_fields(record, existing)

    assert merged["verified"] is False
    assert merged["needs_review"] is True


# --------------------------------------------------------------------------- #
# (c) the citation moved — same rule
# --------------------------------------------------------------------------- #


def test_changed_verse_number_resets_verified_and_flags_for_review():
    existing = reviewed(pipeline.normalize_record(verse_raw(number=1), ANTHOLOGY))
    record = pipeline.normalize_record(verse_raw(number=2), ANTHOLOGY)

    merged = pipeline.merge_generated_fields(record, existing)

    assert merged["verified"] is False
    assert merged["needs_review"] is True


def test_changed_line_range_resets_verified_and_flags_for_review():
    existing = reviewed(pipeline.normalize_record(section_raw(line_start=1, line_end=2), IDYLL))
    record = pipeline.normalize_record(section_raw(line_start=2, line_end=3), IDYLL)

    merged = pipeline.merge_generated_fields(record, existing)

    assert merged["verified"] is False
    assert merged["needs_review"] is True


# --------------------------------------------------------------------------- #
# Scope and persistence
# --------------------------------------------------------------------------- #


def test_unverified_record_is_not_flagged_when_text_changes():
    # Nothing was ever signed off, so there is nothing to revoke: a normal
    # renormalize of a draft verse must not flood the corpus with review flags.
    existing = pipeline.normalize_record(verse_raw(), ANTHOLOGY)
    record = pipeline.normalize_record(verse_raw(sangam=VERSE_TEXT_EDITED), ANTHOLOGY)

    merged = pipeline.merge_generated_fields(record, existing)

    assert merged["verified"] is False
    assert not merged.get("needs_review")


def test_needs_review_survives_the_next_clean_run():
    existing = reviewed(pipeline.normalize_record(verse_raw(), ANTHOLOGY))
    record = pipeline.normalize_record(verse_raw(sangam=VERSE_TEXT_EDITED), ANTHOLOGY)
    first = pipeline.merge_generated_fields(record, existing)
    assert first["needs_review"] is True

    # Same raw/ input again: text now matches the stored text, but no human has
    # looked at it yet, so the flag must stay until someone clears it.
    stored = json.loads(json.dumps(first))
    again = pipeline.merge_generated_fields(
        pipeline.normalize_record(verse_raw(sangam=VERSE_TEXT_EDITED), ANTHOLOGY), stored
    )

    assert again["needs_review"] is True
    assert again["verified"] is False


def test_needs_review_is_never_dropped_while_verified_is_true():
    # Contradictory but reachable: a human ticked the sign-off and left the
    # review flag on. The flag is a review signal — never drop it silently.
    existing = reviewed(pipeline.normalize_record(verse_raw(), ANTHOLOGY))
    existing["needs_review"] = True

    merged = pipeline.merge_generated_fields(
        pipeline.normalize_record(verse_raw(), ANTHOLOGY), existing
    )

    assert merged["verified"] is True
    assert merged["needs_review"] is True


def test_renormalize_marks_review_on_disk(tmp_path, monkeypatch):
    texts = tmp_path / "data" / "texts"
    (texts / "natrinai" / "raw").mkdir(parents=True)
    monkeypatch.setattr(pipeline, "DATA_BASE", texts)

    raw_path = texts / "natrinai" / "raw" / "0001.json"
    raw_path.write_text(json.dumps(verse_raw(), ensure_ascii=False), encoding="utf-8")
    pipeline.normalize_poem(ANTHOLOGY)

    norm_path = texts / "natrinai" / "normalized" / "natrinai_001.json"
    stored = json.loads(norm_path.read_text(encoding="utf-8"))
    stored["verified"] = True
    norm_path.write_text(json.dumps(stored, ensure_ascii=False), encoding="utf-8")

    # Upstream corrects the verse text, then the normalizer runs again.
    raw_path.write_text(
        json.dumps(verse_raw(sangam=VERSE_TEXT_EDITED), ensure_ascii=False), encoding="utf-8"
    )
    pipeline.normalize_poem(ANTHOLOGY)

    result = json.loads(norm_path.read_text(encoding="utf-8"))
    assert result["verified"] is False
    assert result["needs_review"] is True

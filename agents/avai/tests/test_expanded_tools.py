"""Tests for expanded tools (etymology, prosody, colophon metadata, parallel verses)."""

import pytest
from avai.tools import (
    analyze_word_etymology,
    analyze_prosody,
    get_colophon_metadata,
    find_parallel_verses,
)


def test_analyze_word_etymology():
    result = analyze_word_etymology("காந்தள்")
    assert result["queryWord"] == "காந்தள்"
    assert isinstance(result["totalOccurrences"], int)
    assert isinstance(result["verses"], list)
    if result["totalOccurrences"] > 0:
        first = result["verses"][0]
        assert "verseId" in first
        assert "matchedLines" in first


def test_analyze_prosody_valid():
    result = analyze_prosody("kurunthokai_001")
    assert "error" not in result
    assert result["verseId"] == "kurunthokai_001"
    assert result["poem"] == "kurunthokai"
    assert result["lineCount"] > 0
    assert result["meter"] == "ஆசிரியப்பா / அகவற்பா (Akavartpa - Standard Sangam Meter)"
    assert result["meterStatus"] == "work_default"
    assert "monai" in result["prosodicElements"]
    assert "etukai" in result["prosodicElements"]


@pytest.mark.parametrize(
    "verse_id,expected_meter",
    [
        ("kurunthokai_001", "ஆசிரியப்பா / அகவற்பா (Akavartpa - Standard Sangam Meter)"),
        ("kalithokai_002", "கலிப்பா (Kalippa)"),
        ("paripadal_01", "பரிபாடல் (Paripadal Meter)"),
    ],
)
def test_analyze_prosody_supported_sangam_works(verse_id, expected_meter):
    result = analyze_prosody(verse_id)
    assert "error" not in result
    assert result["meter"] == expected_meter
    assert result["meterStatus"] == "work_default"


@pytest.mark.parametrize(
    "verse_id",
    [
        "thirukkural_0001",
        "naladiyar_001",
        "ramavataram_001",
        "manimekalai_001",
        "perunkathai_001",
    ],
)
def test_analyze_prosody_unsupported_works_return_unrecorded(verse_id):
    result = analyze_prosody(verse_id)
    assert "error" not in result
    assert result["meter"] is None
    assert result["meterStatus"] == "unrecorded"


@pytest.mark.parametrize("poem_name", ["kalithokai_commentary", "paripadal_notes", "unknown_work", ""])
def test_analyze_prosody_requires_exact_work_id_match(monkeypatch, poem_name):
    from avai.tools import analysis

    monkeypatch.setattr(
        analysis,
        "get_verse",
        lambda vid: {"poem": poem_name, "lines": [{"text": "வணக்கம்"}]},
    )
    result = analyze_prosody("synthetic_001")
    assert result["meter"] is None
    assert result["meterStatus"] == "unrecorded"


def test_analyze_prosody_invalid():
    result = analyze_prosody("nonexistent_verse_9999")
    assert "error" in result


def test_get_colophon_metadata_valid():
    result = get_colophon_metadata("kurunthokai_001")
    assert "error" not in result
    assert result["verseId"] == "kurunthokai_001"
    assert result["poem"] == "kurunthokai"
    assert result["poet"] == "திப்புத் தோளார்."
    assert result["poetStatus"] == "recorded"
    assert result["tinai"] == "kurinji"
    assert "culturalNotes" in result


def test_get_colophon_metadata_missing_poet_returns_none(monkeypatch):
    from avai.tools import colophon

    monkeypatch.setattr(
        colophon,
        "get_verse",
        lambda verse_id: {
            "id": verse_id,
            "poem": "kurunthokai",
            "number": 191,
            "poet": None,
            "tinai": "mullai",
            "culturalNotes": [],
            "source": "http://example.test/kurunthokai-191.html",
            "verified": False,
            "audioUrl": None,
        },
    )

    result = colophon.get_colophon_metadata("kurunthokai_191")
    assert "error" not in result
    assert result["poet"] is None
    assert result["poetStatus"] == "unrecorded"


def test_get_colophon_metadata_missing_poet_preserves_existing_keys(monkeypatch):
    from avai.tools import colophon

    monkeypatch.setattr(
        colophon,
        "get_verse",
        lambda verse_id: {
            "id": verse_id,
            "poem": "kurunthokai",
            "number": 191,
            "poet": None,
            "tinai": "mullai",
            "culturalNotes": ["note"],
            "source": "http://example.test/kurunthokai-191.html",
            "verified": False,
            "audioUrl": "http://example.test/audio.mp3",
        },
    )

    result = colophon.get_colophon_metadata("kurunthokai_191")
    assert result["verseId"] == "kurunthokai_191"
    assert result["poem"] == "kurunthokai"
    assert result["verseNumber"] == 191
    assert result["tinai"] == "mullai"
    assert result["culturalNotes"] == ["note"]
    assert result["source"] == "http://example.test/kurunthokai-191.html"
    assert result["verified"] is False
    assert result["hasAudio"] is True


def test_get_colophon_metadata_missing_poet_does_not_fabricate_unknown(monkeypatch):
    from avai.tools import colophon

    monkeypatch.setattr(
        colophon,
        "get_verse",
        lambda verse_id: {"id": verse_id, "poem": "kurunthokai", "poet": None},
    )

    result = colophon.get_colophon_metadata("kurunthokai_191")
    assert result["poet"] is None
    assert result["poet"] != "Unknown Sangam Poet"
    assert result["poetStatus"] == "unrecorded"


def test_get_colophon_metadata_whitespace_poet_treated_as_unrecorded(monkeypatch):
    from avai.tools import colophon

    monkeypatch.setattr(
        colophon,
        "get_verse",
        lambda verse_id: {"id": verse_id, "poem": "kurunthokai", "poet": "   "},
    )

    result = colophon.get_colophon_metadata("kurunthokai_191")
    assert result["poet"] is None
    assert result["poetStatus"] == "unrecorded"


def test_get_colophon_metadata_recorded_poet_status_preserved(monkeypatch):
    from avai.tools import colophon

    monkeypatch.setattr(
        colophon,
        "get_verse",
        lambda verse_id: {"id": verse_id, "poem": "kurunthokai", "poet": "திப்புத் தோளார்."},
    )

    result = colophon.get_colophon_metadata("kurunthokai_001")
    assert result["poet"] == "திப்புத் தோளார்."
    assert result["poetStatus"] == "recorded"


def test_get_colophon_metadata_invalid():
    result = get_colophon_metadata("invalid_id_123")
    assert "error" in result


def test_find_parallel_verses():
    results = find_parallel_verses("kurunthokai_001", limit=3)
    assert isinstance(results, list)
    assert len(results) <= 3
    if results:
        first = results[0]
        assert "verseId" in first
        assert first["verseId"] != "kurunthokai_001"
        assert "score" in first
        assert "reasons" in first

def test_find_parallel_verses_insufficient_evidence_for_unknown_tinai_and_poet():
    # Purananooru 2 has no usable tinai/poet evidence in normalized data.
    results = find_parallel_verses("purananooru_002", limit=3)
    assert isinstance(results, list)
    assert len(results) == 1
    assert results[0]["verseId"] == "purananooru_002"
    assert results[0]["insufficientEvidence"] is True
    assert "keyword-only" in results[0]["reason"].lower()


def test_find_parallel_verses_unknown_poet_marker_blocks_keyword_only_false_parallels():
    # kurunthokai_191 has tinai but poet is the Tamil unrecorded-marker string.
    # Unsupported keyword-only cross-collection matches must not be surfaced.
    results = find_parallel_verses("kurunthokai_191", limit=10)
    assert isinstance(results, list)
    assert results
    assert all("insufficientEvidence" not in r for r in results)
    assert all(any(reason.startswith("Matching ti") or reason.startswith("Same poet:") for reason in r.get("reasons", [])) for r in results)
    assert all(r.get("poem") != "ramavataram" for r in results)


def test_find_parallel_verses_keeps_tinai_based_matches():
    # Kurunthokai 1 has usable tinai/poet evidence; normal parallel search should remain.
    results = find_parallel_verses("kurunthokai_001", limit=3)
    assert isinstance(results, list)
    assert results
    assert all("insufficientEvidence" not in r for r in results)
    assert all(r.get("verseId") != "kurunthokai_001" for r in results)
    assert all(isinstance(r.get("score", 0), int) and r["score"] > 0 for r in results)
    assert all(any(reason.startswith("Matching ti") or reason.startswith("Same poet:") for reason in r.get("reasons", [])) for r in results)


@pytest.mark.parametrize(
    "marker",
    [
        "ஆசிரியர் அறியப்படவில்லை.",
        "ஆசிரியர் அறியப்படவில்லை..",
        "ஆசிரியர் பெயர் தெரியவில்லை.",
        "பாடியவர் பெயர் தெரியவில்லை.",
        "பாடியவர் பெயர் கிடைக்கவில்லை.",
    ],
)
def test_usable_poet_rejects_all_tamil_unknown_markers(marker):
    from avai.tools.crossref import _usable_poet

    assert _usable_poet(marker) is None

"""Regression tests for never-destroy merge rules in scrape_projectmadurai (#186)."""

import json
import os

import pytest

from scraper import scrape_projectmadurai as pm


def _line(number: int, text: str, words: list[dict] | None = None) -> dict:
    if words is None:
        words = [
            {"form": w, "root": None, "urichol": None, "etymology": None, "gloss": None}
            for w in text.split()
        ]
    return {"lineNumber": number, "text": text, "words": words}


def test_fill_section_protects_verified_section():
    record = {
        "id": "mullaippattu_01",
        "sectionNumber": 1,
        "lineStart": 1,
        "lineEnd": 2,
        "verified": True,
        "source": "orig",
        "lines": [
            _line(
                1,
                "நனந்தலை உலகம்",
                [
                    {
                        "form": "நனந்தலை",
                        "root": "நன",
                        "urichol": None,
                        "etymology": "குறிப்பு",
                        "gloss": "broad",
                    }
                ],
            )
        ],
        "sangamTamil": "நனந்தலை உலகம்",
    }
    pm_lines = [None, "நனந்தலை உலகம் வளைஇ", "நேமியோடு வலம்புரி பொறித்த"]
    updated, added, repairs, unresolved = pm.fill_section(
        record, pm_lines, "Project Madurai pmuni0496", dry_run=False
    )
    assert (added, repairs, unresolved) == (0, 0, 0)
    assert updated["verified"] is True
    assert len(updated["lines"]) == 1
    assert updated["source"] == "orig"


def test_retarget_sections_does_not_change_verified_range():
    verified_rec = {
        "id": "mullaippattu_01",
        "sectionNumber": 1,
        "lineStart": 1,
        "lineEnd": 1,
        "verified": True,
        "lines": [_line(1, "நேமியோடு வலம்புரி பொறித்த மாதாங்கு")],
    }
    pm_lines = [None, "வேறு வரி ஒன்று", "நேமியோடு வலம்புரி பொறித்த மாதாங்கு"]
    changed = pm._retarget_sections([verified_rec], pm_lines, total=2)
    assert "mullaippattu_01" not in changed
    assert (verified_rec["lineStart"], verified_rec["lineEnd"]) == (1, 1)


def test_fill_section_parks_deleted_line_annotations_and_marks_stale():
    annotated_word = {
        "form": "பழைய",
        "root": "பழ",
        "urichol": None,
        "etymology": "பழைய சொல்",
        "gloss": "old",
    }
    bare_word = {
        "form": "வரி",
        "root": None,
        "urichol": None,
        "etymology": None,
        "gloss": None,
    }
    record = {
        "id": "mullaippattu_01",
        "sectionNumber": 1,
        "lineStart": 1,
        "lineEnd": 2,
        "verified": False,
        "source": "orig",
        "etymologyMeta": {"provider": "openrouter", "runId": "r1"},
        "lines": [
            _line(1, "பழைய வரி", [annotated_word, bare_word]),
        ],
        "sangamTamil": "பழைய வரி",
    }
    pm_lines = [None, "முற்றிலும் புதிய ஒன்று", "இரண்டாவது புதிய நிலை"]
    updated, added, _repairs, _unresolved = pm.fill_section(
        record, pm_lines, "Project Madurai pmuni0496", dry_run=False
    )
    assert added == 2
    assert updated["annotationsNeedReview"] is True
    assert updated["etymologyStale"] == [annotated_word]
    assert updated["etymologyMeta"]["stale"] is True
    assert updated["source"] == "orig; Project Madurai pmuni0496"


def test_fill_section_carries_surviving_annotations_by_surface_form():
    """#186/#335: matching word on a replacement line keeps its annotation."""
    surviving = {
        "form": "உலகம்",
        "root": "உலகு",
        "urichol": None,
        "etymology": "kept note",
        "gloss": "world",
    }
    dropped = {
        "form": "பழஞ்சொல்",
        "root": "பழ",
        "urichol": None,
        "etymology": "old note",
        "gloss": "archaic",
    }
    record = {
        "id": "mullaippattu_01",
        "sectionNumber": 1,
        "lineStart": 1,
        "lineEnd": 2,
        "verified": False,
        "source": "orig",
        "etymologyMeta": {"provider": "openrouter", "runId": "r1"},
        "lines": [
            _line(1, "பழஞ்சொல் உலகம்", [dropped, surviving]),
        ],
        "sangamTamil": "பழஞ்சொல் உலகம்",
    }
    pm_lines = [None, "நனந்தலை உலகம் வளைஇ", "நேமியோடு வலம்புரி"]
    updated, added, _repairs, _unresolved = pm.fill_section(
        record, pm_lines, "Project Madurai pmuni0496", dry_run=False
    )
    assert added == 2
    words_line1 = {w["form"]: w for w in updated["lines"][0]["words"]}
    assert words_line1["உலகம்"]["root"] == "உலகு"
    assert words_line1["உலகம்"]["gloss"] == "world"
    assert updated["etymologyStale"] == [dropped]
    assert updated["annotationsNeedReview"] is True
    assert updated["etymologyMeta"]["stale"] is True


def test_fill_section_persists_one_for_one_placeholder_replacement():
    placeholder_text = "....."
    record = {
        "id": "mullaippattu_01",
        "sectionNumber": 1,
        "lineStart": 1,
        "lineEnd": 2,
        "verified": False,
        "source": "orig",
        "lines": [
            _line(1, "நனந்தலை உலகம் வளைஇ நேமியோடு"),
            _line(2, placeholder_text),
        ],
        "sangamTamil": f"நனந்தலை உலகம் வளைஇ நேமியோடு\n{placeholder_text}",
    }
    pm_lines = [
        None,
        "நனந்தலை உலகம் வளைஇ நேமியோடு",
        "வலம்புரி பொறித்த மாதாங்கு தடக்கை",
    ]
    updated, added, repairs, unresolved = pm.fill_section(
        record, pm_lines, "Project Madurai pmuni0496", dry_run=False
    )
    assert len(updated["lines"]) == 2
    assert added == 1
    assert repairs == 1
    assert unresolved == 0
    assert updated["lines"][1]["text"] == "வலம்புரி பொறித்த மாதாங்கு தடக்கை"
    assert "வலம்புரி பொறித்த மாதாங்கு தடக்கை" in updated["sangamTamil"]
    assert "Project Madurai pmuni0496" in updated["source"]


def test_fill_poem_persists_one_for_one_placeholder_replacement(tmp_path, monkeypatch):
    """End-to-end fill_poem() write-trigger check for same-length placeholder repair."""
    data_base = tmp_path / "data" / "texts"
    norm_dir = data_base / "mullaippattu" / "normalized"
    norm_dir.mkdir(parents=True)
    rec_path = norm_dir / "mullaippattu_01.json"
    record = {
        "id": "mullaippattu_01",
        "poem": "mullaippattu",
        "sectionNumber": 1,
        "lineStart": 1,
        "lineEnd": 2,
        "verified": False,
        "source": "orig",
        "lines": [
            _line(1, "நனந்தலை உலகம் வளைஇ நேமியோடு"),
            _line(2, "....."),
        ],
        "sangamTamil": "நனந்தலை உலகம் வளைஇ நேமியோடு\n.....",
    }
    rec_path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")

    monkeypatch.setattr(pm, "DATA_BASE", data_base)
    monkeypatch.setattr(pm, "PM_SOURCES", {**pm.PM_SOURCES, "mullaippattu": ("pmuni0496", 2)})
    monkeypatch.setattr(pm, "fetch_page", lambda poem, force=False: "")
    monkeypatch.setattr(
        pm,
        "parse_verse_lines",
        lambda html, total: [
            None,
            "நனந்தலை உலகம் வளைஇ நேமியோடு",
            "வலம்புரி பொறித்த மாதாங்கு தடக்கை",
        ],
    )

    report = pm.fill_poem("mullaippattu", dry_run=False, force=False)
    assert report.sections_touched == 1
    assert report.placeholder_repairs == 1
    saved = json.loads(rec_path.read_text(encoding="utf-8"))
    assert len(saved["lines"]) == 2
    assert saved["lines"][1]["text"] == "வலம்புரி பொறித்த மாதாங்கு தடக்கை"
    combined = json.loads((data_base / "mullaippattu" / "mullaippattu.json").read_text(encoding="utf-8"))
    assert combined[0]["lines"][1]["text"] == "வலம்புரி பொறித்த மாதாங்கு தடக்கை"


def test_retarget_sections_does_not_overlap_frozen_verified_sections():
    """Unverified neighbours must stay strictly outside verified ranges (#186)."""
    before = {
        "id": "mullaippattu_01",
        "sectionNumber": 1,
        "lineStart": 1,
        "lineEnd": 5,
        "verified": False,
        "lines": [_line(1, "முதல் வரி")],
    }
    verified_mid = {
        "id": "mullaippattu_02",
        "sectionNumber": 2,
        "lineStart": 4,
        "lineEnd": 6,
        "verified": True,
        "lines": [_line(1, "நடு வரி")],
    }
    after = {
        "id": "mullaippattu_03",
        "sectionNumber": 3,
        "lineStart": 5,
        "lineEnd": 10,
        "verified": False,
        "lines": [_line(1, "நடு வரி")],  # matches earlier PM line inside verified_mid
    }
    pm_lines = [None] + ["முதல் வரி", "வேறு இரண்டு", "வேறு மூன்று", "நடு வரி"] + [
        f"வரி {i}" for i in range(5, 11)
    ]
    changed = pm._retarget_sections([before, verified_mid, after], pm_lines, total=10)
    assert "mullaippattu_02" not in changed
    assert (verified_mid["lineStart"], verified_mid["lineEnd"]) == (4, 6)
    assert before["lineEnd"] < verified_mid["lineStart"]
    assert after["lineStart"] > verified_mid["lineEnd"]
    assert (after["lineStart"], after["lineEnd"]) == (7, 10)


def test_retarget_sections_skips_unverified_when_no_non_overlapping_room():
    verified_a = {
        "id": "mullaippattu_01",
        "sectionNumber": 1,
        "lineStart": 1,
        "lineEnd": 5,
        "verified": True,
        "lines": [_line(1, "முதல் வரி")],
    }
    squeezed = {
        "id": "mullaippattu_02",
        "sectionNumber": 2,
        "lineStart": 6,
        "lineEnd": 6,
        "verified": False,
        "lines": [_line(1, "நடு வரி")],
    }
    verified_b = {
        "id": "mullaippattu_03",
        "sectionNumber": 3,
        "lineStart": 6,
        "lineEnd": 10,
        "verified": True,
        "lines": [_line(1, "இறுதி வரி")],
    }
    pm_lines = [None] + [f"வரி {i}" for i in range(1, 11)]
    changed = pm._retarget_sections([verified_a, squeezed, verified_b], pm_lines, total=10)
    assert changed == set()
    assert (squeezed["lineStart"], squeezed["lineEnd"]) == (6, 6)


def test_fill_poem_rolls_back_normalized_and_artifacts_on_os_replace_failure(
    tmp_path, monkeypatch
):
    """Normalized file and combined artifacts share one atomic write transaction."""
    data_base = tmp_path / "data" / "texts"
    norm_dir = data_base / "mullaippattu" / "normalized"
    norm_dir.mkdir(parents=True)
    rec_path = norm_dir / "mullaippattu_01.json"
    combined_path = data_base / "mullaippattu" / "mullaippattu.json"
    original = {
        "id": "mullaippattu_01",
        "poem": "mullaippattu",
        "sectionNumber": 1,
        "lineStart": 1,
        "lineEnd": 2,
        "verified": False,
        "source": "orig",
        "lines": [_line(1, ".....")],
        "sangamTamil": ".....",
    }
    original_text = json.dumps(original, ensure_ascii=False, indent=2)
    rec_path.write_text(original_text, encoding="utf-8")

    monkeypatch.setattr(pm, "DATA_BASE", data_base)
    monkeypatch.setattr(pm, "PM_SOURCES", {**pm.PM_SOURCES, "mullaippattu": ("pmuni0496", 2)})
    monkeypatch.setattr(pm, "fetch_page", lambda poem, force=False: "")
    monkeypatch.setattr(
        pm,
        "parse_verse_lines",
        lambda html, total: [None] + ["நனந்தலை உலகம் வளைஇ"] * total,
    )

    real_replace = os.replace
    replace_targets: list[str] = []

    def fail_on_combined_replace(src, dst):
        dst_str = os.fspath(dst)
        replace_targets.append(os.path.basename(dst_str))
        if os.path.normcase(dst_str) == os.path.normcase(os.fspath(combined_path)):
            raise OSError("simulated replace failure on combined artifact")
        return real_replace(src, dst)

    monkeypatch.setattr("normalizer.corpus_write.os.replace", fail_on_combined_replace)
    with pytest.raises(OSError, match="simulated replace failure on combined artifact"):
        pm.fill_poem("mullaippattu", dry_run=False, force=False)

    assert "mullaippattu_01.json" in replace_targets
    assert "mullaippattu.json" in replace_targets
    assert rec_path.read_text(encoding="utf-8") == original_text
    assert not combined_path.exists()
    assert not (data_base / "mullaippattu" / "datapackage.json").exists()

"""Tests for normalizer/library_gaps.py — the published gap counts.

Synthetic corpus under ``tmp_path``: the module's three source paths are
monkeypatched, so no real data is read and nothing is written outside the test
directory. Run from backend/python/:

    pytest tests/test_library_gaps.py
"""

import json
from pathlib import Path

import pytest

from normalizer import library_gaps


def _write(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")


@pytest.fixture
def corpus(tmp_path, monkeypatch):
    texts = tmp_path / "texts"
    # One work in the catalog with three verses: one complete, one texts-only,
    # one with no Tamil at all. Plus one work on disk the catalog omits.
    _write(
        tmp_path / "catalog.json",
        {
            "schemaVersion": 1,
            "works": [
                {
                    "id": "listed",
                    "ta": "பட்டியல்",
                    "en": "Listed",
                    "collection": "pathinenkilkkanakku",
                    "count": 4,
                    "translations": ["en"],
                    "availability": "reader",
                },
                {"id": "promised", "availability": "metadata", "count": 10},
            ],
        },
    )
    _write(
        tmp_path / "manifest.json",
        {"versesPerPoem": {"listed": 3, "unlisted": 1}},
    )
    verses = [
        {
            "id": "listed_1",
            "poem": "listed",
            "sangamTamil": "அ",
            "english": "a",
            "urai": "உ",
            "verified": True,
        },
        {"id": "listed_2", "poem": "listed", "sangamTamil": "ஆ", "verified": False},
        {"id": "listed_3", "poem": "listed", "sangamTamil": "", "verified": False},
    ]
    for record in verses:
        _write(texts / "listed" / "normalized" / f"{record['id']}.json", record)
    _write(
        texts / "unlisted" / "normalized" / "unlisted_1.json",
        {"id": "unlisted_1", "poem": "unlisted", "sangamTamil": "இ", "needs_review": True},
    )

    monkeypatch.setattr(library_gaps, "DATA_TEXTS", texts)
    monkeypatch.setattr(library_gaps, "CATALOG_PATH", tmp_path / "catalog.json")
    monkeypatch.setattr(library_gaps, "MANIFEST_PATH", tmp_path / "manifest.json")
    return texts


def test_counts_each_layer_per_work(corpus):
    works = {w.id: w for w in library_gaps.audit()}

    listed = works["listed"]
    assert listed.verses == 3
    assert listed.has["sangamTamil"] == 2  # the third verse has no text
    assert listed.has["english"] == 1
    assert listed.has["urai"] == 1
    assert listed.verified == 1
    assert listed.unreadable == 1


def test_a_work_on_disk_is_reported_outside_the_catalog(corpus):
    totals = library_gaps._totals(library_gaps.audit())

    assert totals["works_catalogued"] == 2
    assert totals["outside_catalog"] == ["unlisted"]
    assert totals["works_on_disk"] == 2
    assert totals["verses"] == 4
    assert totals["needs_review"] == 1


def test_a_catalogued_work_with_no_verses_is_a_known_gap(corpus):
    totals = library_gaps._totals(library_gaps.audit())

    assert totals["no_directory"] == ["promised"]
    assert totals["by_availability"] == {"metadata": 1, "reader": 1}


def test_a_catalog_count_that_differs_from_disk_is_reported_not_corrected(corpus):
    totals = library_gaps._totals(library_gaps.audit())

    assert totals["declared_vs_disk"] == ["listed: catalog 4, on disk 3"]


def test_a_stale_manifest_is_reported(corpus):
    _write(
        library_gaps.MANIFEST_PATH,
        {"versesPerPoem": {"listed": 3, "unlisted": 2, "vanished": 5}},
    )

    mismatches = library_gaps._totals(library_gaps.audit())["manifest_mismatches"]

    assert "unlisted: manifest 2, on disk 1" in mismatches
    assert "vanished: manifest 5, no directory" in mismatches


def test_a_malformed_verse_file_is_counted_and_named(corpus):
    (corpus / "listed" / "normalized" / "broken.json").write_text("{", encoding="utf-8")

    totals = library_gaps._totals(library_gaps.audit())

    assert totals["verses"] == 4  # the broken file is not a verse
    assert len(totals["bad_files"]) == 1
    assert "broken.json" in totals["bad_files"][0]


def test_json_output_is_complete(corpus, capsys):
    library_gaps.main(["--json"])

    payload = json.loads(capsys.readouterr().out)
    assert payload["totals"]["verses"] == 4
    assert [w["id"] for w in payload["works"]] == ["unlisted", "promised", "listed"]

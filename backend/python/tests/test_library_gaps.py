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


def test_a_work_on_disk_is_reported_outside_the_catalog(corpus):
    totals = library_gaps._totals(library_gaps.audit())

    assert totals["works_catalogued"] == 2
    assert totals["outside_catalog"] == ["unlisted"]
    assert totals["works_on_disk"] == 2
    assert totals["verses"] == 4
    assert totals["needs_review"] == 1
    assert totals["unreadable"] == 1


def test_a_scraped_work_with_no_normalised_verses_is_not_called_readable(corpus):
    """`scrape_poem` creates raw/ long before `normalize_all` writes normalized/.

    Counting directories rather than verses would publish such a work as
    readable in the #200 count, where no verse text exists yet.
    """
    (corpus / "scraped-only" / "raw").mkdir(parents=True)

    totals = library_gaps._totals(library_gaps.audit())

    assert totals["outside_catalog"] == ["unlisted"]
    assert totals["outside_catalog_unwritten"] == ["scraped-only"]
    assert totals["works_on_disk"] == 2

    lines = library_gaps._summary(totals)
    readable = [line for line in lines if "readable but outside" in line]
    unwritten = [line for line in lines if "not yet normalised" in line]
    assert readable and "scraped-only" not in readable[0]
    assert unwritten and "scraped-only" in unwritten[0]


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


def test_a_missing_manifest_is_reported_not_raised(corpus):
    for path in corpus.parent.glob("manifest.json"):
        path.unlink()

    mismatches = library_gaps._totals(library_gaps.audit())["manifest_mismatches"]

    assert mismatches == ["manifest.json is missing"]


def test_a_sign_off_that_missed_the_manifest_is_reported(corpus):
    _write(
        library_gaps.MANIFEST_PATH,
        {"versesPerPoem": {"listed": 3, "unlisted": 1}, "signedOff": 0},
    )

    mismatches = library_gaps._totals(library_gaps.audit())["manifest_mismatches"]

    line = " ".join(mismatches)
    assert "signedOff: manifest says 0" in line
    assert "audit counts 1" in line
    # Both inputs are named, so a disagreement cannot be blamed on the manifest.
    assert "verified is True in normalized/*.json" in line


def test_a_malformed_verse_file_is_counted_and_named(corpus):
    (corpus / "listed" / "normalized" / "broken.json").write_text("{", encoding="utf-8")

    totals = library_gaps._totals(library_gaps.audit())

    assert totals["verses"] == 4  # the broken file is not a verse
    assert len(totals["bad_files"]) == 1
    assert "broken.json" in totals["bad_files"][0]


@pytest.mark.parametrize(
    "payload",
    [
        {"id": "drifted", "poem": "listed", "sangamTamil": "அ", "english": ["draft"]},
        {"id": "drifted", "poem": "listed", "sangamTamil": "அ", "english": {"a": 1}},
        {"id": "drifted", "poem": "listed", "sangamTamil": "அ", "english": 7},
    ],
    ids=["list", "object", "number"],
)
def test_a_non_string_layer_lands_in_bad_files_instead_of_aborting(corpus, payload):
    """A hand-edited record must not take the whole audit down."""
    _write(corpus / "listed" / "normalized" / "drifted.json", payload)

    totals = library_gaps._totals(library_gaps.audit())

    assert totals["verses"] == 4  # the drifted file is not counted
    assert len(totals["bad_files"]) == 1
    assert "drifted.json" in totals["bad_files"][0]
    assert "english" in totals["bad_files"][0]


@pytest.mark.parametrize("payload", ["[]", "3", "null"], ids=["list", "number", "null"])
def test_a_record_that_is_not_an_object_lands_in_bad_files(corpus, payload):
    """The non-object path raises TypeError, which the handler must also catch."""
    (corpus / "listed" / "normalized" / "drifted.json").write_text(
        payload, encoding="utf-8"
    )

    totals = library_gaps._totals(library_gaps.audit())

    assert totals["verses"] == 4
    assert len(totals["bad_files"]) == 1
    assert "not an object" in totals["bad_files"][0]


def test_a_declared_translation_with_no_verses_is_a_gap(corpus):
    """`ramavataram` promises `en` on 125 verses and carries none.

    Driven through the verse files rather than by editing ``WorkGaps``, so it
    fails if `_count_work` stops populating the `english` layer.
    """
    _write(
        corpus / "listed" / "normalized" / "listed_1.json",
        {"id": "listed_1", "poem": "listed", "sangamTamil": "அ", "verified": True},
    )

    totals = library_gaps._totals(library_gaps.audit())

    assert totals["has"]["english"] == 0
    assert totals["translation_gaps"] == ["listed: en declared, 0 of 3 verses"]


def test_a_declared_language_nothing_can_measure_is_reported(corpus):
    catalog = json.loads((corpus.parent / "catalog.json").read_text(encoding="utf-8"))
    catalog["works"][0]["translations"] = ["en", "hi"]
    _write(corpus.parent / "catalog.json", catalog)

    totals = library_gaps._totals(library_gaps.audit())

    assert totals["translations_unmeasured"] == ["listed: hi declared, not measurable"]


def test_coverage_names_a_stub_that_is_marked_reader(corpus):
    works = {w.id: w for w in library_gaps.audit()}

    assert library_gaps._coverage(works["listed"]) == "3/4 = 75.0%"
    assert library_gaps._coverage(works["promised"]) == "—"
    assert library_gaps._pct(0, 0) == "—"
    assert library_gaps._coverage_parts(works["listed"]) == {
        "verses": 3,
        "declared": 4,
        "pct": 75.0,
    }
    assert library_gaps._coverage_parts(works["promised"]) is None


def test_coverage_never_prints_more_than_a_hundred_percent(corpus):
    """`manimekalai` has 31 verses against a declared 30 (#197's decision).

    The tool does not correct the catalog, but a >100% coverage reads as a tool
    bug to anyone skimming the table, so the number is qualified instead.
    """
    _write(
        corpus / "listed" / "normalized" / "listed_4.json",
        {"id": "listed_4", "poem": "listed", "sangamTamil": "ஈ"},
    )
    works = {w.id: w for w in library_gaps.audit()}

    assert library_gaps._coverage(works["listed"]) == "4/4 = 100.0%"
    works["listed"].declared_count = 3
    assert library_gaps._coverage(works["listed"]) == "4/3 (over declared)"
    assert library_gaps._coverage_parts(works["listed"])["pct"] is None


def test_the_column_rule_matches_the_columns():
    """A column added to COLUMNS without its alignment renders a broken table."""
    assert library_gaps.COLUMN_RULE.count("|") == len(library_gaps.COLUMNS) + 1
    assert "---:|" in library_gaps.COLUMN_RULE  # verified is right-aligned
    assert library_gaps.COLUMN_RULE.startswith("|---|---|---:")  # work, availability, declared


def test_json_output_is_complete(corpus, capsys):
    library_gaps.main(["--json"])

    payload = json.loads(capsys.readouterr().out)
    assert payload["totals"]["verses"] == 4
    assert [w["id"] for w in payload["works"]] == ["unlisted", "promised", "listed"]
    # Machine-readable mode: an object, not the table's human label.
    assert payload["works"][-1]["coverage"] == {"verses": 3, "declared": 4, "pct": 75.0}
    assert payload["works"][0]["coverage"] is None


def test_markdown_output_nests_the_layer_counts(corpus, capsys):
    library_gaps.main(["--markdown"])

    out = capsys.readouterr().out
    assert "- catalogued works: 2 (metadata 1, reader 1)" in out
    assert "  - sangamTamil" in out
    assert "- | work | availability |" not in out
    assert "| `listed` | reader | 4 | 3 | 3/4 = 75.0% |" in out


def test_plain_output_prints_the_heading_and_the_table(corpus, capsys):
    library_gaps.main([])

    out = capsys.readouterr().out
    assert out.startswith("library gaps\n============\n")
    assert "| work | availability | declared | verses | coverage |" in out

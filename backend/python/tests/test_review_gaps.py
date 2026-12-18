"""Tests for knowledge/review_gaps.py — the published native-review counts.

Synthetic sources under ``tmp_path``: the module's five paths are monkeypatched,
so no real review state is read and nothing is written outside the test
directory. Run from backend/python/:

    pytest tests/test_review_gaps.py
"""

import json

import pytest

from knowledge import review_gaps


def _write(path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def sources(tmp_path, monkeypatch):
    """One file per surface, all synthetic, all under tmp_path."""
    paths = {
        "WORKSHEET": tmp_path / "docs" / "TAMIL_REVIEW.md",
        "LEXICON": tmp_path / "data" / "tani_tamil_lexicon.json",
        "CONVENTIONS": tmp_path / "data" / "conventions.json",
        "COLLECTION_FACTS": tmp_path / "data" / "collection_facts.json",
        "REASONS": tmp_path / "agents" / "reasons_ta.py",
    }
    for name, path in paths.items():
        monkeypatch.setattr(review_gaps, name, path)
    monkeypatch.setattr(review_gaps, "REPO_ROOT", tmp_path)
    return paths


def _worksheet(reviewer="(unfilled)", signed="(unfilled)", rows=3):
    lines = ["# worksheet", "", f"Reviewer: {reviewer}", f"Signed: {signed}", "", "| # | Key | Text |", "|---:|---|---|"]
    lines += [f"| {i} | `COPY.k{i}` | சொல் |" for i in range(1, rows + 1)]
    return "\n".join(lines)


def test_a_missing_source_exits_instead_of_reporting_zero(sources):
    """A surface that moved must not read as "nothing pending" (no silent fallback)."""
    with pytest.raises(SystemExit) as caught:
        review_gaps.worksheet_surface()
    assert "TAMIL_REVIEW.md" in str(caught.value)


def test_an_unsigned_worksheet_counts_every_row_as_pending(sources):
    _write(sources["WORKSHEET"], _worksheet())
    surface = review_gaps.worksheet_surface()
    assert (surface.rows, surface.signed, surface.pending) == (3, 0, 3)


def test_a_placeholder_reviewer_does_not_sign_the_worksheet(sources):
    """`TBD` next to a real date is not a person, so the copy stays unsigned."""
    _write(sources["WORKSHEET"], _worksheet(reviewer="TBD", signed="2026-12-20"))
    assert review_gaps.worksheet_surface().signed == 0


def test_a_named_reviewer_and_a_real_date_sign_every_row(sources):
    _write(sources["WORKSHEET"], _worksheet(reviewer="Preethi", signed="2026-12-20"))
    surface = review_gaps.worksheet_surface()
    assert (surface.rows, surface.signed, surface.pending) == (3, 3, 0)


def test_an_impossible_date_is_not_a_sign_off(sources):
    _write(sources["WORKSHEET"], _worksheet(reviewer="Preethi", signed="2026-02-30"))
    assert review_gaps.worksheet_surface().signed == 0


def test_the_lexicon_counts_reviewed_entries_and_names_a_stale_header(sources):
    _write(sources["WORKSHEET"], _worksheet())
    _write(
        sources["LEXICON"],
        {
            "review": {"native_review": "pending"},
            "loans": [{"term": "a", "reviewed": True}, {"term": "b", "reviewed": False}],
            "allowed": [{"term": "c", "reviewed": False}],
        },
    )
    loans, allowed = review_gaps.lexicon_surfaces()
    assert (loans.rows, loans.signed, loans.pending) == (2, 1, 1)
    assert (allowed.rows, allowed.signed, allowed.pending) == (1, 0, 1)
    assert any("native_review" in note for note in loans.notes)


def test_a_signed_lexicon_entry_with_a_matching_header_raises_no_note(sources):
    _write(sources["LEXICON"], {"review": {"native_review": "signed"}, "loans": [{"reviewed": True}], "allowed": []})
    loans, _ = review_gaps.lexicon_surfaces()
    assert loans.notes == []


def test_reason_templates_are_counted_without_a_per_row_field(sources):
    _write(
        sources["REASONS"],
        "ARAM_TEMPLATES = {'a': 'x', 'b': 'y'}\n"
        "PORUL_TEMPLATES = {'c': 'z'}\n"
        "INBAM_TEMPLATES = {}\n"
        "EVIDENCE_STATUS_TA = {'ok': 'p', 'no': 'q'}\n",
    )
    surface = review_gaps.reasons_surface()
    assert surface.rows == 5
    assert surface.field is None
    assert surface.pending is None
    assert any("no per-row field" in note for note in surface.notes)


def test_a_missing_template_block_is_reported_not_guessed(sources):
    _write(sources["REASONS"], "ARAM_TEMPLATES = {'a': 'x'}\n")
    surface = review_gaps.reasons_surface()
    assert surface.rows == 1
    assert any("not found" in note for note in surface.notes)


def test_source_reviewed_without_a_reviewer_is_not_signed(sources):
    _write(
        sources["CONVENTIONS"],
        {
            "kurinji": {
                "mudhalporul": {
                    "sources": [
                        {"source_reviewed": True, "reviewed_by": "Preethi", "reviewed_on": "2026-12-20"},
                        {"source_reviewed": True},
                        {"source_reviewed": False},
                    ]
                }
            }
        },
    )
    surface = review_gaps.mupporul_surface()
    assert (surface.rows, surface.signed, surface.pending) == (3, 1, 2)
    assert any("without a reviewer" in note for note in surface.notes)


def test_declaring_reviewStatus_reviewed_is_not_a_sign_off(sources):
    _write(
        sources["COLLECTION_FACTS"],
        {
            "works": {
                "signed": {"reviewStatus": "reviewed", "reviewer": "Preethi", "reviewedOn": "2026-12-15"},
                "declared-only": {"reviewStatus": "reviewed"},
                "pending": {"reviewStatus": "unreviewed"},
            }
        },
    )
    surface = review_gaps.totals_surface()
    assert (surface.rows, surface.signed, surface.pending) == (3, 1, 2)
    assert any("declare reviewStatus" in note for note in surface.notes)


def test_pending_total_ignores_the_surface_that_cannot_be_ticked(tmp_path, monkeypatch):
    write_me = tmp_path / "data" / "tani_tamil_lexicon.json"
    _write(write_me, {"review": {"native_review": "pending"}, "loans": [{"reviewed": False}], "allowed": []})
    monkeypatch.setattr(review_gaps, "LEXICON", write_me)
    surfaces = [
        review_gaps.Surface("a", tmp_path, rows=2, signed=0, field="reviewed"),
        review_gaps.Surface("b", tmp_path, rows=9, signed=0, field=None),
    ]
    assert review_gaps.pending_total(surfaces) == 2


def test_the_markdown_table_carries_a_dash_for_a_surface_without_a_field(tmp_path):
    surfaces = [review_gaps.Surface("copy", tmp_path / "f.md", rows=4, signed=0, field=None)]
    table = review_gaps.markdown(surfaces)
    assert "| copy | 4 | 0 | — | — |" in table


def test_json_output_reports_the_same_total(sources):
    _write(sources["WORKSHEET"], _worksheet(rows=2))
    _write(sources["LEXICON"], {"review": {"native_review": "pending"}, "loans": [], "allowed": []})
    _write(sources["CONVENTIONS"], {"kurinji": {"sources": [{"source_reviewed": False}]}})
    _write(sources["COLLECTION_FACTS"], {"works": {}})
    _write(sources["REASONS"], "ARAM_TEMPLATES = {'a': 'x'}\nPORUL_TEMPLATES = {}\nINBAM_TEMPLATES = {}\nEVIDENCE_STATUS_TA = {}\n")
    payload = review_gaps.as_dict(review_gaps.audit())
    assert payload["pending_total"] == 3  # 2 worksheet rows + 1 mupporul row
    assert payload["surfaces"][0]["path"] == "docs/TAMIL_REVIEW.md"

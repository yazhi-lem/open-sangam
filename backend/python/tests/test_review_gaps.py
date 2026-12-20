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


def _table(start, count, removed=0, aligned=False):
    """A generated worksheet table: ``count`` rows, the first ``removed`` removed."""
    lines = ["| # | Key | Current text |", "|---:|---|---|"]
    for offset in range(count):
        number = start + offset
        cell = f"{number:>4}" if aligned else str(number)
        if offset < removed:
            lines.append(
                f"| {cell} | `COPY.removed{number}` | (removed) | Replaced by the அகம் / புறம் switch. |"
            )
        else:
            lines.append(f"| {cell} | `COPY.k{number}` | சொல் | — |")
    return lines


def _worksheet(
    reviewer="(unfilled)",
    signed="(unfilled)",
    rows=3,
    removed=0,
    surface_rows=2,
    aligned=False,
    top_level=True,
    bullet=None,
):
    lines = ["# worksheet", ""]
    if top_level:
        lines += [f"Reviewer: {reviewer}", f"Signed: {signed}", ""]
    if bullet is not None:
        lines += ["## Sign-off", "", f"- Reviewer: {bullet}", ""]
    lines += ["## Strings", "", *_table(1, rows, removed=removed, aligned=aligned), ""]
    lines += ["## App surface strings", "", *_table(1 + rows, surface_rows, aligned=aligned)]
    return "\n".join(lines)


def _minimal_sources(sources, worksheet=None):
    """All five sources with at least one row each, so only the intended test fails."""
    _write(sources["WORKSHEET"], worksheet if worksheet is not None else _worksheet())
    _write(
        sources["LEXICON"],
        {"review": {"native_review": "pending"}, "loans": [{"reviewed": False}], "allowed": [{"reviewed": False}]},
    )
    _write(sources["CONVENTIONS"], {"kurinji": {"sources": [{"source_reviewed": False}]}})
    _write(sources["COLLECTION_FACTS"], {"works": {"kurunthokai": {"reviewStatus": "unreviewed"}}})
    _write(
        sources["REASONS"],
        "ARAM_TEMPLATES = {'a': 'x'}\nPORUL_TEMPLATES = {}\n"
        "INBAM_TEMPLATES = {}\nEVIDENCE_STATUS_TA = {'ok': 'p'}\n",
    )


# A failed run exits 2, not 1: `raise SystemExit("text")` would exit 1, and the
# module, `docs/data/pipeline-scripts.md` and the PR body all document 2.
def test_a_missing_source_exits_2_and_names_the_file(sources, capsys):
    with pytest.raises(SystemExit) as caught:
        review_gaps.worksheet_surfaces()
    assert caught.value.code == 2
    assert "TAMIL_REVIEW.md" in capsys.readouterr().err


def test_a_directory_where_a_source_belongs_exits_2(sources, capsys):
    """``IsADirectoryError`` is an ``OSError`` too; it must not traceback out."""
    sources["WORKSHEET"].mkdir(parents=True)
    with pytest.raises(SystemExit) as caught:
        review_gaps.worksheet_surfaces()
    assert caught.value.code == 2
    assert "cannot read" in capsys.readouterr().err


def test_unparsable_json_exits_2(sources, capsys):
    _write(sources["LEXICON"], "{not json")
    with pytest.raises(SystemExit) as caught:
        review_gaps.lexicon_surfaces()
    assert caught.value.code == 2
    assert "not valid JSON" in capsys.readouterr().err


def test_a_worksheet_that_lost_its_rows_is_a_failed_run_not_zero_pending(sources, capsys):
    """Zero rows from a moved file or a realigned table is the silent fallback."""
    _minimal_sources(
        sources,
        worksheet="# worksheet\n\nReviewer: Preethi\nSigned: 2026-12-20\n\n## Strings\n\nno table here\n",
    )
    with pytest.raises(SystemExit) as caught:
        review_gaps.main([])
    assert caught.value.code == 2
    assert "no rows found" in capsys.readouterr().err


def test_an_unsigned_worksheet_counts_every_live_row_as_pending(sources):
    _write(sources["WORKSHEET"], _worksheet())
    copy, surface = review_gaps.worksheet_surfaces()
    assert (copy.rows, copy.signed, copy.pending) == (3, 0, 3)
    assert (surface.rows, surface.signed, surface.pending) == (2, 0, 2)


def test_removed_rows_keep_their_number_but_are_not_counted(sources):
    """Rows 8 and 9 of the real worksheet hold no Tamil: 272 numbered is 270 live."""
    _write(sources["WORKSHEET"], _worksheet(rows=5, removed=2, surface_rows=1))
    copy, surface = review_gaps.worksheet_surfaces()
    assert (copy.rows, surface.rows) == (3, 1)
    assert any("(removed)" in note for note in copy.notes)


def test_a_right_aligned_number_column_still_counts(sources):
    """``|   1 |`` is the same row as ``| 1 |``; cell padding must not count 0."""
    _write(sources["WORKSHEET"], _worksheet(rows=2, surface_rows=1, aligned=True))
    copy, surface = review_gaps.worksheet_surfaces()
    assert (copy.rows, surface.rows) == (2, 1)


def test_a_missing_worksheet_section_is_named_not_silently_zero(sources):
    _write(
        sources["WORKSHEET"],
        "# w\n\nReviewer: (unfilled)\nSigned: (unfilled)\n\n## Strings\n\n| 1 | `a` | சொல் |\n",
    )
    copy, surface = review_gaps.worksheet_surfaces()
    assert copy.rows == 1
    assert any("App surface strings" in note for note in surface.notes)


def test_a_named_reviewer_and_a_real_date_sign_every_row(sources):
    _write(sources["WORKSHEET"], _worksheet(reviewer="Preethi", signed="2026-12-20"))
    copy, surface = review_gaps.worksheet_surfaces()
    assert (copy.rows, copy.signed, copy.pending) == (3, 3, 0)
    assert (surface.rows, surface.signed, surface.pending) == (2, 2, 0)


def test_a_checklist_bullet_does_not_sign_the_worksheet(sources):
    """The gate reads only column-0 lines; a ticked bullet is not a sign-off."""
    _write(sources["WORKSHEET"], _worksheet(bullet="Preethi"))
    copy, _ = review_gaps.worksheet_surfaces()
    assert copy.signed == 0


def test_a_worksheet_with_only_bulleted_fields_names_the_missing_pair(sources):
    _write(sources["WORKSHEET"], _worksheet(top_level=False, bullet="Preethi"))
    copy, _ = review_gaps.worksheet_surfaces()
    assert copy.signed == 0
    assert any("top-level" in note for note in copy.notes)


# `mobile/scripts/avaiReviewGate.mjs` (`isNamedReviewer`, `isRealIsoDate`) is the
# source of truth for these answers: the same worksheet text read by the gate
# that decides whether the APK/site may ship this copy. The counter must not
# publish "0 pending" while that gate still refuses the build (or the reverse).
GATE_SIGN_OFF_CASES = [
    ("Preethi", "2026-12-20", True),
    ("X", "2026-12-20", False),
    ("TBD.", "2026-12-20", False),
    ("anonymous", "2026-12-20", False),
    ("bot", "2026-12-20", False),
    ("—", "2026-12-20", False),
    ("na", "2026-12-20", True),
    ("Preethi", "20261220", False),
    ("Preethi", "2026-02-30", False),
]


@pytest.mark.parametrize("reviewer,signed_on,accepted", GATE_SIGN_OFF_CASES)
def test_the_worksheet_sign_off_matches_the_build_gate(sources, reviewer, signed_on, accepted):
    _write(sources["WORKSHEET"], _worksheet(reviewer=reviewer, signed=signed_on, rows=2))
    copy, _ = review_gaps.worksheet_surfaces()
    assert copy.signed == (2 if accepted else 0)
    assert copy.pending == (0 if accepted else 2)


def test_an_unaccepted_sign_off_says_which_field_the_gate_rejected(sources):
    _write(sources["WORKSHEET"], _worksheet(reviewer="TBD.", signed="2026-12-20"))
    copy, _ = review_gaps.worksheet_surfaces()
    assert any("reviewer_invalid" in note for note in copy.notes)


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


def test_a_reason_module_that_does_not_parse_exits_2(sources, capsys):
    _write(sources["REASONS"], "ARAM_TEMPLATES = {\n")
    with pytest.raises(SystemExit) as caught:
        review_gaps.reasons_surface()
    assert caught.value.code == 2
    assert "does not parse" in capsys.readouterr().err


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


def test_a_data_record_may_be_signed_by_a_handle_and_must_still_be_dated(sources):
    """``PREETHI2107`` is the recorded reviewer of the canon totals.

    The gate's letter-only name shape applies to the worksheet's ``Reviewer:``,
    not to ``reviewed_by`` in the data files, where a GitHub handle is the name.
    """
    _write(
        sources["COLLECTION_FACTS"],
        {
            "works": {
                "handle": {"reviewStatus": "reviewed", "reviewer": "PREETHI2107", "reviewedOn": "2026-12-15"},
                "nobody": {"reviewStatus": "reviewed", "reviewer": "anonymous", "reviewedOn": "2026-12-15"},
                "undated": {"reviewStatus": "reviewed", "reviewer": "PREETHI2107", "reviewedOn": "20261215"},
            }
        },
    )
    surface = review_gaps.totals_surface()
    assert (surface.rows, surface.signed, surface.pending) == (3, 1, 2)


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


def test_the_plain_table_prints_the_file_a_reviewer_opens(tmp_path):
    """The body promises "counts and file paths": the terminal table carries them too."""
    surface = review_gaps.Surface(
        "copy", tmp_path / "docs" / "TAMIL_REVIEW.md", rows=4, signed=0, field="Reviewer / Signed"
    )
    table = review_gaps.render([surface], markdown_table=False)
    assert "docs/TAMIL_REVIEW.md" in table
    assert "surface" in table and "where" in table


def test_json_output_reports_the_same_total(sources):
    _minimal_sources(sources, worksheet=_worksheet(rows=2, surface_rows=1))
    payload = review_gaps.as_dict(review_gaps.audit())
    # 2 + 1 worksheet rows, 1 loan, 1 allowed, 1 mupporul source; totals unsigned.
    assert payload["pending_total"] == 7
    assert payload["surfaces"][0]["path"] == "docs/TAMIL_REVIEW.md"

"""The Project Madurai gap-fill must not destroy curated data (#186).

`fill_poem` edits stored records in place: it replaces corrupted placeholder
lines and can retarget a section's line range. Two things that only the stored
record owns are at risk — the word annotations attached to a replaced line, and
the scholar sign-off that names a citation this pass can move.

These tests run the real `fill_poem` with the network replaced by a fixture, so
the merge is exercised where it actually happens rather than in isolation.
"""

import copy
import json

import pytest

from scraper import scrape_projectmadurai as pm

POEM = "mullaippattu"
TOTAL = pm.PM_SOURCES[POEM][1]


def word(form, root=None, gloss=None):
    return {"form": form, "root": root, "urichol": None, "etymology": None, "gloss": gloss}


def record(lines, **overrides):
    stored = {
        "id": f"{POEM}_01",
        "poem": POEM,
        "number": 1,
        "sectionNumber": 1,
        "lineStart": 1,
        "lineEnd": len(lines),
        "sangamTamil": "\n".join(line["text"] for line in lines),
        "verified": False,
        "lines": [
            {"lineNumber": index, "text": line["text"], "words": line["words"]}
            for index, line in enumerate(lines, start=1)
        ],
        "etymologyMeta": {"provider": "openrouter", "runId": "r1"},
    }
    stored.update(overrides)
    return stored


def pm_lines(filled):
    """A Project Madurai sequence: `total + 1` entries, mostly unread lines."""
    lines = [None] * (TOTAL + 1)
    for index, text in filled.items():
        lines[index] = text
    return lines


@pytest.fixture
def corpus(tmp_path, monkeypatch):
    texts = tmp_path / "data" / "texts"
    norm = texts / POEM / "normalized"
    norm.mkdir(parents=True)
    monkeypatch.setattr(pm, "DATA_BASE", texts)
    monkeypatch.setattr(pm, "fetch_page", lambda poem, force=False: "<html></html>")
    return norm


def write(norm, stored):
    path = norm / f"{stored['id']}.json"
    path.write_text(json.dumps(stored, ensure_ascii=False), encoding="utf-8")
    return path


def annotations(record_dict):
    """Every annotated word in the record and in its parked queue, by form."""
    found = {}
    for line in record_dict.get("lines", []):
        for entry in line.get("words", []):
            if entry.get("root"):
                found[entry["form"]] = entry["root"]
    for entry in record_dict.get("etymologyStale") or []:
        if entry.get("root"):
            found[entry["form"]] = entry["root"]
    return found


def test_a_replaced_line_cannot_erase_the_annotations_it_dropped(corpus, monkeypatch):
    """The guarantee, not the mechanism: no annotation leaves the record (#186).

    Before the merge, `fill_section` rebuilt a placeholder line from the Project
    Madurai text with `_tokenize()`, so the word dicts — and the `root`/`gloss` a
    model had written for them — were replaced by nulls. Nothing recorded that
    they had ever existed.
    """
    # One stored line against a two-line range: `fill_section` rebuilds the list,
    # so the old line and its word dicts really are replaced.
    stored = record(
        [{"text": "மழை", "words": [word("மழை", root="மழை-வேர்", gloss="g")]}],
        lineEnd=2,
    )
    write(corpus, stored)
    monkeypatch.setattr(
        pm, "parse_verse_lines", lambda html, total: pm_lines({1: "முற்றிலும் வேறு சொற்கள்", 2: "மற்றுமொரு வரி"})
    )

    pm.fill_poem(POEM, dry_run=False, force=False)

    written = json.loads((corpus / f"{stored['id']}.json").read_text(encoding="utf-8"))
    assert annotations(written) == {"மழை": "மழை-வேர்"}
    assert written["lines"][0]["text"] == "முற்றிலும் வேறு சொற்கள்", "the repair still landed"
    assert written["etymologyStale"], "the annotations had nowhere to sit, so they are parked"
    assert written["annotationsNeedReview"] is True
    assert written["etymologyMeta"]["stale"] is True, "the provenance predates the new text"


def test_an_annotation_finds_its_word_again_by_form(corpus, monkeypatch):
    # The word survives the repair, so the annotation follows the word instead of
    # being parked: matching is by surface form, never by position (#176).
    stored = record([{"text": "மழை", "words": [word("மழை", root="மழை-வேர்")]}], lineEnd=2)
    write(corpus, stored)
    monkeypatch.setattr(
        pm,
        "parse_verse_lines",
        lambda html, total: pm_lines({1: "இன்று மழை பெய்கிறது", 2: "மற்றுமொரு வரி"}),
    )

    pm.fill_poem(POEM, dry_run=False, force=False)

    written = json.loads((corpus / f"{stored['id']}.json").read_text(encoding="utf-8"))
    forms = {entry["form"]: entry for line in written["lines"] for entry in line["words"]}
    assert forms["மழை"]["root"] == "மழை-வேர்"
    assert "etymologyStale" not in written, "nothing was left out of place"


def test_a_moved_line_range_revokes_the_sign_off():
    # A sign-off covers one text at one place. A retargeted range moves the
    # place, so the stored record's `verified` must stop covering it (#186) —
    # the rule `merge_generated_fields` already applies to every other path.
    stored = record([{"text": "ஒரு வரி", "words": []}], verified=True, lineStart=5, lineEnd=5)
    repaired = copy.deepcopy(stored)
    repaired["lineStart"] = 6
    repaired["lineEnd"] = 6

    merged = pm.merge_generated_fields(repaired, stored)

    assert merged["verified"] is False
    assert merged["needs_review"] is True


def test_a_repair_that_leaves_the_citation_alone_keeps_the_sign_off():
    # The tripwire in the other direction: a merge that revoked every sign-off
    # would be as wrong as one that never revoked any.
    stored = record([{"text": "ஒரு வரி", "words": []}], verified=True, lineStart=5, lineEnd=5)
    repaired = copy.deepcopy(stored)
    repaired["etymologyMeta"] = {"provider": "openrouter", "runId": "r2"}

    merged = pm.merge_generated_fields(repaired, stored)

    assert merged["verified"] is True
    assert "needs_review" not in merged

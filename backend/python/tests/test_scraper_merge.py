"""The scrape writers must carry stored records forward and write atomically (#172).

Before #172, `write_work()` / `write_package()` rebuilt `normalized/` from scratch,
so a re-scrape erased scholar sign-offs, poets, translations, provenance and word
annotations before `normalize_all` ever ran. These tests pin the three rules that
replace that:

1. merge the stored record into the fresh one before writing it;
2. refuse the run, writing nothing, when a stored record would disappear while it
   still carries curated data (and never delete such a record);
3. stage every output and replace it atomically, so a failed run changes nothing —
   and a reviewed orphan is deleted inside that same transaction, so the drop
   cannot leave `normalized/` and the combined file disagreeing.

Pure local: tmp directories, fabricated records, no network, no real corpus.
Run from backend/python/:

    pytest tests/test_scraper_merge.py
"""

import dataclasses
import json
import sys
from pathlib import Path

import pytest

from normalizer import corpus_write
from normalizer import normalize_all as pipeline
from scraper import scrape_pathinen, scrape_pathinen_minor, scrape_wikisource

KINDS = ["pathinen", "wikisource", "minor"]

WIKI_WORK = {
    "ta": "மணிமேகலை",
    "en": "Manimekalai",
    "adapter": "manimekalai",
    "level": 2,
    "author": "சீத்தலைச் சாத்தனார்",
}

MINOR_WORK = scrape_pathinen_minor.Work(
    id="nanmanikkadikai",
    ta="நான்மணிக்கடிகை",
    en="Nanmanikkadikai",
    poet="விளம்பி நாகனார்",
    unit="verse",
    expected=106,
    pm_id="pm_0235",
)


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #


def word(form, **fields):
    entry = {
        "form": form,
        "root": None,
        "urichol": None,
        "etymology": None,
        "gloss": None,
    }
    entry.update(fields)
    return entry


def stored_record(record_id="thirukkural_0001", words=None, **overrides):
    """A record as it sits on disk after a scholar and an annotation run touched it."""
    record = {
        "id": record_id,
        "poem": "thirukkural",
        "number": 1,
        "sectionNumber": 1,
        "sangamTamil": "ஒன்று இரண்டு",
        "urai": "old urai",
        "english": "A public-domain translation.",
        "englishMeta": {"provider": "projectmadurai", "runId": "stored"},
        "poet": "கபிலர்",
        "tinai": "unknown",
        "lines": [
            {
                "lineNumber": 1,
                "text": "ஒன்று இரண்டு",
                "words": words
                or [
                    word("ஒன்று", root="r1", etymology="e1", gloss="g1"),
                    word("இரண்டு", root="r2", etymology="e2", gloss="g2"),
                ],
            }
        ],
        "culturalNotes": ["a curated note"],
        "audioUrl": None,
        "source": "https://example.invalid/stored",
        "verified": True,
        "etymologyMeta": {"provider": "openrouter", "runId": "stored", "stale": True},
        "etymologyStale": [word("நான்கு", gloss="g4")],
        "annotationsNeedReview": True,
    }
    record.update(overrides)
    return record


def fresh_record(
    record_id="thirukkural_0001", text="ஒன்று இரண்டு", **overrides
):
    """What a writer builds from a scrape: source text and nothing curated."""
    lines = [
        {"lineNumber": index + 1, "text": line, "words": [word(form) for form in line.split()]}
        for index, line in enumerate(text.splitlines())
    ]
    record = {
        "id": record_id,
        "poem": "thirukkural",
        "number": 1,
        "sectionNumber": 1,
        "sangamTamil": text,
        "urai": None,
        "english": None,
        "lines": lines,
        "culturalNotes": [],
        "audioUrl": None,
        "source": "https://example.invalid/fresh",
        "verified": False,
        "structure": {"book": "test"},
    }
    record.update(overrides)
    return record


@pytest.fixture
def tree(tmp_path, monkeypatch):
    """Point all three writers at one tmp texts root."""
    texts = tmp_path / "texts"
    texts.mkdir()
    monkeypatch.setattr(scrape_pathinen, "DATA_BASE", texts)
    monkeypatch.setattr(scrape_wikisource, "TEXTS", texts)
    monkeypatch.setattr(scrape_pathinen_minor, "DATA_TEXT", texts)
    return texts


def work_dir(tree: Path, kind: str) -> Path:
    return {
        "pathinen": tree / "thirukkural",
        "wikisource": tree / "manimekalai",
        "minor": tree / "nanmanikkadikai",
    }[kind]


def write_stored(tree: Path, kind: str, records: list[dict]) -> Path:
    norm = work_dir(tree, kind) / "normalized"
    norm.mkdir(parents=True, exist_ok=True)
    for record in records:
        (norm / f"{record['id']}.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8"
        )
    return norm


def run_writer(
    kind: str,
    records: list[dict],
    *,
    allow_orphan_drop: bool = False,
    allow_text_change: bool = False,
) -> None:
    if kind == "pathinen":
        scrape_pathinen.write_work(
            "thirukkural",
            records,
            allow_orphan_drop=allow_orphan_drop,
            allow_text_change=allow_text_change,
        )
    elif kind == "wikisource":
        scrape_wikisource.write_work(
            "manimekalai", WIKI_WORK, records, [], False,
            allow_orphan_drop=allow_orphan_drop,
            allow_text_change=allow_text_change,
        )
    else:
        scrape_pathinen_minor.write_package(
            MINOR_WORK,
            records,
            allow_orphan_drop=allow_orphan_drop,
            allow_text_change=allow_text_change,
        )


def load_written(tree: Path, kind: str, record_id: str) -> dict:
    path = work_dir(tree, kind) / "normalized" / f"{record_id}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def snapshot(directory: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(directory)): path.read_bytes()
        for path in sorted(directory.rglob("*"))
        if path.is_file()
    }


# --------------------------------------------------------------------------- #
# Preservation
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("kind", KINDS)
def test_writer_keeps_every_curated_field_on_an_unchanged_scrape(tree, kind):
    write_stored(tree, kind, [stored_record()])

    run_writer(kind, [fresh_record()])

    result = load_written(tree, kind, "thirukkural_0001")
    assert result["verified"] is True
    assert "needs_review" not in result
    assert result["poet"] == "கபிலர்"
    assert result["urai"] == "old urai"
    assert result["english"] == "A public-domain translation."
    assert result["englishMeta"] == {"provider": "projectmadurai", "runId": "stored"}
    assert result["culturalNotes"] == ["a curated note"]
    assert [w["gloss"] for w in result["lines"][0]["words"]] == ["g1", "g2"]
    assert result["lines"][0]["words"][0]["etymology"] == "e1"
    assert result["etymologyMeta"]["runId"] == "stored"
    assert [entry["form"] for entry in result["etymologyStale"]] == ["நான்கு"]
    assert result["annotationsNeedReview"] is True


@pytest.mark.parametrize("kind", KINDS)
def test_writer_keeps_matched_annotations_when_a_word_is_inserted(tree, kind):
    write_stored(tree, kind, [stored_record()])

    run_writer(kind, [fresh_record(text="ஒன்று இரண்டு மூன்று")], allow_text_change=True)

    result = load_written(tree, kind, "thirukkural_0001")
    assert [w["gloss"] for w in result["lines"][0]["words"]] == ["g1", "g2", None]
    # The text moved, so the stored sign-off no longer covers this verse.
    assert result["needs_review"] is True


@pytest.mark.parametrize("kind", KINDS)
def test_writer_parks_the_annotation_of_a_removed_word(tree, kind):
    write_stored(tree, kind, [stored_record()])

    run_writer(kind, [fresh_record(text="ஒன்று")], allow_text_change=True)

    result = load_written(tree, kind, "thirukkural_0001")
    assert [w["gloss"] for w in result["lines"][0]["words"]] == ["g1"]
    parked = {entry["form"]: entry["gloss"] for entry in result["etymologyStale"]}
    assert parked == {"இரண்டு": "g2", "நான்கு": "g4"}
    assert result["annotationsNeedReview"] is True
    assert result["needs_review"] is True  # text moved under the stored sign-off


@pytest.mark.parametrize("kind", KINDS)
def test_writer_recovers_a_parked_annotation_when_the_word_returns(tree, kind):
    stored = stored_record(
        words=[word("ஒன்று", gloss="g1")],
        etymologyStale=[word("இரண்டு", gloss="g2")],
        annotationsNeedReview=True,
    )
    write_stored(tree, kind, [stored])

    run_writer(kind, [fresh_record()])

    result = load_written(tree, kind, "thirukkural_0001")
    assert [w["gloss"] for w in result["lines"][0]["words"]] == ["g1", "g2"]
    assert "etymologyStale" not in result
    assert "annotationsNeedReview" not in result


@pytest.mark.parametrize("kind", KINDS)
def test_writer_revokes_a_sign_off_when_the_citation_changes(tree, kind):
    write_stored(tree, kind, [stored_record()])

    run_writer(kind, [fresh_record(text="ஒன்று மாறியது")], allow_text_change=True)

    result = load_written(tree, kind, "thirukkural_0001")
    assert result["verified"] is False
    assert result["needs_review"] is True


def test_merge_keeps_cultural_notes_and_annotations_without_provenance():
    # Approved scope for #172: `culturalNotes` is curated, and word annotations
    # are preserved even when the stored record has no etymologyMeta/Stale.
    stored = stored_record()
    stored.pop("etymologyMeta")
    stored.pop("etymologyStale")
    stored.pop("annotationsNeedReview")
    stored["culturalNotes"] = ["curated"]
    record = pipeline.normalize_record(
        {"number": 1, "sangamTamil": "ஒன்று இரண்டு", "source": "s"},
        {
            "id": "thirukkural",
            "title_ta": "த",
            "title_en": "T",
            "collection": "8thokai",
            "index_url": "http://example.invalid",
            "num_digits": 4,
        },
    )

    merged = pipeline.merge_generated_fields(record, stored)

    assert merged["culturalNotes"] == ["curated"]
    assert [w["gloss"] for w in merged["lines"][0]["words"]] == ["g1", "g2"]


# --------------------------------------------------------------------------- #
# Preflight: curated orphans refuse the run; bare orphans need a flag
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("kind", KINDS)
def test_writer_refuses_and_writes_nothing_when_a_curated_orphan_exists(tree, kind):
    norm = write_stored(
        tree, kind, [stored_record(), stored_record(record_id="thirukkural_0002")]
    )
    combined = work_dir(tree, kind) / "thirukkural.json"
    combined.parent.mkdir(parents=True, exist_ok=True)
    combined.write_text("sentinel", encoding="utf-8")
    before = snapshot(work_dir(tree, kind))

    with pytest.raises(corpus_write.CuratedOrphanError) as caught:
        run_writer(kind, [fresh_record()])

    assert [path.name for path in caught.value.orphans] == ["thirukkural_0002.json"]
    assert snapshot(work_dir(tree, kind)) == before
    assert combined.read_text(encoding="utf-8") == "sentinel"
    assert (norm / "thirukkural_0002.json").exists()
    assert not list(norm.glob("*.tmp"))


def declared_count(kind: str, work: Path) -> int:
    """The record count each writer's datapackage claims."""
    package = json.loads((work / "datapackage.json").read_text(encoding="utf-8"))
    if kind == "pathinen":
        return package["stats"]["records"]
    if kind == "wikisource":
        return package["openSangam"]["records"]
    return package["coverage"]["available"]


@pytest.mark.parametrize("kind", KINDS)
def test_writer_refuses_a_bare_orphan_unless_dropping_is_allowed(tree, kind):
    # Review finding: `preflight()` used to hand bare orphans back as "kept",
    # so the file stayed in `normalized/` while the combined file — the only
    # thing the reader, `pipeline.manifest` and Avai read — stopped listing it.
    # A record must never be half-present: refuse, or delete it.
    norm = write_stored(
        tree, kind, [stored_record(), fresh_record(record_id="thirukkural_0002")]
    )
    before = snapshot(work_dir(tree, kind))

    with pytest.raises(corpus_write.BareOrphanError) as caught:
        run_writer(kind, [fresh_record()])

    assert [path.name for path in caught.value.orphans] == ["thirukkural_0002.json"]
    assert snapshot(work_dir(tree, kind)) == before  # nothing written
    assert (norm / "thirukkural_0002.json").exists()

    run_writer(kind, [fresh_record()], allow_orphan_drop=True)

    assert not (norm / "thirukkural_0002.json").exists()


@pytest.mark.parametrize("kind", KINDS)
def test_writer_reports_the_bare_orphans_it_drops(tree, kind, capsys):
    # The report is the only trace of a deliberate drop, and building it is what
    # used a 3.12-only f-string (#172 review). Exercise it for every writer.
    write_stored(
        tree, kind, [stored_record(), fresh_record(record_id="thirukkural_0002")]
    )

    run_writer(kind, [fresh_record()], allow_orphan_drop=True)

    out = capsys.readouterr().out
    assert "dropped 1 bare orphan(s) as allowed" in out
    assert "thirukkural_0002.json" in out


@pytest.mark.parametrize("kind", KINDS)
def test_writer_does_not_hide_a_bare_orphan_from_the_combined_file(tree, kind):
    # Behavioural form of the finding, independent of how the run reacts: either
    # it refuses (safe), or it writes a corpus where normalized/ and the combined
    # file name the same records. It must not keep the file and drop the record.
    write_stored(
        tree, kind, [stored_record(), fresh_record(record_id="thirukkural_0002")]
    )

    try:
        run_writer(kind, [fresh_record()])
    except corpus_write.CorpusWriteError:
        return  # refusing the run is the safe answer

    work = work_dir(tree, kind)
    combined = json.loads((work / f"{work.name}.json").read_text(encoding="utf-8"))
    on_disk = sorted(path.stem for path in (work / "normalized").glob("*.json"))
    assert sorted(record["id"] for record in combined) == on_disk


@pytest.mark.parametrize("kind", KINDS)
def test_writer_combined_file_lists_exactly_the_records_on_disk(tree, kind):
    # The invariant behind the finding: after any run, normalized/ and the
    # combined file name the same set of records, and the datapackage count
    # agrees with them.
    write_stored(
        tree, kind, [stored_record(), fresh_record(record_id="thirukkural_0002")]
    )

    run_writer(kind, [fresh_record()], allow_orphan_drop=True)

    work = work_dir(tree, kind)
    combined = json.loads((work / f"{work.name}.json").read_text(encoding="utf-8"))
    on_disk = sorted(path.stem for path in (work / "normalized").glob("*.json"))
    assert sorted(record["id"] for record in combined) == on_disk
    assert on_disk == ["thirukkural_0001"]
    assert declared_count(kind, work) == len(combined)


@pytest.mark.parametrize("kind", KINDS)
def test_writer_never_drops_a_curated_orphan_even_when_allowed(tree, kind):
    norm = write_stored(
        tree, kind, [stored_record(), stored_record(record_id="thirukkural_0002")]
    )

    with pytest.raises(corpus_write.CuratedOrphanError):
        run_writer(kind, [fresh_record()], allow_orphan_drop=True)

    assert (norm / "thirukkural_0002.json").exists()


@pytest.mark.parametrize("kind", KINDS)
def test_writer_aborts_on_a_corrupt_stored_record(tree, kind):
    norm = write_stored(tree, kind, [stored_record()])
    (norm / "thirukkural_0001.json").write_text("{not json", encoding="utf-8")
    before = snapshot(work_dir(tree, kind))

    with pytest.raises(corpus_write.CorruptRecordError):
        run_writer(kind, [fresh_record()])

    assert snapshot(work_dir(tree, kind)) == before
    assert (norm / "thirukkural_0001.json").read_text(encoding="utf-8") == "{not json"


# --------------------------------------------------------------------------- #
# Atomicity
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("kind", KINDS)
def test_writer_restores_every_file_when_a_replace_fails(tree, kind, monkeypatch):
    write_stored(tree, kind, [stored_record()])
    run_writer(kind, [fresh_record(text="ஒன்று இரண்டு மூன்று")], allow_text_change=True)
    before = snapshot(work_dir(tree, kind))

    real_replace = corpus_write.os.replace
    calls = {"n": 0}

    def flaky_replace(src, dst):
        calls["n"] += 1
        if calls["n"] == 3:
            raise OSError("disk full")
        return real_replace(src, dst)

    monkeypatch.setattr(corpus_write.os, "replace", flaky_replace)
    with pytest.raises(OSError):
        run_writer(kind, [fresh_record(text="முற்றிலும் வேறு")], allow_text_change=True)

    assert snapshot(work_dir(tree, kind)) == before
    assert not list(work_dir(tree, kind).rglob("*.tmp"))


@pytest.mark.parametrize("kind", KINDS)
def test_writer_is_byte_stable_across_two_runs(tree, kind):
    write_stored(tree, kind, [stored_record()])

    run_writer(kind, [fresh_record(text="ஒன்று இரண்டு மூன்று")], allow_text_change=True)
    first = snapshot(work_dir(tree, kind))
    run_writer(kind, [fresh_record(text="ஒன்று இரண்டு மூன்று")], allow_text_change=True)
    second = snapshot(work_dir(tree, kind))

    assert first == second
    assert not list(work_dir(tree, kind).rglob("*.tmp"))


def test_merge_existing_is_a_noop_when_nothing_is_stored(tmp_path):
    records = [fresh_record()]

    merged = corpus_write.merge_existing(tmp_path / "normalized", records)

    assert merged == records


# --------------------------------------------------------------------------- #
# Line endings and rollback recovery
# --------------------------------------------------------------------------- #


def test_write_files_preserves_crlf_and_lf(tmp_path):
    crlf = tmp_path / "crlf.json"
    crlf.write_bytes(b'{\r\n "a": 1\r\n}\r\n')
    lf = tmp_path / "lf.json"
    lf.write_bytes(b'{\n "a": 1\n}\n')
    fresh = tmp_path / "fresh.json"

    corpus_write.write_files(
        {crlf: '{\n "a": 2\n}\n', lf: '{\n "a": 2\n}\n', fresh: '{\n "a": 2\n}\n'}
    )

    assert crlf.read_bytes() == b'{\r\n "a": 2\r\n}\r\n'  # CRLF stays CRLF
    assert lf.read_bytes() == b'{\n "a": 2\n}\n'  # LF stays LF
    assert fresh.read_bytes() == b'{\n "a": 2\n}\n'  # new files default to LF


@pytest.mark.parametrize("kind", KINDS)
def test_writer_preserves_the_stored_line_endings(tree, kind):
    norm = write_stored(tree, kind, [stored_record()])
    stored_path = norm / "thirukkural_0001.json"
    crlf = stored_path.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    stored_path.write_bytes(crlf)

    run_writer(kind, [fresh_record()])

    written = stored_path.read_bytes()
    assert b"\r\n" in written
    assert written.count(b"\n") == written.count(b"\r\n")


def test_write_files_keeps_a_backup_and_names_every_file_when_rollback_fails(
    tmp_path, monkeypatch
):
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    first.write_bytes(b"one")
    second.write_bytes(b"two")
    original_second = second.read_bytes()

    real_replace = corpus_write.os.replace
    calls = {"n": 0}

    def flaky_replace(src, dst):
        calls["n"] += 1
        if calls["n"] == 2:  # the second replace fails, after the first succeeded
            raise OSError("disk full")
        return real_replace(src, dst)

    real_restore = corpus_write._restore

    def failing_restore(path, original):
        if path == second:
            raise OSError("cannot restore")
        return real_restore(path, original)

    monkeypatch.setattr(corpus_write.os, "replace", flaky_replace)
    monkeypatch.setattr(corpus_write, "_restore", failing_restore)

    with pytest.raises(corpus_write.RollbackError) as caught:
        corpus_write.write_files({first: "ONE", second: "TWO"})

    error = caught.value
    assert error.failed == [second]
    backup = error.backups[second]
    assert backup.exists() and backup.read_bytes() == original_second
    assert first.read_bytes() == b"one"  # the file that could be restored, was
    assert not list(tmp_path.glob("*.tmp"))


# --------------------------------------------------------------------------- #
# Orphan deletion belongs to the write transaction
# --------------------------------------------------------------------------- #


def test_write_files_removes_in_the_same_transaction(tmp_path):
    keep = tmp_path / "keep.json"
    gone = tmp_path / "gone.json"
    keep.write_bytes(b"old")
    gone.write_bytes(b"orphan")

    corpus_write.write_files({keep: "new"}, remove=[gone])

    assert keep.read_bytes() == b"new"
    assert not gone.exists()
    assert not list(tmp_path.glob("*.tmp"))


def test_write_files_puts_a_deleted_file_back_when_a_later_delete_fails(
    tmp_path, monkeypatch
):
    # The gap this closes: deleting after `write_files()` returns leaves the
    # combined file at N records while `normalized/` still holds N+1. Inside the
    # transaction, a failed delete undoes the writes too.
    keep = tmp_path / "keep.json"
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"
    keep.write_bytes(b"old keep")
    first.write_bytes(b"first orphan")
    second.write_bytes(b"second orphan")

    real_remove = corpus_write._remove

    def failing_remove(path):
        if path == second:
            raise OSError("cannot delete")
        return real_remove(path)

    monkeypatch.setattr(corpus_write, "_remove", failing_remove)

    with pytest.raises(OSError):
        corpus_write.write_files({keep: "new keep"}, remove=[first, second])

    assert keep.read_bytes() == b"old keep"
    assert first.read_bytes() == b"first orphan"  # already deleted, put back
    assert second.read_bytes() == b"second orphan"
    assert not list(tmp_path.glob("*.tmp"))


def test_write_files_refuses_a_path_that_is_both_written_and_removed(tmp_path):
    path = tmp_path / "both.json"
    path.write_bytes(b"old")

    with pytest.raises(ValueError):
        corpus_write.write_files({path: "new"}, remove=[path])

    assert path.read_bytes() == b"old"


@pytest.mark.parametrize("kind", KINDS)
def test_writer_deletes_the_bare_orphan_inside_the_write_transaction(
    tree, kind, monkeypatch
):
    # Behavioural form: make the delete fail. The run must leave the corpus
    # byte-identical, orphan included — never the combined file without it.
    norm = write_stored(
        tree, kind, [stored_record(), fresh_record(record_id="thirukkural_0002")]
    )
    before = snapshot(work_dir(tree, kind))
    orphan = norm / "thirukkural_0002.json"

    def failing_remove(path):
        raise OSError("cannot delete")

    monkeypatch.setattr(corpus_write, "_remove", failing_remove)

    with pytest.raises(OSError):
        run_writer(kind, [fresh_record()], allow_orphan_drop=True)

    assert snapshot(work_dir(tree, kind)) == before
    assert orphan.exists()
    assert not list(work_dir(tree, kind).rglob("*.tmp"))
    assert not list(work_dir(tree, kind).rglob("*.rollback.bak"))


# --------------------------------------------------------------------------- #
# CURATED_KEYS is the mirror of the merge, and must not drift from it
# --------------------------------------------------------------------------- #

# Everything `merge_generated_fields()` carries forward. A record holding only
# one of these is not bare: a scrape cannot re-derive it.
PRESERVED_BY_MERGE = (
    "verified",
    "needs_review",
    "annotationsNeedReview",
    "etymologyStale",
    "etymologyMeta",
    "english",
    "englishMeta",
    "yazhi_urai",
    "yazhi_uraiMeta",
    "urai",
    "poet",
    "culturalNotes",
)


def test_curated_keys_cover_every_field_the_merge_preserves():
    # `preflight()` decides what may be deleted; the merge decides what is kept.
    # A field the merge preserves but `CURATED_KEYS` forgets makes a record that
    # carries only that field look bare, and `--allow-orphan-drop` deletes it.
    assert set(PRESERVED_BY_MERGE) <= set(corpus_write.CURATED_KEYS)


def test_curated_word_fields_are_the_pipeline_fields():
    # One constant, not two: a fifth word field added to the merge must be
    # visible to preflight, or the same drop would erase it.
    assert corpus_write.WORD_ANNOTATION_FIELDS is pipeline.WORD_ANNOTATION_FIELDS


@pytest.mark.parametrize("kind", KINDS)
def test_writer_refuses_an_orphan_whose_only_curated_field_is_a_note(tree, kind):
    # The merge keeps `culturalNotes`; preflight must therefore refuse to drop a
    # record whose only curated content is a note.
    note_only = fresh_record(record_id="thirukkural_0002", culturalNotes=["curated"])
    write_stored(tree, kind, [stored_record(), note_only])

    with pytest.raises(corpus_write.CuratedOrphanError):
        run_writer(kind, [fresh_record()], allow_orphan_drop=True)

    assert (work_dir(tree, kind) / "normalized" / "thirukkural_0002.json").exists()




# --------------------------------------------------------------------------- #
# CLI: a refusal is exit code 2, and the flag is wired through
# --------------------------------------------------------------------------- #


def test_pathinen_cli_exits_2_on_a_curated_orphan(tree, monkeypatch, capsys):
    write_stored(
        tree, "pathinen", [stored_record(), stored_record(record_id="thirukkural_0002")]
    )
    monkeypatch.setattr(scrape_pathinen, "build_kural", lambda: [fresh_record()])
    monkeypatch.setattr(sys, "argv", ["scrape_pathinen", "--work", "thirukkural"])

    assert scrape_pathinen.main() == 2
    assert "refusing to rebuild" in capsys.readouterr().err
    assert (work_dir(tree, "pathinen") / "normalized" / "thirukkural_0002.json").exists()


def test_pathinen_cli_drops_a_bare_orphan_only_with_the_flag(tree, monkeypatch):
    norm = write_stored(
        tree, "pathinen", [stored_record(), fresh_record(record_id="thirukkural_0002")]
    )
    monkeypatch.setattr(scrape_pathinen, "build_kural", lambda: [fresh_record()])

    monkeypatch.setattr(sys, "argv", ["scrape_pathinen", "--work", "thirukkural"])
    assert scrape_pathinen.main() == 2
    assert (norm / "thirukkural_0002.json").exists()

    monkeypatch.setattr(
        sys, "argv", ["scrape_pathinen", "--work", "thirukkural", "--allow-orphan-drop"]
    )
    assert scrape_pathinen.main() == 0
    assert not (norm / "thirukkural_0002.json").exists()


def _wikisource_work(pages):
    return {**WIKI_WORK, "pages": list(pages)}


def _stub_wikisource(monkeypatch, tree, records):
    """One cached page and an adapter that yields `records`; no network."""
    monkeypatch.setitem(scrape_wikisource.WORKS, "manimekalai", _wikisource_work(["P1"]))
    raw = tree / "manimekalai" / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    (raw / "P1.wikitext").write_text("text", encoding="utf-8")
    monkeypatch.setitem(
        scrape_wikisource.ADAPTERS,
        "manimekalai",
        lambda work, texts: (list(records), []),
    )


def test_wikisource_cli_exits_2_on_a_curated_orphan(tree, monkeypatch, capsys):
    write_stored(
        tree,
        "wikisource",
        [stored_record(), stored_record(record_id="thirukkural_0002")],
    )
    _stub_wikisource(monkeypatch, tree, [fresh_record()])

    assert scrape_wikisource.main(["--work", "manimekalai", "--offline"]) == 2
    assert "refusing to rebuild" in capsys.readouterr().err
    assert (
        work_dir(tree, "wikisource") / "normalized" / "thirukkural_0002.json"
    ).exists()


def test_wikisource_cli_drops_a_bare_orphan_only_with_the_flag(tree, monkeypatch):
    norm = write_stored(
        tree, "wikisource", [stored_record(), fresh_record(record_id="thirukkural_0002")]
    )
    _stub_wikisource(monkeypatch, tree, [fresh_record()])

    assert scrape_wikisource.main(["--work", "manimekalai", "--offline"]) == 2
    assert (norm / "thirukkural_0002.json").exists()

    assert (
        scrape_wikisource.main(
            ["--work", "manimekalai", "--offline", "--allow-orphan-drop"]
        )
        == 0
    )
    assert not (norm / "thirukkural_0002.json").exists()


def _stub_minor(monkeypatch, records):
    """One contiguous verse, so the count gate passes and the writer runs."""
    work = dataclasses.replace(MINOR_WORK, expected=1, publish=True)
    monkeypatch.setattr(scrape_pathinen_minor, "WORKS", [work])
    monkeypatch.setattr(scrape_pathinen_minor, "fetch", lambda pm_id: [])
    monkeypatch.setattr(scrape_pathinen_minor, "slice_span", lambda lines, w: [])
    monkeypatch.setattr(
        scrape_pathinen_minor,
        "parse_verses",
        lambda span, skip, heading_title: (
            [{"number": 1, "text": "ஒன்று", "chapter": None, "tinai": None}],
            [],
        ),
    )
    monkeypatch.setattr(
        scrape_pathinen_minor, "to_records", lambda w, verses: list(records)
    )


def test_minor_cli_exits_2_on_a_curated_orphan(tree, monkeypatch, capsys):
    write_stored(
        tree,
        "minor",
        [
            stored_record(record_id="nanmanikkadikai_001"),
            stored_record(record_id="nanmanikkadikai_002"),
        ],
    )
    _stub_minor(monkeypatch, [fresh_record(record_id="nanmanikkadikai_001")])

    assert scrape_pathinen_minor.main(["--work", "nanmanikkadikai"]) == 2
    assert "refusing to rebuild" in capsys.readouterr().err
    assert (
        work_dir(tree, "minor") / "normalized" / "nanmanikkadikai_002.json"
    ).exists()


def test_minor_cli_drops_a_bare_orphan_only_with_the_flag(tree, monkeypatch):
    norm = write_stored(
        tree,
        "minor",
        [
            stored_record(record_id="nanmanikkadikai_001"),
            fresh_record(record_id="nanmanikkadikai_002"),
        ],
    )
    _stub_minor(monkeypatch, [fresh_record(record_id="nanmanikkadikai_001")])

    assert scrape_pathinen_minor.main(["--work", "nanmanikkadikai"]) == 2
    assert (norm / "nanmanikkadikai_002.json").exists()

    assert (
        scrape_pathinen_minor.main(
            ["--work", "nanmanikkadikai", "--allow-orphan-drop"]
        )
        == 0
    )
    assert not (norm / "nanmanikkadikai_002.json").exists()


# --------------------------------------------------------------------------- #
# Verse text is not replaced without an explicit review (#180)
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("kind", KINDS)
def test_writer_refuses_and_writes_nothing_when_the_verse_text_changed(tree, kind):
    """A source correction must be read, not silently applied over the corpus."""
    norm = write_stored(tree, kind, [stored_record()])
    before = snapshot(tree)

    with pytest.raises(corpus_write.TextChangeError) as excinfo:
        run_writer(kind, [fresh_record(text="மாறிய வரி")])

    assert "thirukkural_0001" in str(excinfo.value)
    assert corpus_write.verse_text(stored_record()) in str(excinfo.value)
    assert "மாறிய வரி" in str(excinfo.value)
    assert snapshot(tree) == before
    assert norm.exists()


@pytest.mark.parametrize("kind", KINDS)
def test_writer_applies_a_reviewed_text_change_when_allowed(tree, kind):
    write_stored(tree, kind, [stored_record()])

    run_writer(kind, [fresh_record(text="மாறிய வரி")], allow_text_change=True)

    written = load_written(tree, kind, "thirukkural_0001")
    assert written["sangamTamil"] == "மாறிய வரி"
    # The annotations still travel with the words that survived (#176).
    assert written["lines"][0]["text"] == "மாறிய வரி"


@pytest.mark.parametrize("kind", KINDS)
def test_writer_keeps_annotations_of_surviving_words_through_a_text_change(tree, kind):
    write_stored(tree, kind, [stored_record()])

    # "இரண்டு" survives the rewrite; "ஒன்று" does not.
    run_writer(
        kind,
        [fresh_record(text="மூன்று இரண்டு")],
        allow_text_change=True,
    )

    written = load_written(tree, kind, "thirukkural_0001")
    words = {w["form"]: w for w in written["lines"][0]["words"]}
    assert words["இரண்டு"]["etymology"] == "e2"
    assert words["இரண்டு"]["root"] == "r2"
    # The word the source dropped is parked, never erased.
    parked = {entry["form"] for entry in written.get("etymologyStale") or []}
    assert "ஒன்று" in parked
    assert written.get("annotationsNeedReview") is True


@pytest.mark.parametrize("kind", KINDS)
def test_writer_reports_every_changed_record(tree, kind):
    write_stored(
        tree,
        kind,
        [
            stored_record(record_id="thirukkural_0001"),
            stored_record(record_id="thirukkural_0002", number=2),
        ],
    )

    with pytest.raises(corpus_write.TextChangeError) as excinfo:
        run_writer(
            kind,
            [
                fresh_record(record_id="thirukkural_0001", text="புதிய ஒன்று"),
                fresh_record(record_id="thirukkural_0002", number=2, text="புதிய இரண்டு"),
            ],
        )

    message = str(excinfo.value)
    assert "thirukkural_0001" in message
    assert "thirukkural_0002" in message

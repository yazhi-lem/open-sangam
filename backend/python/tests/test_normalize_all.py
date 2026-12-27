"""Tests for normalize_all.py's AI-field preservation on re-normalize.

Pure functions only — no network, no writes to the real corpus.
Run from backend/python/:

    pytest tests
"""

import argparse
import json

import pytest

from normalizer import normalize_all as pipeline
from normalizer import validate_corpus as vc
from pipeline import manifest as corpus_manifest

POEM = {
    "id": "mullaippattu",
    "title_ta": "முல்லைப்பாட்டு",
    "title_en": "Mullaippattu",
    "collection": "8thokai",
    "index_url": "http://example.com/mullaippattu.html",
    "num_digits": 2,
}

# Ten Idylls: section-based records, and raw/ never carries a poet (see #96).
PADDU = {**POEM, "collection": "10paddu"}


def raw_record(number=1, sangam="தமிழ் வரி"):
    return {"number": number, "sangamTamil": sangam, "source": "sangathamizh.com"}


# --------------------------------------------------------------------------- #
# merge_generated_fields
# --------------------------------------------------------------------------- #


def test_merge_is_a_noop_when_nothing_exists_yet():
    record = pipeline.normalize_record(raw_record(), POEM)
    merged = pipeline.merge_generated_fields(dict(record), None)
    assert merged == record


def test_merge_preserves_english_that_raw_never_carries():
    record = pipeline.normalize_record(raw_record(), POEM)
    existing = dict(record)
    existing["english"] = "A draft translation."
    existing["englishMeta"] = {"provider": "openrouter", "runId": "r1"}

    merged = pipeline.merge_generated_fields(dict(record), existing)
    assert merged["english"] == "A draft translation."
    assert merged["englishMeta"] == {"provider": "openrouter", "runId": "r1"}


def test_merge_preserves_yazhi_urai_that_raw_never_carries():
    record = pipeline.normalize_record(raw_record(), POEM)
    existing = dict(record)
    existing["yazhi_urai"] = "எளிய தமிழ்."
    existing["yazhi_uraiMeta"] = {"provider": "openrouter", "runId": "r1"}

    merged = pipeline.merge_generated_fields(dict(record), existing)
    assert merged["yazhi_urai"] == "எளிய தமிழ்."
    assert merged["yazhi_uraiMeta"] == {"provider": "openrouter", "runId": "r1"}


def raw_section(number=1, sangam="தமிழ் வரி"):
    return {"sectionNumber": number, "sangamTamil": sangam, "source": "sangathamizh.com"}


def test_merge_preserves_a_poet_that_raw_never_carries():
    # #175: normalize_record() only sets `poet` on the 8thokai branch, and the
    # 10paddu scraper writes no poet into raw/. The name was added to the data
    # directly (#96), so a rebuild must carry it forward like english/urai.
    record = pipeline.normalize_record(raw_section(), PADDU)
    assert "poet" not in record

    existing = dict(record)
    existing["poet"] = "நப்பூதனார்"

    merged = pipeline.merge_generated_fields(dict(record), existing)
    assert merged["poet"] == "நப்பூதனார்"


def test_merge_lets_a_freshly_scraped_poet_win_over_the_stored_one():
    # The guard is "no fresh poet", not "always prefer existing": an 8thokai
    # scrape that carries a name must still replace what is on disk.
    raw = raw_record()
    raw["poet"] = "கபிலர்"
    record = pipeline.normalize_record(raw, POEM)
    assert record["poet"] == "கபிலர்"

    existing = dict(record)
    existing["poet"] = "ஔவையார்"

    merged = pipeline.merge_generated_fields(dict(record), existing)
    assert merged["poet"] == "கபிலர்"


def test_datapackage_declares_poet_for_10paddu():
    # The field is preserved now, so the OKF schema has to describe it — it was
    # listed only on the 8thokai branch while the value was being dropped.
    records = [pipeline.normalize_record(raw_section(), PADDU)]
    schema = pipeline.build_datapackage(PADDU, records)["resources"][0]["schema"]
    fields = [field["name"] for field in schema["fields"]]

    assert "poet" in fields
    assert "sectionNumber" in fields


def test_merge_prefers_a_fresh_non_empty_urai_from_raw():
    raw = raw_record()
    raw["urai"] = "புதிய உரை"
    record = pipeline.normalize_record(raw, POEM)
    existing = dict(record)
    existing["urai"] = "old"

    merged = pipeline.merge_generated_fields(dict(record), existing)
    assert merged["urai"] == "புதிய உரை"


def test_merge_falls_back_to_existing_urai_when_raw_has_none():
    record = pipeline.normalize_record(raw_record(), POEM)
    assert record.get("urai") is None
    existing = dict(record)
    existing["urai"] = "AI-drafted urai raw/ never had"

    merged = pipeline.merge_generated_fields(dict(record), existing)
    assert merged["urai"] == "AI-drafted urai raw/ never had"


def test_merge_keeps_verified_true_once_a_scholar_has_reviewed():
    record = pipeline.normalize_record(raw_record(), POEM)
    existing = dict(record)
    existing["verified"] = True

    merged = pipeline.merge_generated_fields(dict(record), existing)
    assert merged["verified"] is True


def test_merge_carries_etymology_forward_by_word_position():
    raw = raw_record(sangam="தமிழ் சொல்")
    record = pipeline.normalize_record(raw, POEM)
    existing = json.loads(json.dumps(record))  # deep copy
    existing["etymologyMeta"] = {"provider": "openrouter", "runId": "r1", "wordsAnnotated": 2}
    existing["lines"][0]["words"][0]["root"] = "தமிழ்-root"
    existing["lines"][0]["words"][1]["gloss"] = "word"

    merged = pipeline.merge_generated_fields(dict(record), existing)
    words = merged["lines"][0]["words"]
    assert words[0]["root"] == "தமிழ்-root"
    assert words[1]["gloss"] == "word"
    assert merged["etymologyMeta"]["runId"] == "r1"


def record_with_words(*lines: str) -> dict:
    return pipeline.normalize_record(raw_record(sangam="\n".join(lines)), POEM)


def annotate_words(record: dict) -> dict:
    """Give every word a distinguishable root/etymology/gloss."""
    for line in record["lines"]:
        for word in line["words"]:
            word["root"] = f"root:{word['form']}"
            word["etymology"] = f"etym:{word['form']}"
            word["gloss"] = f"gloss:{word['form']}"
    record["etymologyMeta"] = {"provider": "openrouter", "runId": "r1"}
    return record


def flat(record: dict) -> list[dict]:
    return [word for line in record["lines"] for word in line["words"]]


def annotated_count(record: dict, field: str) -> int:
    return sum(1 for word in flat(record) if word.get(field))


def test_merge_keeps_every_annotation_when_the_words_are_identical():
    existing = annotate_words(record_with_words("தமிழ் சொல்", "வரி இரண்டு"))
    record = record_with_words("தமிழ் சொல்", "வரி இரண்டு")

    merged = pipeline.merge_generated_fields(record, json.loads(json.dumps(existing)))

    assert [word["gloss"] for word in flat(merged)] == [
        "gloss:தமிழ்", "gloss:சொல்", "gloss:வரி", "gloss:இரண்டு"
    ]
    assert merged["etymologyMeta"] == {"provider": "openrouter", "runId": "r1"}
    assert "etymologyStale" not in merged
    assert "annotationsNeedReview" not in merged


def test_merge_keeps_matched_annotations_when_a_line_is_added():
    existing = annotate_words(record_with_words("தமிழ் சொல்"))
    record = record_with_words("தமிழ் சொல்", "........................... காணாள்,")

    merged = pipeline.merge_generated_fields(record, json.loads(json.dumps(existing)))

    assert merged["lines"][0]["words"][0]["root"] == "root:தமிழ்"
    assert merged["lines"][0]["words"][1]["root"] == "root:சொல்"
    assert merged["lines"][1]["words"][0]["root"] is None  # new word, nothing to copy
    assert "etymologyStale" not in merged  # nothing failed to match
    assert "annotationsNeedReview" not in merged
    # The meta predates the text change, and says so.
    assert merged["etymologyMeta"]["stale"] is True


def test_merge_moves_a_removed_word_annotation_to_the_side_field():
    existing = annotate_words(record_with_words("தமிழ் சொல்"))
    record = record_with_words("தமிழ்")

    merged = pipeline.merge_generated_fields(record, json.loads(json.dumps(existing)))

    assert merged["lines"][0]["words"][0]["root"] == "root:தமிழ்"
    stale = merged["etymologyStale"]
    assert len(stale) == 1
    assert stale[0]["form"] == "சொல்"
    assert stale[0]["root"] == "root:சொல்"
    assert stale[0]["gloss"] == "gloss:சொல்"
    assert merged["annotationsNeedReview"] is True
    assert "needs_review" not in merged  # that flag means a revoked sign-off


def test_reconcile_retires_a_parked_annotation_once_its_word_is_filled_again():
    # What a fill run produces: the word that a text correction parked is back in
    # the verse and carries a fresh annotation.
    record = record_with_words("தமிழ் சொல்")
    record["lines"][0]["words"][1].update(
        root="root:சொல்", urichol="urichol:சொல்", etymology="etym", gloss="gloss:சொல்"
    )
    record["etymologyStale"] = [
        {"form": "சொல்", "root": "old-root", "urichol": None, "etymology": None, "gloss": None}
    ]
    record["annotationsNeedReview"] = True

    pipeline.reconcile_review_queue(record)

    assert "etymologyStale" not in record, "the queue must empty once nothing is out of place"
    assert "annotationsNeedReview" not in record, "the pair is only ever written together"
    assert record["lines"][0]["words"][1]["root"] == "root:சொல்", "the fresh annotation wins"


def test_reconcile_backfills_what_the_fresh_run_left_empty():
    # Governance rule from merge_word_annotations: an annotation is only ever
    # moved, never erased. A particle has no root, so a fresh null must not throw
    # away the root already computed for that form.
    record = record_with_words("சொல்")
    record["lines"][0]["words"][0]["gloss"] = "fresh-gloss"
    record["etymologyStale"] = [
        {"form": "சொல்", "root": "old-root", "urichol": "old-class", "etymology": None, "gloss": "old-gloss"}
    ]

    pipeline.reconcile_review_queue(record)

    word = record["lines"][0]["words"][0]
    assert word["root"] == "old-root"
    assert word["urichol"] == "old-class"
    assert word["gloss"] == "fresh-gloss", "a field the fresh run wrote is never overwritten"
    assert "etymologyStale" not in record


def test_reconcile_keeps_a_parked_word_that_is_still_bare():
    record = record_with_words("தமிழ் சொல்")
    record["lines"][0]["words"][0]["root"] = "root:தமிழ்"
    entry = {"form": "சொல்", "root": "old-root", "urichol": None, "etymology": None, "gloss": None}
    record["etymologyStale"] = [dict(entry)]
    record["annotationsNeedReview"] = True

    pipeline.reconcile_review_queue(record)

    assert record["etymologyStale"] == [entry], "a bare word is still waiting for a human"
    assert record["annotationsNeedReview"] is True
    assert record["lines"][0]["words"][1]["root"] is None, "a parked entry is not applied to a bare word"


def test_reconcile_keeps_the_entries_it_could_not_place():
    # One word came back annotated, the other did not: the queue shrinks, and it
    # does not lose the entry that still needs attention.
    record = record_with_words("தமிழ் சொல்")
    record["lines"][0]["words"][0].update(root="root:தமிழ்", gloss="gloss:தமிழ்")
    record["etymologyStale"] = [
        {"form": "தமிழ்", "root": "old", "urichol": None, "etymology": None, "gloss": None},
        {"form": "சொல்", "root": "old", "urichol": None, "etymology": None, "gloss": None},
    ]

    pipeline.reconcile_review_queue(record)

    assert [entry["form"] for entry in record["etymologyStale"]] == ["சொல்"]
    assert record["annotationsNeedReview"] is True


def test_reconcile_keeps_an_entry_without_a_form_queued():
    # The schema requires `form`, so a parked entry without one is malformed. It
    # must stay in the queue rather than pair with a word that also has no form,
    # even when that word carries a fresh annotation.
    record = record_with_words("தமிழ்")
    word = record["lines"][0]["words"][0]
    word.pop("form", None)
    word.update(root="root:தமிழ்", gloss="gloss:தமிழ்")
    record["etymologyStale"] = [{"root": "old", "urichol": None, "etymology": None, "gloss": None}]

    pipeline.reconcile_review_queue(record)

    assert [entry.get("form") for entry in record["etymologyStale"]] == [None]
    assert record["etymologyStale"][0]["root"] == "old", "a malformed entry is not absorbed"
    assert record["annotationsNeedReview"] is True


def test_reconcile_invents_nothing_on_a_record_with_no_queue():
    record = record_with_words("தமிழ் சொல்")
    before = json.loads(json.dumps(record))

    pipeline.reconcile_review_queue(record)

    assert record == before, "no queue means no flag and no touched word"
    assert "annotationsNeedReview" not in record


def test_reconcile_drops_at_most_one_annotation_per_matching_word():
    # Two parked copies of the same form, one annotated word: only one can be
    # absorbed, so the other stays queued rather than silently disappearing.
    record = record_with_words("தமிழ் சொல்")
    record["lines"][0]["words"][1].update(root="root:சொல்", gloss="gloss:சொல்")
    record["etymologyStale"] = [
        {"form": "சொல்", "root": "first", "urichol": None, "etymology": None, "gloss": None},
        {"form": "சொல்", "root": "second", "urichol": None, "etymology": None, "gloss": None},
    ]

    pipeline.reconcile_review_queue(record)

    assert len(record["etymologyStale"]) == 1
    assert record["lines"][0]["words"][1]["root"] == "root:சொல்"


def test_merge_matches_repeated_words_in_order():
    existing = record_with_words("சொல் சொல்")
    existing["lines"][0]["words"][0]["gloss"] = "first"
    existing["lines"][0]["words"][1]["gloss"] = "second"
    existing["etymologyMeta"] = {"provider": "openrouter", "runId": "r1"}

    record = record_with_words("சொல் சொல் சொல்")
    merged = pipeline.merge_generated_fields(record, json.loads(json.dumps(existing)))

    assert [word["gloss"] for word in flat(merged)] == ["first", "second", None]
    assert "etymologyStale" not in merged


def test_merge_keeps_fully_different_text_in_the_side_field():
    existing = annotate_words(record_with_words("பழைய சொல்"))
    record = record_with_words("முற்றிலும் வேறு")

    merged = pipeline.merge_generated_fields(record, json.loads(json.dumps(existing)))

    assert all(word["root"] is None for word in flat(merged))
    assert [entry["form"] for entry in merged["etymologyStale"]] == ["பழைய", "சொல்"]
    assert merged["annotationsNeedReview"] is True


def test_merge_keeps_the_side_field_and_flag_on_a_repeat_run():
    # Run 1 preserved an annotation out of place. Run 2 sees the run-1 output as
    # `existing`; the side field is on disk and nothing in raw/ can rebuild it.
    existing = annotate_words(record_with_words("தமிழ் சொல்"))
    first = pipeline.merge_generated_fields(
        record_with_words("தமிழ்"), json.loads(json.dumps(existing))
    )

    second = pipeline.merge_generated_fields(
        record_with_words("தமிழ்"), json.loads(json.dumps(first))
    )

    assert second["etymologyStale"] == first["etymologyStale"]
    assert second["annotationsNeedReview"] is True
    assert second["etymologyMeta"]["stale"] is True


def test_merge_keeps_annotations_when_a_word_is_inserted_mid_verse():
    # Positional merging cannot survive an insertion — the whole point of #176 is
    # that the old answer (throw the verse's annotations away) destroyed data.
    existing = pipeline.normalize_record(raw_record(sangam="தமிழ் சொல்"), POEM)
    existing = json.loads(json.dumps(existing))
    existing["etymologyMeta"] = {"provider": "openrouter", "runId": "r1"}
    existing["lines"][0]["words"][0]["root"] = "தமிழ்-root"
    existing["lines"][0]["words"][1]["root"] = "சொல்-root"

    new_raw = raw_record(sangam="தமிழ் புதிய சொல்")
    new_record = pipeline.normalize_record(new_raw, POEM)

    merged = pipeline.merge_generated_fields(new_record, existing)
    assert [w["root"] for w in merged["lines"][0]["words"]] == [
        "தமிழ்-root", None, "சொல்-root"
    ]
    assert merged["etymologyMeta"]["runId"] == "r1"
    assert "etymologyStale" not in merged  # every old word found its match


# --------------------------------------------------------------------------- #
# normalize_poem — end to end, on a throwaway corpus
# --------------------------------------------------------------------------- #


@pytest.fixture
def corpus(tmp_path, monkeypatch):
    texts = tmp_path / "data" / "texts"
    (texts / "mullaippattu" / "raw").mkdir(parents=True)
    monkeypatch.setattr(pipeline, "DATA_BASE", texts)
    return texts


def write_raw(texts, number, **fields):
    raw = raw_record(number)
    raw.update(fields)
    path = texts / "mullaippattu" / "raw" / f"{number:04d}.json"
    path.write_text(json.dumps(raw, ensure_ascii=False), encoding="utf-8")


def test_renormalize_preserves_english_and_etymology_on_disk(corpus):
    write_raw(corpus, 1)
    pipeline.normalize_poem(POEM)

    norm_path = corpus / "mullaippattu" / "normalized" / "mullaippattu_01.json"
    record = json.loads(norm_path.read_text(encoding="utf-8"))
    record["english"] = "A draft translation."
    record["englishMeta"] = {"provider": "openrouter", "runId": "r1"}
    record["etymologyMeta"] = {"provider": "openrouter", "runId": "r1"}
    record["lines"][0]["words"][0]["root"] = "root-form"
    norm_path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")

    # Re-run the normalizer against the same raw/ input.
    pipeline.normalize_poem(POEM)

    result = json.loads(norm_path.read_text(encoding="utf-8"))
    assert result["english"] == "A draft translation."
    assert result["englishMeta"]["runId"] == "r1"
    assert result["lines"][0]["words"][0]["root"] == "root-form"

    combined = json.loads((corpus / "mullaippattu" / "mullaippattu.json").read_text(encoding="utf-8"))
    assert combined[0]["english"] == "A draft translation."


def test_datapackage_declares_the_annotation_review_fields():
    records = [pipeline.normalize_record(raw_section(), PADDU)]
    schema = pipeline.build_datapackage(PADDU, records)["resources"][0]["schema"]
    fields = [field["name"] for field in schema["fields"]]

    assert "etymologyStale" in fields
    assert "annotationsNeedReview" in fields


def test_renormalize_keeps_the_poet_on_every_10paddu_record(corpus):
    # Replays the #175 dry run: 18 idyll sections, a poet added to the data by
    # #96, then one re-normalize from raw/ — which carries no poet at all.
    for number in range(1, 19):
        write_raw(corpus, number, **raw_section(number))

    pipeline.normalize_poem(PADDU)
    norm_dir = corpus / "mullaippattu" / "normalized"
    for number in range(1, 19):
        path = norm_dir / f"mullaippattu_{number:02d}.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        assert "poet" not in record  # raw/ has none, so the first pass has none
        record["poet"] = "நப்பூதனார்"
        path.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")

    pipeline.normalize_poem(PADDU)

    combined = json.loads(
        (corpus / "mullaippattu" / "mullaippattu.json").read_text(encoding="utf-8")
    )
    assert len(combined) == 18
    assert [record.get("poet") for record in combined] == ["நப்பூதனார்"] * 18


# --------------------------------------------------------------------------- #
# Replay of #176 on the four records that lost every annotation
# --------------------------------------------------------------------------- #

# What the source text gained upstream: a trailing line, and (in _15) a
# rewritten first line. Either alone makes the word list differ, which is the
# condition that used to discard the whole verse's annotations.
UPSTREAM_LINE = "........................... காணாள், துயர் உழந்து,"
ISSUE_176 = ("mullaippattu_11", "mullaippattu_14", "mullaippattu_15", "mullaippattu_16")


def test_replay_issue_176_keeps_the_annotation_totals(tmp_path, monkeypatch):
    real_texts = pipeline.DATA_BASE
    stored = {
        record["id"]: record
        for record in json.loads(
            (real_texts / "mullaippattu" / "mullaippattu.json").read_text(encoding="utf-8")
        )
    }

    def counts(record: dict) -> dict[str, int]:
        return {field: annotated_count(record, field) for field in ("etymology", "root", "gloss")}

    before = {rid: counts(stored[rid]) for rid in ISSUE_176}
    # The numbers measured in #176 before the loss.
    assert before == {
        "mullaippattu_11": {"etymology": 20, "root": 9, "gloss": 20},
        "mullaippattu_14": {"etymology": 17, "root": 7, "gloss": 17},
        "mullaippattu_15": {"etymology": 41, "root": 28, "gloss": 41},
        "mullaippattu_16": {"etymology": 14, "root": 10, "gloss": 15},
    }

    texts = tmp_path / "texts"
    raw_dir = texts / "mullaippattu" / "raw"
    norm_dir = texts / "mullaippattu" / "normalized"
    raw_dir.mkdir(parents=True)
    norm_dir.mkdir(parents=True)

    for rid in ISSUE_176:
        record = stored[rid]
        (norm_dir / f"{rid}.json").write_text(
            json.dumps(record, ensure_ascii=False), encoding="utf-8"
        )
        lines = record["sangamTamil"].split("\n") + [UPSTREAM_LINE]
        if rid == "mullaippattu_15":
            # The upstream rewrite of line 1. That line is the only one in this
            # verse without annotations, so nothing annotated has to be parked.
            lines[0] = UPSTREAM_LINE
        if rid == "mullaippattu_16":
            # Here the real rewrite also landed on an unannotated line, so one
            # annotated line is replaced instead: this is the unmatched branch
            # running on real annotations.
            index = next(
                position
                for position, line in enumerate(record["lines"])
                if any(word.get("gloss") for word in line["words"])
            )
            lines[index] = "புதிய வரி"
        raw = {
            "id": rid,
            "poem": "mullaippattu",
            "sectionNumber": record["sectionNumber"],
            "title": record["title"],
            "lineStart": record["lineStart"],
            "lineEnd": record["lineEnd"],
            "tinai": record["tinai"],
            "sangamTamil": "\n".join(lines),
            "urai": record["urai"],
            "source": record["source"],
            "verified": record["verified"],
        }
        (raw_dir / f"section_{record['sectionNumber']:02d}.json").write_text(
            json.dumps(raw, ensure_ascii=False), encoding="utf-8"
        )

    monkeypatch.setattr(pipeline, "DATA_BASE", texts)
    pipeline.normalize_poem(PADDU)

    combined = {
        record["id"]: record
        for record in json.loads(
            (texts / "mullaippattu" / "mullaippattu.json").read_text(encoding="utf-8")
        )
    }

    for rid in ISSUE_176:
        record = combined[rid]
        stale = record.get("etymologyStale") or []
        for field in ("etymology", "root", "gloss"):
            kept = annotated_count(record, field) + sum(1 for entry in stale if entry.get(field))
            assert kept == before[rid][field], f"{rid}: {field} {before[rid][field]} -> {kept}"
        # The provenance survives too, marked as predating this text.
        assert record["etymologyMeta"]["stale"] is True

    # _15's rewrite hit its one unannotated line, so everything still matched.
    assert "etymologyStale" not in combined["mullaippattu_15"]

    # _16's replaced line carried annotations: they are parked, not erased.
    sixteen = combined["mullaippattu_16"]
    assert sixteen["annotationsNeedReview"] is True
    assert [entry["form"] for entry in sixteen["etymologyStale"]]
    assert all(entry["gloss"] for entry in sixteen["etymologyStale"])
    assert sixteen.get("needs_review") in (None, False)


# --------------------------------------------------------------------------- #
# The parked side field is reconciled, not accumulated (#176 review)
# --------------------------------------------------------------------------- #


def parked(form: str, **fields) -> dict:
    entry = {"form": form, "root": None, "urichol": None, "etymology": None, "gloss": None}
    entry.update(fields)
    return entry


def test_merge_re_attaches_a_parked_annotation_when_the_word_returns():
    # A word that comes back to the verse must re-absorb the annotation parked
    # for it. Keeping the side copy as well would carry the same annotation
    # twice and leave the flag set forever.
    existing = record_with_words("தமிழ் சொல்")
    existing["etymologyMeta"] = {"provider": "openrouter", "runId": "r1", "stale": True}
    existing["etymologyStale"] = [parked("சொல்", gloss="gloss:old", root="root:old")]
    existing["annotationsNeedReview"] = True

    merged = pipeline.merge_generated_fields(
        record_with_words("தமிழ் சொல்"), json.loads(json.dumps(existing))
    )

    assert [word["gloss"] for word in flat(merged)] == [None, "gloss:old"]
    assert merged["lines"][0]["words"][1]["root"] == "root:old"
    assert "etymologyStale" not in merged
    assert "annotationsNeedReview" not in merged


def test_merge_does_not_duplicate_an_annotation_re_run_in_place():
    # A human or a fresh AI run annotated the word again while the old copy sat
    # in the side field: the fresh annotation wins, the parked copy only fills
    # the fields it lacks, and nothing is left parked.
    existing = record_with_words("தமிழ் சொல்")
    existing["lines"][0]["words"][1]["gloss"] = "gloss:new"
    existing["etymologyMeta"] = {"provider": "openrouter", "runId": "r2"}
    existing["etymologyStale"] = [parked("சொல்", gloss="gloss:old", root="root:old")]
    existing["annotationsNeedReview"] = True

    merged = pipeline.merge_generated_fields(
        record_with_words("தமிழ் சொல்"), json.loads(json.dumps(existing))
    )

    words = flat(merged)
    assert len(words) == 2  # no extra word, no duplicate entry
    assert words[1]["gloss"] == "gloss:new"  # the re-run wins
    assert words[1]["root"] == "root:old"  # nothing the parked copy held is lost
    assert "etymologyStale" not in merged
    assert "annotationsNeedReview" not in merged


def test_merge_keeps_unreconciled_parked_entries_and_the_flag():
    # Nothing matched and the word is still gone: the side field and the flag
    # survive, and the merged record is stable on a second run.
    existing = record_with_words("தமிழ் சொல்")
    existing["etymologyMeta"] = {"provider": "openrouter", "runId": "r1", "stale": True}
    existing["etymologyStale"] = [parked("சொல்", gloss="gloss:old")]
    existing["annotationsNeedReview"] = True

    once = pipeline.merge_generated_fields(
        record_with_words("தமிழ் வரி"), json.loads(json.dumps(existing))
    )
    twice = pipeline.merge_generated_fields(
        record_with_words("தமிழ் வரி"), json.loads(json.dumps(once))
    )

    assert [entry["form"] for entry in once["etymologyStale"]] == ["சொல்"]
    assert once["annotationsNeedReview"] is True
    assert twice["etymologyStale"] == once["etymologyStale"]  # no pile-up
    assert twice["annotationsNeedReview"] is True


def test_annotation_counts_do_not_inflate_across_park_restore_and_rerun(corpus):
    # The review's simulation, end to end: park an annotation, put the word back,
    # re-run the normalizer. The fingerprint must return to where it started
    # instead of counting one more copy per cycle.
    write_raw(corpus, 1, sangamTamil="ஒன்று இரண்டு")
    pipeline.normalize_poem(POEM)
    norm = corpus / "mullaippattu" / "normalized" / "mullaippattu_01.json"
    record = json.loads(norm.read_text(encoding="utf-8"))
    record["lines"][0]["words"][0]["gloss"] = "g1"
    record["lines"][0]["words"][1]["gloss"] = "g2"
    record["etymologyMeta"] = {"provider": "openrouter", "runId": "r1"}
    norm.write_text(json.dumps(record, ensure_ascii=False), encoding="utf-8")
    pipeline.normalize_poem(POEM)  # carries the annotations into the combined file

    def gloss_count() -> int:
        built = corpus_manifest.build_manifest(corpus, corpus)
        return built["annotationsPerPoem"]["mullaippattu"]["gloss"]

    assert gloss_count() == 2

    write_raw(corpus, 1, sangamTamil="ஒன்று மூன்று")  # இரண்டு is gone: parked
    pipeline.normalize_poem(POEM)
    assert gloss_count() == 2  # still on disk, out of place

    write_raw(corpus, 1, sangamTamil="ஒன்று இரண்டு")  # the word comes back
    pipeline.normalize_poem(POEM)
    assert gloss_count() == 2  # re-attached, not copied

    pipeline.normalize_poem(POEM)  # and a plain re-run
    assert gloss_count() == 2

    combined = json.loads(
        (corpus / "mullaippattu" / "mullaippattu.json").read_text(encoding="utf-8")
    )
    assert [word["gloss"] for word in flat(combined[0])] == ["g1", "g2"]
    assert "etymologyStale" not in combined[0]
    assert "annotationsNeedReview" not in combined[0]


# --------------------------------------------------------------------------- #
# Section line ranges after a source text change (#180)
# --------------------------------------------------------------------------- #


def section(number, lines, line_start, *, verified=False):
    return {
        "id": f"mullaippattu_{number:02d}",
        "poem": "mullaippattu",
        "sectionNumber": number,
        "title": f"section {number}",
        "lineStart": line_start,
        "lineEnd": line_start + len(lines) - 1,
        "sangamTamil": "\n".join(lines),
        "verified": verified,
        "lines": [{"lineNumber": i + 1, "text": t, "words": []} for i, t in enumerate(lines)],
    }


def assert_contiguous(records):
    """The invariant validate_corpus.check_section_continuity enforces."""
    report = vc.Report()
    vc.check_section_continuity({"mullaippattu": records}, report)
    assert report.range_issues == {}


def test_repair_leaves_a_contiguous_poem_byte_identical():
    records = [
        section(1, ["a", "b"], 1),
        section(2, ["c", "d"], 3),
    ]
    before = json.dumps(records, ensure_ascii=False, sort_keys=True)

    changed = pipeline.repair_line_ranges(records)

    assert changed == []
    assert json.dumps(records, ensure_ascii=False, sort_keys=True) == before


def test_repair_shifts_following_sections_when_one_gains_a_line():
    """Section 1 grew from 2 to 3 lines, so section 2 no longer starts where it says."""
    records = [
        section(1, ["a", "b", "c"], 1),
        section(2, ["d", "e"], 3),   # heading still says 3; must become 4
        section(3, ["f"], 5),        # and this one must follow
    ]
    assert not all(r["lineStart"] == p["lineEnd"] + 1 for p, r in zip(records, records[1:]))

    changed = pipeline.repair_line_ranges(records)

    assert changed == ["mullaippattu_02", "mullaippattu_03"]
    assert [r["lineStart"] for r in records] == [1, 4, 6]
    assert [r["lineEnd"] for r in records] == [3, 5, 6]
    assert_contiguous(records)


def test_repair_keeps_each_sections_line_count():
    records = [section(1, ["a", "b", "c"], 1), section(2, ["d", "e", "f"], 3)]
    pipeline.repair_line_ranges(records)

    for record in records:
        span = record["lineEnd"] - record["lineStart"] + 1
        assert span == len(record["lines"])


def test_repair_refuses_to_move_a_verified_records_citation():
    """A sign-off covers a place; shifting it silently would revoke it without saying so."""
    records = [
        section(1, ["a", "b", "c"], 1),
        section(2, ["d", "e"], 3, verified=True),
    ]

    with pytest.raises(pipeline.LineRangeError) as excinfo:
        pipeline.repair_line_ranges(records)

    assert "mullaippattu_02" in str(excinfo.value)
    assert "verified" in str(excinfo.value)
    # Refusing must not half-apply: the ranges are untouched.
    assert [r["lineStart"] for r in records] == [1, 3]


def test_repair_ignores_verse_numbered_records():
    """8thokai records have no line range; the repair must not invent one."""
    records = [{"id": "kurunthokai_001", "number": 1, "lines": [{"text": "a", "words": []}]}]
    assert pipeline.repair_line_ranges(records) == []


def test_repair_skips_a_zero_line_record_instead_of_emitting_an_inverted_range():
    """A record with no lines has no range worth re-anchoring.

    Planning it from `expected` while keeping its stale `lineEnd` can emit
    `lineStart > lineEnd`; leaving it untouched hands the problem to
    validate_corpus, which reports it as a gap rather than inventing a range.
    """
    # Section 1 spans 1..9, so the next section is expected at 10. The zero-line
    # record still carries a stale range from before the text shrank (5..4), so
    # re-anchoring it to 10 while keeping `lineEnd` would emit 10..4.
    records = [
        section(1, [f"l{i}" for i in range(1, 10)], 1),
        {
            "id": "mullaippattu_02",
            "poem": "mullaippattu",
            "sectionNumber": 2,
            "lineStart": 5,
            "lineEnd": 4,
            "sangamTamil": "",
            "verified": False,
            "lines": [],
        },
        section(3, ["b"], 11),
    ]

    changed = pipeline.repair_line_ranges(records)

    assert "mullaippattu_02" not in changed
    assert (records[1]["lineStart"], records[1]["lineEnd"]) == (5, 4)
    # Nothing the repair *did* move is inverted.
    moved = [r for r in records if r["id"] in changed]
    assert all(r["lineStart"] <= r["lineEnd"] for r in moved)


# --------------------------------------------------------------------------- #
# CLI exit codes for refusals (#185 review)
# --------------------------------------------------------------------------- #


def test_line_range_error_is_a_corpus_write_error():
    """So the same `except` that catches a scrape refusal catches this one."""
    from normalizer import corpus_write

    assert issubclass(pipeline.LineRangeError, corpus_write.CorpusWriteError)


def _refusing_corpus(tmp_path):
    """A poem whose repair would move a verified record.

    Section 1's heading undercounts its span (1..2 for three lines), so section 2
    is expected at 4; section 2 still says 3..5 and carries a sign-off.
    """
    work = tmp_path / "texts" / "mullaippattu"
    (work / "raw").mkdir(parents=True)
    (work / "normalized").mkdir(parents=True)

    (work / "raw" / "section_01.json").write_text(
        json.dumps({"sectionNumber": 1, "title": "t", "lineStart": 1, "lineEnd": 2,
                    "sangamTamil": "a\nb\nc", "urai": None,
                    "source": "s", "verified": False}),
        encoding="utf-8",
    )
    (work / "raw" / "section_02.json").write_text(
        json.dumps({"sectionNumber": 2, "title": "u", "lineStart": 3, "lineEnd": 5,
                    "sangamTamil": "d\ne\nf", "urai": None,
                    "source": "s", "verified": False}),
        encoding="utf-8",
    )
    for number, start in ((1, 1), (2, 3)):
        (work / "normalized" / f"mullaippattu_0{number}.json").write_text(
            json.dumps({
                "id": f"mullaippattu_0{number}", "poem": "mullaippattu",
                "sectionNumber": number, "title": "stored",
                "lineStart": start, "lineEnd": start + 2,
                "sangamTamil": "a\nb\nc" if number == 1 else "d\ne\nf",
                "poet": "நப்பூதனார்", "verified": number == 2,
                "lines": [{"lineNumber": i + 1, "text": t, "words": []}
                          for i, t in enumerate(("a", "b", "c") if number == 1 else ("d", "e", "f"))],
            }, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return work


def test_cli_exits_2_on_a_line_range_refusal(tmp_path, monkeypatch, capsys):
    work = _refusing_corpus(tmp_path)
    monkeypatch.setattr(pipeline, "DATA_BASE", tmp_path / "texts")

    code = pipeline.main_from_cli(argparse.Namespace(poem="mullaippattu"))

    assert code == 2
    captured = capsys.readouterr()
    assert "mullaippattu_02" in (captured.out + captured.err)
    # Nothing was written for the refused poem.
    assert not (work / "mullaippattu.json").exists()


def test_the_refusal_says_the_guarantee_is_per_poem(tmp_path, monkeypatch, capsys):
    """Under --poem all, earlier poems are already on disk: do not overclaim."""
    _refusing_corpus(tmp_path)
    monkeypatch.setattr(pipeline, "DATA_BASE", tmp_path / "texts")

    pipeline.main_from_cli(argparse.Namespace(poem="mullaippattu"))

    message = capsys.readouterr().err.lower()
    assert "nothing was written for this poem" in message
    assert "poems normalized before it are already on disk" in message
    assert "per poem, not per batch" in message

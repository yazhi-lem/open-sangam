"""Contract tests for the v3 content model.

Runs in CI (.github/workflows/ci.yml, job `corpus-and-python`). Pure local
check: reads data/texts/*/normalized/*.json, no network, no writes.

    cd backend/python && pytest tests/test_model_v3.py
"""

from __future__ import annotations

import copy
import json
from collections import Counter

import pytest
from jsonschema import Draft7Validator

from normalizer import akshara
from normalizer import model_v3 as m


@pytest.fixture(scope="module")
def records():
    return [(path, rec, coll) for path, rec, coll in m._iter_records(m.DATA_TEXTS)]


@pytest.fixture(scope="module")
def sample(records):
    """A cheap but representative slice: first record per work + every 100th."""
    by_work: dict[str, tuple] = {}
    for item in records:
        by_work.setdefault(item[1]["poem"], item)
    picked = list(by_work.values()) + [item for item in records[::100]]
    seen = set()
    unique = []
    for item in picked:
        key = item[1]["id"]
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


# --------------------------------------------------------------------------- #
# Akshara spans


@pytest.mark.parametrize(
    "text,expected",
    [
        ("கொன்ற", ["கொ", "ன்", "ற"]),
        ("க்த", ["க்", "த"]),
        ("தமிழ்", ["த", "மி", "ழ்"]),
        ("ஃ", ["ஃ"]),
        ("a b", ["a", " ", "b"]),
    ],
)
def test_grapheme_clusters(text, expected):
    assert akshara.graphemes(text) == expected


def test_signal_marks_are_not_counted_as_separate_aksharas():
    # Two vowel signs after one consonant stay one cluster.
    assert akshara.grapheme_count("கொ") == 1


def test_slice_and_validate_span():
    assert akshara.slice_graphemes("கொன்ற", 0, 1) == "கொ"
    assert akshara.validate_span("கொன்ற", 0, 2) == "கொன்"
    with pytest.raises(ValueError):
        akshara.slice_graphemes("கொன்ற", 0, 99)
    with pytest.raises(ValueError):
        akshara.validate_span("கொன்ற", -1, 1)


def test_codepoint_span_may_not_start_inside_a_cluster():
    text = "கொன்ற"
    with pytest.raises(ValueError):
        akshara.validate_span(text, 1, 3, unit="codepoint")


def test_word_spans_locate_repeated_words_in_order():
    spans = akshara.word_spans("படித்து படித்து", ["படித்து", "படித்து"])
    assert spans[0][0] < spans[1][0]


# --------------------------------------------------------------------------- #
# Schemas


def test_all_schemas_are_valid_draft7():
    for path in (m.DOCUMENT_SCHEMA, m.ANNOTATION_SCHEMA, m.V2_SCHEMA):
        Draft7Validator.check_schema(json.loads(path.read_text("utf-8")))


def test_annotation_schema_ref_resolves_to_an_object():
    validator = m.annotation_validator()
    ann = {
        "id": "x:1",
        "target": {"document": "kurunthokai_001", "kind": "word", "lineNumber": 1, "wordIndex": 0},
        "type": "gloss",
        "lang": "en",
        "script": "Latn",
        "value": "red field",
        "status": "draft",
        "author": {"kind": "machine", "id": "run-1"},
    }
    assert list(validator.iter_errors(ann)) == []


# --------------------------------------------------------------------------- #
# Migration and round-trip


def test_corpus_is_not_empty(records):
    assert len(records) > 5000


def test_every_record_round_trips_through_v3(records):
    """Every non-null v2 value survives v2 -> v3 -> v2."""
    problems = []
    for path, record, collection in records:
        doc = m.migrate_record(record, collection)
        projected = m.project_record(doc)
        for diff in m._equal_semantics(record, projected):
            problems.append(f"{record['id']}: {diff}")
    assert problems == [], "\n".join(problems[:20])


def test_word_glosses_migrate_to_annotations_and_back():
    record = {
        "id": "kurunthokai_001",
        "poem": "kurunthokai",
        "number": 1,
        "tinai": "kurinji",
        "sangamTamil": "செங்களம்",
        "urai": None,
        "english": None,
        "lines": [
            {
                "lineNumber": 1,
                "text": "செங்களம்",
                "words": [
                    {
                        "form": "செங்களம்",
                        "root": "செம் + களம்",
                        "urichol": "பெயர்",
                        "etymology": "செம்மை + களம்",
                        "gloss": "red battlefield",
                    }
                ],
            }
        ],
        "culturalNotes": [],
        "audioUrl": None,
        "source": "http://example.test/",
        "verified": True,
    }
    doc = m.migrate_record(record)
    types = Counter(ann["type"] for ann in doc["annotations"])
    assert types == {"root": 1, "urichol": 1, "etymology": 1, "gloss": 1}
    for ann in doc["annotations"]:
        assert ann["status"] == "approved"
        assert ann["target"]["kind"] == "word"
        assert ann["type"] != "gloss" or ann["lang"] == "en"
    assert m.project_record(doc)["lines"] == record["lines"]


def test_word_span_offsets_are_grapheme_safe():
    record = {
        "id": "kurunthokai_002",
        "poem": "kurunthokai",
        "number": 2,
        "tinai": "kurinji",
        "sangamTamil": "கொன்ற படர்",
        "urai": None,
        "english": None,
        "lines": [
            {
                "lineNumber": 1,
                "text": "கொன்ற படர்",
                "words": [{"form": "கொன்ற"}, {"form": "படர்"}],
            }
        ],
        "culturalNotes": [],
        "audioUrl": None,
        "source": "http://example.test/",
        "verified": False,
    }
    line = m.migrate_record(record)["text"]["original"]["lines"][0]
    assert [(w["start"], w["end"]) for w in line["words"]] == [(0, 3), (4, 7)]
    assert akshara.validate_span(line["value"], 0, 3) == "கொன்ற"


def test_machine_drafts_keep_provenance_and_are_not_approved(records):
    for _, record, _ in records:
        if not record.get("englishMeta"):
            continue
        doc = m.migrate_record(record)
        english = next(layer for layer in doc["text"]["layers"] if layer["id"] == "english")
        assert english["status"] == ("approved" if record["verified"] else "draft")
        assert english["provenance"]["model"] == record["englishMeta"]["model"]
        return
    pytest.skip("no machine-translated record in the sample")


def test_section_keeps_line_range_and_verse_keeps_number(records):
    for _, record, _ in records:
        doc = m.migrate_record(record)
        if "sectionNumber" in record:
            assert doc["kind"] == "section"
            assert doc["ordinal"]["lineStart"] == record["lineStart"]
            assert doc["ordinal"]["lineEnd"] == record["lineEnd"]
        else:
            assert doc["kind"] == "verse"
            assert doc["ordinal"]["number"] == record["number"]
        return


# --------------------------------------------------------------------------- #
# Schema conformance on a representative sample


def test_sample_documents_validate_against_v3(sample):
    validator = m.document_validator()
    problems = []
    for path, record, collection in sample:
        doc = m.migrate_record(record, collection)
        for err in validator.iter_errors(doc):
            where = "/".join(str(p) for p in err.absolute_path) or "<doc>"
            problems.append(f"{record['id']}: {where}: {err.message[:160]}")
    assert problems == [], "\n".join(problems[:20])


def test_sample_annotations_validate(sample):
    validator = m.annotation_validator()
    problems = []
    for _, record, collection in sample:
        for ann in m.migrate_record(record, collection)["annotations"]:
            for err in validator.iter_errors(ann):
                problems.append(f"{record['id']} {ann['id']}: {err.message[:160]}")
    assert problems == [], "\n".join(problems[:20])


def test_sample_projects_back_as_valid_v2(sample):
    validator = m.v2_validator()
    problems = []
    for _, record, collection in sample:
        projected = m.project_record(m.migrate_record(record, collection))
        for err in validator.iter_errors(projected):
            where = "/".join(str(p) for p in err.absolute_path) or "<rec>"
            problems.append(f"{record['id']}: {where}: {err.message[:160]}")
    assert problems == [], "\n".join(problems[:20])


def test_unknown_annotation_type_is_rejected():
    validator = m.annotation_validator()
    ann = {
        "id": "x:1",
        "target": {"document": "kurunthokai_001", "kind": "document"},
        "type": "typo",
        "lang": "en",
        "script": "Latn",
        "value": "x",
        "status": "draft",
        "author": {"kind": "human"},
    }
    assert list(validator.iter_errors(ann))


def test_annotation_value_cannot_be_null():
    validator = m.annotation_validator()
    ann = {
        "id": "x:1",
        "target": {"document": "kurunthokai_001", "kind": "document"},
        "type": "gloss",
        "lang": "en",
        "script": "Latn",
        "value": None,
        "status": "draft",
        "author": {"kind": "human"},
    }
    assert list(validator.iter_errors(ann))

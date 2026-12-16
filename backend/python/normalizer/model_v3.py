"""
model_v3.py
-----------
The v3 content model: one canonical shape for every unit of original or
derived language content in the Yazhi corpus, plus the lossless bridge from
the v2 poetry record and back.

Design rules
------------
* A document is `document -> text (original + layers) -> annotations`.
* Every human-language string carries `lang` and `script`.
* Every editable string is an annotation with `status`, `author`, `reviewer`
  and provenance, so word glosses, translations and cultural notes share one
  review pipeline.
* Nothing is deleted. Prior values live in `revisions[]`; generation runs live
  in `provenance.runs[]`.
* Spans are grapheme-cluster offsets (see `akshara.py`), never bytes.

The v2 `verse_schema.json` record is a *projection* of a v3 document, so the
static reader and every existing pipeline keep working while the corpus moves
to v3.

Usage
-----
    python -m normalizer.model_v3 --check      # migrate all + project back
    python -m normalizer.model_v3 --write DIR  # emit v3 documents
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft7Validator, RefResolver

from .akshara import word_spans

SCHEMA_DIR = Path(__file__).resolve().parents[3] / "data" / "schema"
DOCUMENT_SCHEMA = SCHEMA_DIR / "document_schema.json"
ANNOTATION_SCHEMA = SCHEMA_DIR / "annotation_schema.json"
V2_SCHEMA = SCHEMA_DIR / "verse_schema.json"
DATA_TEXTS = Path(__file__).resolve().parents[3] / "data" / "texts"

SCHEMA_VERSION = "3.0.0"
DEFAULT_RIGHTS = "CC BY-SA 4.0"

# v2 field -> (layer id, role, lang, script)
LAYER_SPECS = {
    "urai": ("urai", "modern-prose", "ta", "Taml"),
    "yazhi_urai": ("yazhi_urai", "paraphrase", "ta", "Taml"),
    "english": ("english", "translation", "en", "Latn"),
    "transliteration": ("transliteration", "transliteration", "ta", "Latn"),
}
LAYER_IDS = {spec[0] for spec in LAYER_SPECS.values()}

# v2 word field -> (annotation type, lang, script)
WORD_SPECS = {
    "root": ("root", "ta", "Taml"),
    "urichol": ("urichol", "ta", "Taml"),
    "etymology": ("etymology", "ta", "Taml"),
    "gloss": ("gloss", "en", "Latn"),
}
WORD_FIELDS = tuple(WORD_SPECS)

# v2 *Meta field -> provenance.runs[].target
META_SPECS = {
    "uraiMeta": "urai",
    "yazhi_uraiMeta": "yazhi_urai",
    "englishMeta": "english",
    "transliterationMeta": "transliteration",
    "poeticsMeta": "poetics",
    "etymologyMeta": "etymology",
    "notesMeta": "culturalNotes",
}


# --------------------------------------------------------------------------- #
# Schema loading


def _resolver() -> RefResolver:
    store = {
        DOCUMENT_SCHEMA.as_uri(): json.loads(DOCUMENT_SCHEMA.read_text("utf-8")),
        ANNOTATION_SCHEMA.as_uri(): json.loads(ANNOTATION_SCHEMA.read_text("utf-8")),
        V2_SCHEMA.as_uri(): json.loads(V2_SCHEMA.read_text("utf-8")),
    }
    return RefResolver(base_uri=SCHEMA_DIR.as_uri() + "/", referrer={}, store=store)


def document_validator() -> Draft7Validator:
    schema = json.loads(DOCUMENT_SCHEMA.read_text("utf-8"))
    return Draft7Validator(schema, resolver=_resolver())


def annotation_validator() -> Draft7Validator:
    schema = json.loads(ANNOTATION_SCHEMA.read_text("utf-8"))
    return Draft7Validator(schema, resolver=_resolver())


def v2_validator() -> Draft7Validator:
    schema = json.loads(V2_SCHEMA.read_text("utf-8"))
    return Draft7Validator(schema, resolver=_resolver())


# --------------------------------------------------------------------------- #
# v2 -> v3


def _run_from_meta(meta: dict[str, Any] | None, target: str) -> dict[str, Any] | None:
    if not meta:
        return None
    run = {"target": target}
    for key in ("provider", "model", "promptVersion", "generatedAt", "runId"):
        if meta.get(key) is not None:
            run[key] = meta[key]
    if meta.get("wordsAnnotated") is not None:
        run["unitsAnnotated"] = meta["wordsAnnotated"]
    return run


def _author_for(meta: dict[str, Any] | None) -> dict[str, Any]:
    if meta:
        return {"kind": "machine", "id": meta.get("runId") or meta.get("model", "machine")}
    return {"kind": "import", "id": "source"}


def _status(record: dict[str, Any]) -> str:
    return "approved" if record.get("verified") else "draft"


def _provenance_from_meta(meta: dict[str, Any] | None) -> dict[str, Any] | None:
    if not meta:
        return None
    prov: dict[str, Any] = {"kind": "machine"}
    for key in ("provider", "model", "promptVersion", "generatedAt", "runId"):
        if meta.get(key) is not None:
            prov[key] = meta[key]
    return prov


def _word_annotations(record: dict[str, Any], record_id: str) -> list[dict[str, Any]]:
    status = _status(record)
    ety_meta = record.get("etymologyMeta")
    out: list[dict[str, Any]] = []
    for line in record.get("lines") or []:
        line_no = line.get("lineNumber")
        for word_index, word in enumerate(line.get("words") or []):
            for field, (atype, lang, script) in WORD_SPECS.items():
                value = word.get(field)
                if not value:
                    continue
                meta = ety_meta if field in ("root", "urichol", "etymology", "gloss") else None
                out.append(
                    {
                        "id": f"{record_id}:L{line_no}:W{word_index}:{field}",
                        "target": {
                            "document": record_id,
                            "kind": "word",
                            "lineNumber": line_no,
                            "wordIndex": word_index,
                        },
                        "type": atype,
                        "lang": lang,
                        "script": script,
                        "value": value,
                        "status": status,
                        "author": _author_for(meta),
                        "reviewer": None,
                        "provenance": _provenance_from_meta(meta),
                        "revisions": [],
                    }
                )
    return out


def _note_annotations(record: dict[str, Any], record_id: str) -> list[dict[str, Any]]:
    status = _status(record)
    meta = record.get("notesMeta")
    out: list[dict[str, Any]] = []
    for index, note in enumerate(record.get("culturalNotes") or []):
        attributes: dict[str, Any] = {}
        for key in ("title", "category", "sourceVerse", "references"):
            if note.get(key) is not None:
                attributes[key] = note[key]
        out.append(
            {
                "id": f"{record_id}:note{index}",
                "target": {"document": record_id, "kind": "document"},
                "type": "cultural-note",
                "lang": "mul",
                "script": "Taml",
                "value": note.get("description", ""),
                "status": status,
                "author": _author_for(meta),
                "reviewer": None,
                "provenance": _provenance_from_meta(meta),
                "attributes": attributes,
                "revisions": [],
            }
        )
    return out


def _poetics_annotation(record: dict[str, Any], record_id: str) -> list[dict[str, Any]]:
    value = record.get("poetics")
    if not value:
        return []
    meta = record.get("poeticsMeta")
    return [
        {
            "id": f"{record_id}:poetics",
            "target": {"document": record_id, "kind": "document"},
            "type": "poetics",
            "lang": "ta",
            "script": "Taml",
            "value": value,
            "status": _status(record),
            "author": _author_for(meta),
            "reviewer": None,
            "provenance": _provenance_from_meta(meta),
            "revisions": [],
        }
    ]


def migrate_record(
    record: dict[str, Any], collection: str | None = None
) -> dict[str, Any]:
    """Convert one v2 poetry record into a v3 document."""
    record_id = record["id"]
    kind = "section" if "sectionNumber" in record else "verse"

    ordinal: dict[str, Any] = {}
    if kind == "section":
        ordinal = {
            "sectionNumber": record["sectionNumber"],
            "lineStart": record["lineStart"],
            "lineEnd": record["lineEnd"],
        }
    else:
        ordinal = {"number": record["number"]}

    work: dict[str, Any] = {"id": record["poem"]}
    if collection:
        work["collection"] = collection

    meta: dict[str, Any] = {"tinai": record.get("tinai", "unknown")}
    for key in ("title", "heading", "poet"):
        if key in record:
            meta[key] = record[key]

    lines: list[dict[str, Any]] = []
    for line in record.get("lines") or []:
        text = line.get("text", "")
        forms = [word.get("form", "") for word in line.get("words") or []]
        spans = word_spans(text, forms)
        words = [
            {"form": form, "start": start, "end": end}
            for form, (start, end) in zip(forms, spans)
            if form
        ]
        lines.append({"lineNumber": line["lineNumber"], "value": text, "words": words})

    original = {
        "id": "original",
        "role": "original",
        "lang": "ta",
        "script": "Taml",
        "variant": "sangam",
        "value": record.get("sangamTamil", ""),
        "status": _status(record),
        "provenance": None,
        "lines": lines,
    }

    layers: list[dict[str, Any]] = []
    for field, (layer_id, role, lang, script) in LAYER_SPECS.items():
        value = record.get(field)
        if value is None:
            continue
        meta_key = "{}Meta".format(field)
        layers.append(
            {
                "id": layer_id,
                "role": role,
                "lang": lang,
                "script": script,
                "value": value,
                "status": _status(record),
                "provenance": _provenance_from_meta(record.get(meta_key)),
                "revisions": [],
            }
        )

    runs = [
        run
        for meta_field, target in META_SPECS.items()
        if (run := _run_from_meta(record.get(meta_field), target))
    ]

    annotations = (
        _word_annotations(record, record_id)
        + _note_annotations(record, record_id)
        + _poetics_annotation(record, record_id)
    )

    doc: dict[str, Any] = {
        "schemaVersion": SCHEMA_VERSION,
        "id": record_id,
        "kind": kind,
        "work": work,
        "ordinal": ordinal,
        "meta": meta,
        "text": {"original": original, "layers": layers},
        "annotations": annotations,
        "audio": {"url": record.get("audioUrl")},
        "provenance": {
            "source": record.get("source", ""),
            "rights": DEFAULT_RIGHTS,
            "verified": bool(record.get("verified", False)),
            "runs": runs,
        },
    }
    return doc


# --------------------------------------------------------------------------- #
# v3 -> v2


def _meta_from_run(run: dict[str, Any] | None) -> dict[str, Any] | None:
    if not run:
        return None
    meta = {}
    for key in ("provider", "model", "promptVersion", "generatedAt", "runId"):
        if run.get(key) is not None:
            meta[key] = run[key]
    if run.get("unitsAnnotated") is not None:
        meta["wordsAnnotated"] = run["unitsAnnotated"]
    return meta


def project_record(doc: dict[str, Any]) -> dict[str, Any]:
    """Project a v3 document back to the v2 poetry record the reader expects."""
    doc_id = doc["id"]
    work_id = doc["work"]["id"]
    ordinal = doc.get("ordinal") or {}
    meta = doc.get("meta") or {}
    original = doc["text"]["original"]
    layers = {layer["id"]: layer for layer in doc["text"].get("layers") or []}
    runs = {run["target"]: run for run in doc["provenance"].get("runs") or []}

    # Rebuild word fields from word annotations.
    word_values: dict[tuple[int, int], dict[str, str]] = {}
    notes: list[dict[str, Any]] = []
    poetics = None
    for ann in doc.get("annotations") or []:
        target = ann.get("target") or {}
        if ann.get("type") in WORD_FIELDS and target.get("kind") == "word":
            key = (target["lineNumber"], target["wordIndex"])
            word_values.setdefault(key, {})[ann["type"]] = ann["value"]
        elif ann.get("type") == "cultural-note":
            attrs = ann.get("attributes") or {}
            note = {
                "title": attrs.get("title", ""),
                "category": attrs.get("category", ""),
                "description": ann.get("value", ""),
                "sourceVerse": attrs.get("sourceVerse"),
                "references": attrs.get("references") or [],
            }
            notes.append(note)
        elif ann.get("type") == "poetics":
            poetics = ann.get("value")

    lines = []
    for line in original.get("lines") or []:
        line_no = line["lineNumber"]
        words = []
        for index, word in enumerate(line.get("words") or []):
            values = word_values.get((line_no, index), {})
            words.append(
                {
                    "form": word["form"],
                    "root": values.get("root"),
                    "urichol": values.get("urichol"),
                    "etymology": values.get("etymology"),
                    "gloss": values.get("gloss"),
                }
            )
        lines.append({"lineNumber": line_no, "text": line.get("value", ""), "words": words})

    record: dict[str, Any] = {
        "id": doc_id,
        "poem": work_id,
        "tinai": meta.get("tinai", "unknown"),
        "sangamTamil": original.get("value", ""),
        "urai": (layers.get("urai") or {}).get("value"),
        "english": (layers.get("english") or {}).get("value"),
        "lines": lines,
        "culturalNotes": notes,
        "audioUrl": (doc.get("audio") or {}).get("url"),
        "source": doc["provenance"]["source"],
        "verified": bool(doc["provenance"].get("verified", False)),
    }

    if "sectionNumber" in ordinal:
        record["sectionNumber"] = ordinal["sectionNumber"]
        record["lineStart"] = ordinal["lineStart"]
        record["lineEnd"] = ordinal["lineEnd"]
    else:
        record["number"] = ordinal.get("number")

    for key in ("title", "heading", "poet"):
        if meta.get(key) is not None:
            record[key] = meta[key]

    if layers.get("yazhi_urai"):
        record["yazhi_urai"] = layers["yazhi_urai"]["value"]
    if layers.get("transliteration"):
        record["transliteration"] = layers["transliteration"]["value"]
    if poetics is not None:
        record["poetics"] = poetics

    for meta_field, target in META_SPECS.items():
        restored = _meta_from_run(runs.get(target))
        if restored:
            record[meta_field] = restored

    return record


# --------------------------------------------------------------------------- #
# CLI


def _iter_records(texts_dir: Path):
    for path in sorted(texts_dir.glob("*/normalized/*.json")):
        record = json.loads(path.read_text("utf-8"))
        collection = None
        yield path, record, collection


def _equal_semantics(original: Any, projected: Any) -> list[str]:
    """Compare v2 values, treating an absent key and null as equivalent."""
    problems = []
    for key, value in original.items():
        other = projected.get(key)
        if value is None and other is None:
            continue
        if value != other:
            problems.append(f"{key}: {value!r} != {other!r}")
    return problems


def check_corpus(texts_dir: Path = DATA_TEXTS) -> tuple[int, list[str]]:
    doc_validator = document_validator()
    ann_validator = annotation_validator()
    legacy_validator = v2_validator()
    files = 0
    problems: list[str] = []
    for path, record, collection in _iter_records(texts_dir):
        files += 1
        rel = path.relative_to(texts_dir.parent.parent)
        doc = migrate_record(record, collection)
        for err in doc_validator.iter_errors(doc):
            where = "/".join(str(p) for p in err.absolute_path) or "<doc>"
            problems.append(f"{rel}: v3 {where}: {err.message[:160]}")
        for ann in doc.get("annotations") or []:
            for err in ann_validator.iter_errors(ann):
                where = "/".join(str(p) for p in err.absolute_path) or "<ann>"
                problems.append(f"{rel}: ann {ann.get('id')} {where}: {err.message[:160]}")
        projected = project_record(doc)
        for err in legacy_validator.iter_errors(projected):
            where = "/".join(str(p) for p in err.absolute_path) or "<rec>"
            problems.append(f"{rel}: v2 {where}: {err.message[:160]}")
        for diff in _equal_semantics(record, projected):
            problems.append(f"{rel}: roundtrip {diff}")
    return files, problems


def write_corpus(out_dir: Path, texts_dir: Path = DATA_TEXTS) -> int:
    written = 0
    for path, record, collection in _iter_records(texts_dir):
        doc = migrate_record(record, collection)
        target = out_dir / record["poem"] / f"{record['id']}.json"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + "\n", "utf-8")
        written += 1
    return written


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="v2 corpus <-> v3 content model")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="migrate and project every record")
    group.add_argument("--write", metavar="DIR", help="write v3 documents under DIR")
    args = parser.parse_args(argv)

    if args.check:
        files, problems = check_corpus()
        print(f"Records checked: {files}")
        print(f"Problems:        {len(problems)}")
        for problem in problems[:50]:
            print("ERROR", problem)
        return 0 if not problems else 1

    written = write_corpus(Path(args.write))
    print(f"Wrote {written} v3 documents under {args.write}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

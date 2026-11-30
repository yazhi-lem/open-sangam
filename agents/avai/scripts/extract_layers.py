"""Draft the reader's text layers for one poem through OpenRouter.

Writes `data/texts/{poem}/extracted/{verse_id}.json` — **never** into
`normalized/`. Two reasons:

1. `normalizer/normalize_all.py` rebuilds every record from `raw/` and only
   carries forward a known list of fields; a new field written into
   `normalized/` would be silently wiped on the next re-scrape.
2. `data/schema/verse_schema.json` is closed (`additionalProperties: false`) and
   has no `poetics` field. Landing drafts in their own directory keeps the
   corpus schema honest until a Tamil reviewer signs off on a merge.

Preservation: an existing non-empty draft is kept unless `--force`, so a
re-run after a failure costs only the missing layers.

Examples (from `agents/`, ADK venv active):
  python -m avai.scripts.extract_layers --poem inna-narpathu --dry-run
  python -m avai.scripts.extract_layers --poem inna-narpathu --numbers 1-3
  python -m avai.scripts.extract_layers --poem inna-narpathu --layers urai,english
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from avai.extraction_instructions import (
    EXTRACTABLE_LAYERS,
    LAYER_SPECS,
    PROMPT_VERSION,
    build_extraction_prompt,
)
from avai.scripts.openrouter_adapter import OpenRouterAdapter, OpenRouterError, load_env

REPO_ROOT = Path(__file__).resolve().parents[3]
TAMIL_RE = re.compile(r"[\u0B80-\u0BFF]")
DEFAULT_POEM = "inna-narpathu"


def parse_numbers(spec: str, available: list[int]) -> list[int]:
    """Parse `all`, `1-10` or `1,4,9` into the numbers actually on disk."""
    if spec in ("all", "", None):
        return available
    wanted: set[int] = set()
    for chunk in str(spec).split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "-" in chunk:
            start, _, end = chunk.partition("-")
            wanted.update(range(int(start), int(end) + 1))
        else:
            wanted.add(int(chunk))
    missing = sorted(wanted - set(available))
    if missing:
        raise SystemExit(f"verse numbers not in the corpus: {missing}")
    return sorted(wanted)


def verse_number(verse: dict) -> int | None:
    value = verse.get("number") or verse.get("sectionNumber")
    return int(value) if value is not None else None


def load_records(poem: str, root: Path) -> list[dict]:
    directory = root / "data" / "texts" / poem / "normalized"
    if not directory.is_dir():
        raise SystemExit(f"no normalized records for {poem!r} at {directory}")
    records = []
    for path in sorted(directory.glob("*.json")):
        with path.open(encoding="utf-8") as handle:
            records.append(json.load(handle))
    return records


def output_path(poem: str, verse_id: str, out_dir: Path | None, root: Path) -> Path:
    base = out_dir or (root / "data" / "texts" / poem / "extracted")
    return base / f"{verse_id}.json"


def load_existing(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        with path.open(encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"  ! ignoring unreadable {path.name}: {exc}", file=sys.stderr)
        return {}


def validate_payload(layer_id: str, payload: dict) -> tuple[str, str | None]:
    """Return `(status, error)` for one model reply; status is draft|abstained."""
    if payload.get("abstain") is True:
        reason = str(payload.get("reason") or "").strip()
        if not reason:
            return "abstained", "abstained without a reason"
        return "abstained", None

    spec = LAYER_SPECS[layer_id]
    for key in spec.output_keys:
        if key not in payload:
            return "invalid", f"missing key {key!r}"

    if layer_id in ("urai", "english", "poetics"):
        value = payload[spec.output_keys[0]]
        if not isinstance(value, str) or not value.strip():
            return "invalid", f"{spec.output_keys[0]} is empty"
        if spec.tamil_output and not TAMIL_RE.search(value):
            return "invalid", f"{spec.output_keys[0]} is not Tamil"

    if layer_id == "glossary":
        words = payload["words"]
        if not isinstance(words, list) or not words:
            return "invalid", "words is empty"
        for word in words:
            if not isinstance(word, dict):
                return "invalid", "a glossary entry is not an object"
            if not str(word.get("form") or "").strip():
                return "invalid", "a glossary entry has no form"
            if not str(word.get("gloss") or "").strip():
                return "invalid", f"glossary entry {word.get('form')!r} has no gloss"

    if layer_id == "notes":
        notes = payload["culturalNotes"]
        if not isinstance(notes, list) or not notes:
            return "invalid", "culturalNotes is empty"
        for note in notes:
            if not isinstance(note, dict) or not str(note.get("description") or "").strip():
                return "invalid", "a note has no description"
            if not TAMIL_RE.search(str(note.get("description"))):
                return "invalid", "a note description is not Tamil"

    return "draft", None


def write_record(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as handle:
        json.dump(record, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    os.replace(tmp, path)


def extract_verse(
    verse: dict,
    layers: list[str],
    adapter: OpenRouterAdapter | None,
    existing: dict,
    *,
    force: bool,
    pause: float,
    verbose: bool,
    edition_note: bool = True,
) -> dict:
    """Fill the missing layers of one verse record; returns the updated record."""
    record = {
        "id": verse["id"],
        "poem": verse.get("poem"),
        "number": verse_number(verse),
        "promptVersion": PROMPT_VERSION,
        "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "layers": dict(existing.get("layers") or {}),
    }

    for layer_id in layers:
        current = record["layers"].get(layer_id)
        if current and current.get("status") in ("draft", "abstained") and not force:
            print(f"  = {verse['id']} {layer_id}: kept existing draft")
            continue

        system, user = build_extraction_prompt(
            layer_id, verse, edition_note=edition_note
        )
        if verbose:
            print(f"  · {verse['id']} {layer_id}: {len(user)} chars prompt")

        assert adapter is not None  # callers guard dry-run before this point
        try:
            payload, completion = adapter.complete_json(
                system,
                user,
                required_keys=LAYER_SPECS[layer_id].output_keys,
                max_tokens=1200 if layer_id != "glossary" else 2000,
            )
        except OpenRouterError as exc:
            print(f"  ✗ {verse['id']} {layer_id}: {exc}", file=sys.stderr)
            record["layers"][layer_id] = {
                "status": "failed",
                "error": str(exc),
                "model": adapter.model,
                "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "promptVersion": PROMPT_VERSION,
            }
            continue

        status, error = validate_payload(layer_id, payload)
        record["layers"][layer_id] = {
            "status": status,
            "model": completion.model,
            "generatedAt": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "promptVersion": PROMPT_VERSION,
            "promptTokens": completion.prompt_tokens,
            "completionTokens": completion.completion_tokens,
            "latencyMs": completion.latency_ms,
        }
        if error:
            record["layers"][layer_id]["error"] = error
        record["layers"][layer_id]["value"] = payload
        print(f"  {'✓' if not error else '!'} {verse['id']} {layer_id}: {status}"
              + (f" ({error})" if error else ""))
        if pause:
            time.sleep(pause)

    return record


def summarise(records: list[dict]) -> dict[str, int]:
    """Count layer outcomes across the records written in this run."""
    counts = {"draft": 0, "abstained": 0, "failed": 0, "invalid": 0}
    for record in records:
        for layer in (record.get("layers") or {}).values():
            status = layer.get("status")
            if status in counts:
                counts[status] += 1
    return counts


def main(argv: list[str] | None = None) -> int:
    # Tamil prompt/verse text mangles on a cp1252 Windows console otherwise.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    load_env()

    parser = argparse.ArgumentParser(
        description="Draft reader layers for one poem into data/texts/{poem}/extracted/."
    )
    parser.add_argument("--poem", default=DEFAULT_POEM, help=f"poem id (default {DEFAULT_POEM})")
    parser.add_argument(
        "--layers",
        default=",".join(EXTRACTABLE_LAYERS),
        help=f"comma-separated layers (default all: {','.join(EXTRACTABLE_LAYERS)})",
    )
    parser.add_argument("--numbers", default="all", help="all | 1-10 | 1,4,9")
    parser.add_argument("--limit", type=int, default=None, help="stop after N verses")
    parser.add_argument("--force", action="store_true", help="re-draft layers that already exist")
    parser.add_argument("--dry-run", action="store_true", help="print the plan, call nothing")
    parser.add_argument("--model", default=None, help="override SANGAM_EXTRACT_MODEL")
    parser.add_argument("--out-dir", default=None, help="override the extracted/ directory")
    parser.add_argument("--pause", type=float, default=0.0, help="seconds between calls")
    parser.add_argument("--root", default=str(REPO_ROOT), help="repository root")
    parser.add_argument(
        "--no-edition-note",
        action="store_true",
        help="omit SOURCE_EDITION_NOTE (only for reproducing the v1 prompt)",
    )
    parser.add_argument("--verbose", action="store_true")
    args = parser.parse_args(argv)

    layers = [layer.strip() for layer in args.layers.split(",") if layer.strip()]
    unknown = [layer for layer in layers if layer not in LAYER_SPECS]
    if unknown:
        parser.error(
            f"not extractable: {unknown}; choose from {list(EXTRACTABLE_LAYERS)}"
        )

    root = Path(args.root)
    records = load_records(args.poem, root)
    available = [n for n in (verse_number(r) for r in records) if n is not None]
    wanted = parse_numbers(args.numbers, available)
    selected = [r for r in records if verse_number(r) in wanted]
    if args.limit:
        selected = selected[: args.limit]
    if not selected:
        print("no verses selected", file=sys.stderr)
        return 1

    planned_calls = 0
    adapter: OpenRouterAdapter | None = None
    if not args.dry_run:
        adapter = OpenRouterAdapter(model=args.model)
        adapter.require_key()
        print(f"model: {adapter.model} · endpoint: {adapter.api_base}")

    print(
        f"poem: {args.poem} · verses: {len(selected)} · layers: {','.join(layers)}"
        f" · promptVersion: {PROMPT_VERSION}"
    )

    written: list[dict] = []
    for verse in selected:
        path = output_path(args.poem, verse["id"], Path(args.out_dir) if args.out_dir else None, root)
        existing = load_existing(path)
        existing_layers = existing.get("layers") or {}
        pending = [
            layer
            for layer in layers
            if args.force or (existing_layers.get(layer) or {}).get("status") not in ("draft", "abstained")
        ]
        planned_calls += len(pending)

        if args.dry_run:
            print(f"  → {verse['id']}: {', '.join(pending) if pending else 'nothing to do'}")
            if args.verbose and pending:
                system, user = build_extraction_prompt(
                    pending[0], verse, edition_note=not args.no_edition_note
                )
                print("---- system ----\n" + system)
                print("---- user ----\n" + user + "\n----------------")
            continue

        record = extract_verse(
            verse,
            layers,
            adapter,
            existing,
            force=args.force,
            pause=args.pause,
            verbose=args.verbose,
            edition_note=not args.no_edition_note,
        )
        write_record(path, record)
        written.append(record)

    if args.dry_run:
        print(f"dry run: {planned_calls} model call(s) would be made; nothing written")
        return 0

    counts = summarise(written)
    print(
        "done: "
        + " · ".join(f"{key} {value}" for key, value in counts.items() if value)
        + f" · files {len(written)}"
    )
    failed = counts.get("failed", 0) + counts.get("invalid", 0)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

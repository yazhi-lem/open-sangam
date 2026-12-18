"""
review_gaps.py
--------------
Counts the அவை native-review rows that are still unsigned (#214): the app copy,
the pure-Tamil lexicon, the gate reasons, the முப்பொருள் citations and the
canonical totals. The reviewer's sitting is only as measurable as this number,
and until it existed "almost everything is unsigned" was the honest answer
because nobody could say how much "almost" was.

Reads five hand-edited sources, none of them generated:

  * ``docs/avai/TAMIL_REVIEW.md`` — the worksheet. Its numbered rows are the app
    copy, and the two top-level fields ``Reviewer:`` / ``Signed:`` are the one
    signature for all of them.
  * ``data/knowledge/tani_tamil_lexicon.json`` — per-entry ``reviewed``, plus one
    ``review.native_review`` for the file.
  * ``agents/avai/reasons_ta.py`` — the rendered reason templates. There is no
    per-row field: the sign-off is a record in the PR that flips them, so the
    count is what a reviewer has to read, not what a flag can report.
  * ``data/knowledge/conventions.json`` — every source entry's
    ``source_reviewed``, which the schema only accepts together with
    ``reviewed_by`` and ``reviewed_on``.
  * ``data/knowledge/collection_facts.json`` — ``reviewStatus: reviewed`` is
    derived from evidence, so this counts the entries that carry a reviewer and
    a real date, not the ones that merely declare the word.

It reads ``reasons_ta.py`` with ``ast`` instead of importing it: importing
``avai`` pulls in the agent runtime, and a counting command that takes half a
minute is a command nobody runs before a review.

Pure local check: no network, no writes. Runnable by hand:

    cd backend/python
    python -m knowledge.review_gaps             # table + total
    python -m knowledge.review_gaps --markdown  # table for an issue or PR
    python -m knowledge.review_gaps --json      # machine-readable

Exit code is 0 whenever the audit ran: a count is not a failure, and this module
does not gate a review. A missing or unreadable source exits 2 — a surface that
quietly reports 0 pending because its file moved is the silent fallback this
repository does not allow.
"""

from __future__ import annotations

import argparse
import ast
import datetime
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator

REPO_ROOT = Path(__file__).resolve().parents[3]
WORKSHEET = REPO_ROOT / "docs" / "avai" / "TAMIL_REVIEW.md"
LEXICON = REPO_ROOT / "data" / "knowledge" / "tani_tamil_lexicon.json"
CONVENTIONS = REPO_ROOT / "data" / "knowledge" / "conventions.json"
COLLECTION_FACTS = REPO_ROOT / "data" / "knowledge" / "collection_facts.json"
REASONS = REPO_ROOT / "agents" / "avai" / "reasons_ta.py"

# A sign-off is a named person and a calendar date. "TBD" is not a date and a
# placeholder name is not a reviewer, so both are reported as unsigned.
PLACEHOLDERS = frozenset({"", "(unfilled)", "unfilled", "tbd", "todo", "pending", "n/a", "na"})


@dataclass
class Surface:
    """One review surface and how much of it is signed.

    ``rows`` is what a reviewer has to read. ``signed`` is what the file itself
    can prove. ``field`` is ``None`` when the surface has no per-row field, in
    which case ``pending`` is ``None`` too: the count is a reading load, not a
    backlog a flag can drain.
    """

    name: str
    path: Path
    rows: int
    signed: int
    field: str | None
    notes: list[str] = field(default_factory=list)

    @property
    def pending(self) -> int | None:
        return None if self.field is None else self.rows - self.signed


def _where(path: Path) -> str:
    """The path as a reviewer would type it, inside the repo or out of it."""
    try:
        return path.relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def _read_json(path: Path) -> Any:
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        raise SystemExit(f"review_gaps: missing {_where(path)}")
    except json.JSONDecodeError as error:
        raise SystemExit(f"review_gaps: {_where(path)} is not valid JSON: {error}")


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise SystemExit(f"review_gaps: missing {_where(path)}")


def _walk_source_entries(node: Any) -> Iterator[dict[str, Any]]:
    """Yield every dict that carries a ``source_reviewed`` flag."""
    if isinstance(node, dict):
        if "source_reviewed" in node:
            yield node
            return
        for value in node.values():
            yield from _walk_source_entries(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk_source_entries(value)


def _is_signed(fields: dict[str, Any]) -> bool:
    """A review record is complete only with a name and a real date."""
    name = str(fields.get("reviewed_by") or fields.get("reviewer") or "").strip()
    if name.lower() in PLACEHOLDERS:
        return False
    on = str(fields.get("reviewed_on") or fields.get("reviewedOn") or "").strip()
    try:
        datetime.date.fromisoformat(on)
    except ValueError:
        return False
    return True


def worksheet_surface() -> Surface:
    text = _read_text(WORKSHEET)
    rows = sum(1 for line in text.splitlines() if line.startswith("| ") and line[2:3].isdigit())
    fields: dict[str, str] = {}
    for line in text.splitlines():
        for key in ("Reviewer:", "Signed:"):
            if line.startswith(key):
                fields[key.rstrip(":")] = line.split(":", 1)[1].strip()
    notes: list[str] = []
    if "Reviewer" not in fields or "Signed" not in fields:
        notes.append("worksheet has no top-level `Reviewer:`/`Signed:` pair")
    reviewer = fields.get("Reviewer", "").lower()
    signed = 1 if reviewer not in PLACEHOLDERS and _is_signed({"reviewer": fields.get("Reviewer"), "reviewedOn": fields.get("Signed")}) else 0
    return Surface(
        name="app copy (worksheet)",
        path=WORKSHEET,
        rows=rows,
        signed=rows if signed else 0,
        field="Reviewer / Signed",
        notes=notes,
    )


def lexicon_surfaces() -> list[Surface]:
    data = _read_json(LEXICON)
    out = []
    for key, label in (("loans", "lexicon — loans"), ("allowed", "lexicon — allowed")):
        entries = data.get(key) or []
        signed = sum(1 for entry in entries if entry.get("reviewed") is True)
        notes = []
        if signed:
            # The file-level record lags the entries when they are signed one at
            # a time, and a stale "pending" is how a signed list still looks
            # unsigned to everything that reads the header.
            native = (data.get("review") or {}).get("native_review")
            if native != "signed":
                notes.append(f"review.native_review is {native!r} while {signed} entries are reviewed")
        out.append(
            Surface(name=label, path=LEXICON, rows=len(entries), signed=signed, field="reviewed", notes=notes)
        )
    return out


def reasons_surface() -> Surface:
    """Count the rendered reason templates; there is no per-row field to read."""
    try:
        tree = ast.parse(_read_text(REASONS))
    except SyntaxError as error:
        raise SystemExit(f"review_gaps: {_where(REASONS)} does not parse: {error}")
    blocks = {"ARAM_TEMPLATES", "PORUL_TEMPLATES", "INBAM_TEMPLATES", "EVIDENCE_STATUS_TA"}
    rows = 0
    seen: set[str] = set()
    for node in ast.walk(tree):
        targets: list[str] = []
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Dict):
            targets = [t.id for t in node.targets if isinstance(t, ast.Name)]
            value = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.value, ast.Dict):
            targets = [node.target.id] if isinstance(node.target, ast.Name) else []
            value = node.value
        else:
            continue
        for name in targets:
            if name in blocks:
                seen.add(name)
                rows += len(value.keys)
    notes = []
    if seen != blocks:
        notes.append(f"templates not found: {', '.join(sorted(blocks - seen)) or 'none'}")
    return Surface(
        name="gate reason templates",
        path=REASONS,
        rows=rows,
        signed=0,
        field=None,
        notes=notes + ["no per-row field: the sign-off is a record in the PR that flips them"],
    )


def mupporul_surface() -> Surface:
    data = _read_json(CONVENTIONS)
    entries = list(_walk_source_entries(data))
    signed = sum(1 for entry in entries if entry.get("source_reviewed") is True and _is_signed(entry))
    notes = []
    flagged = [entry for entry in entries if entry.get("source_reviewed") is True]
    if len(flagged) != signed:
        notes.append(f"{len(flagged) - signed} entries set source_reviewed without a reviewer and date")
    return Surface(
        name="முப்பொருள் source rows",
        path=CONVENTIONS,
        rows=len(entries),
        signed=signed,
        field="source_reviewed",
        notes=notes,
    )


def totals_surface() -> Surface:
    data = _read_json(COLLECTION_FACTS)
    works = data.get("works") or {}
    signed = sum(
        1
        for entry in works.values()
        if entry.get("reviewStatus") == "reviewed" and _is_signed(entry)
    )
    notes = []
    declared = sum(1 for entry in works.values() if entry.get("reviewStatus") == "reviewed")
    if declared != signed:
        notes.append(f"{declared - signed} works declare reviewStatus: reviewed without a reviewer and date")
    return Surface(
        name="canonical totals",
        path=COLLECTION_FACTS,
        rows=len(works),
        signed=signed,
        field="reviewStatus / reviewer / reviewedOn",
        notes=notes,
    )


def audit() -> list[Surface]:
    return [
        worksheet_surface(),
        *lexicon_surfaces(),
        reasons_surface(),
        mupporul_surface(),
        totals_surface(),
    ]


COLUMNS = ("surface", "rows", "signed", "pending", "field", "where")
NUMERIC = frozenset({"rows", "signed", "pending"})
RULE = "|" + "|".join("---:" if name in NUMERIC else "---" for name in COLUMNS) + "|"


def _cell(value: Any) -> str:
    return "—" if value is None else str(value)


def markdown(surfaces: list[Surface]) -> str:
    lines = ["| " + " | ".join(COLUMNS) + " |", RULE]
    for surface in surfaces:
        where = _where(surface.path)
        lines.append(
            "| " + " | ".join(
                [
                    surface.name,
                    str(surface.rows),
                    str(surface.signed),
                    _cell(surface.pending),
                    surface.field or "—",
                    f"`{where}`",
                ]
            ) + " |"
        )
    return "\n".join(lines)


def pending_total(surfaces: list[Surface]) -> int:
    return sum(surface.pending or 0 for surface in surfaces)


def as_dict(surfaces: list[Surface]) -> dict[str, Any]:
    return {
        "surfaces": [
            {
                "name": surface.name,
                "path": _where(surface.path),
                "rows": surface.rows,
                "signed": surface.signed,
                "pending": surface.pending,
                "field": surface.field,
                "notes": surface.notes,
            }
            for surface in surfaces
        ],
        "pending_total": pending_total(surfaces),
    }


def render(surfaces: list[Surface], markdown_table: bool) -> str:
    if markdown_table:
        table = markdown(surfaces)
    else:
        widths = [max(len(name), *(len(str(getattr(s, name))) if getattr(s, name) is not None else 1 for s in surfaces)) for name in ("name", "rows", "signed", "pending")]
        header = f"{'surface':<{widths[0]}}  {'rows':>6}  {'signed':>6}  {'pending':>7}  field"
        rows = [
            f"{s.name:<{widths[0]}}  {s.rows:>6}  {s.signed:>6}  {_cell(s.pending):>7}  {s.field or 'no per-row field'}"
            for s in surfaces
        ]
        table = "\n".join([header, "-" * len(header), *rows])
    notes = [f"- {s.name}: {note}" for s in surfaces for note in s.notes]
    tail = [f"\nPending rows a reviewer has to sign: {pending_total(surfaces)}"]
    if any(surface.field is None for surface in surfaces):
        tail.append("A surface with no per-row field is a reading load, not a backlog: count it, do not tick it.")
    if notes:
        tail.append("\nNotes:")
        tail.extend(notes)
    return "\n".join([table, *tail])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Count the அவை native-review rows that are still unsigned (#214).")
    parser.add_argument("--markdown", action="store_true", help="print the table as markdown")
    parser.add_argument("--json", action="store_true", help="print machine-readable counts")
    args = parser.parse_args(argv)

    surfaces = audit()
    if args.json:
        print(json.dumps(as_dict(surfaces), ensure_ascii=False, indent=2))
    else:
        print(render(surfaces, markdown_table=args.markdown))
    return 0


if __name__ == "__main__":
    sys.exit(main())

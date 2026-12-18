r"""
review_gaps.py
--------------
Counts the அவை native-review rows that are still unsigned (#214): the app copy,
the pure-Tamil lexicon, the gate reasons, the முப்பொருள் citations and the
canonical totals. The reviewer's sitting is only as measurable as this number,
and until it existed "almost everything is unsigned" was the honest answer
because nobody could say how much "almost" was.

Reads five hand-edited sources, none of them generated:

  * ``docs/avai/TAMIL_REVIEW.md`` — the worksheet. It is counted as two surfaces
    because ``native-review.md`` indexes them separately: § Strings +
    § அவை மண்டபம் strings (both generated from ``frontend/src/data/avaiCouncil.js``)
    and § App surface strings (the launcher, the முப்பால் verdicts, the fallbacks,
    the roster, the pre-reads). The one top-level ``Reviewer:`` / ``Signed:`` pair
    is the signature for every row.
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

A sign-off is a named person and a real ``YYYY-MM-DD`` date, and the worksheet
half of that rule is not re-derived here: it mirrors
``mobile/scripts/avaiReviewGate.mjs`` (``isNamedReviewer``, ``isRealIsoDate``),
the gate that decides whether a build may ship this copy, so the count cannot
publish "0 pending" while the APK/site gate still refuses the build. ``TBD``,
``TBD.``, ``anonymous``, ``X``, ``—``, a bare ``20261220`` and ``2026-02-30`` all
report as unsigned. Data records (``reviewed_by`` / ``reviewed_on``) are signed
by a name *or a handle* plus a real date: ``PREETHI2107`` is the recorded
reviewer of the canonical totals, and the gate's letter-only name shape would
reject it.

Two counting rules, because a drifting number is the bug this module exists to
prevent:

  * Only live rows count. A numbered row whose text cell is ``(removed)`` keeps
    its number so the table stays stable, but there is no Tamil in it to sign,
    so the worksheet reads 270 live of 272 numbered, the figure the doc states.
  * A row is recognised by ``^\|\s*(\d+)\s*\|``, not by one space after the
    pipe: right-aligning the number column must not silently count zero rows.

It reads ``reasons_ta.py`` with ``ast`` instead of importing it: importing
``avai`` pulls in the agent runtime, and a counting command that takes half a
minute is a command nobody runs before a review.

Pure local check: no network, no writes. Runnable by hand:

    cd backend/python
    python -m knowledge.review_gaps             # table + total
    python -m knowledge.review_gaps --markdown  # table for an issue or PR
    python -m knowledge.review_gaps --json      # machine-readable

Exit code is 0 whenever the audit ran: a count is not a failure, and this module
does not gate a review. It exits 2 instead of counting when a source is missing,
unreadable or unparsable, and when a surface that has a sign-off field reports
no rows at all: a surface that quietly reads as 0 pending because its file moved
— or because its row detector stopped matching — is the silent fallback this
repository does not allow.
"""

from __future__ import annotations

import argparse
import ast
import datetime
import json
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator, NoReturn

REPO_ROOT = Path(__file__).resolve().parents[3]
WORKSHEET = REPO_ROOT / "docs" / "avai" / "TAMIL_REVIEW.md"
LEXICON = REPO_ROOT / "data" / "knowledge" / "tani_tamil_lexicon.json"
CONVENTIONS = REPO_ROOT / "data" / "knowledge" / "conventions.json"
COLLECTION_FACTS = REPO_ROOT / "data" / "knowledge" / "collection_facts.json"
REASONS = REPO_ROOT / "agents" / "avai" / "reasons_ta.py"

# The worksheet's sign-off rule, translated from mobile/scripts/avaiReviewGate.mjs.
# That module is the source of truth: when these patterns and the gate's rules
# disagree, the count can publish "0 pending" while the APK/site gate still
# refuses the build. Each pattern below is the gate's own, in the gate's words.
PLACEHOLDER = re.compile(r"^(?:|\(unfilled\)|_unfilled_|unfilled|todo|tbd|pending|n/a|—|-+)$", re.IGNORECASE)
NAMES_NOBODY = re.compile(
    r"^(?:anonymous|unknown|someone|somebody|anyone|nobody|guest|admin|system|bot|ai)$", re.IGNORECASE
)
# Punctuation a placeholder can wear (``TBD.``). Stripped before the placeholder
# check only: a real name can end in an initial's full stop.
TRAILING_PUNCTUATION = re.compile(r"[.\-–—'’]+$")
# The gate's name shape is /^\p{L}[\p{L}\p{M} .'’-]*$/u, and Python's ``re`` has
# no ``\p{...}``: the same character set is spelled out in ``_is_person_name``.
NAME_CHARACTERS = frozenset(" .'’-")
# The textual shape is pinned before the calendar check, so ``20261220``,
# ``2026-1-1`` and a timestamp fail, and so does a well-shaped day that does not
# exist.
ISO_DATE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")

# A worksheet row is a numbered first cell, however the column is padded.
ROW_PATTERN = re.compile(r"^\|\s*(\d+)\s*\|")
REMOVED_CELL = "(removed)"
# The two surfaces ``native-review.md`` indexes separately, and the § headings
# that carry each one. A heading that moves is a named note, not a smaller count.
WORKSHEET_SECTIONS = (
    (
        ("Strings", "அவை மண்டபம் strings"),
        "app copy — § Strings + § அவை மண்டபம் strings",
    ),
    (("App surface strings",), "app surface — § App surface strings"),
)
# Only a line starting at column 0 counts, exactly as the gate reads them: a
# ``- Reviewer:`` checklist bullet must not sign anything.
WORKSHEET_FIELDS = {
    "Reviewer": re.compile(r"^Reviewer:[ \t]*(.*)$", re.MULTILINE),
    "Signed": re.compile(r"^Signed:[ \t]*(.*)$", re.MULTILINE),
}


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


def _fail(message: str) -> NoReturn:
    """A run that could not audit: say why on stderr and exit 2, never 0."""
    print(f"review_gaps: {message}", file=sys.stderr)
    raise SystemExit(2)


def _read_failure(path: Path, error: OSError) -> NoReturn:
    """Missing, a directory, unreadable: all a failed run, all exit 2."""
    if isinstance(error, FileNotFoundError):
        _fail(f"missing {_where(path)}")
    _fail(f"cannot read {_where(path)}: {error.strerror or error}")


def _read_json(path: Path) -> Any:
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except OSError as error:
        _read_failure(path, error)
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        _fail(f"{_where(path)} is not valid JSON: {error}")


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as error:
        _read_failure(path, error)
    except UnicodeDecodeError as error:
        _fail(f"{_where(path)} is not UTF-8 text: {error}")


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


def _text(value: Any) -> str:
    """The field as text; a value that is not a string names nobody."""
    return value.strip() if isinstance(value, str) else ""


def _is_real_iso_date(value: Any) -> bool:
    """``isRealIsoDate`` from mobile/scripts/avaiReviewGate.mjs."""
    match = ISO_DATE.fullmatch(_text(value))
    if match is None:
        return False
    try:
        datetime.date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    except ValueError:
        return False
    return True


def _is_person_name(value: Any) -> bool:
    """``isNamedReviewer`` from mobile/scripts/avaiReviewGate.mjs.

    At least two letters, name characters only, and neither a placeholder nor a
    word that names nobody (``anonymous``, ``bot``, ``system``).
    """
    name = _text(value)
    if not name or not name[0].isalpha():
        return False
    bare = TRAILING_PUNCTUATION.sub("", name).strip()
    if PLACEHOLDER.fullmatch(bare) or NAMES_NOBODY.fullmatch(bare):
        return False
    if not all(
        character.isalpha() or unicodedata.category(character).startswith("M") or character in NAME_CHARACTERS
        for character in name[1:]
    ):
        return False
    # Count letters only: combining marks with no letter (``்்``) name nobody.
    return sum(1 for character in name if character.isalpha()) >= 2


def _is_signed(fields: dict[str, Any]) -> bool:
    """A data record is signed by a name or handle and a real date.

    Deliberately not the gate's name rule: ``reviewed_by`` in the data files
    holds a GitHub handle (``PREETHI2107``), which the gate's letter-only name
    shape would reject. The worksheet, which the gate does validate, uses
    ``_is_person_name``.
    """
    name = _text(fields.get("reviewed_by") or fields.get("reviewer"))
    bare = TRAILING_PUNCTUATION.sub("", name).strip()
    if not name or PLACEHOLDER.fullmatch(bare) or NAMES_NOBODY.fullmatch(bare):
        return False
    return _is_real_iso_date(fields.get("reviewed_on") or fields.get("reviewedOn"))


def _worksheet_sign_off(text: str) -> tuple[dict[str, str], list[str]]:
    """The first top-level ``Reviewer:`` / ``Signed:`` pair, and its problems.

    The problems are the gate's own vocabulary (``reviewer_missing``,
    ``reviewer_invalid``, ``reviewed_on_missing``, ``reviewed_on_invalid``), so
    the count and the build log cannot disagree about which field stopped it.
    """
    fields: dict[str, str] = {}
    for key, pattern in WORKSHEET_FIELDS.items():
        match = pattern.search(text)
        if match is not None:
            fields[key] = match.group(1).strip()
    problems: list[str] = []
    reviewer = fields.get("Reviewer")
    if reviewer is None:
        problems.append("reviewer_missing")
    elif not _is_person_name(reviewer):
        problems.append("reviewer_missing" if PLACEHOLDER.fullmatch(reviewer) else "reviewer_invalid")
    signed_on = fields.get("Signed")
    if signed_on is None:
        problems.append("reviewed_on_missing")
    elif not _is_real_iso_date(signed_on):
        problems.append("reviewed_on_missing" if PLACEHOLDER.fullmatch(signed_on) else "reviewed_on_invalid")
    return fields, problems


def _worksheet_sections(text: str) -> dict[str, list[str]]:
    """Split the worksheet on ``## `` headings; a ``### `` subsection stays put."""
    sections: dict[str, list[str]] = {}
    current: list[str] | None = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = []
            sections[line[3:].strip()] = current
        elif current is not None:
            current.append(line)
    return sections


def _section_rows(lines: list[str]) -> tuple[int, int]:
    """Live rows and numbered ``(removed)`` rows in one worksheet section."""
    live = removed = 0
    for line in lines:
        if ROW_PATTERN.match(line) is None:
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[2] == REMOVED_CELL:
            removed += 1
        else:
            live += 1
    return live, removed


def worksheet_surfaces() -> list[Surface]:
    """The two worksheet surfaces the index lists, counted by live rows."""
    text = _read_text(WORKSHEET)
    sections = _worksheet_sections(text)
    fields, problems = _worksheet_sign_off(text)
    signed = not problems

    shared_notes: list[str] = []
    if "Reviewer" not in fields or "Signed" not in fields:
        shared_notes.append(
            "worksheet has no top-level `Reviewer:`/`Signed:` pair (a line starting at column 0, as the gate reads it)"
        )
    invalid = [problem for problem in problems if problem.endswith("_invalid")]
    if invalid:
        shared_notes.append(f"sign-off rejected by the gate's rule: {', '.join(invalid)}")

    out: list[Surface] = []
    for headings, name in WORKSHEET_SECTIONS:
        lines = [line for heading in headings for line in sections.get(heading, [])]
        live, removed = _section_rows(lines)
        notes = list(shared_notes) if not out else []
        notes += [f"§ {heading} not found" for heading in headings if heading not in sections]
        if removed:
            notes.append(f"{removed} numbered rows marked {REMOVED_CELL} are not counted")
        out.append(
            Surface(
                name=name,
                path=WORKSHEET,
                rows=live,
                signed=live if signed else 0,
                field="Reviewer / Signed",
                notes=notes,
            )
        )
    return out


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
        _fail(f"{_where(REASONS)} does not parse: {error}")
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
        *worksheet_surfaces(),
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


def _plain(surfaces: list[Surface]) -> str:
    """The terminal table: the same columns as the markdown, no padding rules."""
    values = [
        [
            surface.name,
            str(surface.rows),
            str(surface.signed),
            _cell(surface.pending),
            surface.field or "no per-row field",
            _where(surface.path),
        ]
        for surface in surfaces
    ]
    header = list(COLUMNS)
    widths = [
        max([len(header[index])] + [len(row[index]) for row in values]) for index in range(len(header))
    ]
    right_aligned = {index for index, name in enumerate(header) if name in NUMERIC}

    def line(cells: list[str]) -> str:
        return "  ".join(
            cell.rjust(widths[index]) if index in right_aligned else cell.ljust(widths[index])
            for index, cell in enumerate(cells)
        )

    return "\n".join([line(header), "-" * len(line(header)), *(line(row) for row in values)])


def render(surfaces: list[Surface], markdown_table: bool) -> str:
    table = markdown(surfaces) if markdown_table else _plain(surfaces)
    notes = [f"- {s.name}: {note}" for s in surfaces for note in s.notes]
    tail = [f"\nPending rows a reviewer has to sign: {pending_total(surfaces)}"]
    if any(surface.field is None for surface in surfaces):
        tail.append("A surface with no per-row field is a reading load, not a backlog: count it, do not tick it.")
    if notes:
        tail.append("\nNotes:")
        tail.extend(notes)
    return "\n".join([table, *tail])


def _require_rows(surfaces: list[Surface]) -> None:
    """A surface that has a sign-off field and no rows is a failed run.

    Zero rows reached through a moved file or a detector that stopped matching
    would read as "nothing pending", which is the silent fallback this module
    exists to prevent. A count of nothing is not a clean audit.
    """
    empty = [surface for surface in surfaces if surface.field is not None and surface.rows == 0]
    if empty:
        _fail(
            "no rows found for "
            + "; ".join(f"{surface.name} ({_where(surface.path)})" for surface in empty)
            + " — a count of nothing is a failed run, not 0 pending"
        )


def _utf8_output() -> None:
    """Print Tamil on a console whose default code page cannot encode it.

    Windows terminals start at cp1252, where the table's own Tamil surface names
    raise ``UnicodeEncodeError``. A counting command that crashes on its output
    is not one anybody runs before a review.
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError, OSError):
            pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Count the அவை native-review rows that are still unsigned (#214)."
    )
    parser.add_argument("--markdown", action="store_true", help="print the table as markdown")
    parser.add_argument("--json", action="store_true", help="print machine-readable counts")
    args = parser.parse_args(argv)

    _utf8_output()
    surfaces = audit()
    _require_rows(surfaces)
    if args.json:
        print(json.dumps(as_dict(surfaces), ensure_ascii=False, indent=2))
    else:
        print(render(surfaces, markdown_table=args.markdown))
    return 0


if __name__ == "__main__":
    sys.exit(main())

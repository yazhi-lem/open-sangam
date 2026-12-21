"""citation_gate.py — record the 100-answer citation gate (#200 M3).

#200's M3 exit check is: "At least 90 percent cited and no invented citation,
counted by a native reader." The counting is mechanical and belongs in code;
the judgement ("does this verse actually support the claim?") belongs to the
named reader. This module does the first half so the second is the only thing a
person spends time on.

Input is what a live run produced, one JSON object per line:

    {"id": "q001", "question": "…", "answer": "…"}

Each answer goes through the door (``finalize_text``) exactly as the API does, so
the record describes what a reader would see, not what the model wrote. Then:

  * **cited** — delivered with at least one citation whose source is in the corpus
  * **uncited** — delivered with no citation. A defect: the reader cannot check it
  * **abstained:<reason>** — not delivered, and the reason recorded. An answer
    that attempts a fabricated citation surfaces here as
    ``abstained:fabricated_reference`` rather than silently as a plain
    abstention, so "0 invented citations" is auditable instead of asserted
  * **unusable** — no question, or no answer text: reported, never counted as a pass

``--out`` writes the markdown table a reviewer fills in; ``--json`` writes the
counts. Exit 1 when the batch measured nothing (no delivered answer, or any
unusable row) or when a delivered answer is uncited — the conditions that never
need a human opinion. ``--expected`` (default 100) is printed as a shortfall so
a status line cannot quote a 1-answer run as the 100-answer gate; it does not
itself fail a run, so a smaller dry run stays possible. Everything else is reported for the review, not gated on it, because a
rate without the reader's column is not the M3 check.

``_in_corpus`` is belt-and-braces and normally unreachable: the door only returns
citations that ``verify_source`` resolved, using the same lookup. It is kept so
the module is still meaningful if it is ever handed answers this door did not
produce, and so a future door that stops resolving cannot make an unresolvable
citation look cited. The resolution count in the record is still the door's.

Usage, from ``agents/``:

    python -m avai.evals.citation_gate answers.jsonl --out record.md
    python -m avai.evals.citation_gate answers.jsonl --json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..output_contract import finalize_text
from ..tools.corpus import get_verse

CITED = "cited"
UNCITED = "uncited"
UNUSABLE = "unusable"

# #200's thresholds, stated once so the record and the issue agree.
CITED_RATE_TARGET = 0.90
MAX_FABRICATED = 0
# #200's batch. Printed, not enforced: a dry run of ten rows is legitimate; a
# run that claims to be the gate is not, and the shortfall line says which.
EXPECTED_ANSWERS = 100


@dataclass
class Row:
    """One answer, classified. ``verdict`` is mechanical; ``review`` is the human's."""

    id: str
    question: str
    answer: str
    verdict: str = ""
    reason: str = "none"
    citation_ids: list[str] = field(default_factory=list)
    review: str = ""

    @property
    def abstained(self) -> bool:
        return self.verdict.startswith("abstained")

    @property
    def fabricated_attempt(self) -> bool:
        return self.reason == "fabricated_reference"


def _in_corpus(source_id: str) -> bool:
    """True when the corpus holds this verse id. ``get_verse`` returns an error dict.

    Normally unreachable (see the module docstring): the door only returns
    citations it resolved. Kept as a door-independent guard.
    """
    verse = get_verse(source_id)
    return isinstance(verse, dict) and "error" not in verse


def classify(row: Row) -> Row:
    """Fill ``verdict``/``reason``/``citation_ids`` by running the door on ``row.answer``."""
    if not row.question.strip() or not row.answer.strip():
        row.verdict = UNUSABLE
        row.reason = "missing_question" if not row.question.strip() else "missing_answer"
        return row

    final = finalize_text(row.answer, user_query=row.question, strict=True)
    public = final.public_answer
    if public.is_abstained:
        row.verdict = f"abstained:{public.abstention_reason}"
        row.reason = public.abstention_reason
        return row

    ids = [citation.source_id for citation in public.citations if citation.source_id]
    row.citation_ids = ids
    if not ids:
        row.verdict = UNCITED
        return row
    # A delivered answer whose citation names a record the corpus does not hold
    # is worse than uncited: it looks checkable and is not.
    row.verdict = CITED if all(_in_corpus(i) for i in ids) else UNCITED
    if row.verdict == UNCITED:
        row.reason = "citation_outside_corpus"
    return row


def load(path: Path) -> list[Row]:
    rows: list[Row] = []
    with open(path, encoding="utf-8") as handle:
        for number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            try:
                record = json.loads(line)
            except ValueError as exc:
                raise SystemExit(f"{path}:{number}: not JSON: {exc}") from exc
            if not isinstance(record, dict):
                kind = type(record).__name__
                raise SystemExit(f"{path}:{number}: expected an object, got {kind}")
            rows.append(
                Row(
                    id=str(record.get("id") or f"line{number}"),
                    question=str(record.get("question") or ""),
                    answer=str(record.get("answer") or ""),
                )
            )
    return rows


def counts(rows: list[Row], expected: int = EXPECTED_ANSWERS) -> dict[str, Any]:
    """The numbers the record publishes. Cited rate excludes abstentions by definition."""
    total = len(rows)
    abstained = sum(1 for r in rows if r.abstained)
    cited = sum(1 for r in rows if r.verdict == CITED)
    uncited = sum(1 for r in rows if r.verdict == UNCITED)
    unusable = sum(1 for r in rows if r.verdict == UNUSABLE)
    delivered = total - abstained - unusable
    return {
        "answers": total,
        "expected": expected,
        "shortfall": max(expected - total, 0),
        "delivered": delivered,
        "cited": cited,
        "uncited": uncited,
        "abstained": abstained,
        "unusable": unusable,
        "cited_rate": round(cited / delivered, 4) if delivered else 0.0,
        "abstention_reasons": dict(Counter(r.reason for r in rows if r.abstained)),
        "fabricated_attempts": sum(1 for r in rows if r.fabricated_attempt),
        "uncited_ids": [r.id for r in rows if r.verdict == UNCITED],
    }


def _table(rows: list[Row]) -> list[str]:
    header = "| answer | verdict | citations | reviewer | note |"
    rule = "|---|---|---|---|---|"
    lines = [header, rule]
    for row in rows:
        cites = ", ".join(row.citation_ids) if row.citation_ids else "—"
        note = row.reason if row.reason != "none" else ""
        lines.append(f"| `{row.id}` | {row.verdict} | {cites} | _(unfilled)_ | {note} |")
    return lines


def _summary_block(totals: dict[str, Any]) -> list[str]:
    rate = totals["cited_rate"]
    reasons = ", ".join(
        f"{name} {count}" for name, count in sorted(totals["abstention_reasons"].items())
    )
    target = CITED_RATE_TARGET * 100
    lines = [
        f"- answers: {totals['answers']}",
        f"- delivered: {totals['delivered']} "
        f"(cited {totals['cited']}, uncited {totals['uncited']})",
        f"- abstained: {totals['abstained']} ({reasons or 'none'})",
        f"- unusable rows: {totals['unusable']}",
        f"- cited rate: {rate * 100:.1f}% of delivered answers (target >= {target:.0f}%)",
        f"- fabricated-citation attempts: {totals['fabricated_attempts']}"
        f" (target <= {MAX_FABRICATED})",
    ]
    if totals["uncited_ids"]:
        lines.append(
            "- uncited, which is a defect in every case: "
            + ", ".join(totals["uncited_ids"])
        )
    if not totals["delivered"]:
        lines.append(
            "- nothing was measured: no answer was delivered, so this run proves nothing"
        )
    if totals["shortfall"]:
        lines.append(
            f"- short of the gate: {totals['answers']} of {totals['expected']} expected answers"
        )
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Classify live Avai answers for the citation gate."
    )
    parser.add_argument("answers", type=Path, help="JSONL of {id, question, answer}")
    parser.add_argument("--out", type=Path, help="write the reviewer's markdown table here")
    parser.add_argument("--json", action="store_true", help="print the counts as one JSON object")
    parser.add_argument(
        "--expected",
        type=int,
        default=EXPECTED_ANSWERS,
        help=f"answers the batch should hold, for the shortfall line (default {EXPECTED_ANSWERS})",
    )
    args = parser.parse_args(argv)

    rows = [classify(row) for row in load(args.answers)]
    totals = counts(rows, expected=args.expected)

    if args.json:
        payload = {"counts": totals, "answers": [row.__dict__ for row in rows]}
        json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
    else:
        print("\n".join(_summary_block(totals)))
        print()
        print("\n".join(_table(rows)))

    if args.out:
        text = "\n".join([*_summary_block(totals), "", *_table(rows), ""])
        args.out.write_text(text, encoding="utf-8")

    # Two mechanical gates: a batch that measured nothing, and a delivered
    # answer the reader cannot check.
    if totals["delivered"] == 0 or totals["unusable"] or totals["uncited"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

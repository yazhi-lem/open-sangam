"""
library_gaps.py
---------------
Counts the known gaps in the library: which works have Tamil text, a
translation, a commentary and a scholar sign-off, and which do not.

Reads three sources and compares them:

  * ``data/library/catalog.json``  — the inventory and each work's
    ``availability`` (``reader`` / ``metadata`` / ``planned``). Its own
    description scopes it to works *beyond* the Ettuthokai / Pattuppattu
    reader corpus, so a work on disk that it does not list is normal, not a
    defect; the audit still names them so the scope stays visible.
  * ``data/texts/<work>/normalized/*.json`` — the verses themselves
  * ``data/pipeline/manifest.json`` — the generated index, used only to check
    the two agree: a verse count here that differs from ``versesPerPoem`` means
    the manifest is stale and must be regenerated (#185)

A work can be listed in the catalog and still be unreadable, so neither source
is enough on its own: the catalog says what was promised, the verse files say
what exists. Three gap kinds are counted per work:

  * **text** — a verse with no ``sangamTamil`` cannot be read
  * **translation** — a verse with no ``english`` (see ``translations`` in the
    catalog for the languages a work is supposed to carry)
  * **review** — a verse whose ``verified`` is not ``true`` has not been signed
    off by a scholar, per ``docs/data/data-governance.md``

Pure local check: no network, no writes. Runnable by hand:

    cd backend/python
    python -m normalizer.library_gaps                    # summary + per-work table
    python -m normalizer.library_gaps --markdown          # table for an issue or PR
    python -m normalizer.library_gaps --json              # machine-readable

Exit code is 0 whenever the audit ran. A count is not a failure: the purpose is
to publish the number, not to gate on it. Malformed verse JSON and a catalog
entry with no directory are both reported, and are the only conditions that
matter to a caller reading ``--json``.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
CATALOG_PATH = REPO_ROOT / "data" / "library" / "catalog.json"
MANIFEST_PATH = REPO_ROOT / "data" / "pipeline" / "manifest.json"
DATA_TEXTS = REPO_ROOT / "data" / "texts"

# The layers the audit distinguishes. ``urai`` is the inherited commentary and
# ``yazhi_urai`` the generated one, so a verse with neither is a plain gloss of
# the text only; both are counted because the reader renders them separately.
LAYERS = ("sangamTamil", "english", "urai", "yazhi_urai")


@dataclass
class WorkGaps:
    """Verse counts for one work. ``verses`` is what exists on disk."""

    id: str
    ta: str = ""
    en: str = ""
    collection: str = ""
    availability: str = "absent"  # "absent" = on disk but not in the catalog
    declared_count: int | None = None
    translations: list[str] = field(default_factory=list)
    verses: int = 0
    has: dict[str, int] = field(default_factory=lambda: dict.fromkeys(LAYERS, 0))
    verified: int = 0
    needs_review: int = 0
    unreadable: int = 0
    bad_files: list[str] = field(default_factory=list)


def _load(path: Path) -> dict[str, Any]:
    with io.open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _count_work(work: WorkGaps) -> None:
    directory = DATA_TEXTS / work.id / "normalized"
    if not directory.is_dir():
        return
    for path in sorted(directory.glob("*.json")):
        try:
            with io.open(path, encoding="utf-8") as handle:
                record = json.load(handle)
        except (OSError, ValueError) as exc:
            # Relative to the texts root, so the line names data/texts/<work>/…
            # without depending on where the repository itself sits.
            work.bad_files.append(f"{path.relative_to(DATA_TEXTS)}: {exc}")
            continue
        work.verses += 1
        for layer in LAYERS:
            if (record.get(layer) or "").strip():
                work.has[layer] += 1
        if record.get("verified") is True:
            work.verified += 1
        if record.get("needs_review") is True:
            work.needs_review += 1
        if not (record.get("sangamTamil") or "").strip():
            work.unreadable += 1


def audit() -> list[WorkGaps]:
    """Every work the catalog lists, plus every work on disk it does not."""
    catalog = _load(CATALOG_PATH)
    works: dict[str, WorkGaps] = {}
    for entry in catalog.get("works", []):
        works[entry["id"]] = WorkGaps(
            id=entry["id"],
            ta=entry.get("ta", ""),
            en=entry.get("en", ""),
            collection=entry.get("collection", ""),
            availability=entry.get("availability", "unknown"),
            declared_count=entry.get("count"),
            translations=list(entry.get("translations") or []),
        )
    for directory in sorted(DATA_TEXTS.iterdir()):
        if not directory.is_dir():
            continue
        works.setdefault(directory.name, WorkGaps(id=directory.name, availability="absent"))
    for work in works.values():
        _count_work(work)
    return sorted(works.values(), key=lambda w: (w.availability, w.id))


def _manifest_mismatches(works: list[WorkGaps]) -> list[str]:
    """Works whose on-disk verse count disagrees with the generated manifest."""
    if not MANIFEST_PATH.is_file():
        return [f"{MANIFEST_PATH.relative_to(REPO_ROOT)} is missing"]
    per_poem = _load(MANIFEST_PATH).get("versesPerPoem", {})
    mismatches = []
    for work in works:
        recorded = per_poem.get(work.id)
        if recorded is None and not work.verses:
            continue
        if recorded != work.verses:
            mismatches.append(f"{work.id}: manifest {recorded}, on disk {work.verses}")
    for poem in sorted(set(per_poem) - {w.id for w in works}):
        mismatches.append(f"{poem}: manifest {per_poem[poem]}, no directory")
    return mismatches


def _totals(works: list[WorkGaps]) -> dict[str, Any]:
    availability: dict[str, int] = {}
    for work in works:
        availability[work.availability] = availability.get(work.availability, 0) + 1
    catalogued = {k: v for k, v in availability.items() if k != "absent"}
    return {
        "works_catalogued": sum(catalogued.values()),
        "by_availability": dict(sorted(catalogued.items())),
        "works_outside_catalog": availability.get("absent", 0),
        "works_on_disk": sum(1 for w in works if w.verses),
        "verses": sum(w.verses for w in works),
        "has": {layer: sum(w.has[layer] for w in works) for layer in LAYERS},
        "verified": sum(w.verified for w in works),
        "needs_review": sum(w.needs_review for w in works),
        "unreadable": sum(w.unreadable for w in works),
        "outside_catalog": sorted(w.id for w in works if w.availability == "absent"),
        "no_directory": sorted(
            w.id for w in works if w.availability != "absent" and not w.verses
        ),
        "manifest_mismatches": _manifest_mismatches(works),
        # The catalog's ``count`` is the declared total for the work as a whole,
        # which is not always the number of verses ingested. Which number is
        # canonical is #197's decision, so these are reported, never corrected.
        "declared_vs_disk": [
            f"{w.id}: catalog {w.declared_count}, on disk {w.verses}"
            for w in works
            if w.declared_count is not None and w.verses and w.declared_count != w.verses
        ],
        "bad_files": [line for w in works for line in w.bad_files],
    }


def _pct(part: int, whole: int) -> str:
    return f"{part * 100 / whole:.1f}%" if whole else "—"


def _summary(totals: dict[str, Any]) -> list[str]:
    verses = totals["verses"]
    lines = [
        f"catalogued works: {totals['works_catalogued']} "
        f"({', '.join(f'{k} {v}' for k, v in totals['by_availability'].items())})",
        f"works with verses on disk: {totals['works_on_disk']}",
        f"verses: {verses}",
    ]
    for layer in LAYERS:
        count = totals["has"][layer]
        lines.append(f"  {layer:<12} {count:>6}  ({_pct(count, verses)} of verses)")
    lines.append(
        f"  verified     {totals['verified']:>6}  ({_pct(totals['verified'], verses)})"
    )
    lines.append(f"  needs_review {totals['needs_review']:>6}")
    lines.append(f"  unreadable   {totals['unreadable']:>6}  (no sangamTamil)")
    if totals["outside_catalog"]:
        lines.append(
            f"readable but outside catalog.json's scope ({totals['works_outside_catalog']}): "
            + ", ".join(totals["outside_catalog"])
        )
    if totals["no_directory"]:
        lines.append(
            "catalogued but no verses on disk: " + ", ".join(totals["no_directory"])
        )
    if totals["manifest_mismatches"]:
        lines.append(f"manifest disagrees with disk: {len(totals['manifest_mismatches'])}")
        lines.extend(f"  {line}" for line in totals["manifest_mismatches"])
    if totals["declared_vs_disk"]:
        lines.append(
            f"catalog count differs from ingested verses: {len(totals['declared_vs_disk'])}"
            " (canonical total is #197's decision)"
        )
        lines.extend(f"  {line}" for line in totals["declared_vs_disk"])
    if totals["bad_files"]:
        lines.append(f"malformed verse files: {len(totals['bad_files'])}")
        lines.extend(f"  {line}" for line in totals["bad_files"])
    return lines


def _table(works: list[WorkGaps]) -> list[str]:
    header = (
        "| work | availability | declared | verses | Tamil | English | urai "
        "| verified |"
    )
    rule = "|---|---|---:|---:|---:|---:|---:|---:|"
    rows = [header, rule]
    for work in works:
        declared = "—" if work.declared_count is None else str(work.declared_count)
        rows.append(
            f"| `{work.id}` | {work.availability} | {declared} | {work.verses} "
            f"| {work.has['sangamTamil']} | {work.has['english']} "
            f"| {work.has['urai'] + work.has['yazhi_urai']} | {work.verified} |"
        )
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1].strip())
    parser.add_argument(
        "--markdown",
        action="store_true",
        help="print the summary and per-work table as markdown for an issue or PR",
    )
    parser.add_argument(
        "--json", action="store_true", help="print one JSON object: totals and per-work counts"
    )
    args = parser.parse_args(argv)

    works = audit()
    totals = _totals(works)

    if args.json:
        payload = {
            "totals": totals,
            "works": [
                {
                    "id": w.id,
                    "ta": w.ta,
                    "en": w.en,
                    "collection": w.collection,
                    "availability": w.availability,
                    "declared_count": w.declared_count,
                    "translations": w.translations,
                    "verses": w.verses,
                    "has": w.has,
                    "verified": w.verified,
                    "needs_review": w.needs_review,
                    "unreadable": w.unreadable,
                }
                for w in works
            ],
        }
        json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 0

    if args.markdown:
        # Indented summary lines are the per-layer counts; nest them so the
        # pasted block reads as one list rather than as loose bullets.
        bullets = [
            f"  - {line.strip()}" if line.startswith("  ") else f"- {line}"
            for line in _summary(totals)
        ]
        print("\n".join(bullets))
        print()
        print("\n".join(_table(works)))
        return 0

    print("library gaps")
    print("============")
    for line in _summary(totals):
        print(line)
    print()
    print("\n".join(_table(works)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

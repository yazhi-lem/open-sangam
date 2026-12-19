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
    the two agree: a count here that differs from the manifest means the
    manifest is stale and must be regenerated (#185)

A work can be listed in the catalog and still be unreadable, so neither source
is enough on its own: the catalog says what was promised, the verse files say
what exists. Per verse the audit counts the four text layers — ``sangamTamil``
(can it be read at all), ``english``, ``urai`` and ``yazhi_urai`` — plus
``verified``, the scholar sign-off defined in ``docs/data/data-governance.md``.

Beyond those per-verse counts it reports the promises the catalog makes and the
files cannot confirm: a declared ``translations`` language with no verse in that
layer, a ``count`` larger than what was ingested, a catalogued work with no
verses at all. Every such line is reported, never corrected, because each
belongs to another owner.

Pure local check: no network, no writes. Runnable by hand:

    cd backend/python
    python -m normalizer.library_gaps                    # summary + per-work table
    python -m normalizer.library_gaps --markdown          # table for an issue or PR
    python -m normalizer.library_gaps --json              # machine-readable

Exit code is 0 whenever the audit ran. A count is not a failure: the purpose is
to publish the number, not to gate on it. A malformed or schema-drifted verse
file is listed under ``bad_files`` rather than aborting the run, for the same
reason.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[3]
CATALOG_PATH = REPO_ROOT / "data" / "library" / "catalog.json"
MANIFEST_PATH = REPO_ROOT / "data" / "pipeline" / "manifest.json"
DATA_TEXTS = REPO_ROOT / "data" / "texts"

# The text layers, each rendered separately by the reader. ``urai`` is the
# inherited commentary and ``yazhi_urai`` the generated one, so a verse with
# neither is a gloss of the text only; both are counted.
LAYERS = ("sangamTamil", "english", "urai", "yazhi_urai")

# The only translation language the verse schema carries, so the only one a
# declared ``translations`` entry can be measured against. Anything else is
# reported as declared-but-unmeasured rather than guessed at.
LANG_LAYERS = {"en": "english"}

COLUMNS = (
    "work",
    "availability",
    "declared",
    "verses",
    "coverage",
    "Tamil",
    "English",
    "urai",
    "verified",
)
# Derived, not hand-maintained: a column added to COLUMNS without its rule used
# to render a broken table with nothing to catch it.
NUMERIC_COLUMNS = frozenset(
    {"declared", "verses", "coverage", "Tamil", "English", "urai", "verified"}
)
COLUMN_RULE = "|" + "|".join(
    "---:" if name in NUMERIC_COLUMNS else "---" for name in COLUMNS
) + "|"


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
    bad_files: list[str] = field(default_factory=list)


def _load(path: Path) -> dict[str, Any]:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _record_layers(record: dict[str, Any]) -> dict[str, bool]:
    """Which layers this record fills. Raises TypeError on a non-string value."""
    present: dict[str, bool] = {}
    for layer in LAYERS:
        value = record.get(layer)
        if value is None:
            present[layer] = False
        elif isinstance(value, str):
            present[layer] = bool(value.strip())
        else:
            raise TypeError(f"{layer} is {type(value).__name__}, not a string")
    return present


def _count_work(work: WorkGaps) -> None:
    directory = DATA_TEXTS / work.id / "normalized"
    if not directory.is_dir():
        return
    for path in sorted(directory.glob("*.json")):
        # Relative to the texts root, so the line names data/texts/<work>/…
        # without depending on where the repository itself sits.
        where = path.relative_to(DATA_TEXTS)
        try:
            with open(path, encoding="utf-8") as handle:
                record = json.load(handle)
            if not isinstance(record, dict):
                raise TypeError(f"record is {type(record).__name__}, not an object")
            present = _record_layers(record)
            verified = record.get("verified") is True
            revoked = record.get("needs_review") is True
        except (OSError, ValueError, TypeError) as exc:
            # ValueError covers JSONDecodeError and OSError incl. missing files;
            # TypeError covers a wrong-typed record or layer. All three are a
            # bad record to report, never a reason to abort the audit.
            work.bad_files.append(f"{where}: {exc}")
            continue
        work.verses += 1
        for layer, filled in present.items():
            if filled:
                work.has[layer] += 1
        if verified:
            work.verified += 1
        if revoked:
            work.needs_review += 1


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
    """Counts that disagree with the generated manifest, i.e. a stale manifest."""
    if not MANIFEST_PATH.is_file():
        return [f"{MANIFEST_PATH.name} is missing"]
    manifest = _load(MANIFEST_PATH)
    per_poem = manifest.get("versesPerPoem", {})
    mismatches = []
    for work in works:
        recorded = per_poem.get(work.id)
        if recorded is None and not work.verses:
            continue
        if recorded != work.verses:
            mismatches.append(f"{work.id}: manifest {recorded}, on disk {work.verses}")
    for poem in sorted(set(per_poem) - {w.id for w in works}):
        mismatches.append(f"{poem}: manifest {per_poem[poem]}, no directory")
    # #200's review gate hangs on this number, so a sign-off that landed
    # without the baseline being regenerated shows up here rather than in a
    # stale "0 verified" line.
    if "signedOff" in manifest:
        computed = sum(w.verified for w in works)
        if manifest["signedOff"] != computed:
            # Both inputs are named: the manifest counts a truthy ``verified``
            # over the combined ``<poem>.json``, the audit counts ``verified is
            # True`` over ``normalized/*.json``, so a disagreement is not
            # automatically the manifest's fault.
            mismatches.append(
                f"signedOff: manifest says {manifest['signedOff']}"
                f" (combined <poem>.json), audit counts {computed}"
                " (verified is True in normalized/*.json)"
            )
    return mismatches


def _translation_gaps(works: list[WorkGaps]) -> tuple[list[str], list[str]]:
    """Declared translations with no verse, and declared ones nothing can measure."""
    missing: list[str] = []
    unmeasured: list[str] = []
    for work in works:
        if not work.verses:
            continue
        for language in work.translations:
            layer = LANG_LAYERS.get(language)
            if layer is None:
                unmeasured.append(f"{work.id}: {language} declared, not measurable")
            elif not work.has[layer]:
                missing.append(f"{work.id}: {language} declared, 0 of {work.verses} verses")
    return missing, unmeasured


def _totals(works: list[WorkGaps]) -> dict[str, Any]:
    availability: dict[str, int] = {}
    for work in works:
        availability[work.availability] = availability.get(work.availability, 0) + 1
    catalogued = {k: v for k, v in availability.items() if k != "absent"}
    missing, unmeasured = _translation_gaps(works)
    has = {layer: sum(w.has[layer] for w in works) for layer in LAYERS}
    verses = sum(w.verses for w in works)
    return {
        "works_catalogued": sum(catalogued.values()),
        "by_availability": dict(sorted(catalogued.items())),
        "works_on_disk": sum(1 for w in works if w.verses),
        "verses": verses,
        "has": has,
        # By construction the unreadable verses are the ones without a Tamil
        # layer; derived here so the number cannot drift from ``has``.
        "unreadable": verses - has["sangamTamil"],
        "verified": sum(w.verified for w in works),
        "needs_review": sum(w.needs_review for w in works),
        # Readable and outside the catalog's scope: the Ettuthokai /
        # Pattuppattu corpus. ``outside_catalog_unwritten`` is the mid-pipeline
        # case — a ``raw/`` directory that ``normalize_all`` has not reached —
        # kept separate so a scraped work is never published as readable.
        "outside_catalog": sorted(
            w.id for w in works if w.availability == "absent" and w.verses
        ),
        "outside_catalog_unwritten": sorted(
            w.id for w in works if w.availability == "absent" and not w.verses
        ),
        "no_directory": sorted(
            w.id for w in works if w.availability != "absent" and not w.verses
        ),
        "translation_gaps": missing,
        "translations_unmeasured": unmeasured,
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


def _coverage_parts(work: WorkGaps) -> dict[str, Any] | None:
    """Ingested versus declared, for the machine-readable mode.

    ``pct`` is ``None`` when the count is unknown, and also when more verses are
    on disk than the catalog declares: that is the #197-decision case, and a
    number above 100 reads as a bug in the tool rather than a fact about the
    catalog.
    """
    if work.declared_count is None or not work.verses:
        return None
    over = work.verses > work.declared_count
    return {
        "verses": work.verses,
        "declared": work.declared_count,
        "pct": None if over else round(work.verses * 100 / work.declared_count, 1),
    }


def _coverage(work: WorkGaps) -> str:
    """``verses/declared = percent``: a reader-marked work can still be a stub."""
    parts = _coverage_parts(work)
    if parts is None:
        return "—"
    if parts["pct"] is None:
        return f"{parts['verses']}/{parts['declared']} (over declared)"
    return f"{parts['verses']}/{parts['declared']} = {parts['pct']}%"


def _listed(label: str, items: list[str]) -> str:
    return f"{label}: " + ", ".join(items)


def _summary(totals: dict[str, Any]) -> list[str]:
    verses = totals["verses"]
    unverified_gloss = "sign-offs revoked; 0 while nothing is verified"
    inventory = ", ".join(f"{k} {v}" for k, v in totals["by_availability"].items())
    lines = [
        f"catalogued works: {totals['works_catalogued']} ({inventory})",
        f"works with verses on disk: {totals['works_on_disk']}",
        f"verses: {verses}",
    ]
    for layer in LAYERS:
        count = totals["has"][layer]
        lines.append(f"  {layer:<12} {count:>6}  ({_pct(count, verses)} of verses)")
    lines.append(
        f"  {'verified':<12} {totals['verified']:>6}  ({_pct(totals['verified'], verses)})"
    )
    lines.append(
        f"  {'needs_review':<12} {totals['needs_review']:>6}  ({unverified_gloss})"
    )
    lines.append(f"  {'unreadable':<12} {totals['unreadable']:>6}  (no sangamTamil)")
    if totals["outside_catalog"]:
        count = len(totals["outside_catalog"])
        label = f"readable but outside catalog.json's scope ({count})"
        lines.append(_listed(label, totals["outside_catalog"]))
    if totals["outside_catalog_unwritten"]:
        count = len(totals["outside_catalog_unwritten"])
        label = f"outside catalog.json's scope, not yet normalised ({count})"
        lines.append(_listed(label, totals["outside_catalog_unwritten"]))
    if totals["no_directory"]:
        lines.append(_listed("catalogued but no verses on disk", totals["no_directory"]))
    if totals["translation_gaps"]:
        count = len(totals["translation_gaps"])
        label = f"translation declared but absent ({count})"
        lines.append(_listed(label, totals["translation_gaps"]))
    if totals["translations_unmeasured"]:
        count = len(totals["translations_unmeasured"])
        label = f"translation declared, nothing measures it ({count})"
        lines.append(_listed(label, totals["translations_unmeasured"]))
    if totals["manifest_mismatches"]:
        lines.append(f"manifest disagrees with disk: {len(totals['manifest_mismatches'])}")
        lines.extend(f"  {line}" for line in totals["manifest_mismatches"])
    if totals["declared_vs_disk"]:
        count = len(totals["declared_vs_disk"])
        note = "canonical total is #197's decision"
        lines.append(f"catalog count differs from ingested verses ({count}); {note}")
        lines.extend(f"  {line}" for line in totals["declared_vs_disk"])
    if totals["bad_files"]:
        lines.append(f"malformed verse files: {len(totals['bad_files'])}")
        lines.extend(f"  {line}" for line in totals["bad_files"])
    return lines


def _table(works: list[WorkGaps]) -> list[str]:
    header = "| " + " | ".join(COLUMNS) + " |"
    rows = [header, COLUMN_RULE]
    for work in works:
        declared = "—" if work.declared_count is None else str(work.declared_count)
        cells = (
            f"`{work.id}`",
            work.availability,
            declared,
            str(work.verses),
            _coverage(work),
            str(work.has["sangamTamil"]),
            str(work.has["english"]),
            str(work.has["urai"] + work.has["yazhi_urai"]),
            str(work.verified),
        )
        rows.append("| " + " | ".join(cells) + " |")
    return rows


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Count the missing text, translation, commentary and review per work."
    )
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
                    "coverage": _coverage_parts(w),
                    "translations": w.translations,
                    "verses": w.verses,
                    "has": w.has,
                    "verified": w.verified,
                    "needs_review": w.needs_review,
                }
                for w in works
            ],
        }
        json.dump(payload, sys.stdout, ensure_ascii=False, indent=2)
        sys.stdout.write("\n")
        return 0

    if args.markdown:
        # Indented summary lines are the per-layer counts and the detail under
        # a heading; nest them so the pasted block reads as one list rather
        # than as loose bullets.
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

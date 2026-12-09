"""Collection-level metadata for Avai (Phase 2A).

Read-only, deterministic, dependency-free. Two kinds of fact are kept strictly
apart:

* **Corpus facts** — record count, numbering range and gaps, tiṇai
  distribution, poet coverage — are *derived* from the normalized records and
  are never copied into a data file that a pipeline run could overwrite. The
  records are indexed once at import (``_RECORDS_BY_WORK``); the facts
  themselves are recomputed from that index on every call.
* **Editorial facts** — a canonical literary total and its provenance — live
  only in ``data/knowledge/collection_facts.json``, a hand-owned file.
  ``canonicalCount`` is ``null`` until an authorised reviewer supplies a
  source; a corpus count is never presented as a canonical count.

Generated artefacts (``manifest.json``, ``graph.json``, ``datapackage.json``)
are read for cross-checking only. A disagreement with the derived count is
exposed in ``consistency`` instead of being silently accepted. Each generated
artefact reports three separate facts — ``exists``, ``readable`` and
``available`` — so provenance and the consistency check can never disagree
about the same file.

No routing, prompt, citation-validator, gate or API behaviour is wired to these
tools here; Phase 2A only makes the data reachable and testable.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Optional

from ..poem_names import (
    CANONICAL_WORK_IDS,
    TAMIL_WORK_ALIASES,
    is_ambiguous,
    resolve_work,
)
from .corpus import DATA_TEXTS, _VERSE_INDEX

DATA_ROOT = Path(__file__).resolve().parents[3] / "data"
MANIFEST_FILE = DATA_ROOT / "pipeline" / "manifest.json"
GRAPH_FILE = DATA_ROOT / "knowledge" / "graph.json"
FACTS_FILE = DATA_ROOT / "knowledge" / "collection_facts.json"

# How many poets the profile summarises. ``list_poets`` returns the full index,
# capped at ``_MAX_POETS`` per call so one tool result cannot flood a context.
_PROFILE_TOP_POETS = 10
_MAX_POETS = 200

# Some normalized records carry an explicit "author unknown" sentence instead of
# a null poet. That is an absence of attribution, not a poet: listing it would
# fabricate an author. The markers cover the four phrasings that occur in the
# corpus and the common negative-verb forms a future import could introduce:
#   ஆசிரியர் பெயர் தெரியவில்லை.   பாடியவர் பெயர் தெரியவில்லை.
#   ஆசிரியர் அறியப்படவில்லை.      பாடியவர் பெயர் கிடைக்கவில்லை.
#   தெரியாத / தெரியாது             அறியப்படாத / அறியப்படாது
#   கிடைக்காத / கிடைக்காது         அறியோம்
# Tamil markers match only at the end of the trimmed author string, not anywhere
# inside it, so a legitimate name containing a marker mid-string is not rejected.
# The English sentinels are whole-string, casefolded matches, never substrings.
# Corpus-wide guards pin the currently classified set and record counts.
_UNKNOWN_AUTHOR_MARKERS = (
    "தெரியவில்லை",
    "தெரியாத",
    "தெரியாது",
    "அறியப்படவில்லை",
    "அறியப்படாத",
    "அறியப்படாது",
    "கிடைக்கவில்லை",
    "கிடைக்காத",
    "கிடைக்காது",
    "அறியோம்",
)
_UNKNOWN_AUTHOR_SENTINELS = frozenset(
    {"unknown", "unknown author", "author unknown", "unknown poet"}
)
_UNKNOWN_AUTHOR_TRAILING = " .!?…"

_TAMIL_BY_WORK = {work_id: tamil for tamil, work_id in TAMIL_WORK_ALIASES}


def _display(work: str) -> dict:
    """Return the bilingual display block for a work, without inventing a name.

    Only works with a curated Tamil alias carry a Tamil display name. For the
    rest ``ta`` is ``None`` and ``taAvailable`` is ``False``: transliterating,
    guessing or borrowing an unrelated name would present unverified Tamil
    metadata as if it were corpus fact. ``taReason`` makes the absence
    explicit instead of leaving a bare ``null`` for a caller to misread.
    """
    tamil = _TAMIL_BY_WORK.get(work)
    return {
        "ta": tamil,
        "en": work,
        "taAvailable": tamil is not None,
        "taReason": None if tamil is not None else "tamil_display_unavailable",
    }


def _load_json(path: Path) -> dict:
    """Read a JSON file, returning ``{}`` when it is missing or unreadable.

    A broken optional metadata source must never take the service down; the
    profile reports it as unavailable instead.
    """
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


_MANIFEST = _load_json(MANIFEST_FILE)
_GRAPH = _load_json(GRAPH_FILE)
_EDITORIAL = _load_json(FACTS_FILE)


def _index_records_by_work() -> dict[str, list[dict]]:
    """Group the already-loaded verse index by work id."""
    grouped: dict[str, list[dict]] = {}
    for verse in _VERSE_INDEX.values():
        work = verse.get("poem")
        if work:
            grouped.setdefault(work, []).append(verse)
    return grouped


_RECORDS_BY_WORK = _index_records_by_work()


def _normalise_poet(value: Optional[str]) -> str:
    """Trim a corpus poet string and drop the trailing colophon period."""
    if not value:
        return ""
    return value.strip().rstrip(".").strip()


def _is_unknown_author_text(normalised: str) -> bool:
    """True when an author string is an explicit absence-of-attribution phrase."""
    text = normalised.rstrip(_UNKNOWN_AUTHOR_TRAILING)
    if text.casefold() in _UNKNOWN_AUTHOR_SENTINELS:
        return True
    return any(text.endswith(marker) for marker in _UNKNOWN_AUTHOR_MARKERS)


def _poet_kind(value: Optional[str]) -> str:
    """Classify a raw ``poet`` value: ``named``, ``unknown`` or ``none``."""
    normalised = _normalise_poet(value)
    if not normalised:
        return "none"
    if _is_unknown_author_text(normalised):
        return "unknown"
    return "named"


def _unresolved(poem: str) -> dict:
    return {
        "error": f"தொகுப்பு கண்டுபிடிக்கப்படவில்லை: {poem!r}",
        "reason": "ambiguous_alias" if is_ambiguous("work", poem) else "unresolved_argument",
        "expected": list(CANONICAL_WORK_IDS),
    }


def _artifact_state(path: Path, expected_type: type) -> dict:
    """Report three independent facts about a generated JSON artefact.

    ``exists``   — the file is on disk.
    ``readable`` — it parses as JSON of the expected top-level type.
    ``payload``  — the parsed value, or ``None``.

    Existence and readability are kept apart because they fail differently: a
    missing file means the pipeline never ran, a malformed one means it ran
    badly. Collapsing the two into a single boolean is what let the provenance
    block and the consistency check disagree about the same file.
    """
    if not path.exists():
        return {"exists": False, "readable": False, "payload": None}
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"exists": True, "readable": False, "payload": None}
    if not isinstance(payload, expected_type):
        return {"exists": True, "readable": False, "payload": None}
    return {"exists": True, "readable": True, "payload": payload}


def _datapackage_state(work: str) -> dict:
    """Datapackage state, with ``available`` meaning *usable by the check*.

    ``available`` is true only when the file parses *and* carries the
    ``stats.records`` field the consistency check compares. Provenance reports
    this same value, so a present-but-corrupt datapackage cannot be described
    as available while the check calls it unavailable.
    """
    state = _artifact_state(DATA_TEXTS / work / "datapackage.json", dict)
    records = ((state["payload"] or {}).get("stats") or {}).get("records")
    state["records"] = records
    state["available"] = records is not None
    return state


def _combined_poet_counts(records: list) -> dict:
    """Classify the *combined* per-work JSON's poet fields with the same rules.

    The pipeline writes ``data/texts/<work>/<work>.json`` and builds the manifest
    ledger from it. That file represents most "author unknown" records as
    ``null`` but keeps some as text, so comparing it to the normalized files
    requires classifying both shapes the same way.
    """
    counts = {"rawAuthorText": 0, "named": 0, "explicitUnknown": 0, "noPoet": 0,
              "records": len(records)}
    for record in records:
        if record.get("poet"):
            counts["rawAuthorText"] += 1
        kind = _poet_kind(record.get("poet"))
        counts["named" if kind == "named" else "explicitUnknown" if kind == "unknown" else "noPoet"] += 1
    return counts


def _combined_state(work: str) -> dict:
    """Combined-file state, with ``available`` meaning *usable by the check*."""
    state = _artifact_state(DATA_TEXTS / work / f"{work}.json", list)
    counts = _combined_poet_counts(state["payload"]) if state["readable"] else None
    state["poetCounts"] = counts
    state["available"] = counts is not None
    return state


def _corpus_facts(work: str) -> dict:
    records = _RECORDS_BY_WORK.get(work, [])
    numbers = sorted(
        record["number"] for record in records if isinstance(record.get("number"), int)
    )
    number_set = set(numbers)
    missing = (
        [n for n in range(numbers[0], numbers[-1] + 1) if n not in number_set]
        if numbers
        else []
    )
    tinai_counts = Counter(record.get("tinai") or "unknown" for record in records)
    return {
        "corpusCount": len(records),
        "numberRange": {"min": numbers[0], "max": numbers[-1]} if numbers else None,
        "missingNumbers": missing,
        "tinaiCounts": {key: tinai_counts[key] for key in sorted(tinai_counts)},
    }


def _poet_facts(work: str) -> tuple[dict, list[dict]]:
    """Return ``(poetIndex, full_poet_list)`` derived from the records."""
    records = _RECORDS_BY_WORK.get(work, [])
    counts: Counter[str] = Counter()
    named = unknown = none = 0
    for record in records:
        kind = _poet_kind(record.get("poet"))
        if kind == "named":
            named += 1
            counts[_normalise_poet(record.get("poet"))] += 1
        elif kind == "unknown":
            unknown += 1
        else:
            none += 1

    poets = [
        {"poet": poet, "count": count}
        for poet, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]
    available = bool(poets)
    poet_index = {
        "available": available,
        "distinct": len(poets),
        "coverage": {
            # ``withPoet`` counts *named* attributions only; unknown-author
            # sentences live in ``explicitUnknown`` and are never poets.
            "withPoet": named,
            "explicitUnknown": unknown,
            "noPoet": none,
            # Author-text fields of any kind (named + explicit-unknown), i.e.
            # records where the corpus says *something* about authorship.
            "authorTextFields": named + unknown,
            "records": len(records),
        },
        "top": poets[:_PROFILE_TOP_POETS],
        "reason": None if available else "corpus_attribution_absent",
    }
    return poet_index, poets


def _source_checks(
    work: str, corpus: dict, coverage: dict, package: dict, combined: dict
) -> list[dict]:
    """Cross-check the derived facts against the generated artefacts.

    Poet checks compare like with like, because the normalized records and the
    combined per-work JSON encode "author unknown" differently:

    * ``manifest_poet_coverage`` — the manifest's ``withPoet`` is a *raw author
      text* count, so it is compared with the combined file it was built from
      (``rawAuthorText``), never with the named-poet count.
    * ``combined_poet_attribution`` — the combined file's *named* attributions,
      classified with the same markers, are compared with the normalized
      records' ``withPoet``. This is what proves normalisation did not lose or
      invent attributions.
    """
    checks: list[dict] = []

    manifest_counts = (_MANIFEST.get("versesPerPoem") or {}).get(work)
    checks.append(
        {
            "source": "manifest",
            "file": "data/pipeline/manifest.json",
            "field": f"versesPerPoem.{work}",
            "value": manifest_counts,
            "expected": corpus["corpusCount"],
            "status": "unavailable" if manifest_counts is None
            else ("match" if manifest_counts == corpus["corpusCount"] else "discrepancy"),
        }
    )

    package_records = package["records"]
    checks.append(
        {
            "source": "datapackage",
            "file": f"data/texts/{work}/datapackage.json",
            "field": "stats.records",
            "value": package_records,
            "expected": corpus["corpusCount"],
            "status": "unavailable" if package_records is None
            else ("match" if package_records == corpus["corpusCount"] else "discrepancy"),
        }
    )

    graph_node = next(
        (node for node in (_GRAPH.get("nodes") or []) if node.get("id") == f"poem:{work}"),
        None,
    )
    graph_weight = graph_node.get("weight") if graph_node else None
    checks.append(
        {
            "source": "graph",
            "file": "data/knowledge/graph.json",
            "field": f"poem:{work}.weight",
            "value": graph_weight,
            "expected": corpus["corpusCount"],
            "status": "unavailable" if graph_weight is None
            else ("match" if graph_weight == corpus["corpusCount"] else "discrepancy"),
        }
    )

    counts = combined["poetCounts"]
    ledger = ((_MANIFEST.get("poetCoveragePerPoem") or {}).get(work) or {})
    manifest_with = ledger.get("withPoet")
    combined_raw = counts["rawAuthorText"] if counts else None
    checks.append(
        {
            "source": "manifest_poet_coverage",
            "file": "data/pipeline/manifest.json",
            "field": f"poetCoveragePerPoem.{work}.withPoet",
            "value": manifest_with,
            "expected": combined_raw,
            "status": "unavailable" if manifest_with is None or combined_raw is None
            else ("match" if manifest_with == combined_raw else "discrepancy"),
        }
    )

    combined_named = counts["named"] if counts else None
    checks.append(
        {
            "source": "combined_poet_attribution",
            "file": f"data/texts/{work}/{work}.json",
            "field": "poet (named attributions)",
            "value": combined_named,
            "expected": coverage["withPoet"],
            "status": "unavailable" if combined_named is None
            else ("match" if combined_named == coverage["withPoet"] else "discrepancy"),
        }
    )
    return checks


def get_collection_profile(poem: str) -> dict:
    """Return corpus-derived and editorially-established facts about one work.

    Use this for collection-level questions (poem counts, numbering gaps, the
    set of tiṇais in a work, poet coverage) instead of an individual verse
    lookup. ``corpusCount`` is what this repository actually holds;
    ``canonicalCount`` is the literary total and stays ``null`` until a
    reviewed source records it. Never present one as the other. When poet
    attribution is absent the profile says so explicitly rather than returning
    an empty list that could be mistaken for "no poets".

    Args:
        poem: work name in Tamil, Romanised or English, e.g. "குறுந்தொகை".
    """
    work = resolve_work(poem)
    if work is None:
        return _unresolved(poem)

    corpus = _corpus_facts(work)
    poet_index, _ = _poet_facts(work)
    editorial_entry = ((_EDITORIAL.get("works") or {}).get(work) or {})
    editorial_available = bool(editorial_entry)

    canonical_count = editorial_entry.get("canonicalCount")
    count_source = editorial_entry.get("countSource")
    review_status = editorial_entry.get("reviewStatus") or (
        "not_curated" if not editorial_available else "unreviewed"
    )

    package = _datapackage_state(work)
    combined = _combined_state(work)
    checks = _source_checks(work, corpus, poet_index["coverage"], package, combined)
    editorial_status = "match" if editorial_available else "unavailable"
    if canonical_count is not None and count_source is None:
        editorial_status = "discrepancy"
    checks.append(
        {
            "source": "editorial",
            "file": "data/knowledge/collection_facts.json",
            "field": f"works.{work}",
            "value": canonical_count,
            "expected": None,
            "status": editorial_status,
        }
    )
    discrepancies = [check for check in checks if check["status"] == "discrepancy"]

    return {
        "poem": work,
        "display": _display(work),
        "collection": editorial_entry.get("collection"),
        "corpusCount": corpus["corpusCount"],
        "numberRange": corpus["numberRange"],
        "missingNumbers": corpus["missingNumbers"],
        "canonicalCount": canonical_count,
        "countSource": count_source,
        "reviewStatus": review_status,
        "tinaiCounts": corpus["tinaiCounts"],
        "poetIndex": poet_index,
        "provenance": {
            "corpus": {
                "file": f"data/texts/{work}/normalized/",
                "derivation": "corpus_derived",
                "records": corpus["corpusCount"],
            },
            "manifest": {
                "file": "data/pipeline/manifest.json",
                "derivation": "generated",
                "available": bool(_MANIFEST),
            },
            "datapackage": {
                "file": f"data/texts/{work}/datapackage.json",
                "derivation": "generated",
                "exists": package["exists"],
                "readable": package["readable"],
                "available": package["available"],
            },
            "combined": {
                "file": f"data/texts/{work}/{work}.json",
                "derivation": "generated",
                "exists": combined["exists"],
                "readable": combined["readable"],
                "available": combined["available"],
            },
            "graph": {
                "file": "data/knowledge/graph.json",
                "derivation": "generated",
                "available": bool(_GRAPH),
            },
            "editorial": {
                "file": "data/knowledge/collection_facts.json",
                "field": f"works.{work}",
                "derivation": "editorial",
                "available": editorial_available,
            },
        },
        "consistency": {
            "consistent": not discrepancies,
            "checks": checks,
            "discrepancies": discrepancies,
        },
    }


def list_poets(poem: str, limit: int = 50) -> dict:
    """List the poets attributed to one work in the corpus, with counts.

    Derived from the per-record ``poet`` field, not from the knowledge graph
    (which keeps only the top 40 poets). When a work has no attribution — for
    example Purananuru, whose records all carry a null poet — the result says
    ``available: false`` with the coverage numbers, so a caller can report the
    corpus limitation instead of inventing names.

    Args:
        poem: work name in Tamil, Romanised or English, e.g. "புறநானூறு".
        limit: maximum number of poets to return (1-200, clamped).
    """
    work = resolve_work(poem)
    if work is None:
        return _unresolved(poem)

    limit = max(1, min(int(limit), _MAX_POETS))
    poet_index, poets = _poet_facts(work)
    return {
        "poem": work,
        "display": _display(work),
        "available": poet_index["available"],
        "reason": poet_index["reason"],
        "coverage": poet_index["coverage"],
        "distinct": poet_index["distinct"],
        "poets": poets[:limit],
    }


__all__ = ["get_collection_profile", "list_poets"]

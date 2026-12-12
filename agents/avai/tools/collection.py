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
  ``canonicalCount`` is ``null`` until a documented edition supplies the total;
  a corpus count is never presented as a canonical count. The file records the
  evidence (edition, link, any divergence note, reviewer, date) and this module
  derives the review status from it, so an entry cannot declare a sign-off it
  has not received (see ``_editorial_state``).

Generated artefacts (``manifest.json``, ``graph.json``, ``datapackage.json``)
are read for cross-checking only. A disagreement with the derived count is
exposed in ``consistency`` instead of being silently accepted. Each generated
artefact reports three separate facts — ``exists``, ``readable`` and
``available`` — so provenance and the consistency check can never disagree
about the same file. ``consistency`` also keeps *agreement* apart from
*coverage*: ``consistent`` means the checks that ran agree, ``complete`` means
all of them ran, and ``verdict`` is the two together. A source that cannot be
read is reported as ``partial``, never as a clean bill of health. ``graph.json`` is read through ``tools.graph``'s single
import-time cache instead of a second copy, so the two modules cannot disagree
about whether the graph loaded (#194 keeps one surface to remove, not two).

No routing, prompt, citation-validator, gate or API behaviour is wired to these
tools here; Phase 2A only makes the data reachable and testable.
"""

from __future__ import annotations

import json
import logging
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
from .graph import static_graph

DATA_ROOT = Path(__file__).resolve().parents[3] / "data"
MANIFEST_FILE = DATA_ROOT / "pipeline" / "manifest.json"
FACTS_FILE = DATA_ROOT / "knowledge" / "collection_facts.json"

logger = logging.getLogger(__name__)

# How many poets the profile summarises. ``list_poets`` returns the full index,
# capped at ``_MAX_POETS`` per call so one tool result cannot flood a context.
# ``_DEFAULT_POET_LIMIT`` is also the fallback when a caller supplies a limit the
# function cannot use: a model may pass ``null`` or a non-numeric string, and a
# tool must answer rather than raise mid-conversation.
_PROFILE_TOP_POETS = 10
_MAX_POETS = 200
_DEFAULT_POET_LIMIT = 50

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
    profile reports it as unavailable instead. The failure is *logged*: a silently
    empty manifest leaves two of the six consistency checks unrun, and an operator
    should learn that from the log rather than from a caller noticing. The line is
    emitted once per import, not once per request: this reads at import by design.
    """
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("collection metadata unreadable: %s (%s)", path, exc)
        return {}


_MANIFEST = _load_json(MANIFEST_FILE)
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
        "error": f"தொகுப்பைக் கண்டுபிடிக்க முடியவில்லை: {poem!r}",
        "reason": "ambiguous_alias" if is_ambiguous(poem) else "unresolved_argument",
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


# Some source pages print a sentence where a verse was lost, and normalisation
# stores it verbatim. A record like that exists but carries no poem: counting it
# as held text would overstate the corpus by exactly the verses it is missing.
# The whole ``sangamTamil`` field must match, so a real verse *line* that happens
# to contain the words is never reclassified (kurunthokai 201 ends with a poet
# line, not one of these sentences).
_PLACEHOLDER_TEXTS = frozenset(
    {"பாடல் கிடைக்கவில்லை", "பாடல் கிடைக்காது", "பாடல் கிடைத்தில", "பாடல் கிடைக்காத பாடல்"}
)


def _is_placeholder(record: dict) -> bool:
    """True when the record's whole verse text is a "poem not available" sentence."""
    text = (record.get("sangamTamil") or "").strip().rstrip(".!")
    return text in _PLACEHOLDER_TEXTS


def _corpus_facts(work: str) -> dict:
    """Count what this repository holds, separating records from poems.

    ``corpusCount`` is the number of records. ``heldTexts`` is how many of them
    carry an actual verse: a placeholder record keeps the numbering honest while
    admitting the poem is absent, so the two counts differ exactly where text is
    missing. A caller that reports ``corpusCount`` as "poems we have" overstates
    the corpus by ``len(placeholderNumbers)``.
    """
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
    placeholders = sorted(
        record["number"]
        for record in records
        if isinstance(record.get("number"), int) and _is_placeholder(record)
    )
    tinai_counts = Counter(record.get("tinai") or "unknown" for record in records)
    return {
        "corpusCount": len(records),
        "heldTexts": len(records) - len(placeholders),
        "placeholderNumbers": placeholders,
        "numberRange": {"min": numbers[0], "max": numbers[-1]} if numbers else None,
        "missingNumbers": missing,
        "tinaiCounts": {key: tinai_counts[key] for key in sorted(tinai_counts)},
    }


# The locator a work may carry instead of a verse number. A work is only given a
# scheme when *every* record agrees, so a mixed work degrades to ``none`` rather
# than picking whichever field happened to appear first.
_NUMBERING_SCHEMES = (
    ("verse", ("number",)),
    ("line_range", ("lineStart", "lineEnd")),
    ("section", ("sectionNumber",)),
)

# Editorial review states. ``reviewed`` is the only state in which a canonical
# total counts as signed off, and it needs a named reviewer *and* a date, so the
# file cannot declare a sign-off it has not received. The status is derived by
# ``_editorial_state`` and never read back from the file as authority (#197).
_REVIEW_STATUSES = ("not_curated", "unreviewed", "source_recorded", "reviewed")


def _editorial_state(work: str, corpus: dict) -> dict:
    """Derive the editorial block and the review state for one work.

    The curated file records *evidence*; this function decides what the evidence
    is worth. Three things are returned for a caller:

    * ``canonical`` — the literary total, its documented source, and the
      divergence from this repository's ``corpusCount``. ``delta`` is
      ``canonicalCount - corpusCount``, so a positive value means the corpus
      holds fewer poems than the literature, not that the total is wrong.
    * ``review`` — the derived status, the status the file declares, and the
      blockers still standing between the two. An unsigned but documented total
      is ``source_recorded``: citable, and explicitly not yet signed off.
    * ``reason`` — set only when the entry is *inconsistent* (a total without a
      document, a source without a total, an unexplained divergence, or a
      declaration that disagrees with the derived status). Being unsigned is a
      review task, not a data defect, so it is never reported here.

    ``reviewed`` requires all of: an integer ``canonicalCount``, a
    ``countSource`` naming a documented edition, a ``countSourceUrl`` linking to
    it, a named ``reviewer`` and a ``reviewedOn`` date.

    A note is required whenever the numbers do not tell the whole story — a real
    gap (``delta != 0``) *or* placeholder records, where the record count matches
    the canon while the text does not.
    """
    entry = ((_EDITORIAL.get("works") or {}).get(work) or {})
    available = bool(entry)

    canonical_count = entry.get("canonicalCount")
    # ``bool`` is an ``int`` subclass: ``True`` must never read as a total.
    has_total = isinstance(canonical_count, int) and not isinstance(canonical_count, bool)
    source = entry.get("countSource") or None
    source_url = entry.get("countSourceUrl") or None
    note = entry.get("divergenceNote") or None
    # A whitespace-only value is not a name or a date; strip before judging it.
    reviewer = (entry.get("reviewer") or "").strip() or None
    reviewed_on = (entry.get("reviewedOn") or "").strip() or None
    declared = entry.get("reviewStatus")

    signed = bool(reviewer) and bool(reviewed_on)
    documented = has_total and bool(source) and bool(source_url)
    delta = canonical_count - corpus["corpusCount"] if has_total else None
    # Records that carry no poem. With a placeholder the record count can equal
    # the canonical total while the edition is still holding text we lack, so a
    # count match alone is not the whole story.
    content_gap = bool(corpus["placeholderNumbers"])
    unexplained = note is None and (bool(delta) or content_gap)

    if not available:
        status = "not_curated"
    elif documented and signed:
        status = "reviewed"
    elif has_total or source:
        status = "source_recorded"
    else:
        status = "unreviewed"

    blockers: list[str] = []
    if available:
        if not has_total:
            blockers.append("canonical_count_missing")
        if has_total and not source:
            blockers.append("count_source_missing")
        if source and not source_url:
            blockers.append("count_source_url_missing")
        if has_total and unexplained:
            blockers.append("divergence_unexplained")
        if not reviewer:
            blockers.append("reviewer_missing")
        if not reviewed_on:
            blockers.append("reviewed_on_missing")

    reason = None
    if available:
        if has_total != bool(source):
            reason = "incomplete_editorial_pair"
        elif has_total and not source_url:
            # The total must be traceable to a document, not just labelled with
            # one. The link is what makes "names a documented edition" checkable.
            reason = "count_source_url_missing"
        elif has_total and unexplained:
            reason = "divergence_unexplained"
        elif declared not in _REVIEW_STATUSES:
            reason = "unknown_review_status"
        elif declared != status:
            reason = "review_status_stale"

    return {
        "available": available,
        "entry": entry,
        "canonical": {
            "count": canonical_count if has_total else None,
            "delta": delta,
            "heldTexts": corpus["heldTexts"],
            "source": source,
            "sourceUrl": source_url,
            # ``explained`` follows the note, not the size of the gap: a lost
            # verse with no explanation is still unexplained.
            "explained": None if not has_total else not unexplained,
            "note": note,
        },
        "review": {
            "status": status,
            "declaredStatus": declared,
            "signed": signed,
            "reviewer": reviewer,
            "reviewedOn": reviewed_on,
            "blockers": blockers,
        },
        "reason": reason,
    }


def _reviewed_range(state: dict) -> Optional[dict]:
    """Return an explicitly reviewed verse range, or ``None``.

    A range is only usable when all three hold:

    1. the editorial entry exists,
    2. it is *signed off*: a named reviewer and a review date. The previous gate
       accepted the file's own ``reviewStatus: "reviewed"`` string, which let an
       entry vouch for itself; sign-off evidence is now required (#197), and
    3. the range is well formed: integer ``min``/``max``, ``1 <= min <= max``.

    An unsigned or malformed range must never be presented as verified, so every
    other case returns ``None`` and the caller keeps ``boundaryCheck`` unknown.
    ``bool`` is rejected explicitly: it is an ``int`` subclass, and ``True`` is
    not a verse number.
    """
    if not state["available"] or not state["review"]["signed"]:
        return None
    reviewed = state["entry"].get("reviewedNumberRange")
    if not isinstance(reviewed, dict):
        return None
    low, high = reviewed.get("min"), reviewed.get("max")
    for value in (low, high):
        if not isinstance(value, int) or isinstance(value, bool):
            return None
    if low < 1 or high < low:
        return None
    return {"min": low, "max": high}


def _numbering_facts(records: list, reviewed: Optional[dict]) -> dict:
    """Describe how a work is numbered, without asserting unverified boundaries.

    ``observedRange`` is what this corpus happens to hold — an observation, not
    an authority. ``missingNumbers`` (returned separately) only ever describes
    gaps *between* the observed minimum and maximum, so a lost first or last
    verse is invisible there.

    The observed range is derived from ``record["number"]`` only. The ten
    line-numbered idylls and the three section-numbered epics therefore report
    ``observedRange: None`` and ``missingNumbers: []`` because **verse numbering
    was not measured for them at all** — not because they have no gaps.
    ``scheme`` is what distinguishes the two readings; do not treat an empty
    ``missingNumbers`` as evidence of completeness. That is why ``boundaryCheck`` stays ``unknown``
    unless an editorial entry supplies a reviewed range: nothing in the corpus
    alone can prove which verses were meant to exist.

    The same asymmetry makes ``boundaryCheck`` structurally unreachable for those
    thirteen works. ``verified``/``discrepancy`` need an ``observedRange``, and the
    observation is ``record["number"]`` only, so a fully reviewed range for a
    ``line_range`` or ``section`` work stays ``unknown`` no matter who signs it
    off. Editorial review alone cannot clear those boundaries; extending the
    observation to ``lineStart``/``lineEnd``/``sectionNumber`` is the work that
    would.

    Args:
        records: the normalized records of one work.
        reviewed: the reviewed range from ``_reviewed_range``, or ``None``.
    """
    if not records:
        return {
            "scheme": "none",
            "available": False,
            "reason": "no_records",
            "observedRange": None,
            "boundaryCheck": "unknown",
            "reviewedRange": None,
        }

    scheme = "none"
    for candidate, fields in _NUMBERING_SCHEMES:
        # ``bool`` is an ``int`` subclass: ``True`` must not read as a locator,
        # the same trap ``_reviewed_range`` guards against.
        if all(
            all(
                isinstance(record.get(f), int) and not isinstance(record.get(f), bool)
                for f in fields
            )
            for record in records
        ):
            scheme = candidate
            break

    numbers = sorted(
        record["number"] for record in records if isinstance(record.get("number"), int)
    )
    observed = {"min": numbers[0], "max": numbers[-1]} if numbers else None

    boundary = "unknown"
    if reviewed is not None and observed is not None:
        boundary = (
            "verified"
            if observed["min"] == reviewed["min"] and observed["max"] == reviewed["max"]
            else "discrepancy"
        )

    return {
        "scheme": scheme,
        "available": scheme != "none",
        "reason": None if scheme != "none" else "no_numbering_field",
        "observedRange": observed,
        "boundaryCheck": boundary,
        "reviewedRange": reviewed,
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


def _artifact_reason(state: dict) -> str:
    """Why a field read from an artefact cannot be used.

    ``absent`` is a deployment problem, ``unreadable`` a damaged file, and
    ``missing_field`` a file that parsed but carries no value to compare.
    """
    if not state["exists"]:
        return "absent"
    if not state["readable"]:
        return "unreadable"
    return "missing_field"


def _comparison(value, expected, *, missing_reason: str) -> tuple[str, Optional[str]]:
    """Return ``(status, reason)`` for one cross-check.

    ``reason`` is ``None`` for a check that ran, so a caller can read
    "``reason`` is not None" as "this source did not get compared".
    """
    if value is None:
        return "unavailable", missing_reason
    return ("match" if value == expected else "discrepancy"), None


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

    Every check carries a ``reason`` when it cannot compare, because a bare
    ``unavailable`` cannot separate the two cases that matter: a deployment that
    lost ``data/pipeline/`` and a corpus whose datapackage has no ``stats`` both
    read as "unavailable" today. ``absent``/``unreadable``/``missing_field`` name
    the cause; a source that is absent *by design* (no editorial entry yet) is
    ``status: absent`` and does not make the profile incomplete.
    """
    checks: list[dict] = []

    def check(
        source: str, file: str, field: str, value, expected, reason: str
    ) -> dict:
        """One cross-check: status, and the reason when it could not compare."""
        status, why = _comparison(value, expected, missing_reason=reason)
        return {
            "source": source,
            "file": file,
            "field": field,
            "value": value,
            "expected": expected,
            "status": status,
            "reason": why,
        }

    manifest_counts = (_MANIFEST.get("versesPerPoem") or {}).get(work)
    checks.append(
        check(
            "manifest",
            "data/pipeline/manifest.json",
            f"versesPerPoem.{work}",
            manifest_counts,
            corpus["corpusCount"],
            "missing_field" if _MANIFEST else "absent",
        )
    )

    checks.append(
        check(
            "datapackage",
            f"data/texts/{work}/datapackage.json",
            "stats.records",
            package["records"],
            corpus["corpusCount"],
            _artifact_reason(package),
        )
    )

    graph_payload = static_graph()
    graph_node = next(
        (
            node
            for node in (graph_payload.get("nodes") or [])
            if node.get("id") == f"poem:{work}"
        ),
        None,
    )
    graph_weight = graph_node.get("weight") if graph_node else None
    checks.append(
        check(
            "graph",
            "data/knowledge/graph.json",
            f"poem:{work}.weight",
            graph_weight,
            corpus["corpusCount"],
            "missing_field" if graph_payload else "absent",
        )
    )

    counts = combined["poetCounts"]
    ledger = ((_MANIFEST.get("poetCoveragePerPoem") or {}).get(work) or {})
    manifest_with = ledger.get("withPoet")
    combined_raw = counts["rawAuthorText"] if counts else None
    if not _MANIFEST:
        ledger_reason = "absent"
    else:
        ledger_reason = "unreadable" if not combined["readable"] else "missing_field"
    checks.append(
        check(
            "manifest_poet_coverage",
            "data/pipeline/manifest.json",
            f"poetCoveragePerPoem.{work}.withPoet",
            manifest_with if combined_raw is not None else None,
            combined_raw,
            ledger_reason,
        )
    )

    checks.append(
        check(
            "combined_poet_attribution",
            f"data/texts/{work}/{work}.json",
            "poet (named attributions)",
            counts["named"] if counts else None,
            coverage["withPoet"],
            _artifact_reason(combined),
        )
    )
    return checks


def get_collection_profile(poem: str) -> dict:
    """Return corpus-derived and editorially-established facts about one work.

    Use this for collection-level questions (poem counts, numbering gaps, the
    set of tiṇais in a work, poet coverage) instead of an individual verse
    lookup. ``corpusCount`` is what this repository actually holds;
    ``canonicalCount`` is the literary total, ``null`` unless a documented
    edition supplies it, and never copied from ``corpusCount``. Never present
    one as the other: ``canonical`` carries the source, the link and the
    explanation of any gap, and ``review`` carries the derived ``reviewStatus``
    (``not_curated``, ``unreviewed``, ``source_recorded`` or ``reviewed``) with
    the blockers still standing before a sign-off. When poet attribution is
    absent the profile says so explicitly rather than returning an empty list
    that could be mistaken for "no poets".

    Args:
        poem: work name in Tamil, Romanised or English, e.g. "குறுந்தொகை".
    """
    work = resolve_work(poem)
    if work is None:
        return _unresolved(poem)

    corpus = _corpus_facts(work)
    poet_index, _ = _poet_facts(work)
    editorial = _editorial_state(work, corpus)
    editorial_entry = editorial["entry"]
    editorial_available = editorial["available"]
    canonical = editorial["canonical"]
    review = editorial["review"]

    reviewed_range = _reviewed_range(editorial)
    numbering = _numbering_facts(_RECORDS_BY_WORK.get(work, []), reviewed_range)

    package = _datapackage_state(work)
    combined = _combined_state(work)
    checks = _source_checks(work, corpus, poet_index["coverage"], package, combined)
    if not _EDITORIAL:
        # The file itself is missing or unreadable: a deployment problem.
        editorial_status, editorial_reason = "unavailable", "absent"
    elif not editorial_available:
        # Not curated yet is the *expected* state for 35 of 39 works (#197). It
        # is reported, but it must not make the profile look broken.
        editorial_status, editorial_reason = "absent", "not_curated"
    else:
        # ``reason`` is set only for a real data problem: a total without a
        # document, a document without a total, an unexplained divergence, or a
        # declaration that disagrees with the derived status. An unsigned total
        # is a review task, and it is reported in ``review.blockers`` instead.
        editorial_status = "discrepancy" if editorial["reason"] else "match"
        editorial_reason = editorial["reason"]
    checks.append(
        {
            "source": "editorial",
            "file": "data/knowledge/collection_facts.json",
            "field": f"works.{work}",
            "value": canonical["count"],
            "expected": None,
            "status": editorial_status,
            "reason": editorial_reason,
        }
    )
    discrepancies = [check for check in checks if check["status"] == "discrepancy"]
    unavailable = [
        {"source": check["source"], "reason": check["reason"]}
        for check in checks
        if check["status"] == "unavailable"
    ]
    absent = [
        {"source": check["source"], "reason": check["reason"]}
        for check in checks
        if check["status"] == "absent"
    ]

    return {
        "poem": work,
        "display": _display(work),
        "collection": editorial_entry.get("collection"),
        "corpusCount": corpus["corpusCount"],
        "heldTexts": corpus["heldTexts"],
        "placeholderNumbers": corpus["placeholderNumbers"],
        "numberRange": corpus["numberRange"],
        "missingNumbers": corpus["missingNumbers"],
        "numbering": numbering,
        "canonicalCount": canonical["count"],
        "countSource": canonical["source"],
        "countSourceUrl": canonical["sourceUrl"],
        "reviewStatus": review["status"],
        "canonical": canonical,
        "review": review,
        "tinaiCounts": corpus["tinaiCounts"],
        "poetIndex": poet_index,
        "provenance": {
            "corpus": {
                "file": f"data/texts/{work}/normalized/",
                "derivation": "corpus_derived",
                "records": corpus["corpusCount"],
                "heldTexts": corpus["heldTexts"],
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
                "available": bool(static_graph()),
            },
            "editorial": {
                "file": "data/knowledge/collection_facts.json",
                "field": f"works.{work}",
                "derivation": "editorial",
                "available": editorial_available,
            },
        },
        "consistency": {
            # ``consistent`` answers "do the checks that ran agree?"; ``complete``
            # answers "did every check run?". Collapsing the two is how "all six
            # cross-checks agree" gets reported when only four ran — which is what
            # a runtime image without ``data/pipeline/`` would see.
            "verdict": "inconsistent" if discrepancies
            else ("partial" if unavailable else "consistent"),
            "consistent": not discrepancies,
            # A source that is absent *by design* is reported under ``absent`` and
            # does not make the profile incomplete; ``unavailable`` (with its
            # reason) is reserved for a source that should have been usable.
            "complete": not unavailable,
            "checks": checks,
            "discrepancies": discrepancies,
            "unavailable": unavailable,
            "absent": absent,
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
        limit: maximum number of poets to return. Values above 200 are clamped to
            200 and values below 1 to 1; ``None``, a non-numeric string, infinity
            or any other unusable value falls back to ``_DEFAULT_POET_LIMIT``
            instead of raising, so a malformed tool argument cannot break an
            answer. There is no cursor, so a work with more than 200 distinct
            poets (kurunthokai has 240) cannot have its tail listed; the result
            says ``truncated`` rather than implying the list is complete.
    """
    work = resolve_work(poem)
    if work is None:
        return _unresolved(poem)

    try:
        requested = int(limit)
    except (TypeError, ValueError, OverflowError):
        # ``int(float("inf"))`` raises OverflowError, and ``json.loads`` accepts
        # ``Infinity``/``1e999``, so an "unusable" limit really can arrive here.
        requested = _DEFAULT_POET_LIMIT
    limit = max(1, min(requested, _MAX_POETS))
    poet_index, poets = _poet_facts(work)
    return {
        "poem": work,
        "display": _display(work),
        "available": poet_index["available"],
        "reason": poet_index["reason"],
        "coverage": poet_index["coverage"],
        "distinct": poet_index["distinct"],
        "truncated": len(poets) > limit,
        "poets": poets[:limit],
    }


__all__ = ["get_collection_profile", "list_poets"]

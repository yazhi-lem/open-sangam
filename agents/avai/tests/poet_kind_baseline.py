"""Per-work poet-classification baseline for the corpus regression guard.

This is a *generated* baseline, not hand-written data: regenerate it with
``python -m avai.tests.poet_kind_baseline`` after a reviewed corpus change, and
include the diff in the same PR.

Design
------
One character per verse number, per work, in ascending verse order::

    N  the record's ``poet`` classifies as ``named``
    u  ... classifies as ``unknown`` (an explicit absence-of-attribution phrase)
    0  ... classifies as ``none`` (no poet field at all)
    .  ... there is no record at that verse number

Position ``i`` corresponds to verse number ``i + 1``. Records are located by the
trailing number of their id (``kurunthokai_100`` -> 100); the id's prefix is
ignored because several works store an id prefix that differs from the work id
(``ainthinaiappathu_001`` inside ``ainthinai-aimpathu``).

Why this exists
---------------
Per-work *counts* cannot detect a reclassification that a new record
compensates for: move one ``none`` record to ``named`` and add one new ``none``
record, and both class counts return to their previous values. Nothing falls, so
a monotonic count guard sees nothing. Comparing position by position does see it,
because the *existing* position changed while the *new* one landed on a ``.``.

What it protects — and what it does not
---------------------------------------
Protects: the classification assigned to each record that existed when the
baseline was generated. A change of class at a pinned position is a violation
whether or not other records were added or removed at the same time.

Does NOT protect:

* the *content* of a record (text, notes, sign-off) — only its poet class;
* a record whose id changes (that reads as a deletion plus an arrival);
* a new record's classification. Arrivals land on ``.`` positions and are
  therefore unchecked here; ``test_collection_profile._named_author_violations``
  is the correctness net for those;
* a work added after the baseline. Its positions are simply absent from this
  map, so it is unprotected until its own vector is regenerated in.

Boundary verses are unaffected by any of this: which verse *numbers* were
supposed to exist is an editorial fact, handled by the ``numbering`` block.
"""
from __future__ import annotations

import re
from collections.abc import Mapping

from avai.tools.collection import _poet_kind


ID_SUFFIX_RE = re.compile(r"^(?P<prefix>.+)_(?P<number>\d+)$")

# Symbol for each poet class, and the symbol marking "no record at this number".
CLASS_SYMBOLS = {"named": "N", "unknown": "u", "none": "0"}
ABSENT_SYMBOL = "."
ALLOWED_SYMBOLS = frozenset(CLASS_SYMBOLS.values()) | {ABSENT_SYMBOL}


def build_vectors(records_by_work: Mapping[str, list[dict]]) -> dict[str, str]:
    """Build the per-work classification vectors from normalized records.

    Deterministic: the output depends only on which record sits at which verse
    number, never on input order.

    Raises ``ValueError`` on any malformed record, never skipping one: a silent
    skip would shrink the baseline and hide exactly the class of change this
    guard exists to catch. The three rejected shapes are

    * an id with no numeric suffix (``kurunthokai_1a``);
    * two records in one work claiming the same verse number;
    * a verse number below 1 — ``0`` would land on the last position through
      negative indexing, and a sign cannot appear in the suffix at all, so a
      negative number is rejected earlier as a malformed id.

    Args:
        records_by_work: work id -> normalized records, each with ``id`` and an
            optional ``poet``.
    """
    vectors: dict[str, str] = {}
    for work in sorted(records_by_work):
        positions: dict[int, str] = {}
        for record in records_by_work[work]:
            verse_id = record.get("id")
            match = ID_SUFFIX_RE.match(str(verse_id or ""))
            if match is None:
                raise ValueError(
                    f"record id {verse_id!r} in {work!r} has no numeric suffix; "
                    "the classification baseline is positional and needs one"
                )
            number = int(match.group("number"))
            if number < 1:
                raise ValueError(
                    f"verse number {number} in {work!r} (record id {verse_id!r}) is below 1; "
                    "the classification baseline is 1-based, and a non-positive number "
                    "would be written to the wrong position by negative indexing"
                )
            if number in positions:
                raise ValueError(
                    f"duplicate verse number {number} in {work!r}; "
                    "the classification baseline needs unique positions"
                )
            positions[number] = CLASS_SYMBOLS[_poet_kind(record.get("poet"))]
        if not positions:
            continue
        vector = [ABSENT_SYMBOL] * max(positions)
        for number, symbol in positions.items():
            vector[number - 1] = symbol
        vectors[work] = "".join(vector)
    return vectors


def vector_violations(
    baseline: Mapping[str, str], current: Mapping[str, str]
) -> list[tuple[str, int, str]]:
    """Compare two vector sets position by position.

    Returns ``(work, verse_number, kind)`` for every existing classification that
    changed, where ``kind`` is ``reclassified``, ``deleted``, ``work_vanished``,
    or ``work_shrank``. A baseline ``.`` position that now holds a record is an
    arrival, not a violation, which is what lets the corpus grow.

    Args:
        baseline: the committed vectors.
        current: vectors built from the corpus under test.
    """
    violations: list[tuple[str, int, str]] = []
    for work in sorted(baseline):
        expected = baseline[work]
        actual = current.get(work)
        if actual is None:
            violations.append((work, 0, "work_vanished"))
            continue
        shared = min(len(expected), len(actual))
        for index in range(shared):
            was = expected[index]
            now = actual[index]
            if was == now or was == ABSENT_SYMBOL:
                continue
            violations.append(
                (work, index + 1, "reclassified" if now != ABSENT_SYMBOL else "deleted")
            )
        if len(actual) < len(expected):
            violations.append((work, len(actual) + 1, "work_shrank"))
    return violations


# Generated from the committed corpus. 39 works, 6189 positions,
# 9 vectors are non-uniform. Regenerate with ``python -m avai.tests.poet_kind_baseline``.
POET_KIND_VECTORS: dict[str, str] = {
    "acharakkovai": (
        "0000000000000000000000000000000000000000000000.0000000000000000."
        "00000000000000000000000000000000.000"
    ),
    "ainkurunooru": "N" * 500,
    "ainthinai-aimpathu": "0" * 49,
    "ainthinai-ezhupathu": (
        "000000000000000000000000..00000000000000000000000000000000000.00"
        "0000"
    ),
    "akananooru": (
        "NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNuNNuNNNNNNNNNNN"
        "NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNuNNNNNNNNNNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNNNN"
    ),
    "elathi": "0" * 80,
    "iniyavai-narpathu": "0" * 40,
    "inna-narpathu": "0" * 40,
    "kaar-narpathu": "0" * 40,
    "kainnilai": "0" * 60,
    "kalavazhi-narpathu": "0" * 40,
    "kalithokai": (
        ".NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNNNNNNNNNN"
    ),
    "kurinjipattu": "N" * 25,
    "kurunthokai": (
        "NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNuN"
        "NNNNNNNNuNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNu"
        "NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNuNNNNNN."
        "u0NNNuNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN0NNNNNNuNNNuNuNNN"
        "NNNNNNNNNNuNNNNNN"
    ),
    "maduraikanchi": "N" * 63,
    "malaipadukadam": "N" * 45,
    "manimekalai": "0" * 31,
    "mullaippattu": "N" * 18,
    "muthumozhikkanchi": "0" * 100,
    "naladiyar": "N" * 400,
    "nanmanikkadikai": "0" * 106,
    "natrinai": (
        "NNNNNNNuNuNNNNNNNNNNNuNNNNNNNNNNNNNNNNNNNNNNuuNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNNNNNNNuNNNNNNNuNNNNNNNNNNNNNNuuNNuNNNuNNNNNNNNNuuNN"
        "NNNuNuNNNNNNNNNNNNNNNNNNNNNNNNNuuuuuuuuuuuuuuuuuuuuuuuuuuuNNuuNu"
        "uNuNNNNNNNNNNNuNNNNNNNNNNNNNNNNNNNNNuNNNNuuNNNNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNNuNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNuNNNNNNNuNNNNNNNNNNNNuNNNNNNNuNNNNNNNNNNNNNNNNNNNNN"
        "uuNNNNNNNNNuNNuN"
    ),
    "nedunalvadai": "N" * 17,
    "paripadal": (
        "uNNNNNuNNNNNNNNNNNNNNuu"
    ),
    "pathitrupathu": (
        "..........NNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNNN"
        "NNNNNNNNNNNNNNNNNNNNNNNNNN"
    ),
    "pattinappalai": "N" * 30,
    "pazhamozhi-nanuru": (
        "0000000000000000000000000000000000000000000000000000000000000000"
        "0000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000.00000000000000000000.0000000000000.0"
        "0000000000000000000000000000000000000000000000000000000000000000"
        "0000000000000000000000000000000000000000000000000000000000000000"
        "000000000000000000000000000000000000000000000000000000000000.000"
        "000000000000000"
    ),
    "perumpanatrupadai": "0" * 41,
    "perunkathai": "0" * 99,
    "porunaratrupadai": "0" * 21,
    "purananooru": "0" * 400,
    "ramavataram": "0" * 125,
    "sirupanatrupadai": "0" * 25,
    "sirupanjamulam": "0" * 98,
    "thinaimalai-nurraimpathu": "0" * 153,
    "thinaimozhi-aimpathu": "0" * 50,
    "thirikadugam": "0" * 100,
    "thirukkural": "N" * 1330,
    "thirumurugatrupadai": "0" * 32,
}


def render(vectors: Mapping[str, str]) -> str:
    """Format vectors as the annotated ``POET_KIND_VECTORS`` literal.

    Pure, no I/O. The annotation is part of the emitted text because it is part of
    the committed block: without it, pasting the regenerated output over the
    module silently drops ``: dict[str, str]`` and the documented refresh is no
    longer byte-reproducible.
    """

    def literal(vector: str) -> str:
        if len(set(vector)) == 1:
            return f'"{vector[0]}" * {len(vector)}'
        chunks = [vector[i:i + 64] for i in range(0, len(vector), 64)]
        return "(\n{}\n    )".format(
            "\n".join(f'        "{chunk}"' for chunk in chunks)
        )

    lines = [f'    "{work}": {literal(vector)},' for work, vector in vectors.items()]
    return "POET_KIND_VECTORS: dict[str, str] = {\n" + "\n".join(lines) + "\n}"


def regenerate(records_by_work: Mapping[str, list[dict]]) -> str:
    """Rebuild the baseline literal from the corpus, then format it.

    The vectors are computed from ``records_by_work`` rather than read from
    ``POET_KIND_VECTORS``: a regenerator that re-formats the committed literal
    would print the stale vectors back after a corpus change and never fix
    anything. Callers must pass the live corpus — see ``__main__`` below.
    """
    return render(build_vectors(records_by_work))


if __name__ == "__main__":
    from avai.tools.collection import _RECORDS_BY_WORK

    print(regenerate(_RECORDS_BY_WORK))

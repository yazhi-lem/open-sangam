"""Shared isolation for the live runtime stores (issue #193).

``store.artifacts`` and ``store.interaction_graph`` persist to
``data/generated/``, which is meant to hold real ``/avai/ask`` traffic.
``POST /avai/ask`` schedules ``_capture_artifact`` as a background task
(``api/app.py``), so without these fixtures the suite appends to the live
dataset and rewrites the live graph — invisibly, because ``data/generated/`` is
gitignored and ``git status`` stays clean.

Both call sites read their module-level path constant at call time, so
patching the attribute (never importing the constant) is the seam. A test that
genuinely needs the real store must opt out explicitly and say why.

``store.records`` is the third runtime store: ``_capture_artifact`` also appends
the turn to the session's research record. It resolves its database URL at call
time, so the seam is ``AVAI_RECORDS_DATABASE_URL`` plus a dropped engine.
"""

import pytest

from avai.store import artifacts, interaction_graph, records


@pytest.fixture(autouse=True)
def _isolated_runtime_store(tmp_path, monkeypatch):
    """Point both stores at per-test temporary paths and start from an empty graph.

    Function scope on purpose: ``tmp_path`` is unique per test (so this stays
    correct if the suite is ever run under xdist), and ``monkeypatch`` restores
    the real constants *and* the real in-memory graph object on teardown — one
    test's traffic can never leak into the next, or back onto disk.
    """
    monkeypatch.setattr(artifacts, "DATASET_FILE", tmp_path / "agent_artifacts.jsonl")
    monkeypatch.setattr(
        interaction_graph, "GRAPH_FILE", tmp_path / "interaction_graph.json"
    )
    monkeypatch.setattr(
        interaction_graph, "_INTERACTION_GRAPH", interaction_graph._empty_graph()
    )
    # The write lockout a damaged file turns on (#150): a test that loads one
    # must not leave every later test's saves quietly skipped.
    monkeypatch.setattr(interaction_graph, "_LOAD_FAILED", False)
    monkeypatch.setenv(
        "AVAI_RECORDS_DATABASE_URL", f"sqlite:///{tmp_path / 'avai_records.sqlite3'}"
    )
    # The fallback path too: ``describe()`` probes the store, so a test that
    # clears the URL variables would otherwise create the live SQLite file the
    # deployed service reads (same reason as the constants above).
    monkeypatch.setattr(records, "DEFAULT_DB_FILE", tmp_path / "avai_records_default.sqlite3")
    monkeypatch.delenv("AVAI_RECORDS", raising=False)
    records.reset_engine()
    yield
    records.reset_engine()


# --------------------------------------------------------------------------- #
# Corpus-derived facts for the exact-reference tests
#
# Three test modules need the same two facts about the committed corpus: which
# works drop the hyphen in their record ids, and which integers a work actually
# uses as its locator. Deriving them here instead of hardcoding a list in each
# module keeps the guards honest — a tenth hyphen-stripped work, or a work whose
# numbering scheme changes, is picked up without editing three files.
# --------------------------------------------------------------------------- #


def _is_locator_int(value) -> bool:
    """True for a locator integer. ``bool`` is an ``int`` subclass, so exclude it."""
    return isinstance(value, int) and not isinstance(value, bool)


@pytest.fixture(scope="session")
def corpus_index():
    """The loaded normalised corpus (read-only)."""
    from avai.tools.corpus import _VERSE_INDEX

    return _VERSE_INDEX


@pytest.fixture(scope="session")
def hyphen_stripped_works(corpus_index):
    """Works whose stored record ids drop the canonical hyphen (``innanarpathu_005``)."""
    prefixes: dict[str, set[str]] = {}
    for verse in corpus_index.values():
        poem = verse.get("poem")
        if poem:
            prefixes.setdefault(poem, set()).add(
                str(verse.get("id") or "").rsplit("_", 1)[0]
            )
    return tuple(sorted(poem for poem, ids in prefixes.items() if ids != {poem}))


@pytest.fixture(scope="session")
def line_bearing_works(corpus_index):
    """Works that store ``lineStart``..``lineEnd`` ranges, sorted.

    These are the works an explicit line reference ("முல்லைப்பாட்டு 5-ஆம் வரி",
    "Kurinjipattu line 5") can be located in. Derived from the corpus rather than
    listed, so the tests follow the data; each affected module asserts the set is
    the ten idylls it expects.
    """
    works = set()
    for verse in corpus_index.values():
        start, end = verse.get("lineStart"), verse.get("lineEnd")
        if _is_locator_int(start) and _is_locator_int(end):
            works.add(verse.get("poem"))
    return tuple(sorted(work for work in works if work))


@pytest.fixture(scope="session")
def record_covering_line(corpus_index):
    """Return a lookup ``(work, line) -> record`` computed straight from the corpus.

    Deliberately not ``tools/corpus._LINE_SPANS``: the expected record for a line
    reference is recomputed from the records themselves, so the index under test
    cannot vouch for itself.
    """

    def lookup(work: str, line: int) -> dict:
        for verse in corpus_index.values():
            if verse.get("poem") != work:
                continue
            start, end = verse.get("lineStart"), verse.get("lineEnd")
            if _is_locator_int(start) and _is_locator_int(end) and start <= line <= end:
                return verse
        raise AssertionError(f"no record of {work} covers line {line}")

    return lookup


@pytest.fixture(scope="session")
def work_locators(corpus_index):
    """work id -> the sorted integers the corpus stores as that work's locator.

    ``number`` for the 26 verse-numbered works, ``sectionNumber`` for the 13
    section-numbered ones, so a test can ask for "the first/middle/last locator"
    of any work without knowing which scheme that work uses.
    """
    grouped: dict[str, set[int]] = {}
    for verse in corpus_index.values():
        poem = verse.get("poem")
        if not poem:
            continue
        locator = verse.get("number")
        if not isinstance(locator, int) or isinstance(locator, bool):
            locator = verse.get("sectionNumber")
        if isinstance(locator, int) and not isinstance(locator, bool):
            grouped.setdefault(poem, set()).add(locator)
    return {poem: tuple(sorted(values)) for poem, values in grouped.items()}


class _FocusFreeContext:
    """Stand-in for ADK's ReadonlyContext: a session with no focus hint."""

    state: dict = {}


def resolved_instruction(agent) -> str:
    """The instruction text an agent runs with, for a session with no focus.

    Poet agents take an ADK instruction *provider* (``instructions.focus_aware``)
    so the Agam/Puram focus hint can travel as instruction context rather than
    being prepended to the user turn (#288 review, item 5). A test that wants
    the persona text has to call the provider the way ADK does.
    """
    instruction = getattr(agent, "instruction", None)
    if callable(instruction):
        return instruction(_FocusFreeContext())
    return instruction or ""

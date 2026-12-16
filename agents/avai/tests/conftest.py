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
    monkeypatch.delenv("AVAI_RECORDS", raising=False)
    records.reset_engine()
    yield
    records.reset_engine()

"""#150: a swallowed failure must leave a trace.

The audit behind #150 found 33 handlers that swallowed errors with ``pass`` /
``continue``; seven were left on ``main``. Each one now logs a structured
warning — with the file or the request id, and never with user or model text —
and the two that matter most are pinned here: a damaged interaction-graph file,
and a malformed proposal JSON from the model.
"""

from __future__ import annotations

import pytest

from avai import callbacks, telemetry
from avai.citation_validator import parse_raw_proposal
from avai.rate_limit import AsyncRateLimiter
from avai.store import interaction_graph

GRAPH_LOGGER = "avai.store.interaction_graph"


def _records(caplog, name: str) -> list:
    return [record for record in caplog.records if record.name == name]


@pytest.mark.parametrize(
    "damaged_text",
    [
        "{not json",
        "[]",
        '{"nodes": 3, "edges": []}',
    ],
    ids=["unparseable", "not-an-object", "non-list-nodes"],
)
def test_a_damaged_graph_file_is_reported_once_and_kept(
    monkeypatch, caplog, damaged_text
):
    """#150 M1: noticed, logged naming the file, and never overwritten.

    Before the fix, ``_load`` returned an empty graph and the next save wrote it
    over the damaged file, so the one recoverable copy was destroyed silently.
    """
    damaged = interaction_graph.GRAPH_FILE
    damaged.write_text(damaged_text, encoding="utf-8")
    monkeypatch.setattr(interaction_graph, "_LOAD_FAILED", False)

    with caplog.at_level("WARNING", logger=GRAPH_LOGGER):
        monkeypatch.setattr(
            interaction_graph, "_INTERACTION_GRAPH", interaction_graph._load()
        )
        interaction_graph.record_interaction(
            "avvaiyar", [{"poem": "kurunthokai", "tinai": "kurinji"}]
        )

    records = _records(caplog, GRAPH_LOGGER)
    assert len(records) == 1, "one warning for the damaged file, not one per turn"
    assert str(damaged) in records[0].getMessage()
    assert records[0].act == "interaction_graph_load"
    assert records[0].graph_file == str(damaged)
    assert damaged.read_text(encoding="utf-8") == damaged_text, (
        "the damaged file must be kept, not replaced with an empty graph"
    )


def test_a_failed_graph_write_is_logged_and_does_not_raise(monkeypatch, caplog):
    """#150: a turn that could not be persisted says so instead of vanishing."""

    def _disk_full():
        raise OSError("no space left on device")

    monkeypatch.setattr(interaction_graph, "_save", _disk_full)

    with caplog.at_level("WARNING", logger=GRAPH_LOGGER):
        interaction_graph.record_interaction("avvaiyar", [{"poem": "kurunthokai"}])

    records = _records(caplog, GRAPH_LOGGER)
    assert len(records) == 1
    assert records[0].act == "interaction_graph_save"
    assert str(interaction_graph.GRAPH_FILE) in records[0].getMessage()
    assert "not saved" in records[0].getMessage()


def test_a_damaged_graph_file_is_not_saved_over(monkeypatch, caplog):
    """Even a save attempted after the failed load leaves the file alone."""
    damaged = interaction_graph.GRAPH_FILE
    damaged.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(interaction_graph, "_LOAD_FAILED", False)

    with caplog.at_level("WARNING", logger=GRAPH_LOGGER):
        monkeypatch.setattr(
            interaction_graph, "_INTERACTION_GRAPH", interaction_graph._load()
        )
        interaction_graph.record_interaction("avvaiyar", [{"poem": "kurunthokai"}])
        interaction_graph.record_interaction("kapilar", [{"poem": "natrinai"}])

    assert damaged.read_text(encoding="utf-8") == "{not json"
    assert len(_records(caplog, GRAPH_LOGGER)) == 1, "still one warning"


@pytest.mark.parametrize(
    "damaged_text",
    [
        '{"nodes": [1], "edges": []}',
        '{"nodes": [{"id": 3}], "edges": []}',
        '{"nodes": [{"id": "agent:x", "weight": "many"}], "edges": []}',
        '{"nodes": [], "edges": [{}]}',
        '{"nodes": [], "edges": [{"source": "a", "target": "b"}]}',
    ],
    ids=[
        "node-not-object",
        "node-id-not-string",
        "node-weight-not-numeric",
        "edge-not-object",
        "edge-missing-rel",
    ],
)
def test_a_graph_with_unusable_entries_is_damage_not_a_crash(
    monkeypatch, caplog, damaged_text
):
    """A parseable file whose entries the upserts cannot index is still damage.

    ``json.loads`` alone accepted these; ``record_interaction`` then raised
    ``TypeError`` / ``KeyError`` from ``_upsert_node`` / ``_upsert_edge`` despite
    its never-raises contract (#150 review).
    """
    damaged = interaction_graph.GRAPH_FILE
    damaged.write_text(damaged_text, encoding="utf-8")

    with caplog.at_level("WARNING", logger=GRAPH_LOGGER):
        monkeypatch.setattr(
            interaction_graph, "_INTERACTION_GRAPH", interaction_graph._load()
        )
        interaction_graph.record_interaction(
            "avvaiyar", [{"poem": "kurunthokai", "tinai": "kurinji"}]
        )

    records = _records(caplog, GRAPH_LOGGER)
    assert len(records) == 1
    assert records[0].act == "interaction_graph_load"
    assert str(damaged) in records[0].getMessage()
    assert damaged.read_text(encoding="utf-8") == damaged_text, (
        "the unusable file must be kept for recovery, not overwritten"
    )


def test_the_load_failure_is_reported_on_first_use_not_at_import(monkeypatch, caplog):
    """``api/app.py`` imports this module before it installs the JSON handlers.

    A warning raised inside ``_load`` therefore reached ``lastResort`` as plain
    stderr without ``act`` / ``graph_file``, and nothing reported the write
    lockout afterwards. The warning waits for the first call instead (#150
    review).
    """
    damaged = interaction_graph.GRAPH_FILE
    damaged.write_text("{not json", encoding="utf-8")

    with caplog.at_level("WARNING", logger=GRAPH_LOGGER):
        monkeypatch.setattr(
            interaction_graph, "_INTERACTION_GRAPH", interaction_graph._load()
        )
        assert _records(caplog, GRAPH_LOGGER) == [], "the import-time load stays quiet"
        interaction_graph.record_interaction("avvaiyar", [{"poem": "kurunthokai"}])

    records = _records(caplog, GRAPH_LOGGER)
    assert len(records) == 1
    assert records[0].act == "interaction_graph_load"
    assert records[0].graph_file == str(damaged)


def test_a_graph_without_entry_weights_is_still_usable(monkeypatch, caplog):
    """A hand-edited entry without ``weight`` grows from zero instead of raising."""
    interaction_graph.GRAPH_FILE.write_text(
        '{"nodes": [{"id": "agent:avvaiyar", "label": "avvaiyar",'
        ' "type": "agent"}], "edges": [{"source": "agent:avvaiyar",'
        ' "target": "poem:kurunthokai", "rel": "DISCUSSED"}]}',
        encoding="utf-8",
    )

    with caplog.at_level("WARNING", logger=GRAPH_LOGGER):
        monkeypatch.setattr(
            interaction_graph, "_INTERACTION_GRAPH", interaction_graph._load()
        )
        interaction_graph.record_interaction("avvaiyar", [{"poem": "kurunthokai"}])

    assert _records(caplog, GRAPH_LOGGER) == []
    graph = interaction_graph.snapshot()
    assert [node["weight"] for node in graph["nodes"]] == [1]
    assert [edge["weight"] for edge in graph["edges"]] == [1]


def test_a_malformed_citation_reply_is_reported_with_the_request_id(caplog):
    """#150 M2: the warning carries the request id and no user text."""
    telemetry.bind_request_context(request_id="req-malformed-1")
    try:
        with caplog.at_level("WARNING", logger="avai.citation_validator"):
            parsed = parse_raw_proposal('{"claims": [ {"text": "SECRET USER TEXT"')
    finally:
        telemetry.reset_request_context()

    records = _records(caplog, "avai.citation_validator")
    assert len(records) == 1
    record = records[0]
    assert record.request_id == "req-malformed-1"
    assert record.act == "parse_raw_proposal"
    assert record.error_code == "malformed_proposal_json"
    assert "malformed proposal JSON" in record.getMessage()
    assert "SECRET USER TEXT" not in record.getMessage()
    assert record.exc_info is None, "a traceback could carry the raw reply"
    # The malformed JSON still falls through to the footnote parser.
    assert parsed["claims"], "the reply is still parsed, not dropped"


def test_a_well_formed_reply_logs_no_warning(caplog):
    """The warning is for malformed JSON, not for every model answer."""
    with caplog.at_level("WARNING", logger="avai.citation_validator"):
        parsed = parse_raw_proposal('{"answer_text": "ok", "claims": []}')
    assert parsed == {"answer_text": "ok", "claims": []}
    assert _records(caplog, "avai.citation_validator") == []


class _FrozenEvent:
    """An event whose content cannot be rewritten (read-only session record)."""

    @property
    def content(self):
        return None

    @content.setter
    def content(self, value):
        raise TypeError("content is read-only")


def test_a_failed_transcript_rewrite_is_logged_with_the_request_id(caplog):
    """#150: the callback warnings carry ids and act, never the answer text."""
    telemetry.bind_request_context(request_id="req-callback-1")
    try:
        with caplog.at_level("WARNING", logger="avai.callbacks"):
            callbacks._rewrite_event(_FrozenEvent(), "APPROVED MODEL ANSWER")
    finally:
        telemetry.reset_request_context()

    records = _records(caplog, "avai.callbacks")
    assert len(records) == 1
    assert records[0].request_id == "req-callback-1"
    assert records[0].act == "rewrite_event"
    assert "APPROVED MODEL ANSWER" not in records[0].getMessage()


@pytest.mark.asyncio
async def test_a_failed_redis_close_is_logged(caplog):
    """#150 M3: a connection that fails to close is a warning, not silence."""

    class _BrokenRedis:
        async def aclose(self):
            raise ConnectionError("connection already closed")

    limiter = AsyncRateLimiter()
    limiter._redis = _BrokenRedis()

    with caplog.at_level("WARNING", logger="avai.rate_limit"):
        await limiter.close()

    records = _records(caplog, "avai.rate_limit")
    assert len(records) == 1
    assert "redis close failed" in records[0].getMessage()

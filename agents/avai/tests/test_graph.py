import json
import os
from pathlib import Path

import pytest

from avai.tools.graph import query_knowledge_graph

# The expected counts come from the shipped graph, not from a literal: hardcoding
# 279/1358 made every legitimate graph rebuild a test edit (#180), and a stale
# meta block is the thing worth catching, not a number someone forgot to bump.
GRAPH_FILE = Path(__file__).resolve().parents[3] / "data" / "knowledge" / "graph.json"


def shipped_graph() -> dict:
    return json.loads(GRAPH_FILE.read_text(encoding="utf-8"))


def test_query_with_no_args_returns_meta():
    graph = shipped_graph()
    meta = query_knowledge_graph()

    # The tool must surface the file's own meta block...
    assert meta == graph["meta"]
    # ...and that meta must describe the graph it ships with, or readers of the
    # meta (health endpoints, the manifest) are told the wrong size.
    assert meta["nodes"] == len(graph["nodes"])
    assert meta["edges"] == len(graph["edges"])
    assert meta["nodes"] > 0 and meta["edges"] > 0


def test_query_by_node_id():
    result = query_knowledge_graph(node_id="tinai:kurinji")
    assert result["node"]["id"] == "tinai:kurinji"
    assert len(result["edges"]) > 0
    assert all(
        e["source"] == "tinai:kurinji" or e["target"] == "tinai:kurinji"
        for e in result["edges"]
    )


def test_query_by_node_type():
    result = query_knowledge_graph(node_type="tinai")
    # 5 classical tinai + 1 "unknown/unclassified" bucket in the graph data
    assert len(result["nodes"]) == 6
    assert all(n["type"] == "tinai" for n in result["nodes"])


def test_query_by_edge_type():
    result = query_knowledge_graph(edge_type="HAS_TINAI")
    assert len(result["edges"]) > 0
    assert all(e["rel"] == "HAS_TINAI" for e in result["edges"])


def test_a_regenerated_graph_is_visible_to_the_graph_tools(monkeypatch, tmp_path):
    """The graph is one cache, re-read when the file changes (#194).

    Reading ``static_graph()`` at import would leave every tool — query, stats,
    health — serving the first graph of the process lifetime.
    """
    from avai.tools import graph as graph_mod
    from avai.tools.graph import graph_stats, query_knowledge_graph

    written = tmp_path / "graph.json"
    first = {"nodes": [{"id": "tinai:kurinji", "type": "tinai"}], "edges": [], "meta": {"nodes": 1}}
    written.write_text(json.dumps(first), encoding="utf-8")
    monkeypatch.setattr(graph_mod, "GRAPH_FILE", written)

    assert graph_stats()["nodes"] == 1
    assert query_knowledge_graph(node_id="tinai:kurinji")["node"]["id"] == "tinai:kurinji"

    second = {
        "nodes": [{"id": "tinai:mullai", "type": "tinai"}],
        "edges": [],
        "meta": {"nodes": 1, "revision": 2},
    }
    written.write_text(json.dumps(second), encoding="utf-8")

    assert graph_stats()["meta"]["revision"] == 2, "the tool layer held a stale graph"
    assert query_knowledge_graph(node_id="tinai:mullai")["node"] is not None
    assert query_knowledge_graph(node_id="tinai:kurinji")["node"] is None


@pytest.mark.parametrize(
    "payload",
    [
        {"nodes": "not-a-list", "edges": []},
        {"nodes": [], "edges": {"a": 1}},
        {"nodes": {"id": "tinai:kurinji"}, "edges": None},
        {"nodes": 7, "edges": 7},
    ],
)
def test_a_graph_with_non_list_nodes_or_edges_is_reported_not_raised(
    monkeypatch, tmp_path, payload
):
    """#217 edge case: a damaged shape must not raise on every request (#230).

    ``graph_state`` already refuses to call such a file available; the readers
    indexed the payload anyway and raised TypeError/AttributeError per call.
    """
    from avai.tools import graph as graph_mod

    written = tmp_path / "graph.json"
    written.write_text(json.dumps(payload), encoding="utf-8")
    monkeypatch.setattr(graph_mod, "GRAPH_FILE", written)

    state = graph_mod.graph_state()
    assert (state["exists"], state["readable"], state["available"]) == (True, True, False)

    # Every reader runs over the damaged file instead of raising.
    assert graph_mod.graph_stats()["nodes"] == 0
    assert graph_mod.graph_stats()["edges"] == 0
    assert graph_mod.query_knowledge_graph(node_id="tinai:kurinji")["node"] is None
    assert graph_mod.query_knowledge_graph(node_type="tinai")["nodes"] == []


def test_non_object_graph_entries_are_skipped_not_indexed(monkeypatch, tmp_path):
    """A list that carries no objects is as unusable as a field that is not a list."""
    from avai.tools import graph as graph_mod

    written = tmp_path / "graph.json"
    written.write_text(
        json.dumps(
            {
                "nodes": ["tinai:kurinji", 7, {"id": "tinai:mullai", "type": "tinai"}],
                "edges": [None, {"source": "poem:x", "target": "tinai:mullai", "rel": "HAS_TINAI"}],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(graph_mod, "GRAPH_FILE", written)

    assert graph_mod.graph_stats()["nodes"] == 1
    assert graph_mod.graph_stats()["edges"] == 1
    assert graph_mod.query_knowledge_graph(node_id="tinai:mullai")["node"]["type"] == "tinai"


def test_graph_entries_missing_a_key_are_no_match_not_a_key_error(monkeypatch, tmp_path):
    """#217 review: an object without id/source/target must not raise KeyError.

    ``graph_state`` calls such a file available — both fields are lists of
    objects — so the readers must read a missing key the same way they read a
    missing node: no match, not a per-request crash.
    """
    from avai.tools import graph as graph_mod

    written = tmp_path / "graph.json"
    written.write_text(
        json.dumps(
            {
                "nodes": [{"name": "no-id"}, {"id": "tinai:kurinji"}],
                "edges": [{"rel": "HAS_TINAI"}, {"source": "poem:x", "rel": "HAS_TINAI"}],
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(graph_mod, "GRAPH_FILE", written)

    assert graph_mod.query_knowledge_graph(node_id="poem:kurunthokai") == {
        "node": None,
        "edges": [],
    }
    assert graph_mod.query_knowledge_graph(node_id="tinai:kurinji")["node"] == {
        "id": "tinai:kurinji"
    }
    assert graph_mod.query_knowledge_graph(node_type="tinai")["nodes"] == []
    assert graph_mod.query_knowledge_graph(edge_type="HAS_TINAI")["edges"] == [
        {"rel": "HAS_TINAI"},
        {"source": "poem:x", "rel": "HAS_TINAI"},
    ]


def test_a_missing_graph_is_reported_and_logged(monkeypatch, tmp_path, caplog):
    """A missing graph is a deployment fault, not a crash at import (#150, #194)."""
    from avai.tools import graph as graph_mod

    monkeypatch.setattr(graph_mod, "GRAPH_FILE", tmp_path / "no-such-graph.json")
    monkeypatch.setitem(graph_mod._GRAPH_CACHE, "warned", False)

    with caplog.at_level("WARNING"):
        state = graph_mod.graph_state()
        graph_mod.graph_state()

    assert (state["exists"], state["readable"], state["available"]) == (False, False, False)
    assert state["payload"] == {}
    assert len([r for r in caplog.records if "absent" in r.message]) == 1, "warn once, not per call"


def test_an_atomic_graph_replacement_of_the_same_size_is_seen(monkeypatch, tmp_path):
    """#194 follow-up: the graph cache must key on more than mtime and size.

    A regenerated graph replaces the file via os.replace. When the replacement
    has the same byte length and preserved timestamps, only the inode says it
    changed.
    """
    from avai.tools import graph as graph_mod

    written = tmp_path / "graph.json"
    first = {"nodes": [{"id": "poem:kurunthokai", "weight": 400}], "edges": []}
    second = {"nodes": [{"id": "poem:kurunthokai", "weight": 399}], "edges": []}
    written.write_text(json.dumps(first), encoding="utf-8")
    monkeypatch.setattr(graph_mod, "GRAPH_FILE", written)
    assert graph_mod.static_graph()["nodes"][0]["weight"] == 400
    before = written.stat()

    replacement = tmp_path / "graph.replacement"
    replacement.write_text(json.dumps(second), encoding="utf-8")
    os.utime(replacement, ns=(before.st_atime_ns, before.st_mtime_ns))
    os.replace(replacement, written)

    after = written.stat()
    assert (after.st_size, after.st_mtime_ns) == (before.st_size, before.st_mtime_ns)
    assert after.st_ino != before.st_ino
    assert graph_mod.static_graph()["nodes"][0]["weight"] == 399


def test_a_cached_graph_is_not_re_parsed(monkeypatch, tmp_path):
    from avai.tools import graph as graph_mod

    written = tmp_path / "graph.json"
    written.write_text(json.dumps({"nodes": [], "edges": []}), encoding="utf-8")
    monkeypatch.setattr(graph_mod, "GRAPH_FILE", written)

    parses = []
    real = graph_mod._parse_graph

    def counting():
        parses.append(1)
        return real()

    monkeypatch.setattr(graph_mod, "_parse_graph", counting)
    for _ in range(3):
        graph_mod.static_graph()
    assert len(parses) == 1, f"graph parsed {len(parses)}x for 3 calls"

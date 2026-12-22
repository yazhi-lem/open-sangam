"""No tool answer may be big enough to overflow a 128K-token context window.

Found live on sarvam-105b: one graph listing plus a few searches reached
140,000-250,000 tokens and the whole answer failed.
"""

import json

import pytest

from avai.tools import graph, query_knowledge_graph, search_verses

# Tamil runs near one token per character or two on sarvam-105b.
MAX_CHARS = 40_000


def _size(value) -> int:
    return len(json.dumps(value, ensure_ascii=False))


@pytest.mark.parametrize(
    "kwargs",
    [{"node_type": t} for t in ("poet", "poem", "tinai", "entity", "karu", "artifact")]
    + [{"edge_type": r} for r in ("MENTIONS", "HAS_TINAI", "WROTE_IN", "COMPOSED")]
    + [{"node_id": "tinai:kurinji"}, {"node_id": "poem:kurunthokai"}],
)
def test_graph_listing_is_bounded(kwargs):
    assert _size(query_knowledge_graph(**kwargs)) < MAX_CHARS


def test_cut_listing_reports_the_full_count():
    result = query_knowledge_graph(edge_type="MENTIONS")
    assert len(result["edges"]) == graph.MAX_LISTED
    assert result["totals"]["edges"] > graph.MAX_LISTED


def test_type_listing_keeps_only_edges_of_those_nodes():
    result = query_knowledge_graph(node_type="tinai")
    ids = {n["id"] for n in result["nodes"]}
    assert ids and all(e["source"] in ids or e["target"] in ids for e in result["edges"])


def test_search_ignores_an_oversized_limit():
    assert len(search_verses("தனிமை", limit=500)) <= 10


@pytest.mark.parametrize("query", ["இரவு", "பிரிவு", "ஊர்"])
def test_search_stays_bounded_when_a_canto_matches(query):
    assert _size(search_verses(query)) < MAX_CHARS


def test_client_cuts_an_oversized_tool_result():
    from avai import sarvam_client

    sent = sarvam_client._message({"role": "tool", "tool_call_id": "1", "content": "அ" * 455_000})
    assert len(sent["content"]) < sarvam_client.MAX_TOOL_CHARS + 100
    assert sent["tool_call_id"] == "1"

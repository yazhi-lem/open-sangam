"""Usage-driven interaction graph — grows from live /avai/ask traffic.

Kept separate from the curated data/knowledge/graph.json ("nothing is
hand-asserted" — see docs/data/data-collection-plan.md §7, and
backend/python/knowledge/build_graph.py's "base world graph" design goal).
Each turn's citations strengthen agent -> poem / agent -> tiṇai edges, so the
graph keeps growing from real usage without touching the corpus-derived base
graph. Persisted to data/generated/interaction_graph.json and merged into
tools.graph.query_knowledge_graph at query time, so the growth is visible to
agents and callers immediately, not just on disk.
"""

import json
import logging
import threading
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

GRAPH_FILE = Path(__file__).resolve().parents[3] / "data" / "generated" / "interaction_graph.json"

_LOCK = threading.Lock()

# True when GRAPH_FILE exists but could not be read as a graph. ``_save`` then
# refuses to write: an empty graph over a damaged file would destroy the one
# copy an operator can still recover (#150).
_LOAD_FAILED = False


def _empty_graph() -> dict[str, Any]:
    return {
        "meta": {
            "nodeTypes": ["agent"],
            "relTypes": ["DISCUSSED"],
            "generatedFrom": "live /avai/ask traffic",
        },
        "nodes": [],
        "edges": [],
    }


def _load() -> dict[str, Any]:
    """Read the persisted graph, reporting a damaged file instead of hiding it.

    A file that does not parse, or parses to something that is not a graph, is a
    warning naming the file — not a silent reset to an empty graph. The file is
    left in place and :func:`_save` stops writing, so the next turn cannot
    overwrite what an operator can still recover (#150).
    """
    global _LOAD_FAILED
    _LOAD_FAILED = False
    if not GRAPH_FILE.exists():
        return _empty_graph()
    try:
        payload = json.loads(GRAPH_FILE.read_text(encoding="utf-8"))
        if not isinstance(payload, dict) or not all(
            isinstance(payload.get(field), list) for field in ("nodes", "edges")
        ):
            raise ValueError("expected an object with 'nodes' and 'edges' lists")
    except (json.JSONDecodeError, OSError, ValueError) as exc:
        _LOAD_FAILED = True
        logger.warning(
            "interaction graph unreadable: %s (%s); starting from an empty graph "
            "in memory and leaving the damaged file in place",
            GRAPH_FILE,
            exc,
            extra={"act": "interaction_graph_load", "graph_file": str(GRAPH_FILE)},
        )
        return _empty_graph()
    return payload


_INTERACTION_GRAPH = _load()


def _save() -> None:
    if _LOAD_FAILED:
        # The loader already logged why. Writing now would replace a file we
        # could not read with an empty graph (#150).
        return
    GRAPH_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = GRAPH_FILE.with_suffix(".json.tmp")
    tmp.write_text(
        json.dumps(_INTERACTION_GRAPH, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    tmp.replace(GRAPH_FILE)


def _upsert_node(node_id: str, node_type: str, label: str) -> dict:
    node = next((n for n in _INTERACTION_GRAPH["nodes"] if n["id"] == node_id), None)
    if node is None:
        node = {"id": node_id, "label": label, "type": node_type, "weight": 0}
        _INTERACTION_GRAPH["nodes"].append(node)
    node["weight"] += 1
    return node


def _upsert_edge(source: str, target: str, rel: str) -> dict:
    edge = next(
        (
            e
            for e in _INTERACTION_GRAPH["edges"]
            if e["source"] == source and e["target"] == target and e["rel"] == rel
        ),
        None,
    )
    if edge is None:
        edge = {"source": source, "target": target, "rel": rel, "weight": 0}
        _INTERACTION_GRAPH["edges"].append(edge)
    edge["weight"] += 1
    return edge


def record_interaction(pulavar: str, citations: list[dict[str, Any]]) -> None:
    """Grow the interaction graph from one agent turn's citations. A no-op
    (and never raises) when there is nothing to attribute — an uncited
    response teaches the graph nothing."""
    if not citations:
        return
    agent_id = f"agent:{pulavar}"
    try:
        with _LOCK:
            _upsert_node(agent_id, "agent", pulavar)
            for citation in citations:
                poem = citation.get("poem")
                tinai = citation.get("tinai")
                if poem:
                    _upsert_edge(agent_id, f"poem:{poem}", "DISCUSSED")
                if tinai:
                    _upsert_edge(agent_id, f"tinai:{tinai}", "DISCUSSED")
            _save()
    except OSError as exc:
        logger.warning(
            "interaction graph write failed; this turn's citations were not saved: "
            "%s (%s)",
            GRAPH_FILE,
            exc,
            extra={"act": "interaction_graph_save", "graph_file": str(GRAPH_FILE)},
        )


def snapshot() -> dict[str, Any]:
    """Read-only copy of the current interaction graph — used to merge into
    query_knowledge_graph and to report growth via /avai/dataset/stats."""
    with _LOCK:
        return json.loads(json.dumps(_INTERACTION_GRAPH))

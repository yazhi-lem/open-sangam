"""Knowledge-graph tool: query data/knowledge/graph.json (nodes/edges),
merged live with the usage-driven interaction graph (store/interaction_graph.py)
so agents see graph growth from real traffic immediately, not just on disk.

The shipped file is read through one cache (:func:`graph_state`) whose key is
the file's identity — inode, change time, mtime and size, see
:mod:`.artifact_cache` — so a regenerated graph is visible without a restart and
every reader — these tools and ``tools/collection.py``'s provenance block —
describes the same bytes (#194).
"""

import json
import logging
from pathlib import Path
from typing import Optional

from ..store import interaction_graph
from .artifact_cache import artifact_key

GRAPH_FILE = Path(__file__).resolve().parents[3] / "data" / "knowledge" / "graph.json"

logger = logging.getLogger(__name__)

# The whole graph is ~140,000 characters. Returned to a model, one unbounded
# listing overflows a 128K-token context window, so every listing is capped and
# says how much it left out.
MAX_LISTED = 40

# One cache for the whole package. ``payload`` is replaced only when the file
# on disk changes; a missing or damaged file leaves ``readable`` false so the
# provenance block can report why the graph cannot be used.
_GRAPH_CACHE: dict = {"key": None, "readable": False, "payload": {}, "warned": False}


def _parse_graph() -> tuple[bool, dict]:
    """Read ``graph.json``, returning ``(readable, payload)`` and logging failure."""
    try:
        payload = json.loads(GRAPH_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        logger.warning("graph artefact unreadable: %s (%s)", GRAPH_FILE, exc)
        return False, {}
    if not isinstance(payload, dict):
        return False, {}
    return True, payload


def graph_state() -> dict:
    """Report ``exists`` / ``readable`` / ``available`` for ``graph.json``.

    ``available`` is true only when the file parses *and* carries the ``nodes``
    and ``edges`` lists every reader of this module indexes, so a damaged graph
    is never described as available while a check calls it unusable. A file
    that is present but empty is reported as ``exists`` and ``readable`` but
    not ``available``, which is a different fact from a missing one.

    The read is guarded by :func:`artifact_key` — inode, change time, mtime and
    size: the payload is re-parsed only when the file changes, so a long-running
    process picks up a regeneration and a per-request caller does not pay for a
    parse (#194). Inode and change time are in the key because a replacement of
    identical size with preserved timestamps (``os.replace``, ``cp -p``) is
    invisible on mtime and size alone.
    """
    try:
        stat = GRAPH_FILE.stat()
    except OSError as exc:
        # A missing graph is a deployment problem, not a per-request event: warn
        # once on the transition so an operator sees it in the log without every
        # caller emitting the same line (#150).
        if not _GRAPH_CACHE["warned"]:
            logger.warning("graph artefact absent: %s (%s)", GRAPH_FILE, exc)
        _GRAPH_CACHE.update(key=None, readable=False, payload={}, warned=True)
        return {"exists": False, "readable": False, "available": False, "payload": {}}

    key = artifact_key(stat)
    if _GRAPH_CACHE["key"] != key:
        readable, payload = _parse_graph()
        _GRAPH_CACHE.update(key=key, readable=readable, payload=payload, warned=False)

    payload = _GRAPH_CACHE["payload"]
    return {
        "exists": True,
        "readable": _GRAPH_CACHE["readable"],
        "available": _GRAPH_CACHE["readable"]
        and isinstance(payload.get("nodes"), list)
        and isinstance(payload.get("edges"), list),
        "payload": payload,
    }


def static_graph() -> dict:
    """Return the ``graph.json`` payload, re-read only when the file changes.

    The one cache for the whole package. ``tools/collection.py`` cross-checks the
    same file for its provenance block, so it reads through here instead of
    parsing a second copy: two caches are two staleness surfaces, and one file
    parsed twice is what #194 exists to remove.
    """
    return graph_state()["payload"]


def graph_lists(payload: Optional[dict] = None) -> tuple[list[dict], list[dict]]:
    """Return the payload's ``(nodes, edges)`` as object lists, whatever it held.

    A graph whose ``nodes`` or ``edges`` is not a list parses as JSON but is not
    a graph: :func:`graph_state` reports it ``available: false``. Every reader
    still has to index the payload, so the type is checked once here instead of
    raising ``TypeError``/``AttributeError`` on each request (#230). Entries that
    are not objects are skipped, not indexed: a reader looks up ``node["id"]``
    with ``.get``, so an object missing a key reads as no match, not a crash.
    """
    if payload is None:
        payload = static_graph()
    if not isinstance(payload, dict):
        return [], []
    lists = []
    for field in ("nodes", "edges"):
        value = payload.get(field)
        lists.append(
            [entry for entry in value if isinstance(entry, dict)]
            if isinstance(value, list)
            else []
        )
    return lists[0], lists[1]


def _merged_nodes_edges() -> tuple[list[dict], list[dict]]:
    nodes, edges = graph_lists()
    growth = interaction_graph.snapshot()
    return nodes + growth["nodes"], edges + growth["edges"]


def graph_stats() -> dict:
    """Return static knowledge-graph counts for health/capability endpoints.

    Live interaction-graph growth is added separately by the health module so
    this function stays a pure read of the shipped dataset.
    """
    payload = static_graph()
    nodes, edges = graph_lists(payload)
    return {
        "nodes": len(nodes),
        "edges": len(edges),
        "meta": payload.get("meta", {}),
    }


def _capped(result: dict, **lists: list[dict]) -> dict:
    """Add each list to ``result``, cut to ``MAX_LISTED``, heaviest edges first.

    ``totals`` appears only when something was cut, so a model can tell a short
    answer from a shortened one.
    """
    totals = {name: len(items) for name, items in lists.items()}
    for name, items in lists.items():
        if len(items) > MAX_LISTED:
            items = sorted(items, key=lambda i: -(i.get("weight") or 0))[:MAX_LISTED]
        result[name] = items
    if any(total > MAX_LISTED for total in totals.values()):
        result["totals"] = totals
    return result


def query_knowledge_graph(
    node_id: Optional[str] = None,
    node_type: Optional[str] = None,
    edge_type: Optional[str] = None,
) -> dict:
    """சங்க இலக்கிய அறிவுக் வரைபடத்திலிருந்து புலவர்கள், நூல்கள், திணைகள் மற்றும் கருப்பொருள்களுக்கிடையேயான தொடர்புகளை ஆராயும் கருவி.
    """
    nodes, edges = _merged_nodes_edges()

    if node_id:
        # ``.get`` like the node_type/edge_type branch below: a dict entry that is
        # missing ``id``/``source``/``target`` is a graph with no match for this
        # query, not a ``KeyError`` on every request (#217 edge case, #230).
        node = next((n for n in nodes if n.get("id") == node_id), None)
        node_edges = [
            e for e in edges if e.get("source") == node_id or e.get("target") == node_id
        ]
        return _capped({"node": node}, edges=node_edges)

    if node_type or edge_type:
        listed_nodes = [n for n in nodes if not node_type or n.get("type") == node_type]
        listed_edges = [e for e in edges if not edge_type or e.get("rel") == edge_type]
        if node_type:
            ids = {n.get("id") for n in listed_nodes}
            listed_edges = [
                e for e in listed_edges if e.get("source") in ids or e.get("target") in ids
            ]
        else:
            ids = {e.get(end) for e in listed_edges[:MAX_LISTED] for end in ("source", "target")}
            listed_nodes = [n for n in listed_nodes if n.get("id") in ids]
        return _capped({}, nodes=listed_nodes, edges=listed_edges)

    return static_graph().get("meta", {})

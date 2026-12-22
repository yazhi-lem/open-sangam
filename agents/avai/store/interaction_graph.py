"""Usage-driven interaction graph — grows from live /avai/ask traffic.

Kept separate from the curated data/knowledge/graph.json ("nothing is
hand-asserted" — see docs/data/data-collection-plan.md §7, and
backend/python/knowledge/build_graph.py's "base world graph" design goal).
Each turn's citations strengthen agent -> poem / agent -> tiṇai edges, and add
the cited verse with the emotions, food, ornaments and other life terms its own
lines contain, so the graph keeps growing from real usage without touching the corpus-derived base
graph. Persisted to data/generated/interaction_graph.json and merged into
tools.graph.query_knowledge_graph at query time, so the growth is visible to
agents and callers immediately, not just on disk.
"""

import json
import logging
import os
import re
import threading
from functools import lru_cache
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

GRAPH_FILE_ROOT = Path(__file__).resolve().parents[3] / "data"
GRAPH_FILE = Path(__file__).resolve().parents[3] / "data" / "generated" / "interaction_graph.json"

_LOCK = threading.Lock()

# True when GRAPH_FILE exists but could not be read as a graph. ``_save`` then
# refuses to write: an empty graph over a damaged file would destroy the one
# copy an operator can still recover (#150).
_LOAD_FAILED = False

# Why the last load failed, and whether that failure has been logged. The module
# is imported before ``api/app.py`` calls ``telemetry.configure_logging()``, so a
# warning emitted from ``_load`` would fall through to ``lastResort`` as
# unstructured stderr. The warning waits for the first call on a path where the
# JSON handlers are installed (#150 review).
_LOAD_ERROR: str | None = None
_LOAD_WARNED = False


def _empty_graph() -> dict[str, Any]:
    return {
        "meta": {
            "nodeTypes": ["agent", "verse"],
            "relTypes": ["DISCUSSED", "MENTIONS"],
            "generatedFrom": "live /avai/ask traffic",
        },
        "nodes": [],
        "edges": [],
    }


def _validate_graph(payload: Any) -> None:
    """Reject a payload the upserts cannot index (#150 review).

    ``json`` accepts ``{"nodes": [1]}`` or ``{"edges": [{}]}``; those loaded as
    a graph and then raised ``TypeError`` / ``KeyError`` from
    :func:`record_interaction`, which promises never to raise. An entry without
    ``weight`` is fine — the upserts start it at zero.
    """
    if not isinstance(payload, dict):
        raise ValueError("expected a JSON object")
    for field in ("nodes", "edges"):
        if not isinstance(payload.get(field), list):
            raise ValueError(f"expected '{field}' to be a list")
    for index, node in enumerate(payload["nodes"]):
        if not isinstance(node, dict) or not isinstance(node.get("id"), str):
            raise ValueError(f"nodes[{index}] is not an object with a string 'id'")
        _validate_weight(node, f"nodes[{index}]")
    for index, edge in enumerate(payload["edges"]):
        if not isinstance(edge, dict) or not all(
            isinstance(edge.get(key), str) for key in ("source", "target", "rel")
        ):
            raise ValueError(
                f"edges[{index}] is not an object with string "
                "'source', 'target' and 'rel'"
            )
        _validate_weight(edge, f"edges[{index}]")


def _validate_weight(entry: dict, label: str) -> None:
    weight = entry.get("weight", 0)
    if isinstance(weight, bool) or not isinstance(weight, (int, float)):
        raise ValueError(f"{label} has a non-numeric weight")


def _warn_load_failure() -> None:
    """Report a failed load once, after the logging handlers are configured."""
    global _LOAD_WARNED
    if not _LOAD_FAILED or _LOAD_WARNED:
        return
    _LOAD_WARNED = True
    logger.warning(
        "interaction graph unreadable: %s (%s); starting from an empty graph "
        "in memory and leaving the damaged file in place",
        GRAPH_FILE,
        _LOAD_ERROR,
        extra={"act": "interaction_graph_load", "graph_file": str(GRAPH_FILE)},
    )


def _load() -> dict[str, Any]:
    """Read the persisted graph, reporting a damaged file instead of hiding it.

    A file that does not parse, or parses to something that is not a graph, is
    recorded here — not logged — and reported by :func:`_warn_load_failure` on
    first use, because this runs at import, before the JSON handlers exist. The
    file is left in place and :func:`_save` stops writing, so the next turn
    cannot overwrite what an operator can still recover (#150).
    """
    global _LOAD_FAILED, _LOAD_ERROR, _LOAD_WARNED
    _LOAD_FAILED = False
    _LOAD_ERROR = None
    _LOAD_WARNED = False
    if not GRAPH_FILE.exists():
        return _empty_graph()
    try:
        payload = json.loads(GRAPH_FILE.read_text(encoding="utf-8"))
        _validate_graph(payload)
    except (json.JSONDecodeError, OSError, ValueError) as exc:
        _LOAD_FAILED = True
        _LOAD_ERROR = str(exc)
        return _empty_graph()
    return payload


_INTERACTION_GRAPH = _load()


def _save() -> None:
    if _LOAD_FAILED:
        # Say why once, and do not replace a file we could not read with an
        # empty graph (#150).
        _warn_load_failure()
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
    node["weight"] = node.get("weight", 0) + 1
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
    edge["weight"] = edge.get("weight", 0) + 1
    return edge


def enabled() -> bool:
    """``AVAI_GRAPH=off`` keeps test and evaluation traffic out of the graph."""
    return os.getenv("AVAI_GRAPH", "on").strip().lower() not in {"off", "0", "false"}


@lru_cache(maxsize=1)
def _life_terms() -> dict[str, tuple[str, ...]]:
    """Map each attested word form to the curated graph's node ids for it.

    Uses the corpus indexes the curated graph is built from, so the overlay can
    only point at nodes that graph already has.
    """
    library = GRAPH_FILE_ROOT / "library"
    forms: dict[str, set[str]] = {}
    for name, field, prefix in (
        ("corpus-entities.json", "entities", "entity"),
        ("corpus-artifacts.json", "artifacts", "artifact"),
    ):
        try:
            rows = json.loads((library / name).read_text(encoding="utf-8"))[field]
        except (OSError, ValueError, KeyError) as exc:
            logger.warning("life-term index unavailable: %s (%s)", name, exc)
            continue
        for row in rows:
            for form in row.get("forms", []):
                forms.setdefault(form["form"], set()).add(f"{prefix}:{row['id']}")
    return {form: tuple(sorted(ids)) for form, ids in forms.items()}


def life_nodes(text: str) -> list[str]:
    """Curated emotion/object node ids whose word forms occur in ``text``."""
    terms = _life_terms()
    found: dict[str, None] = {}
    for word in re.findall(r"[\u0b80-\u0bff]+", text or ""):
        for node_id in terms.get(word, ()):
            found[node_id] = None
    return list(found)


def _link_verse(agent_id: str, verse_id: str) -> None:
    """Add a cited verse and what its own lines mention. Unknown ids add nothing."""
    from ..tools.corpus import get_verse

    verse = get_verse(verse_id)
    if not isinstance(verse, dict) or verse.get("id") != verse_id:
        return
    node_id = f"verse:{verse_id}"
    is_new = all(n["id"] != node_id for n in _INTERACTION_GRAPH["nodes"])
    _upsert_node(node_id, "verse", verse_id)
    _upsert_edge(agent_id, node_id, "DISCUSSED")
    if is_new:
        # A fact about the verse, not about usage, so it is added only once.
        for target in life_nodes(verse.get("sangamTamil") or ""):
            _upsert_edge(node_id, target, "MENTIONS")


def record_interaction(pulavar: str, citations: list[dict[str, Any]]) -> None:
    """Grow the interaction graph from one agent turn's citations. A no-op
    (and never raises) when there is nothing to attribute — an uncited
    response teaches the graph nothing."""
    _warn_load_failure()
    if not citations or not enabled():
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
                if citation.get("verse_id"):
                    _link_verse(agent_id, citation["verse_id"])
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

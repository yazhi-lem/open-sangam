"""The suite must never write the live runtime stores (issue #193).

``data/generated/`` holds real ``/avai/ask`` traffic, and it is gitignored, so a
test that writes it leaves no trace in ``git status``. These guards drive the
real FastAPI background-task path and assert the live files are untouched while
the write lands in the per-test temporary store.
"""

import hashlib
import json
from pathlib import Path

from fastapi.testclient import TestClient

from avai.api import app as app_module
from avai.store import artifacts, interaction_graph
from avai.tests.test_api import _fake_run_async_factory

REPO_ROOT = Path(__file__).resolve().parents[3]
REAL_DATASET = REPO_ROOT / "data" / "generated" / "agent_artifacts.jsonl"
REAL_GRAPH = REPO_ROOT / "data" / "generated" / "interaction_graph.json"

# The answer test_api uses to produce exactly one valid citation.
CITED_ANSWER = "kurunthokai_100 குறிஞ்சி திணையைச் சேர்ந்தது."
CITED_QUESTION = "What tiṇai is kurunthokai_100?"

client = TestClient(app_module.app)


def _fingerprint(path: Path):
    """``None`` when absent, else (size, st_mtime_ns, sha256).

    Size and mtime catch a rewrite with identical bytes; the digest catches an
    edit that preserved both.
    """
    if not path.exists():
        return None
    stat = path.stat()
    return (stat.st_size, stat.st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest())


def test_every_test_gets_temporary_stores():
    """The autouse fixture must apply to this module like every other one."""
    dataset, graph = artifacts.DATASET_FILE, interaction_graph.GRAPH_FILE
    assert dataset != REAL_DATASET
    assert graph != REAL_GRAPH
    assert dataset != graph
    for path in (dataset, graph):
        assert REPO_ROOT not in path.parents, path


def test_api_ask_writes_only_to_the_isolated_stores(monkeypatch):
    before = (_fingerprint(REAL_DATASET), _fingerprint(REAL_GRAPH))

    monkeypatch.setattr(
        app_module._RUNNERS["avvaiyar"],
        "run_async",
        _fake_run_async_factory(CITED_ANSWER),
    )
    resp = client.post("/avai/ask", json={"message": CITED_QUESTION, "strict": True})

    assert resp.status_code == 200
    # A 200 alone proves nothing: persistence runs as a background task and is
    # skipped entirely when there is nothing to attribute. Assert the citation
    # that actually drives both writers.
    assert len(resp.json()["citations"]) == 1
    assert resp.json()["citations"][0]["verse_id"] == "kurunthokai_100"

    after = (_fingerprint(REAL_DATASET), _fingerprint(REAL_GRAPH))
    assert after == before, "the /avai/ask path wrote to the live data/generated/ store"

    # ...and prove the write happened, in the temporary store.
    assert artifacts.DATASET_FILE.exists()
    assert artifacts.count_artifacts() == 1
    record = next(iter(artifacts.iter_artifacts()))
    assert record["pulavar"] == "avvaiyar"

    assert interaction_graph.GRAPH_FILE.exists()
    graph = json.loads(interaction_graph.GRAPH_FILE.read_text(encoding="utf-8"))
    assert [node["id"] for node in graph["nodes"]] == [
        "agent:avvaiyar",
        "verse:kurunthokai_100",
    ]
    assert any(edge["target"] == "poem:kurunthokai" for edge in graph["edges"])

"""HTTP routes for research records: /avai/ask writes the record, and
/avai/records/* reads, exports and annotates it. The agent runners are
monkeypatched as in tests/test_api.py, so no model is called.
"""

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from avai.api import app as app_module

client = TestClient(app_module.app)



class _FakePart:
    def __init__(self, text):
        self.text = text


def _fake_runner(reply_text):
    async def _run(*, user_id, session_id, new_message, state_delta=None):
        yield SimpleNamespace(content=SimpleNamespace(parts=[_FakePart(reply_text)]))

    return _run


@pytest.fixture
def answered(monkeypatch):
    app_module.sessions._sessions.clear()
    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(
            runner, "run_async", _fake_runner("kurunthokai_100 குறிஞ்சி திணையைச் சேர்ந்தது.")
        )
    resp = client.post(
        "/avai/ask",
        json={"message": "What tiṇai is kurunthokai_100?", "user_id": "researcher-1", "strict": True},
    )
    assert resp.status_code == 200
    yield resp.json()["session_id"]
    app_module.sessions._sessions.clear()


def test_ask_writes_a_research_record(answered):
    resp = client.get(f"/avai/records/{answered}")

    assert resp.status_code == 200
    body = resp.json()
    assert body["topic"] == "What tiṇai is kurunthokai_100?"
    assert body["turns"][0]["pulavar"] == "avvaiyar"
    assert [v["verse_id"] for v in body["cited_verses"]] == ["kurunthokai_100"]


def test_api_list_is_absent_without_an_admin_token(answered, monkeypatch):
    """Unauthenticated listing would expose anyone's questions by user_id."""
    monkeypatch.delenv("AVAI_RECORDS_ADMIN_TOKEN", raising=False)
    resp = client.get("/avai/records", params={"user_id": "researcher-1"})
    assert resp.status_code == 404
    assert answered not in resp.text


def test_api_list_rejects_a_wrong_admin_token(answered, monkeypatch):
    monkeypatch.setenv("AVAI_RECORDS_ADMIN_TOKEN", "op-secret")
    for headers in ({}, {"X-Avai-Admin-Token": "guess"}):
        resp = client.get("/avai/records", params={"user_id": "researcher-1"}, headers=headers)
        assert resp.status_code == 403
        assert answered not in resp.text


def test_api_list_with_admin_token_is_scoped_and_skips_anonymous(answered, monkeypatch):
    monkeypatch.setenv("AVAI_RECORDS_ADMIN_TOKEN", "op-secret")
    admin = {"X-Avai-Admin-Token": "op-secret"}
    anon = client.get("/avai/records", params={"user_id": "anonymous"}, headers=admin)
    assert anon.status_code == 400
    resp = client.get("/avai/records", params={"user_id": "researcher-1"}, headers=admin)
    assert [r["session_id"] for r in resp.json()["records"]] == [answered]


@pytest.mark.parametrize(
    "fmt,media,suffix",
    [("json", "application/json", ".json"), ("markdown", "text/markdown", ".md"), ("bibtex", "application/x-bibtex", ".bib")],
)
def test_api_export_formats(answered, fmt, media, suffix):
    resp = client.get(f"/avai/records/{answered}/export", params={"format": fmt})

    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith(media)
    assert resp.headers["content-disposition"].endswith(f'{suffix}"')
    if fmt == "json":
        assert json.loads(resp.text)["session_id"] == answered


def test_api_export_rejects_unknown_format(answered):
    assert client.get(f"/avai/records/{answered}/export", params={"format": "pdf"}).status_code == 400


def test_api_annotate(answered):
    resp = client.post(
        f"/avai/records/{answered}/annotations",
        json={"note": "ஒப்பிடுக", "author": "ra", "verse_id": "kurunthokai_100"},
    )
    assert resp.status_code == 201
    assert client.get(f"/avai/records/{answered}").json()["annotations"][0]["note"] == "ஒப்பிடுக"

    bad = client.post(f"/avai/records/{answered}/annotations", json={"note": "x", "turn": 9})
    assert bad.status_code == 400
    assert "turn 9" in bad.json()["message"]


def test_api_unknown_record_is_404():
    assert client.get("/avai/records/does-not-exist").status_code == 404
    assert (
        client.post("/avai/records/does-not-exist/annotations", json={"note": "x"}).status_code
        == 404
    )


def test_api_records_honour_the_api_token(answered, monkeypatch):
    monkeypatch.setenv("AVAI_API_TOKEN", "secret")
    assert client.get(f"/avai/records/{answered}").status_code == 401
    ok = client.get(f"/avai/records/{answered}", headers={"Authorization": "Bearer secret"})
    assert ok.status_code == 200


def test_capabilities_report_record_storage():
    body = client.get("/avai/capabilities").json()
    assert body["research_records"]["enabled"] is True

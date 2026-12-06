"""Research records: one durable, citable, annotatable record per session.

No LLM: the store is exercised directly, and the API path monkeypatches the
agent runners as tests/test_api.py does.
"""

import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from avai.api import app as app_module
from avai.store import records

client = TestClient(app_module.app)

CITATION = {
    "verse_id": "kurunthokai_100",
    "poem": "kurunthokai",
    "tinai": "kurinji",
    "poet": "kapilar",
    "quote": "மலை",
}


def _turn(session_id="s-0001-abcd", **overrides):
    values = dict(
        session_id=session_id,
        user_id="researcher-1",
        question="குறிஞ்சித் திணையில் மலை எப்படிப் பாடப்படுகிறது?",
        pulavar="kapilar",
        workflow="search",
        answer="kurunthokai_100 குறிஞ்சி.",
        citations=[CITATION],
        is_abstained=False,
        evidence_status="verified",
        model="test:model",
    )
    values.update(overrides)
    records.record_turn(**values)


def test_first_turn_creates_record_and_topic():
    _turn()
    _turn(question="பரணர் என்ன சொல்கிறார்?", pulavar="paranar", workflow="imagery", citations=[])

    record = records.get_record("s-0001-abcd")

    assert record["topic"].startswith("குறிஞ்சித்")
    assert [t["seq"] for t in record["turns"]] == [1, 2]
    assert record["summary"]["pulavars"] == ["kapilar", "paranar"]
    assert record["summary"]["cited_verse_count"] == 1
    assert record["summary"]["works"] == [{"poem": "kurunthokai", "count": 1}]
    assert record["cited_verses"][0]["turns"] == [1]
    assert record["record_id"].startswith("avai-") and record["record_id"].endswith("-s0001abc")
    assert record["record_id"] in record["cite_as"]
    assert record["url"].endswith("/s-0001-abcd")


def test_records_survive_a_new_engine(tmp_path, monkeypatch):
    """A restart drops the engine; the record must still be there."""
    _turn()
    records.reset_engine()

    assert records.get_record("s-0001-abcd")["summary"]["turn_count"] == 1


def test_abstained_turns_are_counted_not_cited():
    _turn(is_abstained=True, evidence_status="abstained", citations=[])

    summary = records.get_record("s-0001-abcd")["summary"]

    assert summary["abstained_turns"] == 1
    assert summary["answered_turns"] == 0
    assert summary["cited_verse_count"] == 0


def test_missing_record_raises():
    with pytest.raises(records.RecordNotFound):
        records.get_record("nope")


def test_annotation_validation():
    _turn()

    note = records.add_annotation("s-0001-abcd", note="ஒப்பிடுக: நற்றிணை", author="ra", turn=1)
    assert note["turn"] == 1
    records.add_annotation("s-0001-abcd", note="verse note", verse_id="KURUNTHOKAI_100")

    with pytest.raises(records.InvalidAnnotation):
        records.add_annotation("s-0001-abcd", note="   ")
    with pytest.raises(records.InvalidAnnotation):
        records.add_annotation("s-0001-abcd", note="x", turn=5)
    with pytest.raises(records.InvalidAnnotation):
        records.add_annotation("s-0001-abcd", note="x", verse_id="natrinai_001")
    with pytest.raises(records.RecordNotFound):
        records.add_annotation("missing", note="x")

    annotations = records.get_record("s-0001-abcd")["annotations"]
    assert [a["verse_id"] for a in annotations] == [None, "kurunthokai_100"]


def test_list_records_is_scoped_by_user():
    _turn(session_id="a-1")
    _turn(session_id="b-1", user_id="someone-else")

    assert [r["session_id"] for r in records.list_records("researcher-1")] == ["a-1"]


def test_storage_failure_never_raises(monkeypatch):
    def boom():
        raise RuntimeError("db down")

    monkeypatch.setattr(records, "_engine", boom)
    _turn()  # must not raise


def test_disabled_records_write_nothing(monkeypatch):
    monkeypatch.setenv("AVAI_RECORDS", "off")
    _turn()
    monkeypatch.delenv("AVAI_RECORDS")

    with pytest.raises(records.RecordNotFound):
        records.get_record("s-0001-abcd")


def test_exports():
    _turn()
    records.add_annotation("s-0001-abcd", note="கவனிக்க", author="ra", turn=1)
    records.add_annotation("s-0001-abcd", note="பொது", author="ra")
    record = records.get_record("s-0001-abcd")

    md = records.to_markdown(record)
    assert md.startswith("---\nrecord_id: avai-")
    assert "cited_verses: [kurunthokai_100]" in md
    assert "**Note (ra," in md and "கவனிக்க" in md
    assert "## Annotations" in md and "பொது" in md

    bib = records.to_bibtex(record)
    assert bib.startswith("@misc{avai_")
    assert "kurunthokai\\_100" in bib
    assert bib.count("{") == bib.count("}")


def test_bibtex_escapes_braces_in_topic():
    _turn(question="a {b} & 50% _x")
    bib = records.to_bibtex(records.get_record("s-0001-abcd"))
    assert "a \\{b\\} \\& 50\\% \\_x" in bib


def test_describe_reports_durability(monkeypatch):
    assert records.describe()["durable"] is True  # conftest sets an explicit URL
    monkeypatch.delenv("AVAI_RECORDS_DATABASE_URL")
    monkeypatch.delenv("AVAI_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert records.describe()["durable"] is False
    monkeypatch.setenv("AVAI_RECORDS", "off")
    assert records.describe() == {"enabled": False, "durable": False}


# --- API ---------------------------------------------------------------------


class _FakePart:
    def __init__(self, text):
        self.text = text


def _fake_runner(reply_text):
    async def _run(*, user_id, session_id, new_message):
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
        json={"message": "What tiṇai is kurunthokai_100?", "user_id": "researcher-1"},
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


def test_api_list_requires_a_real_user(answered):
    assert client.get("/avai/records", params={"user_id": "anonymous"}).status_code == 400
    resp = client.get("/avai/records", params={"user_id": "researcher-1"})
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

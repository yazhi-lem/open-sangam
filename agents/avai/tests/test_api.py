"""No-LLM tests for the /avai/ask REST API: schema validation, error shapes,
citation extraction, and session id handling. The agent Runner is monkeypatched
so this suite runs without an OPENROUTER_API_KEY, matching the rest of
avai/tests (see avai/evals/qa_smoke.py for the live-LLM equivalent).
"""

from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from avai.api import app as app_module

client = TestClient(app_module.app)


class _FakePart:
    def __init__(self, text):
        self.text = text


class _FakeEvent:
    def __init__(self, text):
        self.content = SimpleNamespace(parts=[_FakePart(text)])


def _fake_run_async_factory(reply_text: str):
    async def _fake_run_async(*, user_id, session_id, new_message, state_delta=None):
        yield _FakeEvent(reply_text)

    return _fake_run_async


@pytest.fixture(autouse=True)
def _reset_sessions(monkeypatch):
    """Run legacy REST API contract tests under explicit strict scholarly mode."""
    monkeypatch.setenv("AVAI_STRICT_MODE", "1")
    app_module.sessions._sessions.clear()
    yield
    app_module.sessions._sessions.clear()


def test_health():
    resp = client.get("/avai/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_ask_qa_workflow_extracts_real_citation(monkeypatch):
    answer = "kurunthokai_100 குறிஞ்சி திணையைச் சேர்ந்தது."
    monkeypatch.setattr(
        app_module._RUNNERS["avvaiyar"],
        "run_async",
        _fake_run_async_factory(answer),
    )

    resp = client.post("/avai/ask", json={"message": "What tiṇai is kurunthokai_100?"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["workflow"] == "qa"
    assert body["poet"] == "avvaiyar"
    assert body["response_text"] == answer
    assert len(body["citations"]) == 1
    assert body["citations"][0]["verse_id"] == "kurunthokai_100"
    assert body["citations"][0]["tinai"] == "kurinji"
    assert body["muppal"]["gates"]["porul"]["passed"] is True
    assert body["pulavar_answer"]["mupporul"]["mudhalporul"]["nilam"]
    assert body["session_id"]
    assert body["metadata"]["elapsed_ms"] >= 0


def test_ask_drops_hallucinated_citation(monkeypatch):
    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(
            runner,
            "run_async",
            _fake_run_async_factory("See not_a_real_id for details."),
        )

    resp = client.post("/avai/ask", json={"message": "hello"})

    assert resp.status_code == 200
    assert resp.json()["citations"] == []


def test_ask_reuses_supplied_session_id(monkeypatch):
    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(runner, "run_async", _fake_run_async_factory("ok"))

    resp = client.post(
        "/avai/ask", json={"message": "hello", "session_id": "sess-fixed-1"}
    )

    assert resp.status_code == 200
    assert resp.json()["session_id"] == "sess-fixed-1"
    assert app_module.sessions.exists("sess-fixed-1")
    assert app_module.sessions.exists("sess-fixed-1", "anonymous")
    assert not app_module.sessions.exists("sess-fixed-1", "other-user")


def test_ask_isolates_same_session_id_across_users(monkeypatch):
    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(runner, "run_async", _fake_run_async_factory("ok"))

    created: list[tuple[str, str]] = []
    orig_create = app_module._session_service.create_session

    async def spy_create(*, app_name, user_id, session_id, **kwargs):
        created.append((user_id, session_id))
        return await orig_create(
            app_name=app_name, user_id=user_id, session_id=session_id, **kwargs
        )

    monkeypatch.setattr(app_module._session_service, "create_session", spy_create)

    r1 = client.post(
        "/avai/ask",
        json={"message": "hello", "session_id": "shared-sid", "user_id": "alice"},
    )
    r2 = client.post(
        "/avai/ask",
        json={"message": "hello", "session_id": "shared-sid", "user_id": "bob"},
    )

    assert r1.status_code == 200
    assert r2.status_code == 200
    assert ("alice", "shared-sid") in created
    assert ("bob", "shared-sid") in created


def test_ask_evicts_expired_sessions_from_session_service(monkeypatch):
    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(runner, "run_async", _fake_run_async_factory("ok"))

    deleted: list[tuple[str, str]] = []
    orig_delete = app_module._session_service.delete_session

    async def spy_delete(*, app_name, user_id, session_id, **kwargs):
        deleted.append((user_id, session_id))
        return await orig_delete(
            app_name=app_name, user_id=user_id, session_id=session_id, **kwargs
        )

    monkeypatch.setattr(app_module._session_service, "delete_session", spy_delete)

    app_module.sessions.touch("stale-sid", "alice")
    app_module.sessions._sessions[("alice", "stale-sid")].last_touched = 0.0

    resp = client.post("/avai/ask", json={"message": "hello", "user_id": "bob"})
    assert resp.status_code == 200
    assert ("alice", "stale-sid") in deleted
    assert not app_module.sessions.exists("stale-sid", "alice")


def test_expired_session_does_not_leak_literature_flag_into_new_session(monkeypatch):
    monkeypatch.setenv("AVAI_STRICT_MODE", "0")
    warm_reply = "நல்ல கேள்விங்க, சேர்ந்து யோசிக்கலாம்."
    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(runner, "run_async", _fake_run_async_factory(_CITED_REPLY))

    deleted: list[tuple[str, str]] = []
    orig_delete = app_module._session_service.delete_session

    async def spy_delete(*, app_name, user_id, session_id, **kwargs):
        deleted.append((user_id, session_id))
        return await orig_delete(
            app_name=app_name, user_id=user_id, session_id=session_id, **kwargs
        )

    monkeypatch.setattr(app_module._session_service, "delete_session", spy_delete)

    first = client.post(
        "/avai/ask",
        json={"message": "குறுந்தொகை 100 பற்றிச் சொல்?", "session_id": "sess-ttl-lit"},
    )
    assert first.status_code == 200
    assert first.json()["metadata"]["mode"] == "scholar"
    assert app_module.sessions.is_literature("sess-ttl-lit", "anonymous") is True

    app_module.sessions._sessions[("anonymous", "sess-ttl-lit")].last_touched = 0.0
    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(runner, "run_async", _fake_run_async_factory(warm_reply))

    second = client.post(
        "/avai/ask",
        json={"message": "ஏன்?", "session_id": "sess-ttl-lit"},
    )
    assert second.status_code == 200
    body = second.json()
    assert ("anonymous", "sess-ttl-lit") in deleted
    assert body["metadata"]["mode"] == "personal"
    assert body["is_abstained"] is False
    assert body["response_text"] == warm_reply
    assert app_module.sessions.is_literature("sess-ttl-lit", "anonymous") is False


_CITED_REPLY = "kurunthokai_100 குறிஞ்சி திணையைச் சேர்ந்தது."


def _ask(monkeypatch, message, **extra):
    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(runner, "run_async", _fake_run_async_factory(_CITED_REPLY))
    return client.post("/avai/ask", json={"message": message, **extra})


def test_a_follow_up_in_an_in_scope_session_is_not_refused(monkeypatch):
    """A continuation names nothing of its own; the conversation says the subject.

    Before #250 the shape rule saw only the last message, so "அதை விளக்கு" was
    answered with "outside Sangam literature" (#250).
    """
    first = _ask(monkeypatch, "குறுந்தொகை 100 பற்றிச் சொல்?", session_id="sess-follow")
    assert first.json()["is_abstained"] is False

    second = _ask(monkeypatch, "அதை விளக்கு", session_id="sess-follow")
    body = second.json()

    assert body["abstention_reason"] != "out_of_scope"
    assert body["is_abstained"] is False


def test_a_topic_switch_in_the_same_session_is_still_refused(monkeypatch):
    """The exemption is for a follow-up, not for the rest of the conversation."""
    _ask(monkeypatch, "குறுந்தொகை 100 பற்றிச் சொல்?", session_id="sess-switch")

    switched = _ask(monkeypatch, "crypto wallet எப்படி?", session_id="sess-switch")

    assert switched.json()["abstention_reason"] == "out_of_scope"


def test_a_short_topic_switch_in_the_same_session_is_still_refused(monkeypatch):
    """A two-word modern question is not a follow-up just because it is short."""
    first = _ask(monkeypatch, "குறுந்தொகை 100 பற்றிச் சொல்?", session_id="sess-short-switch")
    assert first.json()["is_abstained"] is False

    switched = _ask(monkeypatch, "UPI என்ன?", session_id="sess-short-switch").json()

    assert switched["abstention_reason"] == "out_of_scope"
    assert switched["citations"] == []


def test_a_follow_up_with_no_conversation_is_refused(monkeypatch):
    fresh = _ask(monkeypatch, "அதை விளக்கு")

    assert fresh.json()["abstention_reason"] == "out_of_scope"


def test_an_explicit_corpus_hint_makes_the_first_turn_in_scope(monkeypatch):
    """`context.poem` is a corpus hint, so the turn is already about the corpus."""
    hinted = _ask(monkeypatch, "அதை விளக்கு", context={"poem": "kurunthokai"})

    assert hinted.json()["abstention_reason"] != "out_of_scope"


def test_ask_requires_message():
    resp = client.post("/avai/ask", json={})
    assert resp.status_code == 400
    assert "message" in resp.json()["message"]


def test_ask_rejects_empty_message():
    resp = client.post("/avai/ask", json={"message": ""})
    assert resp.status_code == 400


@pytest.mark.parametrize(
    "workflow,expected_pulavar",
    [("search", "kapilar"), ("reimagine", "kapilar"), ("scenario", "tholkappiyar"), ("imagery", "paranar")],
)
def test_ask_routes_workflow_to_expected_pulavar(monkeypatch, workflow, expected_pulavar):
    monkeypatch.setattr(
        app_module._RUNNERS[expected_pulavar], "run_async", _fake_run_async_factory("ok")
    )

    resp = client.post("/avai/ask", json={"message": "hi", "workflow": workflow})

    assert resp.status_code == 200
    assert resp.json()["pulavar"] == expected_pulavar


@pytest.mark.parametrize(
    "payload,expected_workflow,expected_pulavar",
    [
        ({"message": "find verses about love"}, "search", "kapilar"),
        ({"message": "முல்லை நிலத்து மழை பற்றிய பாடல்கள்"}, "search", "kapilar"),
        ({"message": "hii"}, "general", "nakkirar"),
        ({"message": "what is your workflow?"}, "general", "nakkirar"),
        ({"message": "who are you?"}, "general", "nakkirar"),
        (
            {"message": "find verses about love", "pulavar": "nakkirar"},
            "general",
            "nakkirar",
        ),
        ({"message": "காதல் பற்றிய பாடல்களைத் தேடு"}, "search", "kapilar"),
        ({"message": "மழையையும் மேகங்களையும் கார் காலத்தையும் வருணிக்கும் முல்லைப் பாடல்கள் எவை?"}, "search", "kapilar"),
        ({"message": "draw a scene of the seashore"}, "imagery", "paranar"),
        ({"message": "explain grammar and prosody rules in tolkappiyam"}, "scenario", "tholkappiyar"),
        ({"message": "what is the meaning of kurunthokai_40?"}, "qa", "avvaiyar"),
        ({"message": "குறுந்தொகை 40 பாடலின் பொருள் என்ன?"}, "qa", "avvaiyar"),
        ({"message": "நேற்று வரை இந்த பாடலின் பொருள் என்ன?"}, "qa", "avvaiyar"),
        ({"message": "இதுவரை எத்தனை பாடல்கள் உள்ளன?"}, "general", "nakkirar"),
        ({"message": "ஒரு காட்சி வரை"}, "imagery", "paranar"),
        ({"message": "ஓவியம் வரை"}, "imagery", "paranar"),
        ({"message": "படம் வரை"}, "imagery", "paranar"),
        ({"message": "ஒரு ஓவியம் வரைந்து தா"}, "imagery", "paranar"),
        ({"message": "xyz random unrecognized query 12345"}, "general", "nakkirar"),
    ],
)
def test_routing_regression(monkeypatch, payload, expected_workflow, expected_pulavar):
    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(runner, "run_async", _fake_run_async_factory("ok"))

    resp = client.post("/avai/ask", json=payload)

    assert resp.status_code == 200
    body = resp.json()
    assert body["workflow"] == expected_workflow
    assert body["pulavar"] == expected_pulavar
    assert body["metadata"]["routed_pulavar"] == expected_pulavar
    assert body["metadata"]["routing_reason"] is not None
    if payload.get("pulavar"):
        assert body["metadata"]["routing_reason"] == "explicit_pulavar_selected"
        assert body.get("routing_reason") == "explicit_pulavar_selected"


def test_intent_routing_ordinary_word_image(monkeypatch):
    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(runner, "run_async", _fake_run_async_factory("ok"))

    resp = client.post(
        "/avai/ask",
        json={"message": "What is the image of a king in classical society?"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["workflow"] != "imagery", "Ordinary use of 'image' must not route to imagery"
    assert body["pulavar"] != "paranar", "Ordinary use of 'image' must not route to paranar"
    assert body["workflow"] == "general"
    assert body["pulavar"] == "nakkirar"
    assert body["metadata"]["routing_reason"] == "default_convener"


def test_explicit_pulavar_routing_reason(monkeypatch):
    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(runner, "run_async", _fake_run_async_factory("ok"))

    resp = client.post(
        "/avai/ask",
        json={"message": "find verses about love", "pulavar": "nakkirar"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["pulavar"] == "nakkirar"
    assert body["metadata"]["routing_reason"] == "explicit_pulavar_selected"
    assert body.get("routing_reason") == "explicit_pulavar_selected"


def test_ask_agent_failure_returns_502(monkeypatch):
    async def _raise(*, user_id, session_id, new_message, state_delta=None):
        raise RuntimeError("boom")
        yield  # pragma: no cover — makes this an async generator

    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(runner, "run_async", _raise)

    resp = client.post("/avai/ask", json={"message": "hello"})

    assert resp.status_code == 502
    # The provider's own error text stays in the server log, not the response.
    assert resp.json()["message"] == "Agent execution failed. Please try again."
    assert "boom" not in resp.text


def test_ask_agent_failure_detail_visible_in_debug_mode(monkeypatch):
    async def _raise(*, user_id, session_id, new_message, state_delta=None):
        raise RuntimeError("boom")
        yield  # pragma: no cover — makes this an async generator

    for runner in app_module._RUNNERS.values():
        monkeypatch.setattr(runner, "run_async", _raise)
    monkeypatch.setenv("AVAI_DEBUG_ERRORS", "1")

    resp = client.post("/avai/ask", json={"message": "hello"})

    assert resp.status_code == 502
    assert resp.json()["message"] == "Agent execution failed: boom"


def test_ask_rate_limited_per_client(monkeypatch):
    monkeypatch.setattr(
        app_module._RUNNERS["nakkirar"], "run_async", _fake_run_async_factory("வணக்கம்")
    )
    monkeypatch.setenv("AVAI_RATE_LIMIT_PER_MINUTE", "2")
    app_module._rate_limiter.reset()
    headers = {"X-Forwarded-For": "203.0.113.7"}

    assert client.post("/avai/ask", json={"message": "hello"}, headers=headers).status_code == 200
    assert client.post("/avai/ask", json={"message": "hello"}, headers=headers).status_code == 200
    limited = client.post("/avai/ask", json={"message": "hello"}, headers=headers)
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) >= 1

    # A different client is unaffected.
    other = client.post("/avai/ask", json={"message": "hello"}, headers={"X-Forwarded-For": "198.51.100.9"})
    assert other.status_code == 200

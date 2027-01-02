"""A4 regression tests: the ADK door cannot bypass the Track D harness.

These are deterministic and model-free. They exercise the real
``after_agent`` / ``after_model`` callbacks with a fake ADK callback context and
prove:

* a successful answer is left alone;
* an answer the REST-side validator accepts but the harness rejects is replaced
  with an abstention, not returned as a successful answer;
* streaming chunks are buffered until the whole answer can be validated;
* a legitimate abstention survives as an abstention;
* the callback runs on every poet, but only the entry agent enforces it, so
  specialist tool output is not corrupted;
* both doors call the same ``finalize_text`` entry point.
"""

from types import SimpleNamespace

import pytest
from google.adk.agents.base_agent import BaseAgent
from google.adk.events.event import Event
from google.adk.models.llm_response import LlmResponse
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from avai import callbacks
from avai.api import app as app_module
from avai.callbacks import (
    defer_callback_enforcement,
    harness_after_agent_callback,
    harness_after_model_callback,
)
from avai.citation_validator import ABSTENTION_MESSAGES_TA
from avai.output_contract import HARNESS_REJECTION_TEXT, finalize_text
from avai.swarm import poets, root_agent

GOOD_TAMIL_ANSWER = "kurunthokai_100 குறிஞ்சி திணையைச் சேர்ந்தது."
ENGLISH_ANSWER = "kurunthokai_100 is in the kurinji tiṇai."
ABSTENTION_ANSWER = ABSTENTION_MESSAGES_TA["insufficient_evidence"]


def _event(author: str, text: str, event_id: str):
    return SimpleNamespace(
        id=event_id,
        author=author,
        content=types.Content(role="model", parts=[types.Part(text=text)]),
    )


@pytest.fixture(autouse=True)
def _strict_scholar_mode(monkeypatch):
    """These tests verify the blocking scholarly Track D harness contract."""
    monkeypatch.setenv("AVAI_STRICT_MODE", "1")


def _context(
    answer: str,
    *,
    author: str = "nakkirar",
    query: str = "What tiṇai is kurunthokai_100?",
):
    user = _event("user", query, "evt-user")
    reply = _event(author, answer, "evt-answer")
    state = {}
    return SimpleNamespace(
        session=SimpleNamespace(events=[user, reply], state=state),
        state=state,
        agent_name=author,
        user_content=user.content,
        invocation_id="inv-1",
    )


def _returned_text(content: types.Content) -> str:
    return "".join(part.text for part in content.parts if part.text)


def _llm_response(text: str, *, partial: bool | None) -> LlmResponse:
    return LlmResponse(
        content=types.Content(role="model", parts=[types.Part(text=text)]),
        partial=partial,
    )


def _as_specialist_invocation(context, *, name: str) -> None:
    """Pretend the specialist is an AgentTool inside the convener's run."""
    context._invocation_context = SimpleNamespace(
        agent=SimpleNamespace(
            name=name,
            root_agent=SimpleNamespace(name="nakkirar"),
        )
    )


@pytest.mark.asyncio
async def test_successful_answer_passes_untouched():
    context = _context(GOOD_TAMIL_ANSWER)

    replacement = await harness_after_agent_callback(context)

    assert replacement is None
    stored = context.session.events[-1].content.parts[0].text
    assert stored == GOOD_TAMIL_ANSWER


@pytest.mark.asyncio
async def test_harness_rejects_answer_the_validator_alone_accepts():
    # The validator accepts this English answer and extracts a real citation.
    # The Track D இன்பம் gate rejects it on Tamil ratio, so the callback must
    # replace it instead of returning it as a successful answer.
    context = _context(ENGLISH_ANSWER)

    replacement = await harness_after_agent_callback(context)

    assert replacement is not None
    assert _returned_text(replacement) == HARNESS_REJECTION_TEXT
    stored = context.session.events[-1].content.parts[0].text
    assert stored == HARNESS_REJECTION_TEXT
    assert stored != ENGLISH_ANSWER


@pytest.mark.asyncio
async def test_abstention_is_returned_as_abstention_not_generic_rejection():
    # The validator turns an unsupported claim into a reviewed Tamil abstention.
    context = _context(
        "The heroine waits for the hero in the hills.", query="hello"
    )

    replacement = await harness_after_agent_callback(context)

    assert replacement is not None
    # The reviewed abstention message is used for both an abstention and a
    # harness rejection, so this test proves the abstention path is not turned
    # into a hard error or dropped.
    assert _returned_text(replacement) == ABSTENTION_ANSWER
    assert _returned_text(replacement) == HARNESS_REJECTION_TEXT


@pytest.mark.asyncio
async def test_same_event_is_not_validated_twice():
    context = _context(ENGLISH_ANSWER)
    await harness_after_agent_callback(context)

    # A second callback for the same event (specialist -> convener handoff)
    # must not run the harness again or emit a duplicate refusal.
    again = await harness_after_agent_callback(context)

    assert again is None


def test_every_poet_carries_the_shared_callbacks():
    assert root_agent.after_agent_callback is harness_after_agent_callback
    assert root_agent.after_model_callback is harness_after_model_callback
    for poet in poets:
        assert harness_after_agent_callback in (
            poet.after_agent_callback
            if isinstance(poet.after_agent_callback, list)
            else [poet.after_agent_callback]
        )
        model_callback = getattr(poet, "after_model_callback", None)
        if model_callback is not None:
            assert harness_after_model_callback in (
                model_callback
                if isinstance(model_callback, list)
                else [model_callback]
            )


@pytest.mark.asyncio
@pytest.mark.parametrize("poet", poets, ids=lambda poet: poet.name)
async def test_specialist_cannot_bypass_the_harness(poet):
    """A direct specialist run is still an entry-agent run, so it is gated."""
    context = _context("ok", author=poet.name, query="hello")

    replacement = await harness_after_agent_callback(context)

    assert replacement is not None
    assert _returned_text(replacement) == HARNESS_REJECTION_TEXT


@pytest.mark.asyncio
async def test_specialist_tool_output_is_not_corrupted_under_the_convener():
    """Tholkappiyar's Scenario JSON is internal tool output, not a final answer."""
    context = _context('{"tinai": "kurinji"}', author="tholkappiyar")
    _as_specialist_invocation(context, name="tholkappiyar")

    replacement = await harness_after_agent_callback(context)

    assert replacement is None
    assert context.session.events[-1].content.parts[0].text == '{"tinai": "kurinji"}'


@pytest.mark.asyncio
async def test_convener_final_answer_is_gated_after_a_handoff():
    context = _context("ok", author="nakkirar", query="hello")
    context._invocation_context = SimpleNamespace(
        agent=SimpleNamespace(
            name="nakkirar", root_agent=SimpleNamespace(name="nakkirar")
        )
    )

    replacement = await harness_after_agent_callback(context)

    assert replacement is not None
    assert _returned_text(replacement) == HARNESS_REJECTION_TEXT


@pytest.mark.asyncio
async def test_streaming_chunks_are_buffered_then_rejected_once():
    context = _context("ignored")

    first = await harness_after_model_callback(
        context, _llm_response("kurunthokai_100 is in the ", partial=True)
    )
    assert first is not None
    assert _returned_text(first.content) == ""

    final = await harness_after_model_callback(
        context, _llm_response("kurinji tiṇai.", partial=False)
    )
    assert final is not None
    assert _returned_text(final.content) == HARNESS_REJECTION_TEXT
    assert context.session.state["_avai_stream_buffer"] == ""


@pytest.mark.asyncio
async def test_streaming_good_answer_gets_the_full_validated_text():
    context = _context("ignored")

    await harness_after_model_callback(
        context, _llm_response("kurunthokai_100 ", partial=True)
    )
    final = await harness_after_model_callback(
        context, _llm_response("குறிஞ்சி திணையைச் சேர்ந்தது.", partial=False)
    )

    assert final is not None
    assert _returned_text(final.content) == GOOD_TAMIL_ANSWER


@pytest.mark.asyncio
async def test_after_model_leaves_tool_calls_alone():
    context = _context("ignored")
    response = LlmResponse(
        content=types.Content(
            role="model",
            parts=[
                types.Part(
                    function_call=types.FunctionCall(name="get_verse", args={})
                )
            ],
        ),
        partial=False,
    )

    assert await harness_after_model_callback(context, response) is None


def test_rest_and_adk_share_one_validation_entry_point():
    assert app_module.finalize_text is finalize_text
    assert callbacks.finalize_text is finalize_text


@pytest.mark.asyncio
async def test_callback_actually_calls_the_shared_finalizer(monkeypatch):
    calls = []
    real_finalize = callbacks.finalize_text

    def _spy(raw_text, **kwargs):
        calls.append((raw_text, kwargs))
        return real_finalize(raw_text, **kwargs)

    monkeypatch.setattr(callbacks, "finalize_text", _spy)
    context = _context(GOOD_TAMIL_ANSWER)

    await harness_after_agent_callback(context)

    assert calls
    assert calls[0][0] == GOOD_TAMIL_ANSWER
    assert calls[0][1]["user_query"] == "What tiṇai is kurunthokai_100?"


class _FixedAnswerAgent(BaseAgent):
    """Minimal ADK agent that emits one fixed answer, with no model call."""

    async def _run_async_impl(self, ctx):
        yield Event(
            author=self.name,
            content=types.Content(
                role="model", parts=[types.Part(text="ok")]
            ),
        )


@pytest.mark.asyncio
async def test_adk_framework_invokes_the_callback_and_emits_the_refusal():
    """Prove ADK itself runs the callback, not just the unit test harness."""
    agent = _FixedAnswerAgent(
        name="fixed_answer",
        description="fixed answer",
        after_agent_callback=harness_after_agent_callback,
    )
    service = InMemorySessionService()
    runner = Runner(
        app_name="avai-test", agent=agent, session_service=service
    )
    session = await service.create_session(app_name="avai-test", user_id="u")

    yielded = []
    async for event in runner.run_async(
        user_id="u",
        session_id=session.id,
        new_message=types.Content(
            role="user", parts=[types.Part(text="hello")]
        ),
    ):
        yielded.append(event)

    assert yielded
    final_text = _returned_text(yielded[-1].content)
    assert final_text == HARNESS_REJECTION_TEXT
    assert final_text != "ok"


def test_rest_rejected_answer_is_not_returned_as_success(monkeypatch):
    """The REST door enforces the same verdict the ADK callback enforces."""
    from avai.api import app as rest_app

    async def _fake_run_async(*, user_id, session_id, new_message, state_delta=None):
        yield SimpleNamespace(
            content=types.Content(
                role="model", parts=[types.Part(text=ENGLISH_ANSWER)]
            )
        )

    monkeypatch.setattr(
        rest_app._RUNNERS["avvaiyar"], "run_async", _fake_run_async
    )
    rest_app.sessions._sessions.clear()

    from fastapi.testclient import TestClient

    response = TestClient(rest_app.app).post(
        "/avai/ask", json={"message": "What tiṇai is kurunthokai_100?"}
    )

    body = response.json()
    assert response.status_code == 200
    assert body["muppal"]["overall"] is False
    assert body["muppal"]["failed_gates"] == ["inbam"]
    assert body["response_text"] == HARNESS_REJECTION_TEXT
    assert body["response_text"] != ENGLISH_ANSWER
    assert body["is_abstained"] is True
    assert body["abstention_reason"] == "harness_rejected"
    assert body["citations"] == []
    assert body["pulavar_answer"]["is_abstained"] is True
    assert body["pulavar_answer"]["abstention_reason"] == "harness_rejected"
    assert body["pulavar_answer"]["citations"] == []


@pytest.mark.asyncio
async def test_callbacks_skip_enforcement_while_deferred(monkeypatch):
    calls = []
    real_finalize = callbacks.finalize_text

    def _spy(raw_text, **kwargs):
        calls.append(raw_text)
        return real_finalize(raw_text, **kwargs)

    monkeypatch.setattr(callbacks, "finalize_text", _spy)
    context = _context(ENGLISH_ANSWER)

    with defer_callback_enforcement():
        assert (
            await harness_after_model_callback(
                context, _llm_response("partial ", partial=True)
            )
            is None
        )
        assert (
            await harness_after_model_callback(
                context, _llm_response(ENGLISH_ANSWER, partial=False)
            )
            is None
        )
        assert await harness_after_agent_callback(context) is None

    assert calls == []
    assert context.session.state == {}
    assert context.session.events[-1].content.parts[0].text == ENGLISH_ANSWER


@pytest.mark.asyncio
async def test_defer_callback_enforcement_resets_on_exception_and_cancellation():
    import asyncio

    with pytest.raises(RuntimeError, match="boom"):
        with defer_callback_enforcement():
            with defer_callback_enforcement():
                assert callbacks._DEFER_ENFORCEMENT.get() is True
            assert callbacks._DEFER_ENFORCEMENT.get() is True
            raise RuntimeError("boom")
    assert callbacks._DEFER_ENFORCEMENT.get() is False

    async def _cancelled():
        with defer_callback_enforcement():
            raise asyncio.CancelledError()

    with pytest.raises(asyncio.CancelledError):
        await _cancelled()
    assert callbacks._DEFER_ENFORCEMENT.get() is False

    # Standalone ADK invocation remains enforced after cleanup.
    replacement = await harness_after_agent_callback(_context(ENGLISH_ANSWER))
    assert replacement is not None
    assert _returned_text(replacement) == HARNESS_REJECTION_TEXT


@pytest.mark.asyncio
async def test_adk_runner_propagates_callback_deferral():
    """Verify ContextVar deferral propagates through ADK Runner.run_async()."""
    from google.adk.agents import LlmAgent
    from google.adk.models.base_llm import BaseLlm

    observed: list[tuple[str, bool]] = []

    async def _record_after_agent(callback_context):
        observed.append(("after_agent", callbacks._DEFER_ENFORCEMENT.get()))
        return await harness_after_agent_callback(callback_context)

    async def _record_after_model(callback_context, llm_response):
        observed.append(("after_model", callbacks._DEFER_ENFORCEMENT.get()))
        return await harness_after_model_callback(callback_context, llm_response)

    class _FixedLlm(BaseLlm):
        model: str = "fixed-test"

        async def generate_content_async(self, llm_request, stream: bool = False):
            yield _llm_response("ok", partial=False)

    service = InMemorySessionService()

    # 1. after_agent_callback via BaseAgent / Runner.run_async()
    agent = _FixedAnswerAgent(
        name="fixed_answer",
        description="fixed answer",
        after_agent_callback=_record_after_agent,
    )
    runner = Runner(app_name="avai-test", agent=agent, session_service=service)
    session = await service.create_session(app_name="avai-test", user_id="u")

    yielded = []
    with defer_callback_enforcement():
        async for event in runner.run_async(
            user_id="u",
            session_id=session.id,
            new_message=types.Content(
                role="user", parts=[types.Part(text="hello")]
            ),
        ):
            yielded.append(event)

    assert yielded
    assert _returned_text(yielded[-1].content) == "ok"
    assert ("after_agent", True) in observed

    # 2. after_model_callback (and after_agent_callback) via LlmAgent / Runner.run_async()
    observed.clear()
    llm_agent = LlmAgent(
        name="fixed_llm",
        model=_FixedLlm(),
        instruction="Reply ok.",
        after_model_callback=_record_after_model,
        after_agent_callback=_record_after_agent,
    )
    llm_runner = Runner(
        app_name="avai-test", agent=llm_agent, session_service=service
    )
    llm_session = await service.create_session(app_name="avai-test", user_id="u")

    llm_yielded = []
    with defer_callback_enforcement():
        async for event in llm_runner.run_async(
            user_id="u",
            session_id=llm_session.id,
            new_message=types.Content(
                role="user", parts=[types.Part(text="hello")]
            ),
        ):
            llm_yielded.append(event)

    assert llm_yielded
    assert _returned_text(llm_yielded[-1].content) == "ok"
    assert ("after_model", True) in observed
    assert ("after_agent", True) in observed


def test_rest_ask_finalizes_once_and_preserves_rejection_and_safety_telemetry(
    monkeypatch,
):
    from fastapi.testclient import TestClient

    from avai.api import app as rest_app

    calls = []
    real_finalize = rest_app.finalize_text
    telemetry_events = []

    def _spy(raw_text, **kwargs):
        calls.append((raw_text, kwargs))
        return real_finalize(raw_text, **kwargs)

    def _inc(name, **labels):
        telemetry_events.append((name, labels))

    monkeypatch.setattr(rest_app, "finalize_text", _spy)
    monkeypatch.setattr(callbacks, "finalize_text", _spy)
    monkeypatch.setattr(rest_app.telemetry, "inc", _inc)
    rest_app.sessions._sessions.clear()

    def _fake_runner_with_callbacks(reply_text: str):
        async def _fake_run_async(
            *, user_id, session_id, new_message, state_delta=None
        ):
            ctx = _context(reply_text, query=_returned_text(new_message))
            replaced = await harness_after_model_callback(
                ctx, _llm_response(reply_text, partial=False)
            )
            assert replaced is not None
            assert await harness_after_agent_callback(ctx) is None
            yield SimpleNamespace(content=replaced.content)

        return _fake_run_async

    # 1. Track D harness rejection: single pass inside callback captures
    #    blocked / failed_gates and emits only enforced text for persistence.
    monkeypatch.setattr(
        rest_app._RUNNERS["avvaiyar"],
        "run_async",
        _fake_runner_with_callbacks(ENGLISH_ANSWER),
    )
    resp = TestClient(rest_app.app).post(
        "/avai/ask", json={"message": "What tiṇai is kurunthokai_100?"}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(calls) == 1
    assert body["response_text"] == HARNESS_REJECTION_TEXT
    assert body["abstention_reason"] == "harness_rejected"
    assert body["muppal"]["failed_gates"] == ["inbam"]
    assert ("avai_harness_blocks_total", {"pulavar": "avvaiyar"}) in telemetry_events

    # 2. Output safety redaction: single pass preserves safety telemetry and
    #    never yields/persists the raw secret.
    calls.clear()
    telemetry_events.clear()
    leaked = "kurunthokai_100 குறிஞ்சி sk-1234567890abcdef1234"
    monkeypatch.setattr(
        rest_app._RUNNERS["avvaiyar"],
        "run_async",
        _fake_runner_with_callbacks(leaked),
    )
    resp = TestClient(rest_app.app).post(
        "/avai/ask", json={"message": "What tiṇai is kurunthokai_100?"}
    )
    assert resp.status_code == 200
    assert len(calls) == 1
    assert "sk-1234567890abcdef1234" not in resp.json()["response_text"]
    assert (
        "avai_safety_blocks_total",
        {"stage": "output", "category": "secret_leak"},
    ) in telemetry_events
    assert (
        "avai_safety_redactions_total",
        {"category": "secret_leak"},
    ) in telemetry_events

    # 3. Fallback path (callbacks bypassed): stored session event is rewritten.
    calls.clear()
    telemetry_events.clear()
    stored_holder = {}

    async def _fake_runner_bypassing_callbacks(
        *, user_id, session_id, new_message, state_delta=None
    ):
        session = await rest_app._session_service.get_session(
            app_name=rest_app.sessions.APP_NAME,
            user_id=user_id,
            session_id=session_id,
        )
        evt = Event(
            author="avvaiyar",
            content=types.Content(role="model", parts=[types.Part(text=leaked)]),
        )
        await rest_app._session_service.append_event(session, evt)
        stored_holder["session_id"] = session_id
        stored_holder["user_id"] = user_id
        yield evt

    monkeypatch.setattr(
        rest_app._RUNNERS["avvaiyar"],
        "run_async",
        _fake_runner_bypassing_callbacks,
    )
    resp = TestClient(rest_app.app).post(
        "/avai/ask", json={"message": "What tiṇai is kurunthokai_100?"}
    )
    assert resp.status_code == 200
    assert len(calls) == 1
    import asyncio

    stored_session = asyncio.run(
        rest_app._session_service.get_session(
            app_name=rest_app.sessions.APP_NAME,
            user_id=stored_holder["user_id"],
            session_id=stored_holder["session_id"],
        )
    )
    stored_text = _returned_text(stored_session.events[-1].content)
    assert "sk-1234567890abcdef1234" not in stored_text
    assert stored_text == resp.json()["response_text"]


def test_ask_and_discuss_filter_thought_parts_and_partial_events(monkeypatch):
    from fastapi.testclient import TestClient

    from avai.api import app as rest_app

    monkeypatch.setenv("AVAI_STRICT_MODE", "0")
    visible = "மன அழுத்தம் வந்தால் கொஞ்சம் மூச்சு விட்டு ஓய்வெடுத்துப் பாருங்க."
    secret_thought = "Internal English chain-of-thought reasoning."

    async def _streaming_with_thought(
        *, user_id, session_id, new_message, state_delta=None
    ):
        yield SimpleNamespace(
            partial=True,
            content=types.Content(
                role="model", parts=[types.Part(text="partial chunk ")]
            ),
        )
        yield SimpleNamespace(
            partial=False,
            content=types.Content(
                role="model",
                parts=[
                    types.Part(text=secret_thought, thought=True),
                    types.Part(text=visible),
                ],
            ),
        )

    for name in ("nakkirar", "avvaiyar", "paranar"):
        monkeypatch.setattr(
            rest_app._RUNNERS[name], "run_async", _streaming_with_thought
        )

    rest_app.sessions._sessions.clear()
    ask_resp = TestClient(rest_app.app).post(
        "/avai/ask", json={"message": "மன அழுத்தம் அதிகமா இருக்கு"}
    )
    assert ask_resp.status_code == 200
    assert ask_resp.json()["response_text"] == visible
    assert secret_thought not in ask_resp.json()["response_text"]
    assert "partial chunk" not in ask_resp.json()["response_text"]

    discuss_resp = TestClient(rest_app.app).post(
        "/avai/discuss",
        json={
            "topic": "மன அழுத்தம்",
            "participants": ["avvaiyar", "paranar"],
            "rounds": 1,
            "strict": False,
        },
    )
    assert discuss_resp.status_code == 200
    for turn in discuss_resp.json()["discussion"]["turns"]:
        assert turn["answer"]["answer_text"] == visible
        assert secret_thought not in turn["answer"]["answer_text"]
        assert "partial chunk" not in turn["answer"]["answer_text"]


@pytest.mark.asyncio
async def test_callback_deferral_isolated_across_concurrent_tasks():
    import asyncio

    gate = asyncio.Event()

    async def _deferred_task():
        with defer_callback_enforcement():
            await gate.wait()
            return await harness_after_agent_callback(_context(ENGLISH_ANSWER))

    async def _standalone_task():
        await asyncio.sleep(0)
        result = await harness_after_agent_callback(_context(ENGLISH_ANSWER))
        gate.set()
        return result

    deferred_result, standalone_result = await asyncio.gather(
        _deferred_task(), _standalone_task()
    )
    assert deferred_result is None
    assert standalone_result is not None
    assert _returned_text(standalone_result) == HARNESS_REJECTION_TEXT


def _scope_context(events, query):
    return SimpleNamespace(
        session=SimpleNamespace(events=events),
        agent_name="nakkirar",
        user_content=types.Content(role="user", parts=[types.Part(text=query)]),
    )


def test_out_of_scope_assistant_refusal_does_not_establish_conversation_scope():
    events = [
        _event("user", "How do I file my income tax return?", "evt-user-1"),
        _event("nakkirar", ABSTENTION_MESSAGES_TA["out_of_scope"], "evt-model-1"),
        _event("user", "ஏன்?", "evt-user-2"),
    ]
    context = _scope_context(events, "ஏன்?")

    assert callbacks._conversation_in_scope(context) is False


def test_tool_and_specialist_events_do_not_establish_conversation_scope():
    events = [
        _event("user", "How do I file my income tax return?", "evt-user-1"),
        _event("retrieve_passages", "குறுந்தொகை 100 குறிஞ்சித் திணை", "evt-tool-1"),
        _event("_paranar_researcher", "கபிலர் பாடிய குறுந்தொகை", "evt-specialist-1"),
        _event("user", "ஏன்?", "evt-user-2"),
    ]
    context = _scope_context(events, "ஏன்?")

    assert callbacks._conversation_in_scope(context) is False


def test_in_scope_user_history_still_establishes_conversation_scope():
    events = [
        _event("user", "குறுந்தொகை 100 பற்றிச் சொல்?", "evt-user-1"),
        _event("nakkirar", "குறுந்தொகை 100 குறிஞ்சித் திணையைச் சார்ந்தது.", "evt-model-1"),
        _event("user", "ஏன்?", "evt-user-2"),
    ]
    context = _scope_context(events, "ஏன்?")

    assert callbacks._conversation_in_scope(context) is True


def test_out_of_scope_follow_up_keeps_abstention_despite_assistant_mention():
    events = [
        _event("user", "How do I file my income tax return?", "evt-user-1"),
        _event("nakkirar", ABSTENTION_MESSAGES_TA["out_of_scope"], "evt-model-1"),
        _event("user", "ஏன்?", "evt-user-2"),
    ]
    context = _scope_context(events, "ஏன்?")
    cited = (
        "குறுந்தொகை 100-ஆம் பாடல் குறிஞ்சித் திணையைச் சார்ந்தது; "
        "கபிலர் பாடியது [kurunthokai_100]."
    )

    result = callbacks._finalize_for_context(context, cited).public_answer

    assert result.is_abstained is True
    assert result.abstention_reason == "out_of_scope"


def test_rest_discuss_personal_mode_is_not_forced_strict_by_callbacks(monkeypatch):
    from fastapi.testclient import TestClient

    from avai import discussion
    from avai.api import app as rest_app

    monkeypatch.setenv("AVAI_STRICT_MODE", "0")
    warm_reply = "மன அழுத்தம் வந்தால் கொஞ்சம் மூச்சு விட்டு ஓய்வெடுத்துப் பாருங்க."
    callback_calls = []
    discussion_calls = []
    real_finalize = discussion.finalize_text

    def _cb_spy(raw_text, **kwargs):
        callback_calls.append(raw_text)
        return real_finalize(raw_text, **kwargs)

    def _disc_spy(raw_text, **kwargs):
        discussion_calls.append((raw_text, kwargs))
        return real_finalize(raw_text, **kwargs)

    monkeypatch.setattr(callbacks, "finalize_text", _cb_spy)
    monkeypatch.setattr(discussion, "finalize_text", _disc_spy)

    def _make_fake(pulavar: str):
        async def _fake_run_async(
            *, user_id, session_id, new_message, state_delta=None
        ):
            ctx = _context(
                warm_reply,
                author=pulavar,
                query=_returned_text(new_message),
            )
            assert await harness_after_model_callback(
                ctx, _llm_response(warm_reply, partial=False)
            ) is None
            assert await harness_after_agent_callback(ctx) is None
            yield SimpleNamespace(
                content=types.Content(
                    role="model", parts=[types.Part(text=warm_reply)]
                )
            )

        return _fake_run_async

    for name in ("nakkirar", "avvaiyar", "paranar"):
        monkeypatch.setattr(rest_app._RUNNERS[name], "run_async", _make_fake(name))

    resp = TestClient(rest_app.app).post(
        "/avai/discuss",
        json={
            "topic": "மன அழுத்தம்",
            "participants": ["avvaiyar", "paranar"],
            "rounds": 1,
            "strict": False,
        },
    )
    assert resp.status_code == 200, resp.text
    assert callback_calls == []
    assert len(discussion_calls) == 3  # 2 openings + 1 summary
    assert all(kwargs["strict"] is False for _, kwargs in discussion_calls)
    for turn in resp.json()["discussion"]["turns"]:
        assert turn["accepted"] is True
        assert turn["answer"]["answer_text"] == warm_reply
        assert turn["answer"]["answer_text"] != HARNESS_REJECTION_TEXT

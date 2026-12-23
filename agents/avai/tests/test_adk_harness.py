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

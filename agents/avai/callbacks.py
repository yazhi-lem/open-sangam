"""ADK callbacks that enforce the Avai output contract.

``after_agent_callback`` runs after an agent has produced its final response.
It reuses :func:`avai.output_contract.finalize_text`, the exact same validation
and Track D முப்பால் harness the REST door uses, so ``adk run`` / ``adk web``
cannot return a rejected answer as a successful one.

This is an ``after_agent`` gate, not a second model call. It is deterministic
and model-free; the only inputs are the session's last answer text and the user
question.
"""

from __future__ import annotations

import contextvars
import logging
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, Optional

from google.adk.models.llm_response import LlmResponse
from google.genai import types

from . import config, scope, telemetry
from .output_contract import FinalAnswer, finalize_text

logger = logging.getLogger(__name__)

# One state key is enough: the callback may run for a specialist and then for
# the convener in the same invocation. Remembering the last event we inspected
# stops the same text being validated twice.
_HARNESS_STATE_KEY = "_avai_harness_last_event"
# Streaming chunks are held here until the model has finished, so raw text is
# never emitted before the harness has seen the whole answer.
_STREAM_BUFFER_KEY = "_avai_stream_buffer"
# after_model has already emitted the enforced answer for this invocation;
# after_agent must not validate it a second time.
_ENFORCED_INVOCATION_KEY = "_avai_harness_enforced_invocation"
# Active only while a REST door (POST /avai/ask or POST /avai/discuss) drives
# runner.run_async(). Those doors run finalize_text() once with the
# authoritative request inputs, so callbacks skip duplicate enforcement without
# mutating session state.
_DEFER_ENFORCEMENT: contextvars.ContextVar[bool] = contextvars.ContextVar(
    "_avai_defer_callback_enforcement", default=False
)


@contextmanager
def defer_callback_enforcement() -> Iterator[None]:
    """Defer callback enforcement for the current task context.

    Standalone ``adk web`` / ``adk run`` invocations never enter this context
    and remain enforced by both callbacks. Resets automatically on exit,
    exceptions, and task cancellation.
    """
    token = _DEFER_ENFORCEMENT.set(True)
    try:
        yield
    finally:
        _DEFER_ENFORCEMENT.reset(token)


@dataclass
class _RestFinalization:
    user_query: str
    conversation_in_scope: bool
    strict: bool
    validator: Any = None
    result: Optional[FinalAnswer] = None


_REST_FINALIZATION_VAR: contextvars.ContextVar[Optional[_RestFinalization]] = (
    contextvars.ContextVar("_avai_rest_finalization", default=None)
)


@contextmanager
def capture_final_answer(
    *,
    user_query: str,
    conversation_in_scope: bool,
    strict: bool,
    validator: Any = None,
) -> Iterator[_RestFinalization]:
    """Run callback finalization once with authoritative REST inputs and capture it.

    Unlike ``defer_callback_enforcement()`` (used by ``/avai/discuss``, which
    deletes its temporary session), ``/avai/ask`` persists ADK session history.
    Running ``finalize_text()`` inside the callback ensures neither in-memory
    nor database-backed session services ever persist unredacted secrets or
    rejected model output, while letting the REST door reuse the captured
    ``FinalAnswer`` without a second validation pass.
    """
    capture = _RestFinalization(
        user_query=user_query,
        conversation_in_scope=conversation_in_scope,
        strict=strict,
        validator=validator,
    )
    token = _REST_FINALIZATION_VAR.set(capture)
    try:
        yield capture
    finally:
        _REST_FINALIZATION_VAR.reset(token)


def _finalize_for_context(context: Any, raw_text: str) -> FinalAnswer:
    capture = _REST_FINALIZATION_VAR.get()
    if capture is not None:
        result = finalize_text(
            raw_text,
            user_query=capture.user_query,
            validator=capture.validator,
            conversation_in_scope=capture.conversation_in_scope,
            strict=capture.strict,
        )
        capture.result = result
        return result
    return finalize_text(
        raw_text,
        user_query=_user_query(context),
        conversation_in_scope=_conversation_in_scope(context),
        strict=_strict(context),
    )


def _log_extra(context: Any, act: str) -> dict[str, Any]:
    """Structured fields for one callback warning: ids and the act, never text."""
    extra: dict[str, Any] = telemetry.request_log_fields()
    extra["act"] = act
    invocation_id = getattr(context, "invocation_id", None)
    if invocation_id is not None:
        extra["invocation_id"] = invocation_id
    return extra


def content_text(content: Any) -> str:
    """Return concatenated non-thought text parts from an ADK Content object."""
    parts = getattr(content, "parts", None) or []
    return "".join(
        part.text
        for part in parts
        if getattr(part, "text", None) and not getattr(part, "thought", False)
    )


_content_text = content_text


def _is_user_event(event: Any) -> bool:
    return getattr(event, "author", "") == "user"


def _is_entry_agent(context: Any) -> bool:
    """True only for the agent the user is actually talking to.

    In a hub-and-spoke handoff the specialist runs as a tool inside the
    convener's invocation; its output is intermediate, not the final answer.
    Gating it would corrupt structured specialist output (for example
    Tholkappiyar's Scenario JSON). The convener's final answer is gated instead.
    A direct ``adk run`` of a specialist still has that specialist as its root,
    so it is gated normally.
    """
    invocation = getattr(context, "_invocation_context", None)
    agent = getattr(invocation, "agent", None)
    if agent is None:
        # Unit-test fake context: no ADK tree to inspect, so enforce.
        return True
    root = getattr(agent, "root_agent", None) or agent
    return getattr(agent, "name", None) == getattr(root, "name", None)


def _session_state(context: Any) -> Optional[dict]:
    session = getattr(context, "session", None)
    state = getattr(session, "state", None)
    if isinstance(state, dict):
        return state
    state = getattr(context, "state", None)
    if state is not None and hasattr(state, "get") and hasattr(state, "__setitem__"):
        return state
    return None


def _text_events(events: list[Any]) -> list[tuple[Any, str]]:
    found: list[tuple[Any, str]] = []
    for event in events:
        if _is_user_event(event):
            continue
        text = _content_text(getattr(event, "content", None))
        if text.strip():
            found.append((event, text))
    return found


def _last_user_index(events: list[Any]) -> int:
    for index in range(len(events) - 1, -1, -1):
        if _is_user_event(events[index]):
            return index
    return -1


def last_answer_event(context: Any) -> Optional[tuple[Any, str]]:
    """Return ``(event, text)`` for the answer this callback should inspect.

    Prefer the last text event authored by the active agent; fall back to the
    last text event after the user turn because sequential agents emit their
    answer under a child agent's name.
    """
    session = getattr(context, "session", None)
    events = list(getattr(session, "events", None) or [])
    turn = events[_last_user_index(events) + 1 :]
    candidates = _text_events(turn)
    if not candidates:
        return None

    agent_name = getattr(context, "agent_name", "")
    own = [item for item in candidates if getattr(item[0], "author", "") == agent_name]
    return own[-1] if own else candidates[-1]


def _conversation_in_scope(context: Any) -> bool:
    """True when an earlier user turn in this session asked about the corpus.

    The scope rule judges one message at a time, and a follow-up ("அதை விளக்கு",
    "ஏன்?") names nothing of its own, so the ADK door has to say which
    conversation it is continuing (#250).
    """
    session = getattr(context, "session", None)
    events = list(getattr(session, "events", None) or [])
    if not events:
        return False
    for event in events[: _last_user_index(events) + 1]:
        if not _is_user_event(event):
            continue
        text = _content_text(getattr(event, "content", None)).strip()
        if text and not scope.question_is_outside(text):
            return True
    return False


def _strict(context: Any) -> bool:
    """The REST door's rule: literature questions are always gated strictly."""
    session = getattr(context, "session", None)
    events = list(getattr(session, "events", None) or [])
    asked = [
        text
        for event in events
        if getattr(event, "author", None) == "user"
        and (text := _content_text(getattr(event, "content", None)).strip())
    ]
    query = _user_query(context)
    if query and (not asked or asked[-1] != query):
        asked.append(query)
    return config.resolve_strict_mode(None) or scope.last_turn_is_literature(asked)


def _user_query(context: Any) -> str:
    user_content = getattr(context, "user_content", None)
    return _content_text(user_content).strip()


def _seen(context: Any, event: Any) -> bool:
    """True when this exact event has already been through the harness."""
    state = _session_state(context)
    if state is None:
        return False
    try:
        marker = getattr(event, "id", None) or id(event)
        return state.get(_HARNESS_STATE_KEY) == marker
    except (AttributeError, TypeError):
        return False


def _mark_seen(context: Any, event: Any) -> None:
    state = _session_state(context)
    if state is None:
        return
    try:
        state[_HARNESS_STATE_KEY] = getattr(event, "id", None) or id(event)
    except (AttributeError, TypeError) as exc:
        # Enforcement still runs this turn; the harness just cannot remember the
        # event, so a later callback may validate the same text twice (#150).
        logger.warning(
            "harness state not updated: the model event was not marked as seen (%s)",
            type(exc).__name__,
            extra=_log_extra(context, "mark_seen"),
        )


def _enforced_in_this_invocation(context: Any) -> bool:
    state = _session_state(context)
    invocation_id = getattr(context, "invocation_id", None)
    if state is None or invocation_id is None:
        return False
    return state.get(_ENFORCED_INVOCATION_KEY) == invocation_id


def _mark_invocation_enforced(context: Any) -> None:
    state = _session_state(context)
    invocation_id = getattr(context, "invocation_id", None)
    if state is None or invocation_id is None:
        return
    state[_ENFORCED_INVOCATION_KEY] = invocation_id


def _append_stream_text(context: Any, text: str) -> str:
    state = _session_state(context)
    if state is None:
        return text
    buffered = state.get(_STREAM_BUFFER_KEY, "")
    buffered = f"{buffered}{text}"
    state[_STREAM_BUFFER_KEY] = buffered
    return buffered


def _take_stream_text(context: Any) -> str:
    state = _session_state(context)
    if state is None:
        return ""
    buffered = state.get(_STREAM_BUFFER_KEY, "")
    try:
        state[_STREAM_BUFFER_KEY] = ""
    except (AttributeError, TypeError) as exc:
        logger.warning(
            "harness stream buffer not cleared: %s (the buffered text stays in "
            "session state for the next turn)",
            type(exc).__name__,
            extra=_log_extra(context, "take_stream_text"),
        )
    return buffered


def rewrite_event(event: Any, text: str) -> None:
    """Make the persisted final event carry the harness-approved text.

    The callback's returned content is appended as a new event, but the original
    model event may already be in the session. Rewriting it keeps the stored
    transcript honest for the next turn.
    """
    try:
        event.content = types.Content(
            role="model", parts=[types.Part(text=text)]
        )
    except (AttributeError, TypeError, ValueError) as exc:
        # The stored transcript keeps the pre-harness text; the answer returned
        # to the caller is still the enforced one (#150).
        logger.warning(
            "stored transcript not rewritten: the model event keeps the "
            "pre-harness text (%s)",
            type(exc).__name__,
            extra={**telemetry.request_log_fields(), "act": "rewrite_event"},
        )


_rewrite_event = rewrite_event


def _replacement(text: str) -> types.Content:
    return types.Content(role="model", parts=[types.Part(text=text)])


def _enforce(
    context: Any,
    event: Any,
    raw_text: str,
    result: FinalAnswer,
) -> Optional[types.Content]:
    _mark_seen(context, event)

    if result.blocked or result.sanitized:
        rewrite_event(event, result.enforcement_text)
        return _replacement(result.enforcement_text)

    # A legitimate abstention is the safe outcome. If the validator replaced the
    # raw text with its reviewed abstention message, make that the final answer.
    if result.is_abstained:
        if raw_text.strip() != result.enforcement_text.strip():
            rewrite_event(event, result.enforcement_text)
            return _replacement(result.enforcement_text)
        return None

    # Successful answer. If validation cleaned the text, emit the cleaned form;
    # otherwise leave the already-good answer alone.
    if raw_text.strip() != result.enforcement_text.strip():
        rewrite_event(event, result.enforcement_text)
        return _replacement(result.enforcement_text)
    return None


def _model_text(llm_response: Any) -> str:
    content = getattr(llm_response, "content", None)
    return _content_text(content)


def _has_function_call(llm_response: Any) -> bool:
    content = getattr(llm_response, "content", None)
    parts = getattr(content, "parts", None) or []
    return any(getattr(part, "function_call", None) for part in parts)


def _empty_stream_response(llm_response: Any) -> LlmResponse:
    return llm_response.model_copy(
        update={"content": types.Content(role="model", parts=[])}
    )


def _final_model_response(context: Any, llm_response: Any, full_text: str) -> LlmResponse:
    result = _finalize_for_context(context, full_text)
    _mark_invocation_enforced(context)
    return llm_response.model_copy(
        update={"content": _replacement(result.enforcement_text)}
    )


async def harness_after_model_callback(
    callback_context: Any,
    llm_response: LlmResponse,
) -> Optional[LlmResponse]:
    """ADK ``after_model`` callback: validate before the answer is emitted.

    Streaming chunks are buffered and replaced with empty responses, so raw model
    text never reaches the user before the harness has seen the complete answer.
    The final response carries either the approved text or the safe abstention.
    Tool-call responses are left untouched — the specialists need them to work.

    ``after_agent`` remains the final safety net for any path that bypasses this
    callback (for example a non-LLM agent or a future ADK change).
    """
    if _DEFER_ENFORCEMENT.get():
        return None
    if not _is_entry_agent(callback_context):
        return None
    if _has_function_call(llm_response):
        _take_stream_text(callback_context)
        return None

    text = _model_text(llm_response)
    if getattr(llm_response, "partial", None):
        if text:
            _append_stream_text(callback_context, text)
        return _empty_stream_response(llm_response)

    buffered = _take_stream_text(callback_context)
    full_text = f"{buffered}{text}" if buffered else text
    if not full_text.strip():
        return None
    return _final_model_response(callback_context, llm_response, full_text)


async def harness_after_agent_callback(
    callback_context: Any,
) -> Optional[types.Content]:
    """ADK ``after_agent`` callback: every final answer passes the harness.

    Returns replacement :class:`types.Content` when the answer was rejected, when
    the validator abstained, or when validation changed the text. Returns
    ``None`` for an already-compliant answer.
    """
    if _DEFER_ENFORCEMENT.get():
        return None
    if not _is_entry_agent(callback_context):
        return None
    if _enforced_in_this_invocation(callback_context):
        return None

    answer = last_answer_event(callback_context)
    if answer is None:
        return None

    event, raw_text = answer
    if _seen(callback_context, event):
        return None

    result = _finalize_for_context(callback_context, raw_text)
    return _enforce(callback_context, event, raw_text, result)


__all__ = [
    "capture_final_answer",
    "content_text",
    "defer_callback_enforcement",
    "harness_after_agent_callback",
    "harness_after_model_callback",
    "last_answer_event",
    "rewrite_event",
]

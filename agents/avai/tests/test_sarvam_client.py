"""Round trips through ADK's LiteLlm and the direct Sarvam client (no network)."""

import asyncio
import json

import httpx
import pytest
from google.adk.models.lite_llm import LiteLlm
from google.adk.models.llm_request import LlmRequest
from google.genai import types

from avai.sarvam_client import SarvamClient, SarvamError

BASE = "https://api.sarvam.ai/v2"
USAGE = {"prompt_tokens": 7, "completion_tokens": 3, "total_tokens": 10}


def _request() -> LlmRequest:
    tool = types.Tool(
        function_declarations=[
            types.FunctionDeclaration(
                name="get_verse",
                description="Fetch a verse",
                parameters=types.Schema(
                    type=types.Type.OBJECT,
                    properties={"verse_id": types.Schema(type=types.Type.STRING)},
                ),
            )
        ]
    )
    return LlmRequest(
        contents=[types.Content(role="user", parts=[types.Part(text="வணக்கம்")])],
        config=types.GenerateContentConfig(
            tools=[tool], max_output_tokens=900, system_instruction="நீங்கள் கபிலர்."
        ),
    )


def _run(handler, *, stream=False, key="sarvam-key"):
    client = SarvamClient(key, BASE, transport=httpx.MockTransport(handler))
    model = LiteLlm(model="sarvam-105b", llm_client=client)

    async def collect():
        return [r async for r in model.generate_content_async(_request(), stream=stream)]

    return asyncio.run(collect())


def _sse(*chunks) -> httpx.Response:
    base = {"id": "x", "object": "chat.completion.chunk", "created": 1, "model": "sarvam-105b"}
    lines = [f"data: {json.dumps({**base, **chunk})}\n\n" for chunk in chunks]
    return httpx.Response(200, text="".join(lines) + "data: [DONE]\n\n")


def _delta(delta, finish=None):
    return {"choices": [{"index": 0, "delta": delta, "finish_reason": finish}]}


def test_chat_goes_only_to_sarvam_with_its_own_key(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "openai-secret")
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter-secret")
    seen = []

    def handler(request):
        seen.append(request)
        message = {"role": "assistant", "content": "வணக்கம்!"}
        return httpx.Response(
            200,
            json={
                "id": "x",
                "object": "chat.completion",
                "created": 1,
                "model": "sarvam-105b",
                "choices": [{"index": 0, "message": message, "finish_reason": "stop"}],
                "usage": USAGE,
            },
        )

    (reply,) = _run(handler)

    assert reply.content.parts[0].text == "வணக்கம்!"
    assert reply.usage_metadata.prompt_token_count == 7
    (request,) = seen
    assert str(request.url) == f"{BASE}/chat/completions"
    assert request.headers["api-subscription-key"] == "sarvam-key"
    assert "secret" not in str(request.headers)
    body = json.loads(request.content)
    assert body["model"] == "sarvam-105b"
    assert body["max_tokens"] == 900
    # sarvam-105b ignores the "developer" role ADK uses for instructions.
    assert body["messages"][0] == {"role": "system", "content": "நீங்கள் கபிலர்."}
    assert body["tools"][0]["function"]["name"] == "get_verse"


def test_streamed_text_is_aggregated_with_usage():
    replies = _run(
        lambda _: _sse(
            _delta({"role": "assistant", "content": "வண"}),
            _delta({"content": "க்கம்"}),
            _delta({}, "stop"),
            {"choices": [], "usage": USAGE},
        ),
        stream=True,
    )

    assert [r.partial for r in replies[:2]] == [True, True]
    assert replies[-1].content.parts[0].text == "வணக்கம்"
    assert replies[-1].usage_metadata.total_token_count == 10


def test_streamed_tool_call_survives_continuation_chunks_without_a_type():
    first = {"index": 0, "id": "c1", "function": {"name": "get_verse", "arguments": '{"verse'}}
    rest = {"index": 0, "function": {"arguments": '_id": "kurunthokai_40"}'}}
    replies = _run(
        lambda _: _sse(
            _delta({"role": "assistant", "tool_calls": [first]}),
            _delta({"tool_calls": [rest]}),
            _delta({}, "tool_calls"),
        ),
        stream=True,
    )

    call = replies[-1].content.parts[0].function_call
    assert (call.name, call.args) == ("get_verse", {"verse_id": "kurunthokai_40"})


@pytest.mark.parametrize("stream", [False, True])
def test_rejected_key_is_reported_as_a_sarvam_problem(stream):
    error = {"error": {"message": "Invalid credentials", "code": "invalid_api_key_error"}}

    with pytest.raises(SarvamError) as excinfo:
        _run(lambda _: httpx.Response(403, json=error), stream=stream)

    text = str(excinfo.value)
    assert excinfo.value.status_code == 403
    assert "Sarvam" in text and "SARVAM_API_KEY" in text
    assert "OpenAI" not in text and "sarvam-key" not in text


def test_missing_key_fails_before_any_request():
    def handler(_):
        raise AssertionError("no request may be sent without a key")

    with pytest.raises(SarvamError, match="SARVAM_API_KEY is not set"):
        _run(handler, key="")


def test_busy_responses_are_retried(monkeypatch):
    async def no_wait(_):
        return None

    monkeypatch.setattr("avai.sarvam_client.asyncio.sleep", no_wait)
    replies = iter([httpx.Response(503), _sse(_delta({"content": "ok"}), _delta({}, "stop"))])

    assert _run(lambda _: next(replies), stream=True)[-1].content.parts[0].text == "ok"

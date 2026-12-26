"""Tests for the native Sarvam chat backend (``avai.sarvam_llm``).

No network: the ADK request/response conversion is exercised directly, and
``SarvamLlm`` is pointed at an ``httpx.MockTransport`` so the wave of the
request (URL, auth header, body) and the parsing of the response are checked
end to end.
"""

from __future__ import annotations

import json

import httpx
import pytest
from google.adk.models.llm_request import LlmRequest
from google.genai import types

from avai import sarvam_llm
from avai.sarvam_llm import (
    AUTH_HEADER,
    SarvamApiError,
    SarvamLlm,
    build_messages,
    build_payload,
    build_response_format,
    build_tool_choice,
    build_tools,
    response_to_llm_response,
)


def _request(*, contents=None, config=None, model="sarvam-105b") -> LlmRequest:
    return LlmRequest(model=model, contents=contents or [], config=config or types.GenerateContentConfig())


def _user(text: str) -> types.Content:
    return types.Content(role="user", parts=[types.Part(text=text)])


def _config(**kwargs) -> types.GenerateContentConfig:
    return types.GenerateContentConfig(**kwargs)


# --------------------------------------------------------------------------- #
# Request conversion
# --------------------------------------------------------------------------- #


def test_system_instruction_and_user_turn_become_sarvam_messages():
    request = _request(
        contents=[_user("kurunthokai_100 எந்தத் திணை?")],
        config=_config(system_instruction="நீ ஔவையார்."),
    )

    assert build_messages(request) == [
        {"role": "system", "content": "நீ ஔவையார்."},
        {"role": "user", "content": "kurunthokai_100 எந்தத் திணை?"},
    ]


def test_model_tool_call_and_tool_response_round_trip():
    call = types.Part.from_function_call(name="get_verse", args={"verse_id": "kurunthokai_100"})
    call.function_call.id = "call-abc"
    request = _request(
        contents=[
            _user("Show me kurunthokai_100"),
            types.Content(role="model", parts=[call]),
            types.Content(
                role="user",
                parts=[
                    types.Part(
                        function_response=types.FunctionResponse(
                            id="call-abc",
                            name="get_verse",
                            response={"poem": "kurunthokai", "tinai": "kurinji"},
                        )
                    )
                ],
            ),
        ]
    )

    messages = build_messages(request)

    assert messages[1] == {
        "role": "assistant",
        "tool_calls": [
            {
                "id": "call-abc",
                "type": "function",
                "function": {
                    "name": "get_verse",
                    "arguments": '{"verse_id": "kurunthokai_100"}',
                },
            }
        ],
    }
    assert messages[2]["role"] == "tool"
    assert messages[2]["tool_call_id"] == "call-abc"
    assert json.loads(messages[2]["content"]) == {"poem": "kurunthokai", "tinai": "kurinji"}


def test_model_thinking_text_is_not_replayed_to_the_model():
    request = _request(
        contents=[
            types.Content(
                role="model",
                parts=[
                    types.Part(text="thinking about the verse", thought=True),
                    types.Part(text="குறிஞ்சித் திணை."),
                ],
            )
        ]
    )

    assert build_messages(request) == [{"role": "assistant", "content": "குறிஞ்சித் திணை."}]


def test_tool_declarations_become_sarvam_tools_with_lowercased_schema():
    declaration = types.FunctionDeclaration(
        name="get_verse",
        description="Fetch a verse by id",
        parameters=types.Schema(
            type=types.Type.OBJECT,
            properties={
                "verse_id": types.Schema(type=types.Type.STRING, description="e.g. kurunthokai_100"),
                "lines": types.Schema(
                    type=types.Type.ARRAY, items=types.Schema(type=types.Type.INTEGER)
                ),
            },
            required=["verse_id"],
        ),
    )
    config = _config(tools=[types.Tool(function_declarations=[declaration])])

    tools = build_tools(config)

    assert tools == [
        {
            "type": "function",
            "function": {
                "name": "get_verse",
                "description": "Fetch a verse by id",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "verse_id": {"type": "string", "description": "e.g. kurunthokai_100"},
                        "lines": {"type": "array", "items": {"type": "integer"}},
                    },
                    "required": ["verse_id"],
                },
            },
        }
    ]


@pytest.mark.parametrize(
    "mode,allowed,expected",
    [
        (types.FunctionCallingConfigMode.AUTO, None, "auto"),
        (types.FunctionCallingConfigMode.NONE, None, "none"),
        (types.FunctionCallingConfigMode.ANY, ["get_verse"], {"type": "function", "function": {"name": "get_verse"}}),
        (types.FunctionCallingConfigMode.ANY, None, "required"),
    ],
)
def test_tool_choice_maps_adk_modes(mode, allowed, expected):
    config = _config(
        tool_config=types.ToolConfig(
            function_calling_config=types.FunctionCallingConfig(
                mode=mode, allowed_function_names=allowed
            )
        )
    )

    assert build_tool_choice(config) == expected


def test_tool_choice_is_omitted_without_tool_config():
    assert build_tool_choice(_config()) is None


def test_payload_omits_tool_choice_when_no_tools_are_declared():
    request = _request(contents=[_user("hi")])

    payload = build_payload(request, model="sarvam-105b")

    assert payload["model"] == "sarvam-105b"
    assert "tools" not in payload
    assert "tool_choice" not in payload


def test_payload_carries_generation_parameters():
    request = _request(
        contents=[_user("hi")],
        config=_config(temperature=0.2, max_output_tokens=1024, top_p=0.9, stop_sequences=["\n\n"]),
    )

    payload = build_payload(request, model="sarvam-105b")

    assert payload["temperature"] == 0.2
    assert payload["max_tokens"] == 1024
    assert payload["top_p"] == 0.9
    assert payload["stop"] == ["\n\n"]


def test_response_schema_becomes_json_schema_response_format():
    from pydantic import BaseModel

    class Scenario(BaseModel):
        tinai: str

    config = _config(response_schema=Scenario)

    response_format = build_response_format(config)

    assert response_format["type"] == "json_schema"
    assert response_format["json_schema"]["schema"]["properties"]["tinai"]["type"] == "string"


# --------------------------------------------------------------------------- #
# Response conversion
# --------------------------------------------------------------------------- #


def test_text_response_becomes_an_llm_response_with_usage():
    data = {
        "model": "sarvam-105b",
        "choices": [
            {
                "finish_reason": "stop",
                "message": {"role": "assistant", "content": "குறிஞ்சித் திணை."},
            }
        ],
        "usage": {"prompt_tokens": 12, "completion_tokens": 7, "total_tokens": 19},
    }

    response = response_to_llm_response(data)

    assert response.content.parts[0].text == "குறிஞ்சித் திணை."
    assert response.finish_reason == types.FinishReason.STOP
    assert response.usage_metadata.prompt_token_count == 12
    assert response.usage_metadata.candidates_token_count == 7


def test_tool_call_response_becomes_a_function_call_part_with_its_id():
    data = {
        "model": "sarvam-105b",
        "choices": [
            {
                "finish_reason": "tool_calls",
                "message": {
                    "role": "assistant",
                    "content": "\n",
                    "tool_calls": [
                        {
                            "id": "call-1",
                            "type": "function",
                            "function": {
                                "name": "get_colophon_metadata",
                                "arguments": '{"verse_id": "kurunthokai_100"}',
                            },
                        }
                    ],
                },
            }
        ],
    }

    response = response_to_llm_response(data)

    # Whitespace-only content is not an answer; the tool call is.
    assert [part.function_call.name for part in response.content.parts] == ["get_colophon_metadata"]
    call = response.content.parts[0].function_call
    assert call.args == {"verse_id": "kurunthokai_100"}
    assert call.id == "call-1"


def test_malformed_tool_arguments_fail_loudly():
    data = {
        "choices": [
            {
                "message": {
                    "role": "assistant",
                    "tool_calls": [
                        {"id": "call-1", "function": {"name": "get_verse", "arguments": "{oops"}}
                    ],
                }
            }
        ]
    }

    with pytest.raises(ValueError):
        response_to_llm_response(data)


def test_length_finish_reason_maps_to_max_tokens():
    data = {
        "choices": [{"finish_reason": "length", "message": {"role": "assistant", "content": "cut"}}]
    }

    assert response_to_llm_response(data).finish_reason == types.FinishReason.MAX_TOKENS


# --------------------------------------------------------------------------- #
# The model over HTTP (mocked transport)
# --------------------------------------------------------------------------- #


def _json_response(payload: dict, status: int = 200) -> httpx.Response:
    return httpx.Response(status, json=payload)


def _sse_response(events: list[dict], status: int = 200) -> httpx.Response:
    body = "".join(f"data: {json.dumps(event)}\n\n" for event in events) + "data: [DONE]\n\n"
    return httpx.Response(status, content=body.encode("utf-8"))


@pytest.mark.asyncio
async def test_non_streaming_call_hits_sarvam_natively():
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return _json_response(
            {
                "model": "sarvam-105b",
                "choices": [
                    {"finish_reason": "stop", "message": {"role": "assistant", "content": "வணக்கம்"}}
                ],
                "usage": {"prompt_tokens": 5, "completion_tokens": 3, "total_tokens": 8},
            }
        )

    model = SarvamLlm(
        model="sarvam-105b",
        api_key="test-subscription-key",
        api_base="https://api.sarvam.ai/v1",
        transport=httpx.MockTransport(handler),
    )
    try:
        responses = [
            response
            async for response in model.generate_content_async(_request(contents=[_user("hi")]))
        ]
    finally:
        await model.aclose()

    assert len(seen) == 1
    request = seen[0]
    assert str(request.url) == "https://api.sarvam.ai/v1/chat/completions"
    assert request.headers[AUTH_HEADER] == "test-subscription-key"
    assert "authorization" not in {key.lower() for key in request.headers}
    body = json.loads(request.content)
    assert body["model"] == "sarvam-105b"
    assert body["messages"] == [{"role": "user", "content": "hi"}]

    assert len(responses) == 1
    assert responses[0].content.parts[0].text == "வணக்கம்"
    assert responses[0].partial is False


@pytest.mark.asyncio
async def test_http_error_becomes_sarvam_api_error_without_the_key():
    def handler(request: httpx.Request) -> httpx.Response:
        return _json_response(
            {"error": {"message": "invalid subscription key test-subscription-key", "code": 401}},
            status=401,
        )

    model = SarvamLlm(
        model="sarvam-105b",
        api_key="test-subscription-key",
        transport=httpx.MockTransport(handler),
    )
    try:
        with pytest.raises(SarvamApiError) as excinfo:
            async for _ in model.generate_content_async(_request(contents=[_user("hi")])):
                pass
    finally:
        await model.aclose()

    assert excinfo.value.status_code == 401
    assert "test-subscription-key" not in str(excinfo.value)
    assert "[REDACTED_KEY]" in str(excinfo.value)


@pytest.mark.asyncio
async def test_missing_key_fails_before_opening_a_connection(monkeypatch):
    monkeypatch.delenv("SARVAM_API_KEY", raising=False)
    called = False

    def handler(request: httpx.Request) -> httpx.Response:  # pragma: no cover - must not run
        nonlocal called
        called = True
        return _json_response({})

    model = SarvamLlm(api_key=None, transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(RuntimeError) as excinfo:
            async for _ in model.generate_content_async(_request(contents=[_user("hi")])):
                pass
    finally:
        await model.aclose()

    assert "SARVAM_API_KEY" in str(excinfo.value)
    assert called is False


@pytest.mark.asyncio
async def test_streaming_yields_text_deltas_then_a_non_repeating_final_response():
    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert body["model"] == "sarvam-105b"
        assert body["stream"] is True
        return _sse_response(
            [
                {
                    "model": "sarvam-105b",
                    "choices": [{"index": 0, "delta": {"role": "assistant", "content": "குறுந்"}}],
                },
                {
                    "model": "sarvam-105b",
                    "choices": [{"index": 0, "delta": {"content": "தொகை 100"}}],
                },
                {
                    "model": "sarvam-105b",
                    "choices": [{"index": 0, "delta": {}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 9, "completion_tokens": 4, "total_tokens": 13},
                },
            ]
        )

    model = SarvamLlm(
        model="sarvam-105b",
        api_key="test-subscription-key",
        transport=httpx.MockTransport(handler),
    )
    try:
        responses = [
            response
            async for response in model.generate_content_async(
                _request(contents=[_user("hi")]), stream=True
            )
        ]
    finally:
        await model.aclose()

    partials = [r for r in responses if r.partial]
    finals = [r for r in responses if not r.partial]
    assert [part.text for r in partials for part in r.content.parts] == ["குறுந்", "தொகை 100"]
    assert len(finals) == 1
    # The streamed text is not repeated in the final response: the Avai harness
    # would otherwise validate the answer twice.
    assert finals[0].content.parts == []
    assert finals[0].usage_metadata.total_token_count == 13
    assert finals[0].finish_reason == types.FinishReason.STOP


@pytest.mark.asyncio
async def test_streaming_aggregates_a_chunked_tool_call():
    def handler(request: httpx.Request) -> httpx.Response:
        return _sse_response(
            [
                {
                    "model": "sarvam-105b",
                    "choices": [
                        {
                            "index": 0,
                            "delta": {
                                "role": "assistant",
                                "tool_calls": [
                                    {
                                        "index": 0,
                                        "id": "call-9",
                                        "type": "function",
                                        "function": {"name": "get_verse", "arguments": '{"verse_id":'},
                                    }
                                ],
                            },
                        }
                    ],
                },
                {
                    "model": "sarvam-105b",
                    "choices": [
                        {
                            "index": 0,
                            "delta": {
                                "tool_calls": [
                                    {"index": 0, "function": {"arguments": '"kurunthokai_100"}'}}
                                ]
                            },
                            "finish_reason": "tool_calls",
                        }
                    ],
                },
            ]
        )

    model = SarvamLlm(
        model="sarvam-105b",
        api_key="test-subscription-key",
        transport=httpx.MockTransport(handler),
    )
    try:
        responses = [
            response
            async for response in model.generate_content_async(
                _request(contents=[_user("hi")]), stream=True
            )
        ]
    finally:
        await model.aclose()

    final = responses[-1]
    assert final.partial is False
    call = final.content.parts[0].function_call
    assert call.name == "get_verse"
    assert call.args == {"verse_id": "kurunthokai_100"}
    assert call.id == "call-9"


@pytest.mark.asyncio
async def test_streaming_without_events_fails_loudly():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"", headers={"content-type": "text/event-stream"})

    model = SarvamLlm(
        model="sarvam-105b",
        api_key="test-subscription-key",
        transport=httpx.MockTransport(handler),
    )
    try:
        with pytest.raises(ValueError, match="no chat-completion events"):
            async for _ in model.generate_content_async(
                _request(contents=[_user("hi")]), stream=True
            ):
                pass
    finally:
        await model.aclose()


def test_module_exposes_the_native_defaults():
    assert sarvam_llm.DEFAULT_SARVAM_MODEL == "sarvam-105b"
    assert sarvam_llm.DEFAULT_SARVAM_API_BASE == "https://api.sarvam.ai/v1"
    assert AUTH_HEADER == "api-subscription-key"

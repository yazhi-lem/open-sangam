"""Native Sarvam AI chat model for the Sangam Avai agents.

Sarvam is the default — and the only hosted — backend. It is called natively:
an ``httpx`` request to Sarvam's own ``POST {SARVAM_API_BASE}/chat/completions``
endpoint, authenticated with the ``api-subscription-key`` subscription key.
There is no gateway, no LiteLLM provider and no OpenAI-compatible shim in the
path; the OpenAI-shaped request/response bodies are Sarvam's own wire format,
and the conversion between them and ADK's ``LlmRequest``/``LlmResponse`` lives
here so it can be unit tested without a network.

What this module owns:
* ``SarvamLlm`` — the ADK ``BaseLlm`` the poets are constructed with.
* The pure request/response conversion helpers (``build_messages``,
  ``build_tools``, ``build_tool_choice``, ``build_response_format``,
  ``response_to_llm_response``).

Streaming (ADK's SSE mode, used by ``adk web``) sends text deltas as partial
``LlmResponse`` chunks and ends with a non-partial response that carries only
the tool calls. The text is never repeated in the final response: the Avai
harness buffers partial chunks and appends the final text, so repeating it
would hand the citation validator the answer twice.
"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any, AsyncGenerator, Iterable, Optional

import httpx
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from pydantic import PrivateAttr

DEFAULT_SARVAM_MODEL = "sarvam-105b"
DEFAULT_SARVAM_API_BASE = "https://api.sarvam.ai/v1"
DEFAULT_TIMEOUT_SECONDS = 120.0
AUTH_HEADER = "api-subscription-key"

_FINISH_REASON_MAP = {
    "stop": types.FinishReason.STOP,
    "length": types.FinishReason.MAX_TOKENS,
    "tool_calls": types.FinishReason.STOP,
    "function_call": types.FinishReason.STOP,
    "content_filter": types.FinishReason.SAFETY,
}


class SarvamApiError(RuntimeError):
    """A non-2xx response from Sarvam's chat endpoint.

    The message carries the HTTP status and Sarvam's own error text, never the
    subscription key or the request headers.
    """

    def __init__(self, status_code: int, detail: str, *, api_key: str = ""):
        self.status_code = status_code
        self.detail = detail.replace(api_key, "[REDACTED_KEY]") if api_key else detail
        super().__init__(
            f"Sarvam chat request failed with HTTP {status_code}: {self.detail}"
        )


def _missing_key_message() -> str:
    return (
        "SARVAM_API_KEY is not set. Sarvam is the Avai model backend; add the "
        "subscription key to agents/avai/.env or the environment."
    )


# --------------------------------------------------------------------------- #
# ADK request -> Sarvam request
# --------------------------------------------------------------------------- #


def _text_of(parts: Iterable[Any]) -> str:
    """The visible text of ADK parts; model thinking parts are not replayed."""
    return "".join(
        part.text
        for part in parts
        if getattr(part, "text", None) and not getattr(part, "thought", False)
    )


def _system_text(instruction: Any) -> str:
    if instruction is None:
        return ""
    if isinstance(instruction, str):
        return instruction
    return _text_of(getattr(instruction, "parts", None) or [])


def _normalise_schema(node: Any) -> Any:
    """Recursively lower-case ``type`` values and recurse into subschemas."""
    if not isinstance(node, dict):
        return node
    out: dict[str, Any] = {}
    for key, value in node.items():
        if key == "type" and value is not None:
            out[key] = (
                value.value if isinstance(value, types.Type) else str(value)
            ).lower()
        elif key == "properties" and isinstance(value, dict):
            out[key] = {name: _normalise_schema(sub) for name, sub in value.items()}
        elif key == "items" and isinstance(value, dict):
            out[key] = _normalise_schema(value)
        elif key in ("any_of", "one_of") and isinstance(value, list):
            out[key] = [_normalise_schema(sub) for sub in value]
        else:
            out[key] = value
    return out


def _schema_to_json(schema: types.Schema) -> dict:
    return _normalise_schema(schema.model_dump(exclude_none=True))


def _parameter_schema(declaration: types.FunctionDeclaration) -> dict:
    if declaration.parameters_json_schema:
        return _normalise_schema(dict(declaration.parameters_json_schema))
    if declaration.parameters:
        return _schema_to_json(declaration.parameters)
    return {"type": "object", "properties": {}}


def build_tools(config: types.GenerateContentConfig) -> list[dict]:
    """ADK function declarations -> Sarvam ``tools`` entries."""
    tools: list[dict] = []
    for tool in config.tools or []:
        for declaration in tool.function_declarations or []:
            if not declaration.name:
                continue
            tools.append(
                {
                    "type": "function",
                    "function": {
                        "name": declaration.name,
                        "description": declaration.description or "",
                        "parameters": _parameter_schema(declaration),
                    },
                }
            )
    return tools


def build_tool_choice(config: types.GenerateContentConfig) -> Optional[Any]:
    """ADK tool config -> Sarvam ``tool_choice``.

    ``None`` when the request carries no tool config: Sarvam defaults to auto,
    and sending ``tool_choice`` without ``tools`` is rejected.
    """
    tool_config = config.tool_config
    calling = getattr(tool_config, "function_calling_config", None) if tool_config else None
    if calling is None:
        return None
    mode = calling.mode
    if mode == types.FunctionCallingConfigMode.NONE:
        return "none"
    if mode == types.FunctionCallingConfigMode.ANY:
        allowed = list(calling.allowed_function_names or [])
        if len(allowed) == 1:
            return {"type": "function", "function": {"name": allowed[0]}}
        return "required"
    return "auto"


def build_response_format(config: types.GenerateContentConfig) -> Optional[dict]:
    """ADK ``output_schema`` -> Sarvam ``response_format`` (JSON schema)."""
    schema = getattr(config, "response_schema", None)
    if schema is None:
        return None
    if isinstance(schema, types.Schema):
        json_schema = _schema_to_json(schema)
    elif isinstance(schema, dict):
        json_schema = _normalise_schema(schema)
    elif hasattr(schema, "model_json_schema"):
        json_schema = _normalise_schema(schema.model_json_schema())
    else:
        raise TypeError(
            "response_schema must be a pydantic model, a types.Schema, or a dict, "
            f"got {type(schema).__name__}"
        )
    return {
        "type": "json_schema",
        "json_schema": {"name": "response", "schema": json_schema},
    }


def _assistant_message(calls: list[Any], text: str) -> list[dict]:
    if not text and not calls:
        return []
    message: dict[str, Any] = {"role": "assistant"}
    if text:
        message["content"] = text
    if calls:
        message["tool_calls"] = [
            {
                "id": call.id or f"call_{index}",
                "type": "function",
                "function": {
                    "name": call.name,
                    "arguments": json.dumps(call.args or {}, ensure_ascii=False),
                },
            }
            for index, call in enumerate(calls)
        ]
    return [message]


def _content_messages(content: types.Content) -> list[dict]:
    parts = list(content.parts or [])
    responses = [part.function_response for part in parts if part.function_response]
    if responses:
        return [
            {
                "role": "tool",
                "tool_call_id": response.id or f"call_{response.name}",
                "content": json.dumps(response.response or {}, ensure_ascii=False, default=str),
            }
            for response in responses
        ]

    text = _text_of(parts)
    calls = [part.function_call for part in parts if part.function_call]
    if content.role in ("model", "assistant"):
        return _assistant_message(calls, text)
    if text:
        return [{"role": "user", "content": text}]
    return []


def build_messages(llm_request: LlmRequest) -> list[dict]:
    """ADK ``llm_request.contents`` + system instruction -> Sarvam messages."""
    messages: list[dict] = []
    system = _system_text(getattr(llm_request.config, "system_instruction", None))
    if system:
        messages.append({"role": "system", "content": system})
    for content in llm_request.contents or []:
        messages.extend(_content_messages(content))
    return messages


def build_payload(llm_request: LlmRequest, *, model: str) -> dict:
    """The full Sarvam chat-completions request body for one ADK call."""
    config = llm_request.config
    payload: dict[str, Any] = {
        "model": llm_request.model or model,
        "messages": build_messages(llm_request),
    }

    tools = build_tools(config) if config else []
    if tools:
        payload["tools"] = tools
        tool_choice = build_tool_choice(config)
        if tool_choice is not None:
            payload["tool_choice"] = tool_choice

    response_format = build_response_format(config) if config else None
    if response_format is not None:
        payload["response_format"] = response_format

    if config is not None:
        if config.temperature is not None:
            payload["temperature"] = config.temperature
        if config.top_p is not None:
            payload["top_p"] = config.top_p
        if config.max_output_tokens is not None:
            payload["max_tokens"] = config.max_output_tokens
        if config.stop_sequences:
            payload["stop"] = list(config.stop_sequences)
        if config.presence_penalty is not None:
            payload["presence_penalty"] = config.presence_penalty
        if config.frequency_penalty is not None:
            payload["frequency_penalty"] = config.frequency_penalty

    return payload


# --------------------------------------------------------------------------- #
# Sarvam response -> ADK response
# --------------------------------------------------------------------------- #


def _usage_metadata(usage: Any) -> Optional[types.GenerateContentResponseUsageMetadata]:
    if not isinstance(usage, dict) or not usage:
        return None
    cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    return types.GenerateContentResponseUsageMetadata(
        prompt_token_count=int(usage.get("prompt_tokens") or 0),
        candidates_token_count=int(usage.get("completion_tokens") or 0),
        total_token_count=int(usage.get("total_tokens") or 0),
        cached_content_token_count=int(cached),
    )


def _function_call_part(name: str, arguments: Any, call_id: Optional[str], *, position: int) -> types.Part:
    if isinstance(arguments, dict):
        args = arguments
    else:
        try:
            args = json.loads(arguments or "{}")
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Sarvam returned a tool call for {name!r} whose arguments are not JSON"
            ) from exc
        if not isinstance(args, dict):
            raise ValueError(
                f"Sarvam returned non-object arguments for tool call {name!r}"
            )
    part = types.Part.from_function_call(name=name, args=args)
    part.function_call.id = call_id or f"call_{position}"
    return part


def _finish_reason(value: Any) -> Optional[types.FinishReason]:
    if not value:
        return None
    return _FINISH_REASON_MAP.get(str(value).lower(), types.FinishReason.OTHER)


def response_to_llm_response(
    data: dict, *, default_model: str = DEFAULT_SARVAM_MODEL
) -> LlmResponse:
    """One non-streaming Sarvam response body -> an ADK ``LlmResponse``."""
    choices = data.get("choices") or []
    if not choices:
        raise ValueError("Sarvam response contains no choices")
    choice = choices[0]
    message = choice.get("message") or {}

    parts: list[types.Part] = []
    text = message.get("content") or ""
    if text.strip():
        parts.append(types.Part(text=text))
    for index, call in enumerate(message.get("tool_calls") or []):
        function = call.get("function") or {}
        name = function.get("name")
        if not name:
            raise ValueError("Sarvam returned a tool call without a function name")
        parts.append(
            _function_call_part(
                name,
                function.get("arguments"),
                call.get("id"),
                position=index,
            )
        )

    return LlmResponse(
        content=types.Content(role="model", parts=parts),
        partial=False,
        model_version=data.get("model") or default_model,
        finish_reason=_finish_reason(choice.get("finish_reason")),
        usage_metadata=_usage_metadata(data.get("usage")),
    )


# --------------------------------------------------------------------------- #
# The ADK model
# --------------------------------------------------------------------------- #


class SarvamLlm(BaseLlm):
    """ADK model that calls Sarvam AI's own chat endpoint."""

    model: str = DEFAULT_SARVAM_MODEL
    api_key: Optional[str] = None
    api_base: str = DEFAULT_SARVAM_API_BASE
    timeout: float = DEFAULT_TIMEOUT_SECONDS
    # Test seam: an httpx transport (e.g. httpx.MockTransport). None in production.
    transport: Optional[httpx.AsyncBaseTransport] = None
    _clients: dict[int, httpx.AsyncClient] = PrivateAttr(default_factory=dict)

    def _url(self) -> str:
        return self.api_base.rstrip("/") + "/chat/completions"

    def _headers(self) -> dict[str, str]:
        key = self.api_key or os.getenv("SARVAM_API_KEY")
        if not key:
            raise RuntimeError(_missing_key_message())
        return {AUTH_HEADER: key, "Content-Type": "application/json"}

    def _client(self) -> httpx.AsyncClient:
        """A pooled client per running event loop (tests run several loops)."""
        loop_id = id(asyncio.get_running_loop())
        client = self._clients.get(loop_id)
        if client is None or client.is_closed:
            client = httpx.AsyncClient(timeout=self.timeout, transport=self.transport)
            self._clients[loop_id] = client
        return client

    async def aclose(self) -> None:
        """Close every pooled client this model opened."""
        for client in list(self._clients.values()):
            if not client.is_closed:
                await client.aclose()
        self._clients.clear()

    def _error(self, response: httpx.Response, body: str) -> SarvamApiError:
        detail = body.strip() or response.reason_phrase or "no response body"
        return SarvamApiError(
            response.status_code, detail[:500], api_key=self.api_key or os.getenv("SARVAM_API_KEY", "")
        )

    async def _post(self, payload: dict) -> dict:
        response = await self._client().post(
            self._url(), json=payload, headers=self._headers()
        )
        if response.status_code >= 400:
            raise self._error(response, response.text)
        return response.json()

    async def _stream_events(self, payload: dict) -> AsyncGenerator[dict, None]:
        headers = self._headers()
        async with self._client().stream(
            "POST", self._url(), json=payload, headers=headers
        ) as response:
            if response.status_code >= 400:
                body = (await response.aread()).decode("utf-8", "replace")
                raise self._error(response, body)
            async for line in response.aiter_lines():
                line = line.strip()
                if not line.startswith("data:"):
                    continue
                data = line[len("data:") :].strip()
                if data == "[DONE]":
                    break
                if data:
                    yield json.loads(data)

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        self._maybe_append_user_content(llm_request)
        payload = build_payload(llm_request, model=self.model)

        if not stream:
            yield response_to_llm_response(
                await self._post(payload), default_model=self.model
            )
            return

        payload["stream"] = True
        async for response in self._stream_responses(payload):
            yield response

    async def _stream_responses(self, payload: dict) -> AsyncGenerator[LlmResponse, None]:
        tool_calls: dict[int, dict[str, Any]] = {}
        usage: Any = None
        finish_reason: Any = None
        model_version = payload.get("model") or self.model
        saw_event = False

        async for chunk in self._stream_events(payload):
            saw_event = True
            model_version = chunk.get("model") or model_version
            if chunk.get("usage"):
                usage = chunk["usage"]
            choices = chunk.get("choices") or []
            if not choices:
                continue
            choice = choices[0]
            if choice.get("finish_reason"):
                finish_reason = choice["finish_reason"]
            delta = choice.get("delta") or {}

            content = delta.get("content")
            if content:
                yield LlmResponse(
                    content=types.Content(role="model", parts=[types.Part(text=content)]),
                    partial=True,
                    model_version=model_version,
                )

            for index, call in enumerate(delta.get("tool_calls") or [], start=0):
                slot_index = call.get("index", index)
                slot = tool_calls.setdefault(
                    slot_index, {"id": None, "name": "", "arguments": ""}
                )
                if call.get("id"):
                    slot["id"] = call["id"]
                function = call.get("function") or {}
                if function.get("name"):
                    slot["name"] += function["name"]
                if function.get("arguments"):
                    slot["arguments"] += function["arguments"]

        if not saw_event:
            raise ValueError("Sarvam streamed no chat-completion events")

        parts: list[types.Part] = []
        for position, index in enumerate(sorted(tool_calls)):
            slot = tool_calls[index]
            if not slot["name"]:
                continue
            parts.append(
                _function_call_part(
                    slot["name"], slot["arguments"], slot["id"], position=position
                )
            )

        # The text was already yielded as partial deltas; repeating it here
        # would make the citation harness validate the same answer twice.
        yield LlmResponse(
            content=types.Content(role="model", parts=parts),
            partial=False,
            model_version=model_version,
            finish_reason=_finish_reason(finish_reason),
            usage_metadata=_usage_metadata(usage),
        )


__all__ = [
    "AUTH_HEADER",
    "DEFAULT_SARVAM_API_BASE",
    "DEFAULT_SARVAM_MODEL",
    "SarvamApiError",
    "SarvamLlm",
    "build_messages",
    "build_payload",
    "build_response_format",
    "build_tool_choice",
    "build_tools",
    "response_to_llm_response",
]

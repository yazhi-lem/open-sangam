"""Direct HTTPS client for Sarvam AI chat completions.

ADK's LiteLlm wrapper turns agent requests into chat messages and tool schemas,
and turns replies back into ADK events. It sends them through a swappable
``llm_client``. This client posts them straight to Sarvam with httpx, so no
OpenAI or OpenRouter client, credential or endpoint is involved.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, AsyncIterator

import httpx
from google.adk.models.lite_llm import LiteLLMClient
from litellm import ModelResponse
from litellm.types.utils import ModelResponseStream
from pydantic import BaseModel

_RETRY_STATUSES = {429, 503}
_MAX_ATTEMPTS = 3

# Ceiling for one tool result, so several fit in the 128K-token window.
MAX_TOOL_CHARS = 24_000


class SarvamError(RuntimeError):
    """A failed Sarvam request, described without exposing the key."""

    def __init__(self, message: str, status_code: int | None = None):
        super().__init__(message)
        self.status_code = status_code


def _jsonable(value: Any) -> Any:
    if isinstance(value, BaseModel):
        return value.model_dump(exclude_none=True)
    raise TypeError(f"Cannot send {type(value).__name__} to Sarvam")


def _message(message: dict) -> dict:
    """One ADK message as sarvam-105b needs it."""
    if message.get("role") == "developer":
        return {**message, "role": "system"}
    content = message.get("content")
    if message.get("role") == "tool" and isinstance(content, str) and len(content) > MAX_TOOL_CHARS:
        # One stored canto is ~455,000 characters; uncut it fails the whole answer.
        return {**message, "content": content[:MAX_TOOL_CHARS] + "\n[cut: result too long]"}
    return message


def _build_body(params: dict[str, Any]) -> dict[str, Any]:
    body = {key: value for key, value in params.items() if value is not None}
    # Sarvam documents max_tokens only; ADK emits the newer OpenAI name.
    if "max_completion_tokens" in body:
        body["max_tokens"] = body.pop("max_completion_tokens")
    # ADK sends agent instructions as "developer". sarvam-105b accepts that role
    # but ignores it, which silently drops every poet's persona and rules.
    body["messages"] = [_message(message) for message in body.get("messages") or []]
    schema = body.get("response_format")
    if isinstance(schema, type) and issubclass(schema, BaseModel):
        body["response_format"] = {
            "type": "json_schema",
            "json_schema": {"name": schema.__name__, "schema": schema.model_json_schema()},
        }
    return body


def _error(status: int, raw: bytes) -> SarvamError:
    try:
        detail = json.loads(raw)["error"]
        text = f"{detail.get('message')} ({detail.get('code')})"
    except (ValueError, KeyError, TypeError, AttributeError):
        text = raw.decode("utf-8", "replace")[:300]
    hint = " Check SARVAM_API_KEY in agents/avai/.env." if status in (401, 403) else ""
    return SarvamError(f"Sarvam API returned {status}: {text}.{hint}", status)


class SarvamClient(LiteLLMClient):
    """Drop-in ``llm_client`` for ADK's LiteLlm that talks only to Sarvam."""

    def __init__(
        self,
        api_key: str | None,
        api_base: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        self._api_key = api_key
        self._url = f"{api_base.rstrip('/')}/chat/completions"
        self._transport = transport

    def completion(self, model, messages, tools, stream=False, **kwargs):
        raise NotImplementedError("Avai calls Sarvam asynchronously; use acompletion().")

    async def acompletion(self, model, messages, tools, **kwargs):
        # Checked per call, not at import, so tool-only tests need no key.
        if not self._api_key:
            raise SarvamError("SARVAM_API_KEY is not set. Add it to agents/avai/.env.")

        body = _build_body({"model": model, "messages": messages, "tools": tools, **kwargs})
        content = json.dumps(body, ensure_ascii=False, default=_jsonable).encode()
        http = httpx.AsyncClient(
            timeout=httpx.Timeout(180, connect=15), transport=self._transport
        )
        try:
            response = await self._send(http, content)
            if body.get("stream"):
                return self._chunks(http, response)
            result = ModelResponse(**json.loads(await response.aread()))
        except BaseException:
            await http.aclose()
            raise
        await http.aclose()
        return result

    async def _send(self, http: httpx.AsyncClient, content: bytes) -> httpx.Response:
        for attempt in range(1, _MAX_ATTEMPTS + 1):
            request = http.build_request(
                "POST",
                self._url,
                content=content,
                headers={
                    "api-subscription-key": self._api_key,
                    "content-type": "application/json",
                },
            )
            try:
                response = await http.send(request, stream=True)
            except httpx.HTTPError as exc:
                raise SarvamError(
                    f"Could not reach Sarvam: {type(exc).__name__}: {exc}"
                ) from exc
            if response.status_code == 200:
                return response
            raw = await response.aread()
            if response.status_code not in _RETRY_STATUSES or attempt == _MAX_ATTEMPTS:
                raise _error(response.status_code, raw)
            await asyncio.sleep(attempt)
        raise AssertionError("unreachable")

    async def _chunks(
        self, http: httpx.AsyncClient, response: httpx.Response
    ) -> AsyncIterator[ModelResponseStream]:
        try:
            async for line in response.aiter_lines():
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    return
                chunk = json.loads(data)
                if "error" in chunk:
                    raise SarvamError(f"Sarvam stream failed: {chunk['error']}")
                for choice in chunk.get("choices") or []:
                    for call in (choice.get("delta") or {}).get("tool_calls") or []:
                        # Continuation chunks may omit the type, and ADK
                        # silently drops tool calls that lack it.
                        call["type"] = call.get("type") or "function"
                yield ModelResponseStream(**chunk)
        except httpx.HTTPError as exc:
            raise SarvamError(f"Sarvam stream broke: {type(exc).__name__}: {exc}") from exc
        finally:
            await response.aclose()
            await http.aclose()

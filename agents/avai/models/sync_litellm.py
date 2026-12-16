"""ADK-compatible sync LiteLLM wrapper for Ollama to work around async hang.

Mirrors google.adk.models.lite_llm internals but delegates to sync
litellm.completion() in a thread pool; needed because litellm.acompletion()
hangs in this environment when targeting Ollama endpoints.
"""
import asyncio
from typing import Any, AsyncGenerator, Dict, List, Optional

import litellm
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types as genai_types
from pydantic import Field

# Re-use ADK's private helpers so we don't have to reimplement tool/schema
# translation. These are stable in google-adk==0.1.x.
from google.adk.models.lite_llm import (
    _get_completion_inputs,
    _model_response_to_generate_content_response,
)


class SyncLiteLlm(BaseLlm):
    """LiteLLm via synchronous completion wrapped in a thread pool."""

    api_base: str = Field(default="http://127.0.0.1:11434/v1")
    api_key: str = Field(default="not-needed")

    # Extra kwargs forwarded to litellm.completion (e.g. temperature)
    extra_kwargs: Dict[str, Any] = Field(default_factory=dict)

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        # Convert ADK request to LiteLLM inputs using the same helpers
        messages, tools, response_format, generation_params = (
            _get_completion_inputs(llm_request)
        )

        kwargs: Dict[str, Any] = {
            "model": llm_request.model or self.model,
            "messages": messages,
            "api_base": self.api_base,
            "api_key": self.api_key,
            "stream": False,
        }
        if tools:
            kwargs["tools"] = tools
        if response_format:
            kwargs["response_format"] = response_format
        if generation_params:
            kwargs.update(generation_params)
        kwargs.update(self.extra_kwargs)

        loop = asyncio.get_event_loop()
        resp = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: litellm.completion(**kwargs)),
            timeout=120,
        )

        # Convert LiteLLM response back to ADK LlmResponse
        llm_response = _model_response_to_generate_content_response(resp)
        yield llm_response

"""Run Avvaiyar (avai) against agaram-tamil via Ollama,
using a synchronous LiteLLM wrapper to work around an async hang."""
import os
import asyncio
from typing import AsyncGenerator

os.environ["SANGAM_AGENT_BACKEND"] = "ollama"
os.environ["SANGAM_AGENT_MODEL"] = "agaram-tamil"
os.environ["SANGAM_MODEL_API_BASE"] = "http://127.0.0.1:11434"

import litellm
from litellm import completion
from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types as genai_types
from pydantic import Field

class SyncLiteLlm(BaseLlm):
    """ADK-compatible model that wraps sync litellm.completion in a thread pool."""
    api_base: str = Field(default="http://127.0.0.1:11434/v1")
    api_key: str = Field(default="not-needed")

    async def generate_content_async(
        self, llm_request: LlmRequest, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        # Convert ADK LlmRequest to LiteLLM kwargs
        kwargs = {
            "model": f"openai/{llm_request.model or self.model}",
            "api_base": self.api_base,
            "api_key": self.api_key,
            "messages": [{"role": m.role, "content": m.parts[0].text} for m in llm_request.contents],
            "stream": False,
        }

        loop = asyncio.get_event_loop()
        resp = await asyncio.wait_for(
            loop.run_in_executor(None, lambda: completion(**kwargs)),
            timeout=120,
        )

        choice = resp["choices"][0]
        msg = choice["message"]
        content = genai_types.Content(
            role="model",
            parts=[genai_types.Part(text=msg.get("content", ""))],
        )
        yield LlmResponse(
            content=content,
            # partial=False means final response
            partial=False,
        )


# Patch avai config before importing agents
import avai.config
avai.config.get_model = lambda **kwargs: SyncLiteLlm(
    model="agaram-tamil",
    api_base="http://127.0.0.1:11434/v1",
    api_key="not-needed",
)

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from avai.poets.avvaiyar import avvaiyar_agent

async def main():
    session_service = InMemorySessionService()
    runner = Runner(
        app_name="avai-agaram", agent=avvaiyar_agent, session_service=session_service
    )
    await session_service.create_session(
        app_name="avai-agaram", user_id="user", session_id="s1"
    )

    query = "What tiṇai is kurunthokai_100 in?"
    print(f"[User] {query}\n")
    content = types.Content(role="user", parts=[types.Part(text=query)])

    async for event in runner.run_async(user_id="user", session_id="s1", new_message=content):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    print(f"[Avvaiyar] {part.text}\n")

if __name__ == "__main__":
    asyncio.run(main())

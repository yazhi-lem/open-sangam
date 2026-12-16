"""Minimal test of Avvaiyar with agaram-tamil using SyncLiteLlm."""
import os

os.environ["SANGAM_AGENT_BACKEND"] = "ollama"
os.environ["SANGAM_AGENT_MODEL"] = "agaram-tamil"
os.environ["SANGAM_MODEL_API_BASE"] = "http://127.0.0.1:11434"

import asyncio
import avai.config
import avai.models.sync_litellm as sync_mod
from avai.models.sync_litellm import SyncLiteLlm

# Wrap generate_content_async to add debug prints
orig_gca = SyncLiteLlm.generate_content_async

async def debug_gca(self, llm_request, stream=False):
    print(f"[DEBUG] generate_content_async called, model={llm_request.model}, contents={len(llm_request.contents or [])}", flush=True)
    async for item in orig_gca(self, llm_request, stream=stream):
        print("[DEBUG] yielded LlmResponse", flush=True)
        yield item
    print("[DEBUG] generate_content_async done", flush=True)

SyncLiteLlm.generate_content_async = debug_gca

avai.config.get_model = lambda **kwargs: SyncLiteLlm(
    model="openai/agaram-tamil",
    api_base="http://127.0.0.1:11434/v1",
    api_key="not-needed",
)

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from avai.poets.avvaiyar import avvaiyar_agent

async def main():
    print("=== Starting test ===", flush=True)
    ss = InMemorySessionService()
    runner = Runner(app_name="test", agent=avvaiyar_agent, session_service=ss)
    await ss.create_session(app_name="test", user_id="u", session_id="s1")
    content = types.Content(role="user", parts=[types.Part(text="What tiṇai is kurunthokai_100 in?")])
    print("=== Running ===", flush=True)
    async for event in runner.run_async(user_id="u", session_id="s1", new_message=content):
        print("EVENT", flush=True)
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    print(" TEXT:", part.text[:300], flush=True)
                if part.function_call:
                    print(" FUNC_CALL:", part.function_call.name, part.function_call.args, flush=True)
                if part.function_response:
                    print(" FUNC_RESP:", part.function_response.name, flush=True)
    print("=== Done ===", flush=True)

if __name__ == "__main__":
    asyncio.run(main())

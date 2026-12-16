"""Run the Avvaiyar agent against agaram-tamil via Ollama.

Works around a LiteLLM async hang by using a sync completion wrapper.
Usage: cd agents && python run_avai_agaram.py
"""
import os

os.environ["SANGAM_AGENT_BACKEND"] = "ollama"
os.environ["SANGAM_AGENT_MODEL"] = "agaram-tamil"
os.environ["SANGAM_MODEL_API_BASE"] = "http://127.0.0.1:11434"

import asyncio
from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from avai.models.sync_litellm import SyncLiteLlm
from avai.instructions import AVVAIYAR_INSTRUCTION
from avai.tools import (
    analyze_word_etymology,
    get_colophon_metadata,
    get_tinai_context,
    get_verse,
    list_poems,
    query_knowledge_graph,
    retrieve_passages,
    search_verses,
)

avvaiyar_agent = LlmAgent(
    name="avvaiyar",
    model=SyncLiteLlm(
        model="openai/agaram-tamil",
        api_base="http://127.0.0.1:11434/v1",
        api_key="not-needed",
    ),
    description="ஔவையார் (Avvaiyar) — சங்கப் பாடல்கள், புலவர்கள், திணைகள் பற்றிய வினாக்களுக்குப் பாடல் அடையாள எண்களுடன் சான்றளித்துப் பதிலளிக்கும் வினா-விடை வல்லுநர்.",
    instruction=AVVAIYAR_INSTRUCTION,
    tools=[
        get_verse,
        retrieve_passages,
        search_verses,
        list_poems,
        query_knowledge_graph,
        get_tinai_context,
        analyze_word_etymology,
        get_colophon_metadata,
    ],
)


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

    async for event in runner.run_async(
        user_id="user", session_id="s1", new_message=content
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    print(f"[Avvaiyar] {part.text}\n")
                if part.function_call:
                    print(
                        f"[Tool Call] {part.function_call.name} args={part.function_call.args}\n"
                    )
                if part.function_response:
                    print(
                        f"[Tool Response] {part.function_response.name}\n"
                    )


if __name__ == "__main__":
    asyncio.run(main())

"""Debug one-shot run of Avvaiyar with agaram-tamil via ollama."""
import asyncio
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from avai.poets.avvaiyar import avvaiyar_agent

async def main():
    session_service = InMemorySessionService()
    runner = Runner(
        app_name="debug-agaram", agent=avvaiyar_agent, session_service=session_service
    )
    await session_service.create_session(
        app_name="debug-agaram", user_id="debug", session_id="s1"
    )
    content = types.Content(role="user", parts=[types.Part(text="What tiṇai is kurunthokai_100 in?")])
    print("Starting run...")
    try:
        async with asyncio.timeout(45):
            async for event in runner.run_async(
                user_id="debug", session_id="s1", new_message=content
            ):
                print("Event:", event)
                if event.content and event.content.parts:
                    for part in event.content.parts:
                        if part.text:
                            print("  text:", part.text[:200])
                        if part.function_call:
                            print("  function_call:", part.function_call)
                        if part.function_response:
                            print("  function_response:", part.function_response)
    except asyncio.TimeoutError:
        print("TIMED OUT after 45s")
    print("Done.")

if __name__ == "__main__":
    asyncio.run(main())

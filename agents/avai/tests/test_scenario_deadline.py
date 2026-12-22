"""The scenario answer survives a formatter that never finishes."""

import asyncio

from google.adk.agents import LlmAgent
from google.adk.events.event import Event
from google.genai import types

from avai.poets import tholkappiyar


def test_stalled_scenario_json_does_not_lose_the_answer(monkeypatch):
    async def stall(self, ctx):
        await asyncio.sleep(30)
        yield

    class Ctx:
        invocation_id = "i"

        class session:
            events = [
                Event(
                    author="_tholkappiyar_researcher",
                    content=types.Content(role="model", parts=[types.Part(text="திணை குறிஞ்சி")]),
                )
            ]

    monkeypatch.setattr(LlmAgent, "_run_async_impl", stall)
    monkeypatch.setattr(tholkappiyar, "FORMAT_SECONDS", 0.05)

    async def run():
        return [e async for e in tholkappiyar._tholkappiyar_formatter._run_async_impl(Ctx())]

    events = asyncio.run(run())
    assert events[0].content.parts[0].text == "திணை குறிஞ்சி"

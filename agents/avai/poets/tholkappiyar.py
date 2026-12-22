"""தொல்காப்பியர் (Tholkappiyar) — Agam/Puram structure, scenario & prosody specialist."""

import asyncio
import logging
from collections.abc import AsyncGenerator
from typing import Optional

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events.event import Event
from google.genai import types
from pydantic import PrivateAttr

from ..config import get_model
from ..instructions import THOLKAPPIYAR_INSTRUCTION
from ..schemas import Scenario
from ..tools import (
    analyze_tinai_evidence,
    analyze_prosody,
    compare_verses,
    get_colophon_metadata,
    get_tinai_context,
    get_verse,
    search_verses,
)

logger = logging.getLogger(__name__)

# The step normally takes 1-3 seconds. sarvam-105b sometimes never finishes the
# JSON (3 of 6 runs, 23 Dec 2026), and the finished answer was lost with it.
FORMAT_SECONDS = 10.0

_tholkappiyar_researcher = LlmAgent(
    name="_tholkappiyar_researcher",
    model=get_model(),
    description="பாடல்களையும் அகம்/புறம் சூழல்களையும் திரட்டித் தெளிவாகப் பகுக்கும் முகவர்.",
    instruction=THOLKAPPIYAR_INSTRUCTION,
    tools=[
        get_verse,
        search_verses,
        get_tinai_context,
        analyze_prosody,
        get_colophon_metadata,
        analyze_tinai_evidence,
        compare_verses,
    ],
)

_VERSE_TOOLS = {
    "get_verse",
    "search_verses",
    "get_colophon_metadata",
    "analyze_prosody",
    "analyze_tinai_evidence",
    "compare_verses",
}


def _skip_without_verse(callback_context: CallbackContext) -> Optional[types.Content]:
    """Skip the Scenario step when this turn looked at no verse.

    A greeting or a life question has no scenario. Forcing one produced invented
    JSON and calls that ran until they timed out. The researcher's prose is passed
    on, so a poet who called Tholkappiyar as a tool still receives the answer.
    """
    prose = ""
    for event in reversed(callback_context.session.events):
        if event.author == "user":
            break
        if any(call.name in _VERSE_TOOLS for call in event.get_function_calls()):
            return None
        if not prose and event.content and event.content.parts:
            prose = "".join(part.text or "" for part in event.content.parts)
    return types.Content(role="model", parts=[types.Part(text=prose)])


class _BoundedFormatter(LlmAgent):
    """Give up on the Scenario JSON after a deadline; the prose answer stands."""

    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        async def collect() -> list[Event]:
            return [event async for event in super(_BoundedFormatter, self)._run_async_impl(ctx)]

        try:
            events = await asyncio.wait_for(collect(), FORMAT_SECONDS)
        except asyncio.TimeoutError:
            logger.warning("scenario JSON not ready in %ss; keeping the prose", FORMAT_SECONDS)
            events = [Event(author=self.name, invocation_id=ctx.invocation_id, content=_prose(ctx))]
        for event in events:
            yield event


def _prose(ctx: InvocationContext) -> types.Content:
    """The researcher's last answer, for a poet who called Tholkappiyar as a tool."""
    for event in reversed(ctx.session.events):
        if event.author == _tholkappiyar_researcher.name and event.content:
            text = "".join(part.text or "" for part in event.content.parts or [])
            if text.strip():
                return types.Content(role="model", parts=[types.Part(text=text)])
    return types.Content(role="model", parts=[types.Part(text="")])


_tholkappiyar_formatter = _BoundedFormatter(
    name="_tholkappiyar_formatter",
    model=get_model(),
    description="கட்டமைக்கப்பட்ட வடிவத்தில் அகம்/புற சூழலை ஒழுங்குபடுத்தும் முகவர்.",
    instruction="Format the findings into the requested JSON schema. Do not add any conversational text.",
    output_schema=Scenario,
    before_agent_callback=_skip_without_verse,
)


class _ToolExposingSequentialAgent(SequentialAgent):
    """SequentialAgent with an instance-scoped tool list for optional peer wiring."""

    _dummy_tools: list = PrivateAttr(default_factory=list)

    @property
    def tools(self):
        return self._dummy_tools


tholkappiyar_agent = _ToolExposingSequentialAgent(
    name="tholkappiyar",
    description="தொல்காப்பியர் (Tholkappiyar) — அகம்/புறம் சூழல்களைத் தெளிவாகப் பிரித்துப் பார்க்கவும், பாடல் யாப்பு மற்றும் அமைப்பைப் பகுக்கவும் உதவுபவர்.",
    sub_agents=[_tholkappiyar_researcher, _tholkappiyar_formatter],
)

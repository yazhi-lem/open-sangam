"""தொல்காப்பியர் (Tholkappiyar) — Agam/Puram structure, scenario & prosody specialist."""

from typing import Optional

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.agents.callback_context import CallbackContext
from google.genai import types
from pydantic import PrivateAttr

from ..config import get_model
from ..instructions import THOLKAPPIYAR_INSTRUCTION
from ..schemas import Scenario
from ..tools import (
    analyze_prosody,
    get_colophon_metadata,
    get_tinai_context,
    get_verse,
    search_verses,
)

_tholkappiyar_researcher = LlmAgent(
    name="_tholkappiyar_researcher",
    model=get_model(),
    description="பாடல்களையும் அகம்/புறம் சூழல்களையும் திரட்டித் தெளிவாகப் பகுக்கும் முகவர்.",
    instruction=THOLKAPPIYAR_INSTRUCTION,
    tools=[get_verse, search_verses, get_tinai_context, analyze_prosody, get_colophon_metadata],
)

_VERSE_TOOLS = {"get_verse", "search_verses", "get_colophon_metadata", "analyze_prosody"}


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


_tholkappiyar_formatter = LlmAgent(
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

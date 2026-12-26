"""தொல்காப்பியர் (Tholkappiyar) — Agam/Puram structure, scenario & prosody specialist."""

from google.adk.agents import LlmAgent, SequentialAgent
from pydantic import PrivateAttr

from ..config import get_model
from ..instructions import THOLKAPPIYAR_INSTRUCTION, focus_aware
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
    instruction=focus_aware(THOLKAPPIYAR_INSTRUCTION),
    tools=[get_verse, search_verses, get_tinai_context, analyze_prosody, get_colophon_metadata],
)

_tholkappiyar_formatter = LlmAgent(
    name="_tholkappiyar_formatter",
    model=get_model(),
    description="கட்டமைக்கப்பட்ட வடிவத்தில் அகம்/புற சூழலை ஒழுங்குபடுத்தும் முகவர்.",
    instruction="Format the findings into the requested JSON schema. Do not add any conversational text.",
    output_schema=Scenario,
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

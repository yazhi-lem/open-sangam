"""பரணர் (Paranar) — Imagery, storytelling, and scene visualization specialist."""

from collections.abc import AsyncGenerator
import logging

from google.adk.agents import LlmAgent, SequentialAgent
from google.adk.agents.base_agent import BaseAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events.event import Event
from google.genai import types
from pydantic import PrivateAttr

from ..config import get_model
from ..instructions import PARANAR_INSTRUCTION, focus_aware
from ..tools import get_tinai_context, get_verse, list_poems, query_knowledge_graph, search_verses
from ..tools.image import generate_image

logger = logging.getLogger(__name__)

_paranar_researcher = LlmAgent(
    name="_paranar_researcher",
    description="பாடல்களையும் திணைச் சூழல்களையும் திரட்டி விரிவான காட்சி விவரிப்பை உருவாக்கும் முகவர்.",
    instruction=focus_aware(PARANAR_INSTRUCTION),
    model=get_model(),
    tools=[get_verse, search_verses, list_poems, query_knowledge_graph, get_tinai_context],
)


class _DeterministicPainter(BaseAgent):
    name: str = "_paranar_painter"
    description: str = "ஓவியக் கருவியை அழைத்துக் காட்சிச் சித்திரங்களை உருவாக்கும் முகவர்."

    async def _run_async_impl(
        self, ctx: InvocationContext
    ) -> AsyncGenerator[Event, None]:
        researcher_text = ""
        for event in reversed(ctx.session.events):
            if event.author == "_paranar_researcher" and event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        researcher_text += part.text
                break

        if not researcher_text:
            researcher_text = "அமைதியான குறிஞ்சி மலைக்காட்சி, மெல்லிய அருவி, குளிர்ந்த மாலைப்பொழுது"

        try:
            image_result = generate_image(prompt=researcher_text, aspect_ratio="1:1")
            if image_result.image_data_uri:
                result_text = (
                    "இதோ, இந்த உணர்வையும் காட்சியையும் மனக்கண் முன் கொண்டுவரும் சித்திரம்:\n\n"
                    f"![Generated Image]({image_result.image_data_uri})\n\n"
                    "*செயற்கை நுண்ணறிவு கற்பனையாக உருவாக்கிய காட்சி — வரலாற்றுப் பதிவு அல்ல.*"
                )
            else:
                result_text = (
                    "இப்போதைக்கு ஓவியம் வரையும் வசதி இணைக்கப்படல, ஆனா உங்களுக்காக அந்தக் காட்சியை எழுத்தில் கொண்டுவந்திருக்கேன்:\n\n"
                    f"> {researcher_text}\n\n"
                    "*குறிப்பு: படம் உருவாக்க SANGAM_IMAGE_BACKEND அமைப்பை இயக்கலாம்.*"
                )
            content = types.Content(
                parts=[types.Part.from_text(text=result_text)],
                role="model",
            )
        except Exception as exc:
            logger.exception("paranar painter failed: %s", exc)
            content = types.Content(
                parts=[types.Part.from_text(text="இப்போதைக்குப் படம் உருவாக்குறதுல சின்னத் தடங்கல் இருக்கு. கொஞ்ச நேரம் கழிச்சு முயற்சி பண்ணலாம்.")],
                role="model",
            )

        yield Event(author=self.name, content=content)

    @property
    def tools(self):
        return [generate_image]


_paranar_painter = _DeterministicPainter()


class _ToolExposingSequentialAgent(SequentialAgent):
    """SequentialAgent with an instance-scoped tool list for optional peer wiring."""

    _dummy_tools: list = PrivateAttr(default_factory=list)

    @property
    def tools(self):
        return self._dummy_tools


paranar_agent = _ToolExposingSequentialAgent(
    name="paranar",
    description="பரணர் (Paranar) — கதைகள், இயற்கைக் காட்சிகள் மற்றும் பாடல்களின் காட்சிச் சித்திரங்களை இதமான தூய பேச்சுத் தமிழில் உருவாக்குபவர்.",
    sub_agents=[_paranar_researcher, _paranar_painter],
)

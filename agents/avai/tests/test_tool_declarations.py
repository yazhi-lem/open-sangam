"""Every tool on every agent must turn into an ADK function declaration.

ADK builds these declarations when a run starts, so a signature it can't parse
(e.g. a PEP 604 `str | None` under google-adk 1.18) fails every request with a
502 before the model is called — and no other test exercises that path.
"""

import pytest
from google.adk.tools import _automatic_function_calling_util as afc
from google.adk.utils.variant_utils import GoogleLLMVariant

from avai.api.app import _PULAVAR_AGENTS
from avai.tools import get_collection_profile, list_poets


def _all_function_tools():
    seen = {}
    stack = list(_PULAVAR_AGENTS.values())
    while stack:
        agent = stack.pop()
        for tool in getattr(agent, "tools", None) or []:
            if callable(tool) and not hasattr(tool, "process_llm_request"):
                seen[tool.__name__] = tool
        stack.extend(getattr(agent, "sub_agents", None) or [])
    return sorted(seen.items())


TOOLS = _all_function_tools()

# Tools that are exported but not yet bound to an agent. They are not covered by
# the agent sweep above, so a signature ADK cannot parse would only surface as a
# 502 once someone wires them in. Listed explicitly so the coverage cannot drift.
UNBOUND_TOOLS = [
    ("get_collection_profile", get_collection_profile),
    ("list_poets", list_poets),
]

ALL_TOOLS = TOOLS + UNBOUND_TOOLS


def test_agents_expose_tools():
    assert len(TOOLS) >= 5


def test_unbound_tools_are_exported_and_unique():
    names = [name for name, _ in ALL_TOOLS]
    assert len(names) == len(set(names)), "a tool is declared twice"
    assert {"get_collection_profile", "list_poets"} <= set(names)


@pytest.mark.parametrize("variant", [GoogleLLMVariant.GEMINI_API, GoogleLLMVariant.VERTEX_AI])
@pytest.mark.parametrize("name,func", ALL_TOOLS, ids=[n for n, _ in ALL_TOOLS])
def test_tool_declaration_builds(name, func, variant):
    decl = afc.build_function_declaration(func=func, variant=variant)
    assert decl.name == name

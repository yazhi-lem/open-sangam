"""Swarm wiring for the Sangam Avai peer mesh.

This module initializes the poet agents and connects them together for ADK agent transfer.
"""

from .poets.nakkirar import nakkirar_agent
from .poets.avvaiyar import avvaiyar_agent
from .poets.kapilar import kapilar_agent
from .poets.tholkappiyar import tholkappiyar_agent
from .poets.paranar import paranar_agent
from .routing import route_to_pulavar
from google.adk.tools.agent_tool import AgentTool



poets = [nakkirar_agent, avvaiyar_agent, kapilar_agent, tholkappiyar_agent, paranar_agent]

def wire_mesh():
    """Connects all agents together to allow mid-conversation handoffs."""
    for poet in poets:
        for peer in poets:
            if poet.name != peer.name:
                # Wrap peer agent in AgentTool to allow agent transfer
                agent_tool = AgentTool(agent=peer)
                # Check if it's already added by name to avoid duplicates
                # AgentTool has a .name attribute, whereas regular functions have .__name__
                existing_tool_names = [getattr(t, 'name', getattr(t, '__name__', '')) for t in poet.tools]
                
                if agent_tool.name not in existing_tool_names:
                    poet.tools.append(agent_tool)

wire_mesh()

# Nakkirar is the convener and default entry point
root_agent = nakkirar_agent

_AGENTS_BY_ID = {agent.name: agent for agent in poets}


def select_agent(message: str):
    """Deterministic entry point for the ADK door.

    Routes a message to one pulavar using the same table as ``POST /avai/ask``
    (``avai.routing``), so the two doors cannot disagree. Unknown intents fall
    back to the convener, Nakkirar.
    """
    return _AGENTS_BY_ID.get(route_to_pulavar(message), nakkirar_agent)

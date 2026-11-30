"""Swarm wiring for the Sangam Avai council.

Default topology is hub-and-spoke: நக்கீரர் (Nakkirar) is the convener and holds
a handoff tool for every specialist; specialists do not hand off to each other.
The full peer mesh is kept as an opt-in for demos via ``wire_mesh()``.

The mesh is selected at process start with ``SANGAM_AVAI_TOPOLOGY=mesh``; it is
never a per-request routing outcome. ``active_topology()`` reports what is wired.

Both doors share one router: ``select_agent`` and ``POST /avai/ask`` both use
``avai.routing`` so the ADK door and the REST door cannot disagree.
"""

import os

from google.adk.tools.agent_tool import AgentTool

from .poets.avvaiyar import avvaiyar_agent
from .poets.kapilar import kapilar_agent
from .poets.nakkirar import nakkirar_agent
from .poets.paranar import paranar_agent
from .poets.tholkappiyar import tholkappiyar_agent
from .routing import route_to_pulavar

poets = [nakkirar_agent, avvaiyar_agent, kapilar_agent, tholkappiyar_agent, paranar_agent]

# Nakkirar is the convener and default entry point.
root_agent = nakkirar_agent


def _existing_tool_names(agent) -> set[str]:
    return {
        getattr(tool, "name", None) or getattr(tool, "__name__", "")
        for tool in agent.tools
    }


def _add_peer_tool(agent, peer) -> None:
    """Give ``agent`` a handoff tool for ``peer`` unless it already has one."""
    tool = AgentTool(agent=peer)
    if tool.name not in _existing_tool_names(agent):
        agent.tools.append(tool)


def wire_hub() -> None:
    """Hub-and-spoke: the convener reaches every specialist, and only the convener.

    Specialists answer the task they are handed and return to the caller; they do
    not reach each other. This keeps the 5x4 mesh down to 4 handoff tools and
    removes the loops a full mesh allows. Idempotent.
    """
    for peer in poets:
        if peer.name != root_agent.name:
            _add_peer_tool(root_agent, peer)


def wire_mesh() -> None:
    """Full peer mesh — opt-in for demos, not the default topology.

    Every poet gets a handoff tool for every other poet. Idempotent, so calling
    it after ``wire_hub()`` only adds the missing specialist-to-specialist edges.
    """
    for poet in poets:
        for peer in poets:
            if poet.name != peer.name:
                _add_peer_tool(poet, peer)


# Topology is a process-start decision, not a per-request one. Anything other
# than "mesh" keeps the hub-and-spoke default.
_TOPOLOGY = os.getenv("SANGAM_AVAI_TOPOLOGY", "hub").strip().lower()


def active_topology() -> str:
    """Return the topology actually wired in this process."""
    return "peer_mesh" if _TOPOLOGY == "mesh" else "hub_and_spoke"


if _TOPOLOGY == "mesh":
    wire_mesh()
else:
    wire_hub()

_AGENTS_BY_ID = {agent.name: agent for agent in poets}


def select_agent(message: str):
    """Deterministic entry point for the ADK door.

    Routes a message with the same table as ``POST /avai/ask`` and returns the
    matching specialist. Unknown intents fall back to the convener.
    """
    return _AGENTS_BY_ID.get(route_to_pulavar(message), root_agent)

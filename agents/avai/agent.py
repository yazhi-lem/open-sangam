"""Root agent for `adk run` / `adk web` — நக்கீரர் (Nakkirar) as entry point.

This exposes the hub-and-spoke council (via swarm.py): நக்கீரர் is the convener
and holds a handoff tool for every specialist.
"""

from .swarm import root_agent

__all__ = ["root_agent"]

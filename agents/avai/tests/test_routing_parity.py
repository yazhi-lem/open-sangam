"""Parity between the REST door and the ADK door.

Both doors must pick the same pulavar for the same message. These tests fail if
`avai.routing` is ever bypassed by `api/app.py` or `swarm.py`.
"""

import pytest

from .. import routing
from ..api.app import classify_message as rest_classify_message
from ..swarm import select_agent
from .test_routing import ROUTING_CASES


def test_rest_door_reuses_router():
    """api/app.py must not carry its own copy of the classifier."""
    assert rest_classify_message is routing.classify_message


@pytest.mark.parametrize("message, expected_workflow, expected_pulavar", ROUTING_CASES)
def test_adk_door_matches_rest_door(message, expected_workflow, expected_pulavar):
    """The ADK door must route exactly as the REST contract says it will."""
    workflow, _ = routing.classify_message(message)
    assert workflow == expected_workflow, (message, workflow)
    assert select_agent(message).name == expected_pulavar, (message, expected_pulavar)


def test_router_never_returns_the_mesh():
    """`swarm` is an explicit opt-in, not a routing outcome."""
    assert "swarm" not in set(routing.WORKFLOW_TO_PULAVAR.values())


def test_unknown_intent_falls_back_to_convener():
    assert routing.route_to_pulavar("xyz random unrecognized query 12345") == "nakkirar"

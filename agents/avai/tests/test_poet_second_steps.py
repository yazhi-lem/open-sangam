"""Paranar's painter and Tholkappiyar's formatter must not spoil the answer."""

from types import SimpleNamespace

from google.adk.events import Event
from google.genai import types

from avai.poets.tholkappiyar import _skip_without_verse


def _event(author, *parts):
    return Event(author=author, content=types.Content(parts=list(parts)))


def _context(*events):
    return SimpleNamespace(session=SimpleNamespace(events=list(events)))


def test_life_question_skips_the_scenario_step_and_keeps_the_prose():
    ctx = _context(_event("user", types.Part(text="?")), _event("r", types.Part(text="விடை")))
    assert _skip_without_verse(ctx).parts[0].text == "விடை"


def test_verse_question_still_builds_a_scenario():
    call = types.Part(function_call=types.FunctionCall(name="get_verse", args={}))
    ctx = _context(_event("user", types.Part(text="?")), _event("r", call), _event("r", types.Part(text="விடை")))
    assert _skip_without_verse(ctx) is None


def test_verse_from_an_earlier_turn_does_not_count():
    call = types.Part(function_call=types.FunctionCall(name="get_verse", args={}))
    ctx = _context(_event("r", call), _event("user", types.Part(text="?")), _event("r", types.Part(text="விடை")))
    assert _skip_without_verse(ctx) is not None

"""Avai answers grow the overlay graph and never touch the curated one."""

import hashlib

import pytest

from avai.store import interaction_graph as overlay
from avai.tools import graph

CITATION = {"verse_id": "kurunthokai_040", "poem": "kurunthokai", "tinai": "kurinji"}


def _edges(rel):
    return {(e["source"], e["target"]) for e in overlay.snapshot()["edges"] if e["rel"] == rel}


def test_cited_verse_is_linked_to_the_emotion_in_its_lines():
    # Its last line begins "அன்புடை நெஞ்சம்"; the lookup is on attested forms.
    assert overlay.life_nodes("காதல் யானை") and overlay.life_nodes("கணினி") == []
    overlay.record_interaction("kapilar", [CITATION])
    assert ("agent:kapilar", "verse:kurunthokai_040") in _edges("DISCUSSED")


def test_every_link_ends_at_a_curated_node():
    curated = {n["id"] for n in graph.graph_lists()[0]}
    overlay.record_interaction("kapilar", [{"verse_id": "ainkurunooru_195"}])
    targets = {target for _, target in _edges("MENTIONS")}
    assert "entity:emotion-kātal" in targets
    assert targets <= curated


def test_repeat_citation_does_not_inflate_verse_facts():
    for _ in range(3):
        overlay.record_interaction("kapilar", [{"verse_id": "ainkurunooru_195"}])
    assert {e["weight"] for e in overlay.snapshot()["edges"] if e["rel"] == "MENTIONS"} == {1}


def test_unknown_verse_adds_no_node():
    overlay.record_interaction("kapilar", [{"verse_id": "kurunthokai_9999"}])
    assert not [n for n in overlay.snapshot()["nodes"] if n["type"] == "verse"]


def test_curated_sangam_world_file_is_untouched():
    before = hashlib.sha256(graph.GRAPH_FILE.read_bytes()).hexdigest()
    overlay.record_interaction("kapilar", [CITATION])
    assert hashlib.sha256(graph.GRAPH_FILE.read_bytes()).hexdigest() == before


@pytest.mark.parametrize("value", ["off", "0", "false"])
def test_evaluation_traffic_can_be_kept_out(monkeypatch, value):
    monkeypatch.setenv("AVAI_GRAPH", value)
    overlay.record_interaction("kapilar", [CITATION])
    assert overlay.snapshot()["edges"] == []

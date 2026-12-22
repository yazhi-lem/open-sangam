"""சுவடி leaves hold only corpus text and wait for a person before publishing."""

import re

import pytest

from knowledge import suvadi

STARTER = suvadi.load(suvadi.STARTERS)["starters"][0]


def reply(**changes):
    return {
        "response_text": "உங்கள் கேள்வி: எப்படி?\n\nகாதல் பற்றிய விடை [ainkurunooru_195].",
        "question_ta": "எப்படி?",
        "citations": [{"verse_id": "ainkurunooru_195"}],
        **changes,
    }


def test_thirty_starters_on_life_and_emotion():
    starters = suvadi.load(suvadi.STARTERS)["starters"]
    nodes = suvadi.curated_nodes()
    assert len({s["id"] for s in starters}) == 30
    assert {s["theme"] for s in starters} == {"life", "emotion"}
    for s in starters:
        assert set(s["graphNodes"]) <= nodes, s["id"]
        assert not re.search(r"[A-Za-zஜஶஷஸஹ]", s["questionTa"]), s["id"]
        if s["today"]:
            assert s["today"]["sourceUrl"].startswith("https://") and s["today"]["date"]


def test_leaf_takes_verse_text_from_the_corpus():
    leaf = suvadi.make_leaf(STARTER, reply())
    assert "கடல்கெழு கொண்கன் காதல் மடமகள்" in leaf["verses"][0]["lines"]
    assert "entity:emotion-kātal" in leaf["graphNodes"]
    assert leaf["status"] == "draft" and "உங்கள் கேள்வி" not in leaf["answerTa"]


@pytest.mark.parametrize(
    "changes",
    [
        {"citations": []},
        {"citations": [{"verse_id": "kurunthokai_9999"}]},
        {"is_abstained": True},
        {"response_text": "உங்கள் கேள்வி: எப்படி?\n\nThis is English."},
    ],
)
def test_unusable_answers_are_refused(changes):
    with pytest.raises(ValueError):
        suvadi.make_leaf(STARTER, reply(**changes))


def test_changed_verse_line_is_caught():
    leaf = suvadi.make_leaf(STARTER, reply())
    leaf["verses"][0]["lines"][0] = "புனைந்த வரி"
    assert suvadi.leaf_problems(leaf)


def test_unreviewed_leaf_cannot_become_an_article():
    leaf = suvadi.make_leaf(STARTER, reply())
    with pytest.raises(SystemExit):
        suvadi.preread_text(leaf, "2026-12-25")
    leaf.update(status="reviewed", reviewedBy="மதிப்பாய்வாளர்")
    assert "reviewed: false" in suvadi.preread_text(leaf, "2026-12-25")


def test_stored_leaves_and_frontend_copy_are_valid():
    assert suvadi.check() == 0

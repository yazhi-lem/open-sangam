"""Track C data contract: ஐந்திணை முப்பொருள்.

The supplied source is a secondary Tamil blog page, transcribed with its URL and
a section-level quote; per-value quotes and the Tolkappiyam citation are pending
#155. These tests lock the shape and ensure a cited answer gets the three
elements attached before the பொருள் gate runs.
"""

import pytest

from avai.output_contract import finalize_text
from avai.tools.tinai import get_tinai_context

TINAIS = ["kurinji", "mullai", "marutam", "neytal", "palai"]

KARU_CATEGORIES = [
    "deity",
    "people",
    "food",
    "village",
    "water",
    "tree",
    "flower",
    "bird",
    "animal",
    "drum",
    "yazh",
    "pan",
    "work",
]


def _sources(section: dict) -> list[dict]:
    return section.get("sources") or []


@pytest.mark.parametrize("tinai", TINAIS)
def test_every_tinai_has_the_three_elements(tinai):
    context = get_tinai_context(tinai)
    assert "error" not in context

    mudhal = context["mudhalporul"]
    assert mudhal["nilam"].strip()
    assert mudhal["perumpozhudhu"]
    assert mudhal["sirupozhudhu"]
    assert _sources(mudhal)

    uripporul = context["uripporul"]
    assert uripporul["ta"].strip()
    assert _sources(uripporul)

    karu = context["karupporul"]
    for category in KARU_CATEGORIES:
        assert karu[category], (tinai, category)
    assert _sources(karu)


@pytest.mark.parametrize("tinai", TINAIS)
def test_every_source_is_attributed(tinai):
    context = get_tinai_context(tinai)
    for section in ("mudhalporul", "karupporul", "uripporul"):
        for source in _sources(context[section]):
            assert source["source_id"]
            assert source["url"].startswith("https://arangameena.blogspot.com/")
            assert source["quote"].strip()
            assert source["retrieved"]
            assert source["transcription_checked"] is True
            assert source["source_reviewed"] is False, (
                "flip source_reviewed only after the Tolkappiyam citation and "
                "native review in #155 land"
            )


def test_cited_answer_gets_mupporul_attached():
    result = finalize_text(
        "kurunthokai_100 குறிஞ்சி திணையைச் சேர்ந்தது.",
        user_query="What tiṇai is kurunthokai_100?",
    )

    assert result.answer.is_abstained is False
    assert result.answer.mupporul is not None
    assert result.answer.mupporul.mudhalporul.nilam
    assert result.answer.mupporul.uripporul.ta
    assert result.harness.porul.passed is True
    assert result.harness.overall is True

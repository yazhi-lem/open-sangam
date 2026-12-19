"""Track C data contract: ஐந்திணை முப்பொருள்.

Each tiṇai carries two kinds of source: a secondary Tamil blog page (the value
lists, transcribed with its URL and quote) and Tolkappiyam sutras quoted line by
line from a named transcription. Which value is covered by which source, and
which values are still gaps, is enforced by
``backend/python/tests/test_mupporul_citations.py``; these tests lock the shape
and ensure a cited answer gets the three elements attached before the பொருள்
gate runs.

Nothing here is marked reviewed: the native Tamil sign-off in #155 has not
happened, and ``agents/avai/tests/test_mupporul_sources.py`` keeps it that way.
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
            assert source["url"].startswith("https://"), source["source_id"]
            assert source["quote"].strip(), source["source_id"]
            assert source["retrieved"], source["source_id"]
            assert source["transcription_checked"] is True
            assert source["quote_scope"] in {"value", "sutra", "section"}, source["source_id"]
            # A reviewed source must show the evidence. This used to assert
            # `is False`, i.e. the test failed the day a reviewer signed a value
            # — a check blocking the sign-off it exists to protect (#214). The
            # schema refuses a bare `true`, and this names what is missing.
            if source["source_reviewed"]:
                assert source.get("reviewed_by"), (
                    f"{source['source_id']}: reviewed with no reviewer "
                    "(see docs/avai/mupporul-review-packet.md)"
                )
                assert source.get("reviewed_on"), f"{source['source_id']}: reviewed with no date"
                assert source.get("edition") or source.get("sutra"), (
                    f"{source['source_id']}: reviewed with no edition or sutra"
                )


@pytest.mark.parametrize("tinai", TINAIS)
def test_the_secondary_blog_and_a_primary_text_are_both_attributed(tinai):
    """The value lists come from the blog; the sutra lines from Tolkappiyam."""
    context = get_tinai_context(tinai)
    for section in ("mudhalporul", "karupporul", "uripporul"):
        sources = _sources(context[section])
        types = {source.get("source_type") for source in sources}
        assert "secondary_blog" in types, (tinai, section)
        assert "primary_text_transcription" in types, (tinai, section)
        for source in sources:
            if source.get("source_type") == "primary_text_transcription":
                assert source.get("sutra"), (tinai, section)
                assert source.get("edition"), (tinai, section)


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

"""A model's slightly wrong tool arguments must not end the answer."""

import pytest

from avai import tools
from avai.instructions import CREATIVE_RULE, HARM_RULE
from avai import instructions


@pytest.mark.parametrize("limit", [None, "5", 5.0, "", [5]])
@pytest.mark.parametrize(
    "name, first",
    [("search_verses", "மலை"), ("find_parallel_verses", "kurunthokai_040"), ("retrieve_passages", "மலை")],
)
def test_odd_limits_still_return_results(name, first, limit):
    assert getattr(tools, name)(first, limit=limit)


def test_listed_and_numeric_ids_do_not_crash():
    assert tools.get_verse(["kurunthokai_040"])["id"] == "kurunthokai_040"
    assert "error" in tools.get_verse(40)
    assert "error" in tools.get_verse(None)
    assert "error" not in tools.get_tinai_context(["kurinji"])


@pytest.mark.parametrize("name", ["குறிஞ்சி", "முல்லை", "மருதம்", "நெய்தல்", "பாலை"])
def test_tamil_landscape_name_filters_search(name):
    assert tools.search_verses("ன்", tinai=name)


def test_error_inside_a_tool_is_not_hidden():
    from avai.tools.tolerant import tolerant

    def broken(query: str) -> str:
        raise TypeError("real bug")

    with pytest.raises(TypeError, match="real bug"):
        tolerant(broken)("x")


@pytest.mark.parametrize("poet", ["NAKKIRAR", "AVVAIYAR", "KAPILAR", "THOLKAPPIYAR", "PARANAR"])
def test_every_poet_carries_the_harm_and_creative_rules(poet):
    text = getattr(instructions, f"{poet}_INSTRUCTION")
    assert HARM_RULE in text and CREATIVE_RULE in text

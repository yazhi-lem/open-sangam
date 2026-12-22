"""Research tools: real verses in, checkable evidence out, honest silence otherwise."""

import pytest

from avai import tools


def test_quotation_is_found_whatever_its_spacing():
    result = tools.check_quotation("யாயும் ஞாயும்  யார்ஆகியரோ!")
    assert (result["status"], result["verses"][0]["verse_id"]) == ("exact", "kurunthokai_040")


def test_misquoted_line_returns_the_stored_one():
    result = tools.check_quotation("செம்புலப் பெயல்நீர் போலே")
    assert result["status"] == "close"
    assert result["verses"][0]["stored_line"] == "செம்புலப் பெயல் நீர் போல,"


def test_invented_line_is_not_attributed_to_anyone():
    result = tools.check_quotation("நான் உன்னை விரும்புகிறேன் அன்பே")
    assert result["status"] == "not_found" and "verses" not in result


def test_unrecorded_poet_is_reported_not_guessed():
    result = tools.check_quotation("யாதும் ஊரே யாவரும் கேளிர்")
    assert result["verses"][0]["poet"] == "பதிவு இல்லை"


def test_similes_show_their_subject_and_marker():
    result = tools.find_similes("மயில்", limit=3)
    assert len(result["similes"]) == 3 < result["count"]
    assert all("மயில்" in s["text"] and s["marker"] in s["text"] for s in result["similes"])


def test_word_count_does_not_split_an_akshara():
    # மான் (deer) is not in பெருமான் (lord), and பால (பால்) is not in பாலை.
    assert tools.trace_word("பால")["verses"] < tools.trace_word("பால, பாலை")["verses"]
    traced = tools.trace_word("அரிசி")
    assert traced["verses"] == sum(g["verses"] for g in traced["groups"]) > 10


def test_poet_profile_keeps_similar_names_apart():
    profile = tools.get_poet_profile("கபிலர்")
    assert "தொல்கபிலர்" in profile["similar_names"]
    assert sum(profile["works"].values()) == profile["verses"]


def test_tinai_evidence_and_comparison():
    evidence = tools.analyze_tinai_evidence("kurunthokai_003")
    assert (evidence["tinai"], evidence["supporting"]) == ("kurinji", ["குறிஞ்சி"])
    assert evidence["karupporul_found"][0]["line"] == 3
    assert tools.compare_verses("kurunthokai_003", "kurunthokai_040")["same_tinai"]
    assert "error" in tools.compare_verses("kurunthokai_003", "kurunthokai_9999")


@pytest.mark.parametrize("feeling", ["தனிமை", "Loneliness"])
def test_feeling_finds_sangam_verses_only(feeling):
    result = tools.find_by_feeling(feeling)
    assert result["feeling"] == "தனிமை" and len(result["verses"]) == 5
    assert {v["group"] for v in result["verses"]} <= {"எட்டுத்தொகை", "பத்துப்பாட்டு"}


def test_dossier_spreads_across_works_and_names_its_gaps():
    dossier = tools.build_research_dossier("உணவு அரிசி விருந்து")
    assert len(dossier["works_covered"]) >= 4
    ids = {e["verse_id"] for e in dossier["evidence"]}
    assert set(dossier["gaps"]["urai_not_reviewed"]) <= ids
    assert tools.build_research_dossier("கணினிமயம்")["gaps"]["words_never_found"] == ["கணினிமயம்"]


def test_new_writing_check_finds_copying_and_wrong_period():
    bad = tools.check_new_writing("யாயும் ஞாயும் யார் ஆகியரோ?\nவீணை இசைத்தாள் rain")
    assert bad["copied_lines"][0]["verse_id"] == "kurunthokai_040"
    assert (bad["ok"], bad["out_of_period"], bad["latin"]) == (False, ["வீணை"], ["rain"])
    assert tools.check_new_writing("மழை பெய்த மாலையில் அவள் யாழ் மீட்டினாள்")["ok"]


@pytest.mark.parametrize(
    "tool",
    ["check_quotation", "find_similes", "trace_word", "get_poet_profile", "find_by_feeling",
     "build_research_dossier", "check_new_writing", "analyze_tinai_evidence"],
)
def test_empty_or_missing_argument_never_crashes(tool):
    call = getattr(tools, tool)
    assert "error" in call("  ") and "error" in call(None)

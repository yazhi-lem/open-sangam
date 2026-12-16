"""Tests for ai/generate_study_layers.py — pure functions, no network, no writes.

Run from backend/python/:

    pytest tests
"""

import copy

import pytest

from ai import generate_study_layers as studio


def verse(**overrides):
    record = {
        "id": "naladiyar_001",
        "poem": "naladiyar",
        "number": 1,
        "title": "செல்வம் நிலையாமை",
        "sangamTamil": "அறுசுவை யுண்டி அமர்ந்தில்லாள் ஊட்ட\nமறுசிகை நீக்கியுண் டாரும்",
        "urai": None,
        "english": "Who today dine luxuriously tomorrow beg...",
        "lines": [
            {
                "lineNumber": 1,
                "text": "அறுசுவை யுண்டி",
                "words": [
                    {"form": "அறுசுவை", "root": None, "urichol": None, "etymology": None, "gloss": None},
                    {"form": "யுண்டி", "root": None, "urichol": None, "etymology": None, "gloss": None},
                ],
            },
            {
                "lineNumber": 2,
                "text": "மறுசிகை நீக்கி",
                "words": [
                    {"form": "மறுசிகை", "root": None, "urichol": None, "etymology": None, "gloss": None},
                    {"form": "நீக்கி", "root": None, "urichol": None, "etymology": None, "gloss": None},
                ],
            },
        ],
        "culturalNotes": [],
        "verified": False,
    }
    record.update(overrides)
    return record


META = {"provider": "test", "model": "test/model", "promptVersion": studio.PROMPT_VERSION, "runId": "r1"}

PAYLOAD = {
    "urai": "செல்வம் நிலையற்றது என்பதை இப்பாடல் விளக்குகிறது.",
    "yazhi_urai": "செல்வம் எப்போதும் இருக்காது.",
    "transliteration": "aṟucuvai yuṇṭi amarntillāḷ ūṭṭa",
    "poetics": "வெண்பா; நான்கு அடிகள்; மோனை ஒன்று.",
    "notes": [{"title": "அறுசுவை", "category": "உணவு", "description": "ஆறு சுவைகள்."}],
    "words": [
        {"form": "அறுசுவை", "root": "அறு + சுவை", "urichol": "பெயர்ச்சொல்", "etymology": None, "gloss": "ஆறு சுவைகள்"},
        {"form": "யுண்டி", "root": "உண்", "urichol": "வினையெச்சம்", "etymology": None, "gloss": "உண்டு"},
        {"form": "மறுசிகை", "root": "மறு + சிகை", "urichol": "பெயர்ச்சொல்", "etymology": None, "gloss": "மீதமான உணவு"},
        {"form": "நீக்கி", "root": "நீக்கு", "urichol": "வினையெச்சம்", "etymology": None, "gloss": "நீக்கி"},
    ],
}


# --------------------------------------------------------------------------- #
# prompt + parsing
# --------------------------------------------------------------------------- #


def test_build_messages_names_the_verse_and_every_word():
    messages = studio.build_messages(verse())
    assert messages[0]["role"] == "system"
    assert "நாலடியார் பாடல் 1" in messages[-1]["content"]
    for word in ("அறுசுவை", "யுண்டி", "மறுசிகை", "நீக்கி"):
        assert word in messages[-1]["content"]


def test_build_messages_only_asks_for_missing_layers():
    messages = studio.build_messages(verse(), ["urai", "glossary"])
    content = messages[-1]["content"]
    assert "நவீனத் தமிழ் உரை" in content
    assert "சொல்லகராதி" in content
    assert "ஒலிபெயர்ப்பு" not in content.split("சொற்கள்")[0]


def test_parse_response_plain_and_fenced_and_chatty():
    assert studio.parse_response('{"urai": "x"}') == {"urai": "x"}
    assert studio.parse_response('```json\n{"urai": "x"}\n```') == {"urai": "x"}
    assert studio.parse_response('இதோ:\n{"urai": "x"}\nநன்றி') == {"urai": "x"}


def test_parse_response_handles_braces_inside_strings():
    payload = studio.parse_response('{"urai": "செல்வம் {நிலையற்றது}", "n": 1}')
    assert payload["urai"] == "செல்வம் {நிலையற்றது}"


def test_parse_response_rejects_non_json():
    with pytest.raises(ValueError):
        studio.parse_response("மன்னிக்கவும், என்னால் முடியவில்லை.")


# --------------------------------------------------------------------------- #
# missing layers
# --------------------------------------------------------------------------- #


def test_missing_layers_reports_everything_on_a_fresh_record():
    assert set(studio.missing_layers(verse())) == set(studio.ALL_LAYERS)


def test_missing_layers_respects_requested_subset():
    assert studio.missing_layers(verse(), ["urai", "transliteration"]) == ["urai", "transliteration"]


def test_missing_glossary_is_complete_only_when_every_word_has_a_gloss():
    record = verse()
    for line in record["lines"]:
        for word in line["words"]:
            word["gloss"] = "பொருள்"
    assert "glossary" not in studio.missing_layers(record)
    record["lines"][0]["words"][0]["gloss"] = None
    assert "glossary" in studio.missing_layers(record)


def test_partial_notes_and_poetics_count_as_filled():
    record = verse(poetics="வெண்பா", culturalNotes=[{"title": "x", "description": "y"}])
    missing = studio.missing_layers(record)
    assert "poetics" not in missing
    assert "notes" not in missing


# --------------------------------------------------------------------------- #
# merge + preservation
# --------------------------------------------------------------------------- #


def test_merge_fills_all_requested_layers_and_meta():
    record = verse()
    written = studio.merge_layers(record, copy.deepcopy(PAYLOAD), meta=META)

    assert set(written) >= {"urai", "yazhi_urai", "transliteration", "poetics", "culturalNotes", "glossary"}
    assert record["urai"] == PAYLOAD["urai"]
    assert record["uraiMeta"] == META
    assert record["transliterationMeta"] == META
    assert record["poeticsMeta"] == META
    assert record["etymologyMeta"] == META
    assert record["culturalNotes"][0]["title"] == "அறுசுவை"
    assert record["culturalNotes"][0]["sourceVerse"] == "naladiyar_001"

    words = studio.verse_words(record)
    assert [w["gloss"] for w in words] == ["ஆறு சுவைகள்", "உண்டு", "மீதமான உணவு", "நீக்கி"]


def test_merge_never_touches_verified_or_english():
    record = verse(verified=False)
    studio.merge_layers(record, copy.deepcopy(PAYLOAD), meta=META)
    assert record["verified"] is False
    assert record["english"] == verse()["english"]


def test_merge_preserves_existing_urai_without_force():
    record = verse(urai="பழைய உரை")
    studio.merge_layers(record, copy.deepcopy(PAYLOAD), meta=META)
    assert record["urai"] == "பழைய உரை"


def test_merge_overwrites_existing_urai_with_force():
    record = verse(urai="பழைய உரை")
    studio.merge_layers(record, copy.deepcopy(PAYLOAD), meta=META, force=True)
    assert record["urai"] == PAYLOAD["urai"]


def test_merge_only_fills_blank_word_fields_unless_forced():
    record = verse()
    record["lines"][0]["words"][0]["gloss"] = "கைவரை உரை"
    payload = copy.deepcopy(PAYLOAD)
    studio.merge_layers(record, payload, meta=META)
    assert record["lines"][0]["words"][0]["gloss"] == "கைவரை உரை"
    assert record["lines"][0]["words"][1]["gloss"] == "உண்டு"

    studio.merge_layers(record, copy.deepcopy(PAYLOAD), meta=META, force=True)
    assert record["lines"][0]["words"][0]["gloss"] == "ஆறு சுவைகள்"


def test_merge_deduplicates_notes_by_title():
    record = verse(culturalNotes=[{"title": "அறுசுவை", "description": "பழையது"}])
    studio.merge_layers(record, copy.deepcopy(PAYLOAD), meta=META)
    assert len(record["culturalNotes"]) == 1


def test_merge_ignores_words_not_in_the_verse():
    payload = copy.deepcopy(PAYLOAD)
    payload["words"].append({"form": "புதுச்சொல்", "gloss": "கற்பனை"})
    record = verse()
    studio.merge_layers(record, payload, meta=META)
    forms = [w["form"] for w in studio.verse_words(record)]
    assert "புதுச்சொல்" not in forms


def test_merge_skips_layers_not_requested():
    record = verse()
    written = studio.merge_layers(record, copy.deepcopy(PAYLOAD), meta=META, layers=["urai"])
    assert written == ["urai"]
    assert record.get("yazhi_urai") is None
    assert record.get("culturalNotes") == []
    assert all(w["gloss"] is None for w in studio.verse_words(record))


def test_merge_handles_a_notes_dict_and_a_words_dict():
    payload = copy.deepcopy(PAYLOAD)
    payload["notes"] = payload["notes"][0]
    payload["words"] = {w["form"]: w for w in payload["words"]}
    record = verse()
    studio.merge_layers(record, payload, meta=META)
    assert record["culturalNotes"][0]["title"] == "அறுசுவை"
    assert record["lines"][0]["words"][0]["gloss"] == "ஆறு சுவைகள்"


def test_normalize_form_and_punctuation_gloss_matching():
    assert studio.normalize_form(" கூற்று. ") == "கூற்று"
    assert studio.normalize_form("—") == ""
    assert studio.is_word_form("கூற்று.") is True
    assert studio.is_word_form("-") is False

    record = verse()
    record["lines"][1]["words"][1]["form"] = "நீக்கி."
    payload = copy.deepcopy(PAYLOAD)
    payload["words"][-1]["form"] = "நீக்கி"
    studio.merge_layers(record, payload, meta=META)
    assert record["lines"][1]["words"][1]["gloss"] == "நீக்கி"


def test_punctuation_only_tokens_do_not_block_glossary_completeness():
    record = verse()
    record["lines"][1]["words"].append(
        {"form": "-", "root": None, "urichol": None, "etymology": None, "gloss": None}
    )
    for line in record["lines"]:
        for word in line["words"]:
            if studio.is_word_form(word["form"]):
                word["gloss"] = "பொருள்"
    assert "glossary" not in studio.missing_layers(record)


def test_glossary_only_prompt_lists_only_unannotated_words():
    record = verse()
    record["lines"][0]["words"][0]["gloss"] = "ஏற்கனவே உள்ளது"
    messages = studio.build_messages(record, ["glossary"])
    content = messages[-1]["content"]
    word_block = content.split("இதே வரிசையில்")[-1]
    assert "1. யுண்டி" in word_block
    assert "மறுசிகை" in word_block
    assert "அறுசுவை" not in word_block
    assert "ஒலிபெயர்ப்பு" not in content


def test_parse_response_repairs_an_unquoted_string_value():
    broken = '{"words": [{"form": "நோக்கித்", "gloss":ப்பார்த்து"}]}'
    payload = studio.parse_response(broken)
    assert payload["words"][0]["gloss"] == "ப்பார்த்து"


def test_parse_response_repairs_trailing_commas():
    payload = studio.parse_response('{"urai": "உரை", "notes": [1, 2,],}')
    assert payload["urai"] == "உரை"


def test_merge_matches_a_slightly_respelled_sandhi_form():
    record = verse()
    record["lines"][0]["words"][1]["form"] = "உணர்வினால்"
    payload = {"words": [{"form": "உணர்விஎனால்", "root": "உணர்", "gloss": "அறிவினால்"}]}
    studio.merge_layers(record, payload, meta=META, layers=["glossary"])
    assert record["lines"][0]["words"][1]["gloss"] == "அறிவினால்"


def test_merge_does_not_fuzzy_match_a_different_word():
    record = verse()
    payload = {"words": [{"form": "முழுவேறானசொல்", "gloss": "x"}]}
    studio.merge_layers(record, payload, meta=META, layers=["glossary"])
    assert all(w["gloss"] is None for w in studio.verse_words(record))

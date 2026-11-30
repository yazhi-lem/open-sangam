"""Contract tests for the Tamil layer-extraction instructions (no network)."""

import re

import pytest

from avai.extraction_instructions import (
    EXTRACTABLE_LAYERS,
    LAYER_SPECS,
    NON_EXTRACTABLE_LAYERS,
    PROMPT_VERSION,
    build_extraction_prompt,
    get_spec,
    verse_lines,
)

TAMIL_RE = re.compile(r"[\u0B80-\u0BFF]")

VERSE = {
    "id": "innanarpathu_001",
    "poem": "inna-narpathu",
    "number": 1,
    "tinai": "unknown",
    "sangamTamil": "பந்தமில் லாத மனையின் வனப்பின்னா",
    "lines": [{"lineNumber": 1, "text": "பந்தமில் லாத மனையின் வனப்பின்னா"}],
}


def test_every_extractable_layer_has_a_tamil_instruction():
    assert EXTRACTABLE_LAYERS == ("urai", "english", "glossary", "notes", "poetics")
    for layer_id, spec in LAYER_SPECS.items():
        assert spec.id == layer_id
        assert TAMIL_RE.search(spec.instruction), layer_id
        assert spec.output_keys, layer_id
        assert spec.tamil_name, layer_id


def test_source_and_tinai_layers_are_not_extractable():
    assert set(NON_EXTRACTABLE_LAYERS) == {"original", "context"}
    assert not set(NON_EXTRACTABLE_LAYERS) & set(LAYER_SPECS)
    for layer_id in NON_EXTRACTABLE_LAYERS:
        with pytest.raises(KeyError):
            get_spec(layer_id)


def test_unknown_layer_is_rejected():
    with pytest.raises(KeyError):
        get_spec("transliteration")
    with pytest.raises(KeyError):
        get_spec("voice")


def test_prompt_carries_the_verse_and_the_layer_name():
    system, user = build_extraction_prompt("urai", VERSE)
    assert "EXTRACTION CONTRACT" in system
    assert "உரை" in system
    assert VERSE["lines"][0]["text"] in user
    assert "inna-narpathu" in user
    # The instruction must forbid invention, not merely ask for quality.
    assert "ஊகித்துச் சேர்க்கக் கூடாது" in system
    assert '{"abstain": true' in system


def test_each_layer_asks_for_its_own_output_shape():
    expected = {
        "urai": '{"urai"',
        "english": '{"english"',
        "glossary": '{"words"',
        "notes": '{"culturalNotes"',
        "poetics": '{"poetics"',
    }
    for layer_id, shape in expected.items():
        system, _ = build_extraction_prompt(layer_id, VERSE)
        assert shape in system, layer_id


def test_verse_without_source_text_is_rejected():
    with pytest.raises(ValueError):
        build_extraction_prompt("urai", {"id": "x", "lines": [], "sangamTamil": ""})


def test_lines_prefer_the_structured_field():
    assert verse_lines(VERSE) == ["பந்தமில் லாத மனையின் வனப்பின்னா"]
    assert verse_lines({"sangamTamil": "ஒரு வரி"}) == ["ஒரு வரி"]


def test_prompt_version_is_pinned():
    assert PROMPT_VERSION.count(".") == 1


def test_edition_note_is_opt_in_and_explains_the_source_convention():
    plain_system, _ = build_extraction_prompt("urai", VERSE)
    noted_system, _ = build_extraction_prompt("urai", VERSE, edition_note=True)
    assert "SOURCE EDITION NOTE" not in plain_system
    assert "SOURCE EDITION NOTE" in noted_system
    # It must name the actual defect the corpus carries, not a generic warning.
    assert "வனப்பின்னா" in noted_system
    assert '"abstain": true' in noted_system
    assert len(noted_system) > len(plain_system)

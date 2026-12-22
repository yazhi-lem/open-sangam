"""What a reader sees when one turn produces several text events."""

from avai.output_contract import reader_text


def test_scenario_json_is_not_shown_to_the_reader():
    parts = [("_tholkappiyar_researcher", "வணக்கம்"), ("_tholkappiyar_formatter", '{"tinai": "x"}')]
    assert reader_text(parts) == "வணக்கம்"


def test_json_survives_when_it_is_the_only_output():
    assert reader_text([("_tholkappiyar_formatter", "{}")]) == "{}"


def test_text_quoted_in_full_later_appears_once():
    parts = [("_paranar_researcher", "மலைக் காட்சி"), ("_paranar_painter", "குறிப்பு:\n> மலைக் காட்சி")]
    assert reader_text(parts) == "குறிப்பு:\n> மலைக் காட்சி"


def test_distinct_texts_keep_their_order():
    assert reader_text([("kapilar", "ஒன்று "), ("kapilar", "இரண்டு")]) == "ஒன்று இரண்டு"

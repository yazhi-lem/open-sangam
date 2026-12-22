"""Every answer is in Tamil and opens with the question in Tamil."""

import pytest

from avai import instructions
from avai.output_contract import finalize_text, question_in_tamil, reader_text


@pytest.mark.parametrize("poet", ["NAKKIRAR", "AVVAIYAR", "KAPILAR", "THOLKAPPIYAR", "PARANAR"])
def test_every_poet_carries_the_rule(poet):
    assert instructions.TAMIL_QUESTION_RULE in getattr(instructions, f"{poet}_INSTRUCTION")


@pytest.mark.parametrize(
    "text",
    ["உங்கள் கேள்வி: தனிமை என்றால் என்ன?\n\nவிடை", "**உங்கள் கேள்வி:** தனிமை என்றால் என்ன?\nவிடை"],
)
def test_question_line_is_read(text):
    assert question_in_tamil(text) == "தனிமை என்றால் என்ன?"


@pytest.mark.parametrize("text", ["", "வணக்கம்", "உங்கள் கேள்வி: What is loneliness?\n\nவிடை"])
def test_missing_or_untranslated_question_is_none(text):
    assert question_in_tamil(text) is None


def test_question_line_survives_validation():
    text = "உங்கள் கேள்வி: தனிமையை எப்படித் தாங்குவது?\n\nமெதுவாப் பேசலாம், சொல்லுங்க."
    assert question_in_tamil(finalize_text(text).response_text) == "தனிமையை எப்படித் தாங்குவது?"


def test_narration_before_a_tool_call_is_dropped():
    parts = [
        ("kapilar", "உங்கள் கேள்வி: How?\n\nஒரு நிமிடம்."),
        ("kapilar", "உங்கள் கேள்வி: எப்படி?\n\nவிடை"),
    ]
    assert reader_text(parts) == "உங்கள் கேள்வி: எப்படி?\n\nவிடை"

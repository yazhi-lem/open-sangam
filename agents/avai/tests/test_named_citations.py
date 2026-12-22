"""Poems an answer names, in words or with a mistyped id, become verified links."""

from avai import tools
from avai.citation_validator import PulavarCitationValidator


def test_poems_named_in_words_get_verified_links():
    text = (
        "குறுந்தொகை 40-ஆம் பாடலும் நற்றிணை 265-ஆம் பாடலும் இதைச் சொல்கின்றன. "
        "அகநானூற்றில் 101 தடவை யானை வருகிறது. குறுந்தொகை 9999-ஆம் பாடல் இல்லை."
    )
    answer = PulavarCitationValidator()._validate_lenient(text)
    assert [c.source_id for c in answer.citations] == ["kurunthokai_040", "natrinai_265"]
    assert answer.answer_text == text


def test_id_typed_with_a_space_is_mended_only_when_it_exists():
    answer = PulavarCitationValidator()._validate_lenient(
        "[ain kurunooru_291] (ainkurunooru_291) மயில் ஆடும். [ain kurunooru_9999] இல்லை."
    )
    assert [c.source_id for c in answer.citations] == ["ainkurunooru_291"]
    assert "[ainkurunooru_291]" in answer.answer_text


def test_search_results_carry_the_tamil_work_name():
    result = tools.search_verses("மயில்", poem="ainkurunooru", limit=1)[0]
    assert result["poem_ta"] == "ஐங்குறுநூறு"


def test_two_spellings_of_one_id_are_one_link():
    answer = PulavarCitationValidator()._validate_lenient("kurunthokai_40, kurunthokai_040")
    assert [c.source_id for c in answer.citations] == ["kurunthokai_040"]

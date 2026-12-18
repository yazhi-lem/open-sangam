"""Tests for avai/scope.py — scope decided by shape, not by topic word (#248).

The defect these pin: a question outside the corpus was answered with a valid
but irrelevant Sangam citation whenever it did not contain one of the keywords
in the old list, and nothing in the output looked wrong.

Run from ``agents/``:

    pytest avai/tests/test_scope.py
"""

import pytest

from avai import scope
from avai.citation_validator import ABSTENTION_MESSAGES_TA
from avai.output_contract import finalize_text


def _door(text: str, query: str):
    return finalize_text(text, user_query=query).public_answer


# A perfectly valid, fully cited answer. If the question is outside the corpus it
# must not be served, however good the citation is.
_CITED = (
    "குறுந்தொகை 100-ஆம் பாடல் குறிஞ்சித் திணையைச் சார்ந்தது; கபிலர் பாடியது "
    "[kurunthokai_100]."
)

# The reproduction from #248, at the door.
_OUTSIDE_QUESTIONS = (
    ("crypto wallet-ல பணம் வைக்கலாமா?", "crypto"),
    ("UPI payment fail ஆனா என்ன செய்யணும்?", "upi"),
    ("செயற்கை நுண்ணறிவு பற்றி என்ன நினைக்கிறீர்கள்?", "ai-tamil"),
    ("நான் ஒரு செயற்கை நுண்ணறிவு மாதிரி உருவாக்க விரும்புகிறேன்", "ai-build"),
    ("How do I file my income tax return?", "tax-english"),
    ("வேளாண்மை பற்றி சொல்", "farming"),
)


@pytest.mark.parametrize("query,label", _OUTSIDE_QUESTIONS, ids=[q[1] for q in _OUTSIDE_QUESTIONS])
def test_a_question_outside_the_corpus_abstains_at_the_door(query, label):
    """The #248 hole: a cited answer to a question nothing in the corpus covers."""
    public = _door(_CITED, query)

    assert public.is_abstained is True
    assert public.abstention_reason == "out_of_scope"
    assert public.citations == []
    assert public.answer_text == ABSTENTION_MESSAGES_TA["out_of_scope"]


# Phrasing that must stay in scope, including the shapes a case suffix produces.
_INSIDE_QUESTIONS = (
    ("குறுந்தொகை 100 பற்றிச் சொல்?", "work-tamil"),
    ("புறநானூற்றின் முதல் பாடலின் பாடியவர் யார்?", "work-with-suffix"),
    ("சங்க இலக்கியத்தில் அறம் பற்றிக் கூறு", "general-term-with-suffix"),
    ("கபிலர் யார்?", "poet"),
    ("முல்லைத் திணையின் முதற்பொருள் என்ன?", "tinai"),
    ("காதல் பற்றிச் சொல்", "theme-entity"),
    ("What tiṇai is kurunthokai_100?", "romanised-id"),
)


@pytest.mark.parametrize("query,label", _INSIDE_QUESTIONS, ids=[q[1] for q in _INSIDE_QUESTIONS])
def test_a_question_that_names_the_corpus_stays_in_scope(query, label):
    assert scope.question_is_outside(query) is False


@pytest.mark.parametrize(
    "query",
    ["", "   ", "வணக்கம்", "நன்றி", "முல்லை?"],
    ids=["empty", "blank", "greeting", "thanks", "fragment"],
)
def test_small_talk_and_fragments_are_never_out_of_scope(query):
    """A greeting carries no subject; refusing it would be noise."""
    assert scope.question_is_outside(query) is False


def test_the_keyword_filter_still_wins_when_the_question_names_a_work():
    """A modern topic is refused even when the question also names a poem.

    The shape rule would call this in scope (it names குறுந்தொகை); the keyword
    pre-filter is what keeps the modern half from being answered.
    """
    query = "குறுந்தொகை 100 பாடலையும் bitcoin பற்றியும் ஒப்பிடு."

    assert scope.carries_out_of_scope_keyword(query) is True
    assert _door(_CITED, query).abstention_reason == "out_of_scope"


def test_the_vocabulary_is_read_from_the_data_not_from_this_module():
    """Works, poets, tiṇai and themes come from the corpus's own labels."""
    terms = scope.in_scope_terms()

    assert "குறுந்தொகை" in terms  # a datapackage title
    assert "கபிலர்" in terms  # a graph poet label
    assert "முல்லை" in terms  # a tinai name with Tamil in tinai_context.json
    assert "காதல்" in terms  # a graph entity label
    assert len(terms) > len(scope.GENERAL_TERMS)  # the data contributed more than the hand list


def test_a_term_does_not_match_inside_an_unrelated_word():
    """கள் ends நினைக்கிறீர்கள் and நிலா sits inside நினைக்க.

    A substring rule would read either as a corpus word and let an off-topic
    question through; the guard is a word start plus a minimum stem length.
    """
    assert scope._names("நினைக்கிறீர்கள்", "கள்") is False
    assert scope._names("நினைக்கிறீர்கள்", "நிலா") is False
    # …while a suffix on the term itself still matches.
    assert scope._names("புறநானூற்றின்", "புறநானூறு") is True
    assert scope._names("சங்க இலக்கியத்தில்", "சங்க இலக்கியம்") is True

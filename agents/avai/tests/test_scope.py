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
# The review of #250 found two systematic escapes: a hand term matching as a
# prefix of a longer word, and the character floor skipping short questions.
_PREFIX_ESCAPES = (
    ("தமிழ்நாட்டில் தேர்தல் எப்போது?", "state-election"),
    ("தமிழ் சினிமாவில் சிறந்த படம் எது?", "cinema"),
    ("பொருளாதாரம் பற்றி சொல்", "economics"),
    ("மொழிபெயர்ப்பு கருவி பற்றி சொல்", "translation-tool"),
)

_SHORT_OUTSIDE = (
    ("UPI என்ன?", "upi"),
    ("டிவி என்ன?", "tv"),
    ("API என்ன?", "api"),
    ("AI?", "ai-terse"),
    ("TV?", "tv-terse"),
    ("டிவி?", "tv-tamil-terse"),
)

# Inflections of hand-list terms: the right boundary has to accept the ending the
# term actually takes, or the review's own regression list reappears.
_INFLECTED = (
    ("பொருளைப் பற்றிச் சொல்", "porul-accusative"),
    ("பாடலைப் பற்றிச் சொல்", "paadal-accusative"),
    ("அறத்தைப் பற்றிச் சொல்", "aram-accusative"),
    ("அகத்தைப் பற்றிச் சொல்", "akam-accusative"),
    ("யாப்பிலக்கணம் என்ன?", "yaappilakkanam"),
    ("பொருளிலக்கணம் பற்றிச் சொல்", "porulilakkanam"),
    ("மொழி பற்றிச் சொல்", "mozhi"),
)

# Collections the corpus's own works belong to: the names arrive from no data
# file, and refusing a question about them served a message that was untrue.
_COLLECTIONS = (
    ("எட்டுத்தொகை என்றால் என்ன?", "eight-anthologies"),
    ("எட்டுத்தொகையில் உள்ள நூல்கள் யாவை?", "eight-anthologies-suffix"),
    ("பத்துப்பாட்டு பற்றிச் சொல்", "ten-idylls"),
)

_INSIDE_QUESTIONS = (
    ("குறுந்தொகை 100 பற்றிச் சொல்?", "work-tamil"),
    ("புறநானூற்றின் முதல் பாடலின் பாடியவர் யார்?", "work-with-suffix"),
    ("சங்க இலக்கியத்தில் அறம் பற்றிக் கூறு", "general-term-with-suffix"),
    ("கபிலர் யார்?", "poet"),
    ("முல்லைத் திணையின் முதற்பொருள் என்ன?", "tinai"),
    ("காதல் பற்றிச் சொல்", "theme-entity"),
    ("What tiṇai is kurunthokai_100?", "romanised-id"),
)


@pytest.mark.parametrize("query,label", _PREFIX_ESCAPES, ids=[q[1] for q in _PREFIX_ESCAPES])
def test_a_general_term_does_not_make_a_longer_word_in_scope(query, label):
    """தமிழ் matched தமிழ்நாட்டில், பொருள் matched பொருளாதாரம், மொழி matched மொழிபெயர்ப்பு.

    The hand list is matched with a right boundary now, so a container word can
    no longer carry a current-affairs question into scope.
    """
    public = _door(_CITED, query)

    assert public.is_abstained is True
    assert public.abstention_reason == "out_of_scope"
    assert public.citations == []


@pytest.mark.parametrize("query,label", _SHORT_OUTSIDE, ids=[q[1] for q in _SHORT_OUTSIDE])
def test_a_short_out_of_scope_question_is_judged_rather_than_skipped(query, label):
    """The character floor once skipped every question under twelve characters.

    The floor still protects a fragment, but the fragments that must stay in
    scope stay in scope by naming something (முல்லை?, கபிலர்?), not by length.
    """
    public = _door(_CITED, query)

    assert public.abstention_reason == "out_of_scope"


@pytest.mark.parametrize("query,label", _COLLECTIONS, ids=[q[1] for q in _COLLECTIONS])
def test_a_collection_name_is_in_scope_even_though_no_data_file_holds_it(query, label):
    """எட்டுத்தொகை and பத்துப்பாட்டு name the collections the works belong to.

    Refusing them served a message calling the question "outside Sangam
    literature", which is simply false.
    """
    assert scope.question_is_outside(query) is False
    assert _door(_CITED, query).abstention_reason != "out_of_scope"


@pytest.mark.parametrize("query,label", _INSIDE_QUESTIONS, ids=[q[1] for q in _INSIDE_QUESTIONS])
def test_a_question_that_names_the_corpus_stays_in_scope(query, label):
    assert scope.question_is_outside(query) is False


@pytest.mark.parametrize("query,label", _INFLECTED, ids=[q[1] for q in _INFLECTED])
def test_an_inflected_hand_term_stays_in_scope(query, label):
    """The boundary accepts the case ending the term takes.

    பொருள் takes ளை, பாடல் takes ை, அறம் takes த்தை - three different shapes, and
    a boundary that only knew whole-word endings refused all three.
    """
    assert scope.question_is_outside(query) is False


@pytest.mark.parametrize(
    "query",
    ["", "   ", "வணக்கம்", "நன்றி", "சரி", "ஆம்", "ok", "yes", "முல்லை?"],
    ids=["empty", "blank", "greeting", "thanks", "agreement", "yes-ta", "ok", "yes-en", "fragment"],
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
    assert "beetle" in terms and "bee" in terms  # `வண்டு · beetle / bee`
    assert len(terms) > len(scope.GENERAL_TERMS)  # the data contributed more than the hand list


def test_a_term_does_not_match_inside_an_unrelated_word():
    """கள் ends நினைக்கிறீர்கள் and நிலா sits inside நினைக்க.

    A substring rule would read either as a corpus word and let an off-topic
    question through; the guard is a word start plus a minimum stem length.
    """
    assert scope._names("நினைக்கிறீர்கள்", "கள்") is False
    assert scope._names("நினைக்கிறீர்கள்", "நிலா") is False
    # …and the hand list needs a right boundary, which a data name does not:
    # "தமிழ்நாட்டில்" is a different word from "தமிழ்", while "தமிழ் பற்றி" is
    # the term itself followed by a suffix or a space.
    assert scope._names_general("தமிழ்நாட்டில் தேர்தல்", "தமிழ்") is False
    assert scope._names_general("பொருளாதாரம்", "பொருள்") is False
    # Asserted through the config, not only the helper: this term is in the list,
    # so the check tracks GENERAL_TERMS rather than a term nobody uses.
    assert scope.question_is_outside("பாடல் பற்றிச் சொல்") is False
    assert scope.question_is_outside("பாடல்களில் அன்பு") is False
    assert scope._names_general("சங்க இலக்கியத்தில் அறம்", "சங்க இலக்கியம்") is True
    # …while a suffix on the term itself still matches.
    assert scope._names("புறநானூற்றின்", "புறநானூறு") is True
    assert scope._names("சங்க இலக்கியத்தில்", "சங்க இலக்கியம்") is True

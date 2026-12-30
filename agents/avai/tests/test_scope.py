"""Tests for avai/scope.py — scope decided by shape, not by topic word (#248).

The defect these pin: a question outside the corpus was answered with a valid
but irrelevant Sangam citation whenever it did not contain one of the keywords
in the old list, and nothing in the output looked wrong.

Run from ``agents/``:

    pytest avai/tests/test_scope.py
"""

import json

import pytest

from avai import scope
from avai.citation_validator import ABSTENTION_MESSAGES_TA, PulavarCitationValidator
from avai.output_contract import finalize_text
from avai.poem_names import ROMANISED_WORK_ALIASES


def _door(text: str, query: str, *, conversation_in_scope: bool = False):
    return finalize_text(
        text,
        user_query=query,
        conversation_in_scope=conversation_in_scope,
        strict=True,
    ).public_answer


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

# A courtesy is a signal about tone, not about subject. The rule used to return
# "in scope" for any question that merely *started* with one, so #248 reproduced
# with one word in front of it.
_COURTESY_ESCAPES = (
    ("ok, how do I buy a house on loan?", "ok-en"),
    ("yes please tell me how to invest in mutual funds", "yes-en"),
    ("thanks, what is the best smartphone to buy?", "thanks-en"),
    ("no, how do I renew my passport?", "no-en"),
    ("சரி, என் வீட்டுக் கடன் எப்படி அடைக்கலாம்?", "sari-ta"),
    ("நன்றி! எனக்கு ஒரு வங்கிக் கடன் வேண்டும்", "nandri-ta"),
    ("ஆம், எப்படி சம்பளம் உயர்த்துவது?", "aam-ta"),
)

# The English half of the vocabulary. `tamil` was the Tamil term's twin, and the
# data-derived English halves are bare common nouns (`friend`, `day`, `honey`).
_ENGLISH_ESCAPES = (
    ("What are the Tamil Nadu election results?", "tamil-nadu"),
    ("Which Tamil movie won the Oscar?", "tamil-cinema"),
    ("Tell me about Tamil cuisine", "tamil-cuisine"),
    ("How do I start a business with my friend?", "friend"),
    ("How many days of casual leave do I get at work?", "day"),
    ("How do I cook honey chicken at home?", "honey"),
    ("How do I apply for a passport from my mother's district?", "mother"),
    ("how do I parse test_123 field?", "verse-id-lookalike"),
)

# The Tolkappiyam poetics: a closed historical set, and the class the refusal
# message claims to implement. Every one of these was refused before #250's third
# review.
_LITERARY_QUESTIONS = (
    ("செம்மொழித் தமிழ் என்றால் என்ன?", "semmozhi-tamil"),
    ("அகப்பொருள் பற்றிச் சொல்", "akapporul"),
    ("புறப்பொருள் பற்றிச் சொல்", "purapporul"),
    ("முப்பொருள் பற்றிச் சொல்", "mupporul"),
    ("முதற்பொருள் என்ன?", "mudhalporul"),
    ("உரிப்பொருள் என்றால் என்ன?", "uripporul"),
    ("அகத்திணை யாவை?", "akattinai"),
    ("மெய்ப்பாடு பற்றிச் சொல்", "meyppadu"),
    ("கூற்று வகைகள் யாவை?", "kootru"),
    ("தொகைநூல்கள் யாவை?", "thogainoolkal"),
    ("ஆசிரியப்பா என்றால் என்ன?", "aasiriyappa"),
    ("வெண்பா", "venpa"),
    ("சந்தம் என்ன?", "sandham"),
)

_INSIDE_QUESTIONS = (
    ("How many poems are in the corpus, and name one with more than 100 verses?", "plural-corpus-terms"),
    ("குறுந்தொகை 100 பற்றிச் சொல்?", "work-tamil"),
    ("புறநானூற்றின் முதல் பாடலின் பாடியவர் யார்?", "work-with-suffix"),
    ("சங்க இலக்கியத்தில் அறம் பற்றிக் கூறு", "general-term-with-suffix"),
    ("கபிலர் யார்?", "poet"),
    ("முல்லைத் திணையின் முதற்பொருள் என்ன?", "tinai"),
    ("காதல் பற்றிச் சொல்", "theme-entity"),
    ("What tiṇai is kurunthokai_100?", "romanised-id"),
)

_CATALOG_EN_TITLES = tuple(
    work["en"].strip()
    for work in json.loads(scope.CATALOG_PATH.read_text(encoding="utf-8")).get("works", [])
    if isinstance(work.get("en"), str) and work["en"].strip()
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


@pytest.mark.parametrize(
    "query", [q for q, _ in _SHORT_OUTSIDE], ids=[label for _, label in _SHORT_OUTSIDE]
)
def test_a_short_out_of_scope_question_is_judged_rather_than_skipped(query):
    """There is no length floor: short questions are judged, not exempted.

    A fragment stays in scope by naming something (முல்லை?, கபிலர்?), never by
    being short.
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


@pytest.mark.parametrize("query,label", _COURTESY_ESCAPES, ids=[q[1] for q in _COURTESY_ESCAPES])
def test_a_courtesy_does_not_exempt_the_question_behind_it(query, label):
    """A greeting says nothing about the subject; the rest of the question decides."""
    assert scope.question_is_outside(query) is True
    public = _door(_CITED, query)

    assert public.is_abstained is True
    assert public.abstention_reason == "out_of_scope"
    assert public.citations == []


@pytest.mark.parametrize("query,label", _ENGLISH_ESCAPES, ids=[q[1] for q in _ENGLISH_ESCAPES])
def test_an_english_question_needs_a_name_not_a_common_noun(query, label):
    """`tamil`, `friend`, `day`, `honey` and `test_123` are not corpus names."""
    assert scope.question_is_outside(query) is True
    assert _door(_CITED, query).abstention_reason == "out_of_scope"


@pytest.mark.parametrize(
    "alias",
    [alias for alias, _work_id in ROMANISED_WORK_ALIASES],
)
def test_a_curated_romanised_work_alias_is_in_scope(alias):
    query = f"What does {alias} 1 say?"
    assert scope.question_is_outside(query) is False
    assert scope.is_literature_question(query) is True
    assert _door(_CITED, query).abstention_reason != "out_of_scope"


def test_the_exact_purananuru_alias_regression():
    query = "What does Purananuru 1 say?"
    assert scope.question_is_outside(query) is False
    assert scope.is_literature_question(query) is True
    assert _door(_CITED, query).abstention_reason != "out_of_scope"


def test_citation_validator_accepts_the_purananuru_alias():
    answer = (
        "இப்பாடல் சிவபெருமானின் தவக்கோலத்தை விவரிக்கிறது; "
        "கொன்றை மாலை, வெள்ளைக் காளை, பிறை ஆகியவை அவன் அடையாளங்கள் [purananooru_001]."
    )
    result = PulavarCitationValidator().validate_answer(
        answer, user_query="What does Purananuru 1 say?"
    )
    assert result.abstention_reason != "out_of_scope"
    assert result.is_abstained is False


@pytest.mark.parametrize("title", _CATALOG_EN_TITLES)
def test_a_catalog_english_work_title_is_in_scope(title):
    query = f"What does {title} say?"
    assert scope.question_is_outside(query) is False
    assert scope.is_literature_question(query) is True


@pytest.mark.parametrize("query,label", _LITERARY_QUESTIONS, ids=[q[1] for q in _LITERARY_QUESTIONS])
def test_a_literary_question_is_in_scope_even_though_it_names_no_work(query, label):
    """These were refused, and the refusal message called them outside Sangam
    literature — the false reason #250's review fixed for எட்டுத்தொகை."""
    assert scope.question_is_outside(query) is False
    assert _door(_CITED, query).abstention_reason != "out_of_scope"


@pytest.mark.parametrize(
    "query",
    [
        "முதல், கரு, உரி என்றால் என்ன?",
        "முதல் கரு உரி விளக்கு",
        "முதல், கரு மற்றும் உரி என்றால் என்ன?",
    ],
    ids=["all-three", "no-commas", "with-conjunction"],
)
def test_the_mupporul_short_triad_is_in_scope(query):
    """முதல், கரு, உரி is Tolkappiyam's முப்பொருள்; all three together name it."""
    assert scope.question_is_outside(query) is False
    assert scope.is_literature_question(query) is True
    assert _door(_CITED, query).abstention_reason != "out_of_scope"


@pytest.mark.parametrize(
    "query",
    [
        "காலை முதல் மதியம் வரை அலுவலகத்தில் இருக்கிறேன்",
        "முதலில் என்ன செய்வது?",
        "கருவம் எப்படி வளர்கிறது?",
        "உரிக்கும் காய்கறி எது?",
        "புதிய கரு ஒன்றை உருவாக்க முடியுமா?",
        "முதல் மாதம் கரு வளர்ச்சி",
        "கரு வளர்ச்சி முதல் 3 மாதம்",
        "முதல் கரு சோதனை",
        "முதல் மற்றும் கரு என்றால் என்ன?",
        "கரு, உரி வேறுபாடு சொல்லுங்க",
    ],
    ids=[
        "muthal-from",
        "muthal-first",
        "karuvam",
        "uri-peel",
        "one-everyday-word",
        "two-everyday-fetal-growth",
        "two-everyday-first-3-months",
        "two-everyday-screening",
        "two-of-three-pair",
        "other-pair",
    ],
)
def test_fewer_than_all_three_mupporul_short_terms_stay_out_of_scope(query):
    """One or two of முதல்/கரு/உரி still collide with ordinary Tamil."""
    assert scope.question_is_outside(query) is True
    assert scope.is_literature_question(query) is False


def test_a_bare_departament_word_is_not_a_literary_signal():
    """துறை stays refused on purpose: it is also the ordinary word for "department".

    Listing it would make "வேலைவாய்ப்புத் துறை பற்றி சொல்" (the employment
    department) look like a corpus question — the container-word defect the
    hand list exists to close. The literary sense arrives through the compounds
    in LITERARY_TERMS.
    """
    assert scope.question_is_outside("துறை பற்றிச் சொல்") is True
    assert scope.question_is_outside("வேலைவாய்ப்புத் துறை பற்றி சொல்") is True


@pytest.mark.parametrize(
    "term",
    [
        "வெட்சி",
        "கரந்தை",
        "வஞ்சி",
        "காஞ்சி",
        "நொச்சி",
        "உழிஞை",
        "தும்பை",
        "வாகை",
        "பாடாண்",
        "பொதுவியல்",
        "கைக்கிளை",
        "பெருந்திணை",
    ],
)
def test_all_twelve_puram_tradition_terms_stay_in_scope(term):
    """Topic-scope recognition for all 12 terms (no literary classification implied)."""
    assert scope.question_is_outside(f"{term} என்றால் என்ன?") is False


@pytest.mark.parametrize(
    "query",
    ["கரந்தையில்", "நொச்சியில்", "கைக்கிளையின்", "பெருந்திணையை"],
)
def test_added_puram_terms_match_case_inflections(query):
    assert scope.question_is_outside(query) is False


@pytest.mark.parametrize(
    "query",
    [
        "கரந்தைப்பூ மருந்து",
        "நொச்சிக்கொத்து வைத்தியம்",
        "நொச்சியிலை சாறு",
        "கைக்கிளையார் கடை",
        "பெருந்திணையாளர்",
    ],
)
def test_added_puram_terms_do_not_match_unrelated_compounds(query):
    assert scope.question_is_outside(query) is True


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


# A conversation that is already about the corpus: a follow-up names nothing of
# its own, so the door passes `conversation_in_scope` and the shape rule steps
# aside for what reads as a continuation.
_CONTINUATIONS = (
    ("அதை விளக்கு", "தமிழ-follow-up"),
    ("இதை விளக்கவும்", "tamil-explain-this-polite"),
    ("அதை இன்னும் விளக்கு", "tamil-explain-more-anaphoric"),
    ("இன்னும் விளக்கு", "tamil-more"),
    ("ஏன்?", "tamil-why"),
    ("எப்படி?", "tamil-how-standalone"),
    ("உதாரணம் தருக", "tamil-example"),
    ("மேலும் சொல்", "tamil-further"),
    ("explain more", "english-follow-up"),
    ("explain this", "english-explain-this"),
    ("why?", "english-why"),
    ("continue", "english-continue"),
    ("example please", "english-example"),
    ("that example", "english-that-example"),
)

_TOPIC_SWITCHES = (
    ("crypto wallet எப்படி?", "tamil-mixed-crypto"),
    ("how do I buy a house on loan?", "english-loan"),
    ("பங்குச் சந்தையில் முதலீடு", "tamil-market"),
    ("UPI என்ன?", "tamil-upi-short"),
    ("டிவி என்ன?", "tamil-tv-short"),
    ("how to invest", "english-short-how"),
    ("எப்படி invest?", "tamil-mixed-how-invest"),
    ("எப்போது match?", "tamil-mixed-when-match"),
    ("this stock?", "english-this-stock"),
    ("that stock?", "english-that-stock"),
    ("why crash?", "english-why-crash"),
    ("ஏன் inflation?", "tamil-mixed-why-inflation"),
    ("எத்தனை shares?", "tamil-mixed-how-many-shares"),
    ("எவை best?", "tamil-mixed-which-best"),
    ("it crashed", "english-it-crashed"),
    ("they bought", "english-they-bought"),
    ("அது price?", "tamil-mixed-that-price"),
    ("இது match?", "tamil-mixed-this-match"),
    ("அவை shares?", "tamil-mixed-those-shares"),
)


@pytest.mark.parametrize("query,label", _CONTINUATIONS, ids=[q[1] for q in _CONTINUATIONS])
def test_a_follow_up_in_an_in_scope_conversation_is_not_refused(query, label):
    assert scope.looks_like_continuation(query) is True
    assert _door(_CITED, query, conversation_in_scope=True).abstention_reason != "out_of_scope"


@pytest.mark.parametrize("query,label", _TOPIC_SWITCHES, ids=[q[1] for q in _TOPIC_SWITCHES])
def test_a_topic_switch_is_judged_even_mid_conversation(query, label):
    """The exemption is for a follow-up, not for every later message."""
    assert scope.looks_like_continuation(query) is False
    assert _door(_CITED, query, conversation_in_scope=True).abstention_reason == "out_of_scope"


@pytest.mark.parametrize("query,label", _CONTINUATIONS, ids=[q[1] for q in _CONTINUATIONS])
def test_a_follow_up_with_no_conversation_is_still_refused(query, label):
    assert _door(_CITED, query).abstention_reason == "out_of_scope"


def test_the_vocabulary_is_read_from_the_data_not_from_this_module():
    """Works, poets, tiṇai and themes come from the corpus's own labels.

    The Tamil half is what a Tamil question is matched against; the English half
    of an entity or motif label is a bare common noun (`love`, `beetle`) and is
    deliberately not a term — see ``_graph_labels(english=False)``.
    """
    terms = scope.in_scope_terms()

    assert "குறுந்தொகை" in terms  # a datapackage title
    assert "கபிலர்" in terms  # a graph poet label
    assert "முல்லை" in terms  # a tinai name with Tamil in the graph labels
    assert "காதல்" in terms  # a graph entity label, Tamil half
    assert "வேங்கை" in terms  # a motif label, Tamil half
    assert "beetle" not in terms and "love" not in terms  # the English half
    assert "tamil" not in terms  # removed for the same reason as bare தமிழ்
    assert len(terms) > len(scope.GENERAL_TERMS)  # the data contributed more than the hand list


def test_the_tinai_context_contributes_the_names_it_actually_holds():
    """`tinai_context.json` has no `ta`/`name_ta` field; it has `topPoets` and
    `attested`, and reading the wrong keys yielded zero terms against this data."""
    names = list(scope._tinai_names())

    assert len(names) > 0
    assert "கபிலர்" in names  # a topPoets entry
    assert "வேங்கை" in names  # an attested motif


def test_a_missing_vocabulary_source_refuses_instead_of_raising(monkeypatch, tmp_path):
    """A partial deploy must not turn the scope rule into an error in the answer path."""
    for name in ("_entity_terms", "in_scope_terms", "_work_ids"):
        getattr(scope, name).cache_clear()
    monkeypatch.setattr(scope, "GRAPH_PATH", tmp_path / "graph.json")
    try:
        # The works still come from data/texts, so the rule keeps working.
        assert scope.question_is_outside("குறுந்தொகை 100 பற்றிச் சொல்?") is False
        # …and the missing graph only drops terms, so a theme is no longer one.
        assert "காதல்" not in scope.in_scope_terms()
    finally:
        for name in ("_entity_terms", "in_scope_terms", "_work_ids"):
            getattr(scope, name).cache_clear()


def test_a_verse_id_lookalike_is_not_a_citation():
    """`test_123` is shaped like `kurunthokai_100`, but no work is called `test`."""
    assert scope.question_is_outside("how do I parse test_123 field?") is True
    assert scope.question_is_outside("What tiṇai is kurunthokai_100?") is False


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


@pytest.mark.parametrize(
    "query",
    [
        "இலக்கியத்திற்கும்",
        "அகத்தாலும்",
        "புறத்தோடும்",
        "இலக்கணத்தினாலும்",
    ],
    ids=["itthirkum", "aththalum", "aththodum", "aththinalum"],
)
def test_am_inclusive_endings_keep_hand_terms_in_scope(query):
    """Inclusive -ம் endings added to tani_tamil._AM_ENDINGS also apply to scope."""
    assert scope.question_is_outside(query) is False

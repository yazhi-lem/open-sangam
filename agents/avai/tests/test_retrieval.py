"""Tests for line-level passage retrieval (tools/retrieval.py).

Pure local: reads the committed corpus, no network, no model calls.
"""

import socket

import pytest

from avai.poem_names import TAMIL_WORK_ALIASES
from avai.tools.retrieval import BM25Index, graphemes, retrieve_passages, tokenize


def test_exact_line_returns_its_source():
    results = retrieve_passages("வல்வில் ஓரி கொல்லி குடவரை", limit=5)
    assert results, "expected at least one passage"
    top = results[0]
    assert top["source_id"] == "kurunthokai_100:5"
    assert top["verse_id"] == "kurunthokai_100"
    assert top["field"] == "sangam"
    assert top["line"] == 5
    assert "ஓரி" in top["text"]


def test_inflected_query_still_finds_line():
    # "கொல்லியின்" is not in the corpus line; the prefix stem must match "கொல்லி".
    results = retrieve_passages("ஓரியின் கொல்லியின் குடவரை", limit=10)
    assert "kurunthokai_100:5" in {r["source_id"] for r in results}


def test_idyll_section_reports_whole_poem_line():
    results = retrieve_passages("வானி யைந்த இரு முந்நீர்ப்", poem="maduraikanchi", limit=3)
    top = results[0]
    assert top["verse_id"] == "maduraikanchi_007"
    assert top["line"] == 1
    assert top["poem_line"] == 75  # section 7 starts at line 75


def test_poem_filter():
    results = retrieve_passages("அருவி", poem="kurunthokai", limit=20)
    assert results
    assert all(r["poem"] == "kurunthokai" for r in results)


def test_every_result_has_provenance():
    for r in retrieve_passages("யானை மலை", limit=20):
        assert r["source_id"].startswith(r["verse_id"] + ":")
        assert r["field"] in {"sangam", "colophon", "urai", "english"}
        assert isinstance(r["draft"], bool)
        assert r["score"] > 0


def test_commentary_is_marked_draft_until_verified():
    results = retrieve_passages("அருவி", limit=50)
    commentary = [r for r in results if r["field"] != "sangam"]
    # No record is scholar-verified yet, so all commentary must be flagged.
    assert all(r["draft"] for r in commentary)


@pytest.mark.parametrize("query", ["", "   ", "!!!"])
def test_empty_or_symbol_query_returns_nothing(query):
    assert retrieve_passages(query) == []


def test_limit_is_clamped():
    assert len(retrieve_passages("அருவி", limit=500)) <= 20
    assert len(retrieve_passages("அருவி", limit=0)) <= 1


def test_ranking_is_deterministic():
    a = [r["source_id"] for r in retrieve_passages("காந்தள் வேலி", limit=10)]
    b = [r["source_id"] for r in retrieve_passages("காந்தள் வேலி", limit=10)]
    assert a == b


def test_retrieval_makes_no_network_calls(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("retrieval must not open network connections")

    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(socket.socket, "connect", refuse)
    assert retrieve_passages("காந்தள்", limit=3)


def test_graphemes_keep_vowel_signs_and_pulli_with_their_letter():
    assert graphemes("கொல்லியின்") == ["கொ", "ல்", "லி", "யி", "ன்"]
    assert graphemes("ஔவை") == ["ஔ", "வை"]


def test_tokenize_adds_grapheme_prefix_stems():
    assert tokenize("கொல்லியின்") == ["கொல்லியின்", "~கொல்", "~கொல்லி"]
    assert tokenize("ஓரி") == ["ஓரி", "~ஓரி"]
    assert tokenize("Kapilar") == ["kapilar", "~ka", "~kap"]


def test_bm25_prefers_rarer_terms():
    passages = [
        {"text": "யானை மலை", "poem": "x"},
        {"text": "யானை", "poem": "x"},
        {"text": "யானை காந்தள்", "poem": "x"},
    ]
    index = BM25Index(passages)
    ranked = index.search("காந்தள் யானை", limit=3)
    assert ranked[0][1] == 2


def test_poet_colophon_line_is_labelled():
    results = retrieve_passages("கபிலர்", poem="kurunthokai", limit=20)
    colophon = [r for r in results if r["source_id"] == "kurunthokai_100:8"]
    assert colophon and colophon[0]["field"] == "colophon"


def test_retrieve_passages_builds_an_adk_function_declaration() -> None:
    # ADK builds tool declarations at run start; an unparseable signature
    # (e.g. a PEP 604 union) fails every request before the model is called.
    from google.adk.tools import _automatic_function_calling_util as afc
    from google.adk.utils.variant_utils import GoogleLLMVariant

    for variant in (GoogleLLMVariant.GEMINI_API, GoogleLLMVariant.VERTEX_AI):
        decl = afc.build_function_declaration(func=retrieve_passages, variant=variant)
        assert decl.name == "retrieve_passages"


# --------------------------------------------------------------------------- #
# Exact poem/verse references must target that verse, not BM25 neighbours.
# --------------------------------------------------------------------------- #

_NAMED_VERSES = [
    ("குறுந்தொகை 100-ஆம் பாடல்", "kurunthokai_100"),
    ("நற்றிணை 1-ஆம் பாடல்", "natrinai_001"),
    ("புறநானூறு 1-ஆம் பாடலைப் பற்றி", "purananooru_001"),
    ("ஐங்குறுநூறு 129-ஆம் பாடல்", "ainkurunooru_129"),
    ("புறநானூறு 267-ஆம் பாடல்", "purananooru_267"),
    ("purananooru_001", "purananooru_001"),
    # an idiomatic Tamil case-marked work name
    ("குறுந்தொகையில் 100-ஆம் பாடல்", "kurunthokai_100"),
    ("புறநானூற்றில் 1-ஆம் பாடல்", "purananooru_001"),
]


@pytest.mark.parametrize(("query", "verse_id"), _NAMED_VERSES)
def test_a_named_verse_is_returned_first(query, verse_id):
    results = retrieve_passages(query, limit=8)
    assert results, query
    assert results[0]["verse_id"] == verse_id
    assert results[0]["exact_match"] is True
    assert results[0]["score"] > 0
    assert results[0]["source_id"].startswith(verse_id + ":")


def test_named_verse_results_stay_on_that_verse():
    results = retrieve_passages("குறுந்தொகை 100-ஆம் பாடல்", limit=8)
    exact = [r for r in results if r["exact_match"]]
    assert exact
    assert {r["verse_id"] for r in exact} == {"kurunthokai_100"}


def test_conflicting_poem_filter_returns_nothing():
    assert retrieve_passages("புறநானூறு 1", poem="kurunthokai") == []


def test_a_nonexistent_verse_number_returns_nothing():
    """A verse-numbered work has a canonical index: an absent verse is absent."""
    assert retrieve_passages("புறநானூறு 9999") == []


def test_named_verse_respects_limit_and_provenance():
    results = retrieve_passages("குறுந்தொகை 100", limit=3)
    assert len(results) == 3
    assert all(r["source_id"].startswith("kurunthokai_100:") for r in results)
    assert all(r["score"] > 0 for r in results)


def test_exact_reference_with_limit_one():
    results = retrieve_passages("குறுந்தொகை 100", limit=1)
    assert [r["source_id"] for r in results] == ["kurunthokai_100:1"]
    assert results[0]["exact_match"] is True


def test_exact_reference_with_limit_two_reserves_the_commentary():
    """limit=2 must keep one source line *and* the urai that explains it."""
    results = retrieve_passages("புறநானூறு 1", limit=2)
    assert [r["source_id"] for r in results] == [
        "purananooru_001:1",
        "purananooru_001:urai",
    ]
    assert all(r["exact_match"] is True for r in results)


def test_exact_reference_ordering_is_fixed():
    """purananooru_001 has 13 source lines then its urai.

    With limit=8 the last slot is reserved for the commentary, so the first
    seven lines are followed by the urai — a fixed order, not merely a stable
    one within one process.
    """
    results = retrieve_passages("புறநானூறு 1", limit=8)
    assert [r["source_id"] for r in results] == [
        *(f"purananooru_001:{line}" for line in range(1, 8)),
        "purananooru_001:urai",
    ]


def test_no_reference_query_keeps_the_bm25_path():
    results = retrieve_passages("அருவி", limit=5)
    assert results
    assert all(r["exact_match"] is False for r in results)


# --------------------------------------------------------------------------- #
# Nine works store record ids with the hyphen removed: the exact branch must
# resolve (work_id, number) through the corpus, never rebuild the id string.
# --------------------------------------------------------------------------- #


def test_hyphen_stripped_work_ids_target_the_actual_record(
    hyphen_stripped_works, work_locators
):
    from avai.tools.corpus import get_verse_by_number

    assert hyphen_stripped_works, "the corpus is expected to have some"
    for work in hyphen_stripped_works:
        numbers = work_locators[work]
        for number in (numbers[0], numbers[len(numbers) // 2], numbers[-1]):
            actual = get_verse_by_number(work, number)["id"]
            results = retrieve_passages(f"{work.replace('-', ' ')} {number}", limit=3)
            assert results, (work, number)
            assert results[0]["verse_id"] == actual
            assert results[0]["exact_match"] is True
            assert results[0]["source_id"].startswith(actual + ":")


# --------------------------------------------------------------------------- #
# Section- and line-numbered works: 13 of the 39 store no verse number, so the
# number is read as a section, or as a line inside a section.
# --------------------------------------------------------------------------- #


def test_a_section_numbered_work_is_retrieved_by_section():
    results = retrieve_passages("மதுரைக்காஞ்சி 5", limit=3)
    assert results[0]["verse_id"] == "maduraikanchi_005"
    assert results[0]["exact_match"] is True
    assert results[0]["source_id"].startswith("maduraikanchi_005:")


def test_a_line_reference_is_retrieved_by_the_record_that_contains_it():
    # Maduraikkanchi has 63 sections; line 100 falls inside section 9.
    results = retrieve_passages("மதுரைக்காஞ்சி 100", limit=2)
    assert results[0]["verse_id"] == "maduraikanchi_009"
    assert results[0]["exact_match"] is True


def test_an_unplaceable_locator_stays_inside_the_named_work():
    """No section or line 9999 exists: BM25 answers, scoped to that one work."""
    results = retrieve_passages("முல்லைப்பாட்டு 9999 மழை", limit=4)
    assert results
    assert {r["poem"] for r in results} == {"mullaippattu"}
    assert all(r["exact_match"] is False for r in results)


def test_an_empty_poem_filter_is_no_filter():
    results = retrieve_passages("குறுந்தொகை 100", poem="", limit=2)
    assert results[0]["verse_id"] == "kurunthokai_100"
    assert [r["source_id"] for r in retrieve_passages("அருவி", poem="", limit=3)] == [
        r["source_id"] for r in retrieve_passages("அருவி", limit=3)
    ]


def test_an_exact_reference_reserves_a_slot_for_its_commentary():
    results = retrieve_passages("புறநானூறு 1", limit=8)

    assert len(results) == 8
    assert any(
        r["field"] == "urai" and r["verse_id"] == "purananooru_001" for r in results
    )
    assert all(r["exact_match"] is True for r in results)


def test_limit_zero_returns_nothing():
    assert retrieve_passages("குறுந்தொகை 100", limit=0) == []
    assert retrieve_passages("அருவி", limit=0) == []

# --------------------------------------------------------------------------- #
# An explicit line reference, for all ten line-bearing works
#
# The number in "முல்லைப்பாட்டு 5-ஆம் வரி" is a *line*, and line 5 lives in a
# different record from section 5 in every one of these works. Reading it as a
# section returned a whole different verse with ``exact_match: True``.
# --------------------------------------------------------------------------- #

_LINE_BEARING_WORKS = (
    "kurinjipattu",
    "maduraikanchi",
    "malaipadukadam",
    "mullaippattu",
    "nedunalvadai",
    "pattinappalai",
    "perumpanatrupadai",
    "porunaratrupadai",
    "sirupanatrupadai",
    "thirumurugatrupadai",
)

_TAMIL_NAMES = {work: tamil for tamil, work in TAMIL_WORK_ALIASES}


def test_the_line_bearing_works_are_the_ten_idylls(line_bearing_works):
    assert line_bearing_works == _LINE_BEARING_WORKS


@pytest.mark.parametrize("work", _LINE_BEARING_WORKS)
def test_a_tamil_line_reference_returns_the_line_record(work, record_covering_line):
    line_five = record_covering_line(work, 5)
    results = retrieve_passages(f"{_TAMIL_NAMES[work]} 5-ஆம் வரி", limit=3)
    assert results, work
    assert results[0]["verse_id"] == line_five["id"]
    assert results[0]["exact_match"] is True
    assert results[0]["source_id"].startswith(line_five["id"] + ":")


@pytest.mark.parametrize("work", _LINE_BEARING_WORKS)
def test_an_english_line_reference_returns_the_line_record(work, record_covering_line):
    line_five = record_covering_line(work, 5)
    for query in (f"{work} 5th line", f"{work} line 5"):
        results = retrieve_passages(query, limit=3)
        assert results, query
        assert results[0]["verse_id"] == line_five["id"], query
        assert results[0]["exact_match"] is True, query


@pytest.mark.parametrize("work", _LINE_BEARING_WORKS)
def test_an_unplaceable_line_never_becomes_an_exact_match(work):
    """No line 9999: BM25 answers, scoped to the work, never exact."""
    results = retrieve_passages(f"{work} 9999th line மழை", limit=4)
    assert results, work
    assert {r["poem"] for r in results} == {work}
    assert all(r["exact_match"] is False for r in results)


def test_a_line_reference_and_a_bare_number_reach_different_records():
    section = retrieve_passages("மதுரைக்காஞ்சி 5", limit=1)[0]
    line = retrieve_passages("மதுரைக்காஞ்சி 5-ஆம் வரி", limit=1)[0]
    assert (section["verse_id"], section["exact_match"]) == ("maduraikanchi_005", True)
    assert (line["verse_id"], line["exact_match"]) == ("maduraikanchi_001", True)


def test_a_line_unit_on_a_verse_numbered_work_is_refused():
    """Kuṟuntokai keeps no line range, so there is nothing to pin as exact."""
    results = retrieve_passages("குறுந்தொகை 100-ஆம் வரி", limit=2)
    assert all(r["exact_match"] is False for r in results)
    assert all(r["poem"] == "kurunthokai" for r in results)


# --------------------------------------------------------------------------- #
# Surrounding punctuation must not block the exact branch
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "query",
    [
        "(குறுந்தொகை 100)",
        '"குறுந்தொகை 100"',
        "‘குறுந்தொகை 100’",
        "  குறுந்தொகை 100  ",
        "குறுந்தொகை 100.",
    ],
)
def test_a_quoted_or_bracketed_reference_still_returns_the_verse(query):
    results = retrieve_passages(query, limit=2)
    assert results, query
    assert results[0]["verse_id"] == "kurunthokai_100"
    assert results[0]["exact_match"] is True
    assert all(r["verse_id"] == "kurunthokai_100" for r in results if r["exact_match"])


@pytest.mark.parametrize(
    "query",
    [
        "குறுந்தொகை 1,000 பாடல்கள்",
        "குறுந்தொகை 2,000 poems",
        "புறநானூறு 400 பாடல்கள்",
    ],
)
def test_a_collection_total_is_never_pinned_as_a_verse(query):
    assert all(r["exact_match"] is False for r in retrieve_passages(query, limit=4))


# --------------------------------------------------------------------------- #
# F-A1/F-A2/F-A3 at the passage surface
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("query", "expected", "section"),
    [
        ("Maduraikanchi 5th Line", "maduraikanchi_001", "maduraikanchi_005"),
        ("MaDuRaIkAnChI 5Th LiNe", "maduraikanchi_001", "maduraikanchi_005"),
        ("Mullaippattu 5TH LINE", "mullaippattu_01", "mullaippattu_05"),
        ("KURINJIPATTU LINE 5", "kurinjipattu_01", "kurinjipattu_05"),
    ],
)
def test_a_capitalised_line_unit_is_retrieved_as_a_line(query, expected, section):
    results = retrieve_passages(query, limit=3)
    assert results, query
    assert results[0]["verse_id"] == expected
    assert results[0]["exact_match"] is True
    assert results[0]["source_id"].startswith(expected + ":")
    # Never the section that shares this work's number (per case, not one constant).
    assert results[0]["verse_id"] != section


@pytest.mark.parametrize(
    "query",
    [
        "Maduraikanchi 5 LINES",
        "Maduraikanchi 5 Lines",
        "புறநானூறு 400 POEMS",
        "புறநானூறு 400 Poems",
        "குறுந்தொகை 1,00,000 பாடல்கள்",
        "குறுந்தொகை 1,00,000 poems",
        "புறநானூறு 4,00 பாடல்கள்",
        "மதுரைக்காஞ்சி 5 வரியான பாடல்",
        "மதுரைக்காஞ்சி 5 அடியான செய்யுள்",
    ],
)
def test_a_count_or_unreadable_line_is_never_an_exact_passage(query):
    assert all(r["exact_match"] is False for r in retrieve_passages(query, limit=4))


def test_a_refused_line_ending_is_not_the_section():
    assert retrieve_passages("மதுரைக்காஞ்சி 5", limit=1)[0]["verse_id"] == (
        "maduraikanchi_005"
    )
    refused = retrieve_passages("மதுரைக்காஞ்சி 5 வரியான பாடல்", limit=4)
    assert all(r["exact_match"] is False for r in refused)
    # Not merely un-flagged: the section record must not be served at all.
    assert "maduraikanchi_005" not in {r["verse_id"] for r in refused}


# --------------------------------------------------------------------------- #
# Wrapper punctuation between the number and its unit/total (passage surface)
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("query", "expected", "section"),
    [
        ("மதுரைக்காஞ்சி 5» வரி", "maduraikanchi_001", "maduraikanchi_005"),
        ("மதுரைக்காஞ்சி 5‹ அடி", "maduraikanchi_001", "maduraikanchi_005"),
        ("Maduraikanchi 5» line", "maduraikanchi_001", "maduraikanchi_005"),
        ("Maduraikanchi 5> LINE", "maduraikanchi_001", "maduraikanchi_005"),
        ("Mullaippattu 5« Line", "mullaippattu_01", "mullaippattu_05"),
    ],
)
def test_wrapper_punctuation_does_not_hide_a_line_unit(query, expected, section):
    results = retrieve_passages(query, limit=2)
    assert results, query
    assert results[0]["verse_id"] == expected
    assert results[0]["exact_match"] is True
    assert results[0]["verse_id"] != section


@pytest.mark.parametrize(
    "query",
    [
        "புறநானூறு 400» பாடல்கள்",
        "புறநானூறு 400> poems",
        "புறநானூறு 400› POEMS",
        "குறுந்தொகை 1,000« பாடல்கள்",
    ],
)
def test_wrapper_punctuation_does_not_hide_a_collection_total(query):
    results = retrieve_passages(query, limit=3)
    assert all(r["exact_match"] is False for r in results)


# --------------------------------------------------------------------------- #
# Id-form references — a stored id names the record exactly
# --------------------------------------------------------------------------- #
def test_a_stored_id_is_an_exact_reference():
    results = retrieve_passages("innanarpathu_005", limit=1)

    assert [r["verse_id"] for r in results] == ["innanarpathu_005"]
    assert results[0]["exact_match"] is True


def test_a_stored_id_respects_the_poem_filter():
    assert retrieve_passages("innanarpathu_005", poem="kurunthokai") == []


def test_a_stored_id_plus_a_different_reference_offers_no_exact_match():
    results = retrieve_passages("innanarpathu_005 and kurunthokai_100", limit=3)

    assert results
    assert not any(r["exact_match"] for r in results)


def test_two_stored_ids_offer_no_exact_match():
    results = retrieve_passages(
        "innanarpathu_005 மற்றும் ainthinaiaimpathu_001", limit=3
    )

    assert not any(r["exact_match"] for r in results)


# --------------------------------------------------------------------------- #
# Issue #319: Unicode NFC normalization, ZWNJ/ZWJ-safe tokenization, and
# trailing divider vs. poet colophon classification.
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("nfc_word", "nfd_word"),
    [
        ("\u0ba4\u0bca\u0b9f\u0bc1", "\u0ba4\u0bc6\u0bbe\u0b9f\u0bc1"),  # தொடு (ொ)
        ("\u0ba4\u0bcb\u0b9f\u0bc1", "\u0ba4\u0bc7\u0bbe\u0b9f\u0bc1"),  # தோடு (ோ)
        ("\u0b95\u0bcc\u0bb0\u0bb5\u0bae\u0bcd", "\u0b95\u0bc6\u0bd7\u0bb0\u0bb5\u0bae\u0bcd"),  # கௌரவம் (ௌ)
        ("\u0b94\u0bb5\u0bc8", "\u0b92\u0bd7\u0bb5\u0bc8"),  # ஔவை (ஔ)
        ("\u0ba4\u0bca\u0b9f\u0bc1", "\u0ba4\u0bc6\u200c\u0bbe\u0b9f\u0bc1"),  # ZWNJ-split தொடு
        ("\u0ba4\u0bca\u0b9f\u0bc1", "\u0ba4\u0bc6\u200d\u0bbe\u0b9f\u0bc1"),  # ZWJ-split தொடு
    ],
)
def test_tokenize_normalizes_tamil_nfc_and_joiners(nfc_word, nfd_word):
    assert tokenize(nfd_word) == tokenize(nfc_word)


@pytest.mark.parametrize(
    ("raw_text", "expected_token"),
    [
        ("திருங்கா ழ\u200cகிலொடு வெள்ளயிர் புகைப்பக்", "ழகிலொடு"),   # nedunalvadai_06:12
        ("தொகுவாய்க் கன்னற் ற\u200cண்ணீ ருண்ணார்", "றண்ணீ"),        # nedunalvadai_06:21
        ("மலியோத\u200cத் தொலிகூடற்", "மலியோதத்"),                    # pattinappalai_06:21
        ("ம\u200cலவ னாட்டியு முரவுத்திரை யுழக்கியும்", "மலவ"),        # pattinappalai_06:24
        ("ம\u200cகலாக் காதலொடு பகல்விளை யாடிப்", "மகலாக்"),          # pattinappalai_06:26
        ("ம\u200dலவ", "மலவ"),                                        # ZWJ variant
    ],
)
def test_tokenize_joins_words_across_zwnj_and_zwj(raw_text, expected_token):
    tokens = tokenize(raw_text)
    assert expected_token in tokens
    assert tokenize(raw_text.replace("\u200c", "").replace("\u200d", "")) == tokens


@pytest.mark.parametrize(
    ("nfc_query", "nfd_query", "poem", "expected_source_id"),
    [
        ("கொட்ப", "\u0b95\u0bc6\u0bbe\u0b9f\u0bcd\u0baa", "maduraikanchi", "maduraikanchi_001:5"),
        ("தொடுப்பின்", "\u0ba4\u0bc6\u0bbe\u0b9f\u0bc1\u0baa\u0bcd\u0baa\u0bbf\u0ba9\u0bcd", "maduraikanchi", "maduraikanchi_001:11"),
        ("அவிரொளி", "\u0b85\u0bb5\u0bbf\u0bb0\u0bc6\u0bbe\u0bb3\u0bbf", "thirumurugatrupadai", "thirumurugatrupadai_01:3"),
        ("கொல்", "\u0b95\u0bc6\u0bbe\u0bb2\u0bcd", "sirupanatrupadai", "sirupanatrupadai_01:4"),
    ],
)
def test_retrieve_passages_matches_nfc_and_nfd_identically(
    nfc_query, nfd_query, poem, expected_source_id
):
    nfc_results = retrieve_passages(nfc_query, poem=poem, limit=10)
    nfd_results = retrieve_passages(nfd_query, poem=poem, limit=10)
    assert nfc_results == nfd_results
    assert expected_source_id in {r["source_id"] for r in nfc_results}


@pytest.mark.parametrize(
    ("query", "poem", "expected_source_id"),
    [
        ("ழகிலொடு", "nedunalvadai", "nedunalvadai_06:12"),
        ("றண்ணீ", "nedunalvadai", "nedunalvadai_06:21"),
        ("மலியோதத்", "pattinappalai", "pattinappalai_06:21"),
        ("மலவ", "pattinappalai", "pattinappalai_06:24"),
        ("மகலாக்", "pattinappalai", "pattinappalai_06:26"),
    ],
)
def test_retrieve_passages_finds_zwnj_words_with_plain_query(
    query, poem, expected_source_id
):
    results = retrieve_passages(query, poem=poem, limit=10)
    assert expected_source_id in {r["source_id"] for r in results}


@pytest.mark.parametrize("source_id", ["kurunthokai_322:8", "kurunthokai_368:9"])
def test_trailing_punctuation_dividers_are_not_labelled_colophon(source_id):
    from avai.tools.retrieval import _default_index

    matches = [p for p in _default_index().passages if p["source_id"] == source_id]
    assert len(matches) == 1
    assert matches[0]["field"] == "sangam"


def test_passages_labels_colophon_before_trailing_blank_line_and_keeps_dividers():
    from avai.tools.retrieval import _passages

    fake_index = {
        "fake_001": {
            "poem": "kurunthokai",
            "lines": [
                {"lineNumber": 1, "text": "செங்களம் படக் கொன்ற"},
                {"lineNumber": 2, "text": "- கபிலர்."},
                {"lineNumber": 3, "text": "   "},
            ],
        },
        "fake_002": {
            "poem": "kurunthokai",
            "lines": [
                {"lineNumber": 1, "text": "செங்களம் படக் கொன்ற"},
                {"lineNumber": 2, "text": "---------"},
            ],
        },
        "fake_003": {
            "poem": "kurunthokai",
            "lines": [
                {"lineNumber": 1, "text": "செங்களம் படக் கொன்ற"},
                {"lineNumber": 2, "text": "- - - - - - -"},
                {"lineNumber": 3, "text": ""},
            ],
        },
    }
    by_id = {p["source_id"]: p["field"] for p in _passages(fake_index)}
    assert by_id["fake_001:1"] == "sangam"
    assert by_id["fake_001:2"] == "colophon"
    assert by_id["fake_002:2"] == "sangam"
    assert by_id["fake_003:2"] == "sangam"


@pytest.mark.parametrize("query", ["\u200c", "\u200d", "\u200c   \u200d"])
def test_retrieve_passages_joiner_only_query_returns_empty(query):
    assert retrieve_passages(query, limit=5) == []


@pytest.mark.parametrize(
    ("query", "expected_verse_id"),
    [
        ("கு\u200cறுந்தொகை 100", "kurunthokai_100"),
        ("மது\u200dரைக்காஞ்சி 5", "maduraikanchi_005"),
        ("kuru\u200cnthokai_100", "kurunthokai_100"),
    ],
)
def test_retrieve_passages_resolves_exact_reference_across_zwnj_and_zwj(
    query, expected_verse_id
):
    results = retrieve_passages(query, limit=2)
    assert results
    assert results[0]["verse_id"] == expected_verse_id
    assert results[0]["exact_match"] is True


def test_bm25_verse_ids_filters_before_ranking_and_preserves_scores():
    passages = [
        {"verse_id": "v1", "poem": "a", "text": "மலை அருவி அருவி அருவி"},
        {"verse_id": "v2", "poem": "a", "text": "மலை அருவி அருவி"},
        {"verse_id": "v3", "poem": "b", "text": "மலை அருவி"},
    ]
    index = BM25Index(passages)
    unfiltered = index.search("மலை அருவி", limit=3)
    assert index.search("மலை அருவி", limit=3, verse_ids=None) == unfiltered
    # v3 ranks last globally (outside limit=1), yet filtering before ranking
    # returns it with its exact global-IDF BM25 score.
    filtered = index.search("மலை அருவி", limit=1, verse_ids={"v3"})
    assert len(filtered) == 1
    assert filtered[0][1] == 2
    global_score_for_v3 = dict((i, s) for s, i in unfiltered)[2]
    assert filtered[0][0] == global_score_for_v3


@pytest.mark.parametrize("empty", [frozenset(), set()])
def test_bm25_empty_verse_ids_returns_nothing(empty):
    passages = [{"verse_id": "v1", "poem": "a", "text": "மலை அருவி"}]
    index = BM25Index(passages)
    assert index.search("மலை", limit=5, verse_ids=empty) == []


def test_bm25_combines_poem_and_verse_ids_filters():
    passages = [
        {"verse_id": "v1", "poem": "a", "text": "மலை அருவி"},
        {"verse_id": "v2", "poem": "b", "text": "மலை அருவி"},
        {"verse_id": "v3", "poem": "a", "text": "மலை அருவி"},
    ]
    index = BM25Index(passages)
    ranked = index.search("மலை", limit=5, poem="a", verse_ids={"v2", "v3"})
    assert [i for _, i in ranked] == [2]
@pytest.mark.parametrize(
    "alias",
    [
        "குறுந்தொகை",      # Tamil display alias
        "Kurunthokai",      # capitalized canonical id
        "kurunthogai",      # romanised alias
        " kurunthokai ",    # whitespace-padded canonical id
    ],
)
def test_retrieve_passages_poem_filter_resolves_work_aliases(alias):
    expected = retrieve_passages("அருவி", poem="kurunthokai", limit=5)
    assert expected
    assert retrieve_passages("அருவி", poem=alias, limit=5) == expected


@pytest.mark.parametrize("alias", ["inna narpathu", "Inna Narpathu", "inna-narpathu"])
def test_retrieve_passages_poem_filter_resolves_spaced_and_hyphenated_ids(alias):
    expected = retrieve_passages("அருவி", poem="inna-narpathu", limit=5)
    assert expected
    assert retrieve_passages("அருவி", poem=alias, limit=5) == expected
    assert all(r["poem"] == "inna-narpathu" for r in expected)


def test_retrieve_passages_exact_reference_with_poem_alias_filter():
    expected = retrieve_passages("குறுந்தொகை 100", poem="kurunthokai", limit=2)
    actual = retrieve_passages("குறுந்தொகை 100", poem="குறுந்தொகை", limit=2)
    assert actual == expected
    assert actual
    assert actual[0]["verse_id"] == "kurunthokai_100"
    assert actual[0]["exact_match"] is True


@pytest.mark.parametrize("unknown", ["not-a-work", "unknown"])
def test_retrieve_passages_unknown_poem_filter_stays_empty(unknown):
    assert retrieve_passages("அருவி", poem=unknown, limit=5) == []


def test_retrieve_passages_ambiguous_poem_filter_stays_unmatched(monkeypatch):
    import avai.tools.retrieval as retrieval

    # An alias the resolver refuses (unknown or ambiguous) must stay a filter
    # that matches nothing, never become an unfiltered search.
    monkeypatch.setattr(retrieval, "resolve_work", lambda value: None)
    assert retrieval.retrieve_passages("அருவி", poem="ambiguous", limit=5) == []
    assert retrieval.retrieve_passages("அருவி", poem="குறுந்தொகை", limit=5) == []


@pytest.mark.parametrize("empty", [None, ""])
def test_retrieve_passages_none_and_empty_poem_filter_mean_no_filter(empty):
    assert retrieve_passages("அருவி", poem=empty, limit=5) == retrieve_passages(
        "அருவி", limit=5
    )

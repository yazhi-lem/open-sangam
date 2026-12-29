from collections import Counter

import pytest

from avai.poem_names import TAMIL_WORK_ALIASES
from avai.tools.corpus import get_verse, get_verse_by_number, list_poems, search_verses


def test_get_verse_known_id():
    verse = get_verse("kurunthokai_100")
    assert verse["poem"] == "kurunthokai"
    assert verse["tinai"] == "kurinji"
    assert "அருவி" in verse["sangamTamil"]


def test_get_verse_unknown_id():
    result = get_verse("not_a_real_id")
    assert "error" in result


def test_search_verses_tamil_text():
    results = search_verses("அருவி")
    assert len(results) > 0
    # search_verses matches across sangamTamil, urai and cultural notes — a hit
    # may come from the urai alone (e.g. several paripadal verses), so assert
    # against the whole searched surface rather than the Tamil text only.
    assert all(
        "அருவி" in f"{v['sangamTamil'] or ''} {v['urai'] or ''}" for v in results
    )


def test_search_verses_tinai_filter():
    results = search_verses("அருவி", tinai="kurinji", limit=50)
    assert len(results) > 0
    assert all(v["tinai"] == "kurinji" for v in results)


@pytest.mark.parametrize(
    "raw_tinai,canonical",
    [
        ("Kurinji", "kurinji"),
        ("  குறிஞ்சி  ", "kurinji"),
        ("kurunji", "kurinji"),
        ("மருதம்", "marutam"),
        ("Marutham", "marutam"),
        ("நெய்தல்", "neytal"),
        ("neythal", "neytal"),
    ],
)
def test_search_verses_tinai_filter_normalizes_input(raw_tinai, canonical):
    expected = search_verses("", tinai=canonical, limit=5)
    actual = search_verses("", tinai=raw_tinai, limit=5)
    assert len(actual) > 0
    assert actual == expected
    assert all(v["tinai"] == canonical for v in actual)


@pytest.mark.parametrize("unsupported", ["puram", "kanchi", "not_a_tinai"])
def test_search_verses_tinai_filter_keeps_unsupported_values_empty(unsupported):
    assert search_verses("அருவி", tinai=unsupported, limit=5) == []


def test_search_verses_tinai_filter_preserves_unknown_and_blank_behavior():
    # Blank/whitespace means "no filter"; "unknown" still matches unrecorded records.
    assert search_verses("அருவி", tinai="   ", limit=2) == search_verses("அருவி", limit=2)
    unknown_hits = search_verses("புறநானூறு 1", tinai="unknown", limit=2)
    assert unknown_hits and unknown_hits[0]["id"] == "purananooru_001"


def test_search_verses_respects_limit():
    results = search_verses("a", limit=3)
    assert len(results) <= 3


def test_list_poems_includes_known_poems():
    poems = {p["poem"] for p in list_poems()}
    assert "kurunthokai" in poems
    assert "akananooru" in poems


# --------------------------------------------------------------------------- #
# Exact poem/verse references must beat the substring path
# --------------------------------------------------------------------------- #


def test_search_verses_exact_reference_is_returned_first():
    results = search_verses("புறநானூறு 1")
    assert results, "expected an exact verse"
    assert results[0]["id"] == "purananooru_001"
    assert results[0]["exact_match"] is True


def test_search_verses_canonical_id_targets_the_verse():
    results = search_verses("purananooru_001")
    assert results[0]["id"] == "purananooru_001"
    assert results[0]["exact_match"] is True


def test_search_verses_exact_reference_respects_poem_filter():
    assert search_verses("புறநானூறு 1", poem="kurunthokai") == []


def test_search_verses_exact_reference_respects_tinai_filter():
    # purananooru_001 records no tiṇai ("unknown"), so a kurinji filter conflicts.
    assert search_verses("புறநானூறு 1", tinai="kurinji") == []


def test_search_verses_exact_reference_respects_limit():
    # purananooru_174's urai mentions "புறநானூறு 1", so this query has both an
    # exact reference and a substring hit: the limit must cap the two together.
    results = search_verses("புறநானூறு 1", limit=2)
    assert len(results) == 2
    assert results[0]["id"] == "purananooru_001"
    assert results[0]["exact_match"] is True
    assert results[1]["exact_match"] is False


def test_search_verses_exact_reference_with_limit_one():
    """limit=1 must return the exact verse alone, not the verse plus a neighbour."""
    results = search_verses("புறநானூறு 1", limit=1)
    assert len(results) == 1
    assert results[0]["id"] == "purananooru_001"
    assert results[0]["exact_match"] is True


def test_search_verses_no_reference_keeps_the_substring_path():
    results = search_verses("அருவி", limit=3)
    assert results
    assert all(v["exact_match"] is False for v in results)


def test_search_verses_nonexistent_verse_returns_nothing():
    assert search_verses("புறநானூறு 9999") == []


def test_search_verses_ignores_an_empty_poem_filter():
    """``poem=""`` is what a model emits for "no filter"; it must not mean "nothing"."""
    assert search_verses("குறுந்தொகை 100", poem="", limit=2)[0]["id"] == "kurunthokai_100"
    assert search_verses("அருவி", poem="", limit=2) == search_verses("அருவி", limit=2)


def test_search_verses_hyphen_stripped_work_ids_target_the_actual_record(
    hyphen_stripped_works, work_locators
):
    from avai.tools.corpus import get_verse_by_number

    assert hyphen_stripped_works, "the corpus is expected to have some"
    for work in hyphen_stripped_works:
        numbers = work_locators[work]
        for number in (numbers[0], numbers[len(numbers) // 2], numbers[-1]):
            actual = get_verse_by_number(work, number)["id"]
            results = search_verses(f"{work.replace('-', ' ')} {number}", limit=2)
            assert results, (work, number)
            assert results[0]["id"] == actual
            assert results[0]["exact_match"] is True


def test_search_verses_limit_zero_returns_nothing():
    assert search_verses("குறுந்தொகை 100", limit=0) == []
    assert search_verses("அருவி", limit=0) == []


# --------------------------------------------------------------------------- #
# Every work locates its records one of three ways: verse number, section
# number, or a line inside a record's span. The resolver has to read all three,
# or a third of the corpus is unreachable by an exact reference.
# --------------------------------------------------------------------------- #


def test_every_canonical_work_has_a_locator_scheme():
    from avai.poem_names import CANONICAL_WORK_IDS
    from avai.tools.corpus import numbering_scheme

    schemes = {work: numbering_scheme(work) for work in CANONICAL_WORK_IDS}
    assert set(schemes) == set(CANONICAL_WORK_IDS)
    assert "none" not in schemes.values(), schemes


def test_locator_schemes_match_the_collection_profile_fields():
    """corpus lookup and the editorial profile must consult the same fields."""
    from avai.tools import collection
    from avai.tools.corpus import _SCHEME_BY_WORK, _LOCATOR_SCHEMES

    corpus_fields = {field for _, fields in _LOCATOR_SCHEMES for field in fields}
    profile_fields = {
        field for _, fields in collection._NUMBERING_SCHEMES for field in fields
    }
    assert corpus_fields == profile_fields
    assert set(_SCHEME_BY_WORK) == set(collection._RECORDS_BY_WORK)


# --------------------------------------------------------------------------- #
# The locator index has to be countable, not merely set-comparable.
#
# Comparing sets of keys (the earlier guard) cannot see a duplicate: two records
# claiming (verse, work, 1) collapse to one key and the set still matches. These
# guards count records, and a controlled in-memory duplicate proves they fail.
# --------------------------------------------------------------------------- #

_LOCATOR_FIELDS = (("verse", "number"), ("section", "sectionNumber"))


def _eligible_locator_records(corpus_index) -> list[tuple[str, str, int]]:
    """``(scheme, work, number)`` for every record that stores that locator."""
    return [
        (scheme, verse["poem"], verse[field])
        for scheme, field in _LOCATOR_FIELDS
        for verse in corpus_index.values()
        if isinstance(verse.get(field), int)
        and not isinstance(verse.get(field), bool)
    ]


def _count_guard_failures(by_locator, eligible: list[tuple[str, str, int]]) -> list[str]:
    """The counting rule the real corpus must satisfy, reused by the simulation.

    ``len(set(eligible)) != len(eligible)`` is the clause a dictionary cannot
    satisfy on its own: two eligible records claiming the same key collapse to one
    entry, so the index can only equal the record count when the eligible keys are
    unique. (An earlier version compared the key count with ``len(by_locator)``,
    which is true for every dict and therefore asserted nothing.)
    """
    failures = []
    if len(by_locator) != len(eligible):
        failures.append(f"{len(by_locator)} indexed locator records for {len(eligible)} eligible")
    if len(set(eligible)) != len(eligible):
        failures.append("two eligible records claim the same locator key")
    if set(by_locator) != set(eligible):
        failures.append("the indexed keys are not the eligible locators")
    return failures


def test_every_eligible_locator_record_is_indexed_exactly_once(corpus_index):
    from avai.tools.corpus import _BY_LOCATOR

    eligible = _eligible_locator_records(corpus_index)
    # Every record of the corpus carries exactly one locator field, so the
    # eligible count is the corpus count; a record that lost its locator would
    # show up here rather than vanish from the index.
    assert len(eligible) == len(corpus_index)
    # Unique eligible keys == eligible records: the count guard below is only
    # meaningful because this holds, and it is asserted here, not assumed.
    assert len(set(eligible)) == len(eligible)
    assert _count_guard_failures(_BY_LOCATOR, eligible) == []


def test_the_corpus_has_no_duplicate_locator_keys(corpus_index):
    """A duplicate key would silently hide the second record; report, do not hide."""
    from avai.tools.corpus import _LOCATOR_CONFLICTS

    counts = Counter(_eligible_locator_records(corpus_index))
    assert [key for key, count in counts.items() if count > 1] == []
    assert _LOCATOR_CONFLICTS == {}


def _fake_record(verse_id: str, **fields) -> dict:
    return {"id": verse_id, **fields}


def test_a_duplicate_verse_number_is_detected_and_both_records_are_reported():
    from avai.tools.corpus import _build_locators

    records = {
        "fake-work": [
            _fake_record("fakework_001", poem="fake-work", number=1),
            _fake_record("fakework_002", poem="fake-work", number=1),
        ]
    }
    by_locator, _, _, conflicts = _build_locators(records)

    # One key, but two claimants: the index keeps the first deterministically...
    assert len(by_locator) == 1
    assert by_locator[("verse", "fake-work", 1)]["id"] == "fakework_001"
    # ...and the clash is reported instead of being hidden by setdefault.
    assert conflicts == {
        ("verse", "fake-work", 1): ("fakework_001", "fakework_002")
    }
    # The counting guard the real corpus must pass fails on this input.
    assert _count_guard_failures(by_locator, [("verse", "fake-work", 1)] * 2)


def test_a_duplicate_section_number_is_detected():
    from avai.tools.corpus import _build_locators

    records = {
        "fake-idyll": [
            _fake_record("fakeidyll_01", poem="fake-idyll", sectionNumber=1),
            _fake_record("fakeidyll_02", poem="fake-idyll", sectionNumber=1),
        ]
    }
    by_locator, _, _, conflicts = _build_locators(records)

    assert by_locator[("section", "fake-idyll", 1)]["id"] == "fakeidyll_01"
    assert conflicts == {
        ("section", "fake-idyll", 1): ("fakeidyll_01", "fakeidyll_02")
    }
    assert _count_guard_failures(by_locator, [("section", "fake-idyll", 1)] * 2)


def test_overlapping_line_spans_are_detected():
    """Two records covering the same line is a duplicate locator too."""
    from avai.tools.corpus import _build_locators

    records = {
        "fake-idyll": [
            _fake_record(
                "fakeidyll_01", poem="fake-idyll", sectionNumber=1, lineStart=1, lineEnd=5
            ),
            _fake_record(
                "fakeidyll_02", poem="fake-idyll", sectionNumber=2, lineStart=5, lineEnd=9
            ),
        ]
    }
    _, _, _, conflicts = _build_locators(records)
    assert conflicts == {
        ("line_range", "fake-idyll", 5): ("fakeidyll_01", "fakeidyll_02")
    }


def test_distinct_locator_keys_are_not_reported_as_conflicts():
    """The detection must be specific, not just "two records in one work"."""
    from avai.tools.corpus import _build_locators

    records = {
        "fake-work": [
            _fake_record("fakework_001", poem="fake-work", number=1),
            _fake_record("fakework_002", poem="fake-work", number=2),
        ]
    }
    by_locator, _, _, conflicts = _build_locators(records)
    assert len(by_locator) == 2
    assert conflicts == {}
    assert _count_guard_failures(
        by_locator, [("verse", "fake-work", 1), ("verse", "fake-work", 2)]
    ) == []


def test_get_verse_by_number_reads_each_works_own_locator(work_locators):
    from avai.tools.corpus import get_verse_by_number, numbering_scheme

    for work, values in work_locators.items():
        verse = get_verse_by_number(work, values[0])
        assert "error" not in verse, work
        assert verse["poem"] == work
        if numbering_scheme(work) == "verse":
            assert verse["number"] == values[0]
        else:
            assert verse["sectionNumber"] == values[0]


def test_a_section_numbered_work_is_resolved_by_section():
    from avai.tools.corpus import get_verse_by_number

    verse = get_verse_by_number("maduraikanchi", 5)
    assert verse["id"] == "maduraikanchi_005"
    assert verse["sectionNumber"] == 5


def test_a_line_past_the_last_section_lands_on_the_record_that_contains_it():
    """Maduraikkanchi has 63 sections and lines 1..782, so line 100 is section 9."""
    from avai.tools.corpus import get_verse_by_number

    verse = get_verse_by_number("maduraikanchi", 100)
    assert verse["id"] == "maduraikanchi_009"
    assert verse["lineStart"] <= 100 <= verse["lineEnd"]


def test_the_locator_scheme_can_be_forced():
    from avai.tools.corpus import get_verse_by_number

    assert get_verse_by_number("maduraikanchi", 60, scheme="line_range")["id"] == (
        "maduraikanchi_005"
    )
    assert get_verse_by_number("maduraikanchi", 60, scheme="section")["id"] == (
        "maduraikanchi_060"
    )
    # Perunkathai numbers sections but stores no line ranges.
    assert "error" in get_verse_by_number("perunkathai", 60, scheme="line_range")
    assert "error" in get_verse_by_number("purananooru", 1, scheme="section")


def test_search_verses_targets_a_section_numbered_work():
    results = search_verses("மதுரைக்காஞ்சி 5", limit=2)
    assert results[0]["id"] == "maduraikanchi_005"
    assert results[0]["exact_match"] is True


def test_search_verses_targets_a_line_reference():
    results = search_verses("மதுரைக்காஞ்சி 100", limit=2)
    assert results[0]["id"] == "maduraikanchi_009"
    assert results[0]["exact_match"] is True


def test_search_verses_unknown_locator_returns_nothing():
    # Perunkathai stores sections 1..99 and no line ranges, so 500 names nothing.
    assert search_verses("பெருங்கதை 500") == []


def test_search_verses_does_not_pin_an_inflected_collection_total():
    assert search_verses("புறநானூறு 400 பாடல்களைக் கொண்டது") == []

# --------------------------------------------------------------------------- #
# An explicit line reference, for all ten line-bearing works
#
# "முல்லைப்பாட்டு 5-ஆம் வரி" asks for line 5. In each of these works line 5 falls
# in a different record from section 5, so a resolver that reads the number as a
# section answers with the wrong verse — the failure these tests pin down.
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
    # The regression: section 5 is a different record, and was the wrong answer.
    assert get_verse_by_number(work, 5, scheme="section")["id"] != line_five["id"]

    results = search_verses(f"{_TAMIL_NAMES[work]} 5-ஆம் வரி", limit=1)
    assert results, work
    assert results[0]["id"] == line_five["id"]
    assert results[0]["exact_match"] is True


@pytest.mark.parametrize("work", _LINE_BEARING_WORKS)
def test_an_english_line_reference_returns_the_line_record(work, record_covering_line):
    line_five = record_covering_line(work, 5)
    for query in (f"{work} 5th line", f"{work} line 5"):
        results = search_verses(query, limit=1)
        assert results, query
        assert results[0]["id"] == line_five["id"], query
        assert results[0]["exact_match"] is True, query


@pytest.mark.parametrize("work", _LINE_BEARING_WORKS)
def test_an_unplaceable_line_is_refused_not_replaced_by_a_section(work):
    assert search_verses(f"{work} 9999th line") == []
    assert search_verses(f"{_TAMIL_NAMES[work]} 9999-ஆம் வரி") == []


def test_a_line_reference_and_a_bare_number_reach_different_records():
    """Ordinary section resolution is preserved; only the line unit changes it."""
    assert search_verses("மதுரைக்காஞ்சி 5", limit=1)[0]["id"] == "maduraikanchi_005"
    assert search_verses("மதுரைக்காஞ்சி 5-ஆம் வரி", limit=1)[0]["id"] == (
        "maduraikanchi_001"
    )


def test_a_line_unit_on_a_verse_numbered_work_is_refused():
    """Kuṟuntokai stores no line range, so its "line 5" names nothing we can pin."""
    assert search_verses("குறுந்தொகை 100-ஆம் வரி") == []


# --------------------------------------------------------------------------- #
# F-A1/F-A2/F-A3 at the search surface
#
# A capitalised unit or an unreadable grouped number must never be answered with
# a confident record — least of all the section that shares the line's number.
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Maduraikanchi 5th Line", "maduraikanchi_001"),
        ("MaDuRaIkAnChI 5Th LiNe", "maduraikanchi_001"),
        ("Mullaippattu 5TH LINE", "mullaippattu_01"),
        ("KURINJIPATTU LINE 5", "kurinjipattu_01"),
    ],
)
def test_a_capitalised_line_unit_targets_the_line_record(query, expected):
    results = search_verses(query, limit=1)
    assert results, query
    assert results[0]["id"] == expected
    assert results[0]["exact_match"] is True


@pytest.mark.parametrize(
    "query",
    [
        "Maduraikanchi 5 LINES",
        "Maduraikanchi 5 Lines",
        "புறநானூறு 400 POEMS",
        "புறநானூறு 400 Poems",
        "குறுந்தொகை 1,00,000 பாடல்கள்",
        "புறநானூறு 4,00 பாடல்கள்",
        "மதுரைக்காஞ்சி 5 வரியான பாடல்",
        "மதுரைக்காஞ்சி 5 அடியான செய்யுள்",
    ],
)
def test_a_count_or_unreadable_line_names_no_record(query):
    assert search_verses(query) == []


def test_a_refused_line_ending_is_not_answered_with_the_section():
    """The N1 failure mode: section 5 instead of the refused line 5."""
    assert search_verses("மதுரைக்காஞ்சி 5", limit=1)[0]["id"] == "maduraikanchi_005"
    assert search_verses("மதுரைக்காஞ்சி 5 வரியான பாடல்") == []


# --------------------------------------------------------------------------- #
# Wrapper punctuation between the number and its unit/total (search surface)
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("மதுரைக்காஞ்சி 5» வரி", "maduraikanchi_001"),
        ("மதுரைக்காஞ்சி 5‹ அடி", "maduraikanchi_001"),
        ("Maduraikanchi 5» line", "maduraikanchi_001"),
        ("Maduraikanchi 5> LINE", "maduraikanchi_001"),
        ("Kurinjipattu 5« Line", "kurinjipattu_01"),
    ],
)
def test_wrapper_punctuation_does_not_hide_a_line_unit(query, expected):
    results = search_verses(query, limit=1)
    assert results, query
    assert results[0]["id"] == expected
    assert results[0]["exact_match"] is True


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
    assert search_verses(query) == []


def test_search_verses_never_returns_more_than_the_limit(monkeypatch):
    """The limit is checked before each append, not only after it.

    With an exact match already in ``results``, the loop used to reach its
    ``len(results) >= limit`` check only *after* appending a substring hit — so
    if the first record it iterated also matched the query text, ``limit=1``
    returned two results. Not reachable with the current corpus (the first
    record's text carries no reference), but the invariant belongs in the code,
    not in the data order.
    """
    import avai.tools.corpus as corpus

    real = dict(corpus.get_verse("kurunthokai_100"))
    sticky = {
        **real,
        "id": "fabricated_999",
        "sangamTamil": "குறுந்தொகை 100 குறித்த ஒரு வரி",
        "urai": "",
        "english": "",
        "culturalNotes": [],
    }
    deck = {"fabricated_999": sticky, **dict(corpus._VERSE_INDEX)}
    monkeypatch.setattr(corpus, "_VERSE_INDEX", deck)

    results = corpus.search_verses("குறுந்தொகை 100", limit=1)

    assert len(results) == 1
    assert results[0]["id"] == "kurunthokai_100"
    assert results[0]["exact_match"] is True


# --------------------------------------------------------------------------- #
# Id-form references — the docstring advertises "purananooru_001", and nine
# works drop the hyphen in their ids, so the prefix alone finds nothing.
# --------------------------------------------------------------------------- #
def test_a_stored_id_is_an_exact_reference():
    results = search_verses("innanarpathu_005", limit=1)

    assert [r["id"] for r in results] == ["innanarpathu_005"]
    assert results[0]["exact_match"] is True


def test_a_stored_id_respects_the_filters():
    assert search_verses("innanarpathu_005", poem="kurunthokai") == []
    assert search_verses("innanarpathu_005", limit=0) == []


def test_a_stored_id_does_not_override_a_two_verse_refusal():
    """The text names two verses; returning one as exact would be the one-sided
    hint the tri-state refusal exists to prevent."""
    assert search_verses("குறுந்தொகை 100 மற்றும் innanarpathu_005") == []


def test_a_stored_id_plus_a_different_reference_is_not_an_exact_match():
    """The query names two verses; one-sided exactness is what the refusal stops."""
    results = search_verses("innanarpathu_005 and kurunthokai_100", limit=3)

    assert not any(r["exact_match"] for r in results)


def test_two_stored_ids_are_not_an_exact_match():
    results = search_verses("innanarpathu_005 மற்றும் ainthinaiaimpathu_001", limit=3)

    assert not any(r["exact_match"] for r in results)


def test_the_same_verse_named_twice_is_still_exact():
    results = search_verses("புறநானூறு 1 and purananooru_001", limit=2)

    assert results[0]["id"] == "purananooru_001"
    assert results[0]["exact_match"] is True


# --------------------------------------------------------------------------- #
# Issue #319: Unicode NFC/NFD parity and ZWNJ/ZWJ-insensitive search_verses().
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("nfc_query", "nfd_query", "poem", "expected_id"),
    [
        ("கொட்ப", "\u0b95\u0bc6\u0bbe\u0b9f\u0bcd\u0baa", "maduraikanchi", "maduraikanchi_001"),
        ("தொடுப்பின்", "\u0ba4\u0bc6\u0bbe\u0b9f\u0bc1\u0baa\u0bcd\u0baa\u0bbf\u0ba9\u0bcd", "maduraikanchi", "maduraikanchi_001"),
        ("அவிரொளி", "\u0b85\u0bb5\u0bbf\u0bb0\u0bc6\u0bbe\u0bb3\u0bbf", "thirumurugatrupadai", "thirumurugatrupadai_01"),
        ("கொல்", "\u0b95\u0bc6\u0bbe\u0bb2\u0bcd", "sirupanatrupadai", "sirupanatrupadai_01"),
    ],
)
def test_search_verses_matches_nfc_and_nfd_identically(
    nfc_query, nfd_query, poem, expected_id
):
    nfc_results = search_verses(nfc_query, poem=poem, limit=20)
    nfd_results = search_verses(nfd_query, poem=poem, limit=20)
    assert nfc_results == nfd_results
    assert expected_id in {r["id"] for r in nfc_results}


@pytest.mark.parametrize(
    ("query", "poem", "expected_id"),
    [
        ("ழகிலொடு", "nedunalvadai", "nedunalvadai_06"),
        ("றண்ணீ", "nedunalvadai", "nedunalvadai_06"),
        ("மலியோதத்", "pattinappalai", "pattinappalai_06"),
        ("மலவ", "pattinappalai", "pattinappalai_06"),
        ("மகலாக்", "pattinappalai", "pattinappalai_06"),
    ],
)
def test_search_verses_matches_plain_query_against_zwnj_corpus_lines(
    query, poem, expected_id
):
    results = search_verses(query, poem=poem, limit=20)
    assert expected_id in {r["id"] for r in results}


@pytest.mark.parametrize(
    ("stored_text", "query"),
    [
        ("\u0ba4\u0bc7\u0bbe\u0b9f\u0bc1", "\u0ba4\u0bcb\u0b9f\u0bc1"),             # தோடு (ோ)
        ("\u0b95\u0bc6\u0bd7\u0bb0\u0bb5\u0bae\u0bcd", "\u0b95\u0bcc\u0bb0\u0bb5\u0bae\u0bcd"),  # கௌரவம் (ௌ)
        ("\u0b92\u0bd7\u0bb5\u0bc8", "\u0b94\u0bb5\u0bc8"),                         # ஔவை (ஔ)
        ("\u0ba4\u0bc6\u200c\u0bbe\u0b9f\u0bc1", "\u0ba4\u0bca\u0b9f\u0bc1"),       # ZWNJ-split தொடு
        ("\u0ba4\u0bc6\u200d\u0bbe\u0b9f\u0bc1", "\u0ba4\u0bca\u0b9f\u0bc1"),       # ZWJ-split தொடு
    ],
)
def test_search_verses_normalizes_remaining_tamil_compositions_and_joiners(
    monkeypatch, stored_text, query
):
    import avai.tools.corpus as corpus

    fake = {
        "synthetic_001": {
            "id": "synthetic_001",
            "poem": "kurunthokai",
            "number": 1,
            "poet": "கபிலர்",
            "tinai": "kurinji",
            "sangamTamil": stored_text,
            "urai": "",
            "english": "",
            "culturalNotes": [],
        }
    }
    monkeypatch.setattr(corpus, "_VERSE_INDEX", fake)
    results = corpus.search_verses(query, limit=5)
    assert [r["id"] for r in results] == ["synthetic_001"]
    assert results[0]["sangamTamil"] == stored_text


@pytest.mark.parametrize(
    "query", ["\u200c", "\u200d", "\u200c\u200d", "\u200c \u200d", "\u200c   \u200d"]
)
def test_search_verses_joiner_only_query_returns_empty(query):
    assert search_verses(query, limit=5) == []


@pytest.mark.parametrize("query", ["", "   "])
def test_search_verses_empty_query_still_supports_tinai_filter(query):
    results = search_verses(query, tinai="kurinji", limit=5)
    assert len(results) == 5
    assert all(r["tinai"] == "kurinji" for r in results)


@pytest.mark.parametrize(
    ("query", "expected_id"),
    [
        ("கு\u200cறுந்தொகை 100", "kurunthokai_100"),
        ("மது\u200dரைக்காஞ்சி 5", "maduraikanchi_005"),
        ("kuru\u200cnthokai_100", "kurunthokai_100"),
    ],
)
def test_search_verses_resolves_exact_reference_across_zwnj_and_zwj(query, expected_id):
    results = search_verses(query, limit=2)
    assert results
    assert results[0]["id"] == expected_id
    assert results[0]["exact_match"] is True


def test_search_verses_cache_ignores_stale_entry_when_record_replaced(monkeypatch):
    import avai.tools.corpus as corpus

    replaced = {
        **corpus.get_verse("kurunthokai_100"),
        "sangamTamil": "த\u0bc6\u200c\u0bbeடு குறித்த சோதனை",
        "urai": "",
        "english": "",
        "culturalNotes": [],
    }
    monkeypatch.setattr(corpus, "_VERSE_INDEX", {"kurunthokai_100": replaced})
    results = corpus.search_verses("தொடு", limit=5)
    assert [r["id"] for r in results] == ["kurunthokai_100"]
    assert corpus.search_verses("அருவி", limit=5) == []


def test_search_verses_cache_handles_in_place_mutation(monkeypatch):
    import avai.tools.corpus as corpus

    original = corpus._VERSE_INDEX["kurunthokai_100"]
    replaced = {
        **original,
        "sangamTamil": "சோதனைத்தொடு புதிய சொல்",
        "urai": "",
        "english": "",
        "culturalNotes": [],
    }
    inserted = {
        "id": "synth_inplace_001",
        "poem": "synth",
        "number": 1,
        "tinai": "kurinji",
        "poet": "கபிலர்",
        "sangamTamil": "புதியசேர்க்கை தனித்தமிழ்",
        "urai": "",
        "english": "",
        "culturalNotes": [],
    }
    monkeypatch.setitem(corpus._VERSE_INDEX, "kurunthokai_100", replaced)
    monkeypatch.setitem(corpus._VERSE_INDEX, "synth_inplace_001", inserted)

    replaced_hits = [r["id"] for r in corpus.search_verses("சோதனைத்தொடு", limit=5)]
    assert replaced_hits == ["kurunthokai_100"]
    inserted_hits = [r["id"] for r in corpus.search_verses("புதியசேர்க்கை", limit=5)]
    assert inserted_hits == ["synth_inplace_001"]


@pytest.mark.parametrize(
    "alias",
    [
        "குறுந்தொகை",      # Tamil display alias
        "Kurunthokai",      # capitalized canonical id
        "kurunthogai",      # romanised alias
        " kurunthokai ",    # whitespace-padded canonical id
    ],
)
def test_search_verses_poem_filter_resolves_work_aliases(alias):
    expected = search_verses("அருவி", poem="kurunthokai", limit=5)
    assert expected
    assert search_verses("அருவி", poem=alias, limit=5) == expected


@pytest.mark.parametrize("alias", ["inna narpathu", "Inna Narpathu", "inna-narpathu"])
def test_search_verses_poem_filter_resolves_spaced_and_hyphenated_ids(alias):
    expected = search_verses("", poem="inna-narpathu", limit=5)
    assert expected
    assert search_verses("", poem=alias, limit=5) == expected
    assert all(r["poem"] == "inna-narpathu" for r in expected)


def test_search_verses_exact_reference_with_poem_alias_filter():
    expected = search_verses("குறுந்தொகை 100", poem="kurunthokai", limit=2)
    actual = search_verses("குறுந்தொகை 100", poem="குறுந்தொகை", limit=2)
    assert actual == expected
    assert actual
    assert actual[0]["id"] == "kurunthokai_100"
    assert actual[0]["exact_match"] is True


@pytest.mark.parametrize("unknown", ["not-a-work", "unknown"])
def test_search_verses_unknown_poem_filter_stays_empty(unknown):
    assert search_verses("அருவி", poem=unknown, limit=5) == []


def test_search_verses_ambiguous_poem_filter_stays_unmatched(monkeypatch):
    import avai.tools.corpus as corpus

    # An alias the resolver refuses (unknown or ambiguous) must stay a filter
    # that matches nothing, never become an unfiltered search.
    monkeypatch.setattr(corpus, "resolve_work", lambda value: None)
    assert corpus.search_verses("அருவி", poem="ambiguous", limit=5) == []
    assert corpus.search_verses("அருவி", poem="குறுந்தொகை", limit=5) == []


@pytest.mark.parametrize("empty", [None, ""])
def test_search_verses_none_and_empty_poem_filter_mean_no_filter(empty):
    assert search_verses("அருவி", poem=empty, limit=5) == search_verses(
        "அருவி", limit=5
    )

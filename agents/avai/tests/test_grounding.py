"""Tests for deterministic Tamil verse grounding."""

import asyncio
import time

from google.adk.models.llm_request import LlmRequest
from google.genai import types

import pytest

from avai.grounding import TamilGroundingPlugin, extract_verse_id
from avai.poem_names import TAMIL_WORK_ALIASES, resolve_reference


def test_extract_verse_id_latin():
    assert extract_verse_id("What tinai is kurunthokai_100?") == "kurunthokai_100"


def test_extract_verse_id_tamil_name_and_digits():
    assert extract_verse_id("குறுந்தொகை ௧௦௦ பாடலின் திணை என்ன?") == "kurunthokai_100"
    assert extract_verse_id("புறநானூறு 192 பற்றி கூறுக") == "purananooru_192"


def test_extract_verse_id_absent():
    assert extract_verse_id("சங்க இலக்கியம் பற்றி கூறுக") is None


def test_plugin_appends_verified_evidence_and_tamil_instruction():
    request = LlmRequest(
        contents=[
            types.Content(
                role="user",
                parts=[types.Part(text="குறுந்தொகை 100 பாடலின் திணை என்ன?")],
            )
        ]
    )

    asyncio.run(TamilGroundingPlugin().before_model_callback(None, request))

    text = request.contents[0].parts[0].text
    assert "verse_id=kurunthokai_100" in text
    assert "tinai=kurinji" in text
    assert "Reply in Tamil" in text


def test_plugin_does_not_duplicate_hint():
    plugin = TamilGroundingPlugin()
    request = LlmRequest(
        contents=[
            types.Content(
                role="user",
                parts=[types.Part(text="குறுந்தொகை 100 பாடலின் திணை என்ன?")],
            )
        ]
    )

    asyncio.run(plugin.before_model_callback(None, request))
    once = request.contents[0].parts[0].text
    asyncio.run(plugin.before_model_callback(None, request))

    assert request.contents[0].parts[0].text.count("verse_id=kurunthokai_100") == 1
    assert request.contents[0].parts[0].text == once


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("Kurunthokai 100-ஆம் பாடல்", "kurunthokai_100"),
        ("Purananuru 1", "purananooru_001"),
        ("Natrinai 1", "natrinai_001"),
        ("Ainkurunooru 129", "ainkurunooru_129"),
        ("புறநானூறு 1", "purananooru_001"),
        ("குறுந்தொகை 100", "kurunthokai_100"),
        ("குறுந்தொகையில் 100-ஆம் பாடல்", "kurunthokai_100"),
        ("புறநானூற்றில் 1-ஆம் பாடல்", "purananooru_001"),
    ],
)
def test_extract_verse_id_romanised_and_tamil_names(query, expected):
    assert extract_verse_id(query) == expected


def test_extract_verse_id_does_not_turn_a_collection_total_into_a_verse():
    assert extract_verse_id("புறநானூறு 400 பாடல்கள்") is None
    assert extract_verse_id("புறநானூறு 400 பாடல்களைக் கொண்டது") is None


def test_extract_verse_id_returns_the_actual_record_for_hyphenated_works(
    hyphen_stripped_works, work_locators
):
    from avai.tools.corpus import get_verse_by_number

    assert hyphen_stripped_works, "the corpus is expected to have some"
    for work in hyphen_stripped_works:
        numbers = work_locators[work]
        for number in (numbers[0], numbers[len(numbers) // 2], numbers[-1]):
            actual = get_verse_by_number(work, number)["id"]
            assert extract_verse_id(f"{work.replace('-', ' ')} {number}") == actual
            assert extract_verse_id(f"{work}_{number:03d}") == actual


def test_extract_verse_id_handles_hyphenated_canonical_ids():
    assert extract_verse_id("inna-narpathu_005") == "innanarpathu_005"
    assert extract_verse_id("ainthinai-aimpathu_001") == "ainthinaiaimpathu_001"
    # Non-hyphenated ids keep their existing behaviour.
    assert extract_verse_id("kurunthokai_100") == "kurunthokai_100"


def test_extract_verse_id_resolves_a_section_numbered_work():
    """13 works store no verse number; the number is their section (or a line)."""
    assert extract_verse_id("மதுரைக்காஞ்சி 1") == "maduraikanchi_001"
    assert extract_verse_id("மதுரைக்காஞ்சி 100") == "maduraikanchi_009"
    assert extract_verse_id("முல்லைப்பாட்டு 5") == "mullaippattu_05"


def test_extract_verse_id_returns_none_for_an_absent_locator():
    assert extract_verse_id("புறநானூறு 9999") is None
    assert extract_verse_id("பெருங்கதை 500") is None


# --------------------------------------------------------------------------- #
# More than one reference in one question
# --------------------------------------------------------------------------- #


def test_two_distinct_canonical_ids_get_no_hint():
    assert extract_verse_id("kurunthokai_100 and purananooru_1") is None
    assert extract_verse_id("purananooru_1 and purananooru_2") is None


def test_the_same_canonical_id_twice_still_resolves():
    assert extract_verse_id("kurunthokai_100 and kurunthokai_100") == "kurunthokai_100"
    # Same verse, two spellings of the number.
    assert extract_verse_id("kurunthokai_0100, kurunthokai_100") == "kurunthokai_100"


def test_an_unresolvable_first_token_does_not_block_the_real_one():
    assert extract_verse_id("version_2 of kurunthokai_100") == "kurunthokai_100"
    assert extract_verse_id("see 2020_report for purananooru_1") == "purananooru_001"
    # An absent verse next to a real one resolves the real one.
    assert extract_verse_id("purananooru_9999 and kurunthokai_100") == "kurunthokai_100"


def test_a_long_hyphenated_run_is_scanned_in_linear_time():
    """20 KB of hyphens used to take ~1.6 s with the backtracking pattern.

    The linear scan needs ~1 ms, so the bound is two orders of magnitude of
    headroom; a return to quadratic backtracking fails it by two orders.
    """
    started = time.perf_counter()
    assert extract_verse_id(("ab-" * 7000)[:20000]) is None
    elapsed = time.perf_counter() - started
    assert elapsed < 0.2, f"extract_verse_id took {elapsed:.3f}s on 20 KB of hyphens"

# --------------------------------------------------------------------------- #
# An explicit line reference grounds the record that contains the line
#
# Line 5 is in a different record from section 5 in each of the ten idylls, so
# reading the number as a section grounded the wrong verse.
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
def test_grounding_returns_the_record_containing_the_line(work, record_covering_line):
    line_five = record_covering_line(work, 5)
    for query in (
        f"{_TAMIL_NAMES[work]} 5-ஆம் வரி",
        f"{work} 5th line",
        f"{work} line 5",
    ):
        assert extract_verse_id(query) == line_five["id"], query


@pytest.mark.parametrize("work", _LINE_BEARING_WORKS)
def test_grounding_refuses_a_line_that_does_not_exist(work):
    """No line 9999: refuse rather than ground the section with that number."""
    assert extract_verse_id(f"{work} 9999th line") is None
    assert extract_verse_id(f"{_TAMIL_NAMES[work]} 9999-ஆம் வரி") is None


def test_a_line_reference_and_a_bare_number_ground_different_verses():
    assert extract_verse_id("மதுரைக்காஞ்சி 5") == "maduraikanchi_005"
    assert extract_verse_id("மதுரைக்காஞ்சி 5-ஆம் வரி") == "maduraikanchi_001"


# --------------------------------------------------------------------------- #
# Two distinct references get no hint, however they are written
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "text",
    [
        "kurunthokai_100 and புறநானூறு 1",
        "புறநானூறு 1 மற்றும் kurunthokai_100",
        "kurunthokai_100 and purananooru 1",
        "Natrinai 1 and kurunthokai_100",
        "குறுந்தொகை 100 மற்றும் நற்றிணை 1",
    ],
)
def test_a_canonical_id_plus_a_distinct_natural_reference_gets_no_hint(text):
    """The id path used to win outright and ground a one-sided verse."""
    assert extract_verse_id(text) is None


def test_one_reference_in_two_representations_still_grounds():
    """The same verse spelled as an id and as a name is one reference."""
    assert extract_verse_id("kurunthokai_100 and குறுந்தொகை 100") == "kurunthokai_100"
    assert extract_verse_id(
        "purananooru_1, also written புறநானூறு 1-ஆம் பாடல்"
    ) == "purananooru_001"


def _ask(text: str) -> str:
    request = LlmRequest(
        contents=[types.Content(role="user", parts=[types.Part(text=text)])]
    )
    asyncio.run(TamilGroundingPlugin().before_model_callback(None, request))
    return request.contents[0].parts[0].text


def test_the_plugin_adds_no_evidence_hint_for_two_distinct_verses():
    text = _ask("kurunthokai_100 and புறநானூறு 1 — இவை யார் பாடியவை?")
    assert "verse_id=" not in text
    # The language instruction is still applied: nothing is grounded, but the
    # reply language is not lost.
    assert "Reply in Tamil" in text


def test_the_plugin_still_grounds_a_single_mixed_reference():
    assert "verse_id=purananooru_001" in _ask("(புறநானூறு 1) பற்றிக் கூறுக")


# --------------------------------------------------------------------------- #
# Collection totals and surrounding punctuation
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "text",
    [
        "குறுந்தொகை 1,000 பாடல்கள்",
        "குறுந்தொகை 2,000 poems",
        "புறநானூறு 400 பாடல்கள்",
    ],
)
def test_grounding_ignores_a_digit_grouped_collection_total(text):
    assert extract_verse_id(text) is None


@pytest.mark.parametrize(
    "text",
    [
        "(குறுந்தொகை 100)",
        '"குறுந்தொகை 100"',
        "‘குறுந்தொகை 100’",
        "  குறுந்தொகை 100  ",
    ],
)
def test_grounding_resolves_a_quoted_or_bracketed_reference(text):
    assert extract_verse_id(text) == "kurunthokai_100"


# --------------------------------------------------------------------------- #
# F-A1/F-A2/F-A3 at the grounding surface
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Maduraikanchi 5th Line", "maduraikanchi_001"),
        ("MaDuRaIkAnChI 5Th LiNe", "maduraikanchi_001"),
        ("Mullaippattu 5TH LINE", "mullaippattu_01"),
        ("KURINJIPATTU LINE 5", "kurinjipattu_01"),
        ("Maduraikanchi 5 வரியில்", "maduraikanchi_001"),
        ("Maduraikanchi 5 அடியில்", "maduraikanchi_001"),
    ],
)
def test_grounding_resolves_a_line_unit_in_any_case(text, expected):
    assert extract_verse_id(text) == expected


@pytest.mark.parametrize(
    "text",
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
        "மதுரைக்காஞ்சி 5 வரியாக",
        "மதுரைக்காஞ்சி 5 வரியிடம்",
    ],
)
def test_grounding_injects_no_hint_for_a_count_or_unreadable_line(text):
    """No hint at all, and specifically not the section with the same number."""
    assert extract_verse_id(text) is None


def test_the_plugin_adds_no_evidence_for_a_refused_line_ending():
    text = _ask("மதுரைக்காஞ்சி 5 வரியான பாடல் யாது?")
    assert "verse_id=" not in text
    assert "maduraikanchi_005" not in text


# --------------------------------------------------------------------------- #
# Wrapper punctuation between the number and its unit/total (grounding surface)
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("மதுரைக்காஞ்சி 5» வரி", "maduraikanchi_001"),
        ("மதுரைக்காஞ்சி 5‹ அடி", "maduraikanchi_001"),
        ("Maduraikanchi 5» line", "maduraikanchi_001"),
        ("Maduraikanchi 5> LINE", "maduraikanchi_001"),
        ("Mullaippattu 5« Line", "mullaippattu_01"),
    ],
)
def test_grounding_sees_a_line_unit_through_wrapper_punctuation(text, expected):
    assert extract_verse_id(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "புறநானூறு 400» பாடல்கள்",
        "புறநானூறு 400> poems",
        "புறநானூறு 400› POEMS",
        "குறுந்தொகை 1,000« பாடல்கள்",
    ],
)
def test_grounding_sees_a_collection_total_through_wrapper_punctuation(text):
    assert extract_verse_id(text) is None


# --------------------------------------------------------------------------- #
# F1 — the number scan is linear, not quadratic
#
# ``resolve_reference`` sliced and normalised the whole prefix per numeric match,
# so a digit-heavy input cost O(n²): 60 KB of "1 " took ~12 s. Both the prefix and
# the tail are now bounded windows.
# --------------------------------------------------------------------------- #
def test_a_long_digit_run_is_scanned_in_linear_time():
    small = ("1 " * 10_000)[:20_000]
    large = ("1 " * 20_000)[:40_000]

    started = time.perf_counter()
    assert extract_verse_id(small) is None
    small_elapsed = time.perf_counter() - started
    started = time.perf_counter()
    assert extract_verse_id(large) is None
    large_elapsed = time.perf_counter() - started

    # The invariant is the *ratio*: doubling the input must not more than triple
    # the time, because quadratic scanning multiplies it by four or worse. The
    # absolute bound is deliberately loose — it only catches a catastrophic
    # regression, and a tight wall-clock cap on a shared CI runner is a flake,
    # not a measurement (this one was 0.44 s here against a 1.5 s cap).
    assert large_elapsed < small_elapsed * 3 + 0.2, (
        f"40 KB took {large_elapsed:.3f}s against {small_elapsed:.3f}s at 20 KB"
    )
    assert large_elapsed < 10.0, f"40 KB took {large_elapsed:.3f}s"


def test_a_long_repeated_reference_is_scanned_in_linear_time():
    small = ("புறநானூறு 1-ஆம் " * 2000)[:24_000]
    large = ("புறநானூறு 1-ஆம் " * 4000)[:48_000]
    started = time.perf_counter()
    resolve_reference(small)
    small_elapsed = time.perf_counter() - started
    started = time.perf_counter()
    resolve_reference(large)
    large_elapsed = time.perf_counter() - started

    # Same rule as the digit deck above: the ratio is the invariant, the
    # absolute bound only catches a catastrophic regression.
    assert large_elapsed < small_elapsed * 3 + 0.2, (
        f"48 KB took {large_elapsed:.3f}s against {small_elapsed:.3f}s at 24 KB"
    )
    assert large_elapsed < 10.0, f"48 KB of repeated references took {large_elapsed:.3f}s"


# --------------------------------------------------------------------------- #
# F3 — the tri-state refusal is honoured in both directions
# --------------------------------------------------------------------------- #
def test_a_refusal_with_one_missing_record_still_resolves_the_real_one():
    """Two references, one of which names no record: the same rule as any token
    that names no record. The refusal exists to stop a one-sided choice between
    two *existing* verses."""
    assert extract_verse_id("குறுந்தொகை 100 மற்றும் குறுந்தொகை 9999") == "kurunthokai_100"
    assert extract_verse_id("குறுந்தொகை 100 மற்றும் குறுந்தொகை 200") is None
    assert extract_verse_id("குறுந்தொகை 100 மற்றும் நற்றிணை 1") is None


# --------------------------------------------------------------------------- #
# Id-form references — nine works drop the hyphen in their stored ids
#
# Reading "innanarpathu_005"'s prefix as a work spelling found no record (the
# work is "inna-narpathu"), so the grounding hint silently vanished for 872 of
# the 6167 records. A stored id is now read verbatim.
# --------------------------------------------------------------------------- #
def test_every_stored_verse_id_round_trips():
    from avai.tools.corpus import _VERSE_INDEX

    unresolved = [vid for vid in _VERSE_INDEX if extract_verse_id(vid) != vid]

    assert unresolved == []


def test_a_hyphen_dropped_work_id_resolves():
    assert extract_verse_id("innanarpathu_005") == "innanarpathu_005"
    assert extract_verse_id("ainthinaiaimpathu_001") == "ainthinaiaimpathu_001"
    assert extract_verse_id("pazhamozhinanuru_001") == "pazhamozhinanuru_001"


def test_an_id_next_to_a_second_verse_gets_no_one_sided_hint():
    assert extract_verse_id("குறுந்தொகை 100 மற்றும் innanarpathu_005") is None


def test_two_stored_ids_get_no_one_sided_hint():
    assert extract_verse_id("innanarpathu_005 and ainthinaiaimpathu_001") is None
    assert extract_verse_id("innanarpathu_005 and kurunthokai_100") is None

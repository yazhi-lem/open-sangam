"""Integrity tests for the work-name tables in ``avai.poem_names``.

Two things can silently drift here and neither is caught anywhere else:

* ``CANONICAL_WORK_IDS`` against the corpus on disk — a work added or removed
  without updating the table would leave the resolver accepting a work that has
  no records, or refusing one that does;
* the Tamil work-name directions — ``poem_names.TAMIL_WORK_ALIASES`` (Tamil ->
  id, used by grounding and the retrieval tools) and
  ``citation_validator._POEM_TA`` (id -> Tamil). A name changed in one place
  only would make a reader see one spelling and the citation validator another.

No model call, no network access: everything is a read of the committed tree.
"""

import unicodedata

import pytest

import avai.poem_names as poem_names


def _work_reference(text):
    """The ``(work_id, number)`` pair, through the public ``resolve_reference``.

    These cases used to call ``poem_names.resolve_work_reference``, a
    compatibility wrapper no production code read. It was deleted (the module's
    own rule: a helper with no caller is not carried), so the cases now exercise
    the entry point ``grounding`` and the tools actually use.
    """
    reference = poem_names.resolve_reference(text).reference
    return None if reference is None else (reference.work_id, reference.number)
from avai import grounding
from avai import citation_validator
from avai.tools.corpus import DATA_TEXTS

ALIASES = dict(poem_names.TAMIL_WORK_ALIASES)


def test_canonical_work_ids_match_the_normalized_corpus():
    """Every canonical id has a normalized corpus directory, and only those."""
    on_disk = {
        path.name
        for path in DATA_TEXTS.iterdir()
        if path.is_dir() and (path / "normalized").is_dir()
    }
    assert set(poem_names.CANONICAL_WORK_IDS) == on_disk


def test_every_alias_targets_a_canonical_work():
    assert set(ALIASES.values()) <= set(poem_names.CANONICAL_WORK_IDS)


def test_no_alias_name_or_id_is_listed_twice():
    assert len(ALIASES) == len(poem_names.TAMIL_WORK_ALIASES), "duplicate Tamil name"
    ids = [work for _, work in poem_names.TAMIL_WORK_ALIASES]
    assert len(ids) == len(set(ids)), "duplicate work id"


def test_tamil_work_names_are_nfc():
    """Composed form only: a decomposed alias would not match the corpus text."""
    for tamil, work in poem_names.TAMIL_WORK_ALIASES:
        assert unicodedata.is_normalized("NFC", tamil), work


def test_the_tamil_work_maps_agree():
    """poem_names and the citation validator cannot disagree.

    This is the drift guard the ``TAMIL_WORK_ALIASES`` comment promises: the same
    Tamil spelling must mean the same work in both places, in both directions.
    Grounding resolves through ``poem_names.resolve_reference`` now, so it has no
    second table to drift.
    """
    validator = dict(citation_validator._POEM_TA)

    assert validator == {work: tamil for tamil, work in ALIASES.items()}, (
        "citation_validator._POEM_TA drifted from poem_names"
    )


@pytest.mark.parametrize("tamil,work", poem_names.TAMIL_WORK_ALIASES)
def test_grounding_resolves_every_tamil_alias(tamil, work, work_locators):
    """Grounding resolves through the shared table and returns a real record id.

    Every one of the 39 works locates its records (verse number, section number
    or a line), so a "<work> <n>" reference resolves to a stored record. Before
    section and line lookup were added the 13 section-numbered works returned
    ``None`` here — a third of the corpus unreachable by an exact reference.
    """
    from avai.tools.corpus import get_verse_by_number

    verse = get_verse_by_number(work, work_locators[work][0])
    assert "error" not in verse, work
    assert grounding.extract_verse_id(f"{tamil} {work_locators[work][0]}") == verse["id"]


def test_an_ambiguous_alias_is_refused(monkeypatch):
    """The collision branch must refuse, even though the live tables have none."""
    key = poem_names.normalize_name("குறுந்தொகை")
    monkeypatch.setitem(poem_names.WORK_COLLISIONS, key, ("kurunthokai", "natrinai"))
    assert _work_reference("குறுந்தொகை 5") is None


def test_singular_collection_phrasing_is_a_documented_limitation():
    """Only plural totals are refused; "400 பாடல்" remains ambiguous by design."""
    assert _work_reference("புறநானூறு 400 பாடல்") == ("purananooru", 400)
    assert _work_reference("புறநானூறு 400 பாடல்கள்") is None


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        # Tamil names, ordinals, Tamil digits
        ("குறுந்தொகை 100-ஆம் பாடல்", ("kurunthokai", 100)),
        ("குறுந்தொகை ௧௦௦", ("kurunthokai", 100)),
        ("புறநானூறு 1-ஆம் பாடலைப் பற்றி", ("purananooru", 1)),
        ("நற்றிணை 1-ஆம் பாடல்", ("natrinai", 1)),
        ("ஐங்குறுநூறு 129", ("ainkurunooru", 129)),
        ("புறநானூறு 267-ஆம் பாடல்", ("purananooru", 267)),
        # romanised / English names
        ("Purananuru 1", ("purananooru", 1)),
        ("Kurunthokai 100-ஆம் பாடல்", ("kurunthokai", 100)),
        ("Natrinai 1", ("natrinai", 1)),
        ("In Purananuru poem 1", ("purananooru", 1)),
        # canonical ids, with and without padding
        ("purananooru_001", ("purananooru", 1)),
        ("purananooru 1", ("purananooru", 1)),
        # multiword canonical alias
        ("inna narpathu 5", ("inna-narpathu", 5)),
        # identical repeated references dedupe safely
        ("புறநானூறு 1 மற்றும் புறநானூறு 1", ("purananooru", 1)),
    ],
)
def test_resolve_reference_resolves_explicit_locators(query, expected):
    assert _work_reference(query) == expected


@pytest.mark.parametrize(
    "query",
    [
        "புறநானூறு 400 பாடல்கள்",  # collection total, not verse 400
        "புறநானூறு 400 poems",
        "குறுந்தொகை 100 மற்றும் நற்றிணை 1",  # two distinct references
        "குறுந்தொகை 100 மற்றும் 200",  # second number = same work's verse 200
        "புறநானூறு 100 மற்றும் 200",
        "புறநானூறு 100, 200",
        "புறநானூறு 100, புறநானூறு 200",
        "12 ஆம் நூற்றாண்டு",
        "சங்க இலக்கியம் பற்றி",
        "அருவி மலை",
        "புறநானூறு பற்றிக் கூறுக",  # no number
        "",
    ],
)
def test_resolve_reference_refuses_ambiguous_or_unrelated(query):
    assert _work_reference(query) is None


@pytest.mark.parametrize("tamil,work", poem_names.TAMIL_WORK_ALIASES)
def test_resolve_work_round_trips_each_alias(tamil, work):
    assert poem_names.resolve_work(tamil) == work
    assert poem_names.resolve_work(work) == work

# --------------------------------------------------------------------------- #
# Tamil case-marked work names
# --------------------------------------------------------------------------- #


def test_case_aliases_resolve_to_their_work():
    for form, work in poem_names.TAMIL_CASE_ALIASES:
        assert poem_names.resolve_work(form) == work, form


def test_case_aliases_are_nfc():
    for form, work in poem_names.TAMIL_CASE_ALIASES:
        assert unicodedata.is_normalized("NFC", form), work


def test_case_aliases_do_not_collide():
    keys = {poem_names.normalize_name(form) for form, _ in poem_names.TAMIL_CASE_ALIASES}
    assert keys.isdisjoint(poem_names.WORK_COLLISIONS), sorted(
        keys & set(poem_names.WORK_COLLISIONS)
    )


def test_generated_case_aliases_reuse_the_shared_endings():
    """No private ending list: every generated ending is in ``tani_tamil``."""
    from avai.tani_tamil import INFLECTION_ENDINGS

    assert set(poem_names._GLIDING_CASE_ENDINGS) <= INFLECTION_ENDINGS["vowel"]
    generated = {
        (tamil + ending, work)
        for tamil, work in poem_names.TAMIL_WORK_ALIASES
        if tamil.endswith(poem_names._GLIDING_FINALS)
        for ending in poem_names._GLIDING_CASE_ENDINGS
    }
    assert generated <= set(poem_names.TAMIL_CASE_ALIASES), sorted(
        generated - set(poem_names.TAMIL_CASE_ALIASES)
    )


@pytest.mark.parametrize(
    "tamil",
    [tamil for tamil, _ in poem_names.TAMIL_WORK_ALIASES if tamil.endswith(("ை", "ி"))],
)
def test_every_gliding_work_has_a_locative_form(tamil):
    work = dict(poem_names.TAMIL_WORK_ALIASES)[tamil]
    assert poem_names.resolve_work(tamil + "யில்") == work


def test_unsupported_case_endings_are_refused():
    """Documented gap, not a guess: final-உ dative/sociative need a reviewer.

    ``TAMIL_CASE_ALIASES`` lists the spellings that resolve. A form that is not
    listed stays unresolved rather than being produced by a sandhi rule — a
    guessed spelling would enter the alias index and could match the wrong work.
    """
    assert poem_names.resolve_work("புறநானூற்றுக்கு") is None
    assert poem_names.resolve_work("புறநானூற்றோடு") is None
    assert poem_names.resolve_work("புறநானூற்றிலிருந்து") is None


@pytest.mark.parametrize(
    "query",
    [
        "புறநானூறு 400 பாடல்களைக் கொண்டது",
        "குறுந்தொகை 400 பாடல்களின் தொகுப்பு",
        "ஐங்குறுநூறு 500 பாடல்களைக் கொண்டது",
        "புறநானூறு 400 பாடல்களாகும்",
        "குறுந்தொகை 400 பாடல்களில்",
        "மதுரைக்காஞ்சி 5 வரிகள்",
        "புறநானூறு 400 poems",
    ],
)
def test_inflected_collection_totals_are_refused(query):
    """A count is a plural stem plus any case ending, not a verse number."""
    assert _work_reference(query) is None


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("குறுந்தொகையில் 100-ஆம் பாடல்", ("kurunthokai", 100)),
        ("புறநானூற்றில் 1-ஆம் பாடல்", ("purananooru", 1)),
        ("நற்றிணையில் 1", ("natrinai", 1)),
        ("மதுரைக்காஞ்சியில் 5", ("maduraikanchi", 5)),
        ("பதிற்றுப்பத்தில் 3", ("pathitrupathu", 3)),
        ("முல்லைப்பாட்டில் 2", ("mullaippattu", 2)),
        ("பரிபாடலில் 4", ("paripadal", 4)),
        ("மலைபடுகடாத்தில் 2", ("malaipadukadam", 2)),
        ("ஐங்குறுநூற்றில் 129", ("ainkurunooru", 129)),
        ("குறிஞ்சிப்பாட்டில் 3", ("kurinjipattu", 3)),
        ("அகநானூற்றில் 5", ("akananooru", 5)),
    ],
)
def test_resolve_reference_accepts_case_marked_work_names(query, expected):
    assert _work_reference(query) == expected


# --------------------------------------------------------------------------- #
# An explicit line unit is a line, never the section with the same number
#
# In every one of the ten idylls that store line ranges, line 5 and section 5
# are different records. Reading "முல்லைப்பாட்டு 5-ஆம் வரி" as section 5 therefore
# answered a line question with a different verse.
# --------------------------------------------------------------------------- #

_LINE_REFERENCE_QUERIES = [
    # Tamil, with the ordinal between number and unit
    ("முல்லைப்பாட்டு 5-ஆம் வரி", "mullaippattu", 5),
    ("மதுரைக்காஞ்சி 5-ஆம் வரி", "maduraikanchi", 5),
    ("குறிஞ்சிப்பாட்டு 5 ஆம் வரி", "kurinjipattu", 5),
    ("மலைபடுகடாம் 5-ஆம் அடி", "malaipadukadam", 5),
    # Tamil, with a case ending on the unit (ending sanctioned by tani_tamil)
    ("முல்லைப்பாட்டு 5-ஆம் வரியில்", "mullaippattu", 5),
    ("நெடுநல்வாடை 5 ஆம் அடியை", "nedunalvadai", 5),
    # English: unit after the number, and unit before it
    ("Maduraikanchi 5th line", "maduraikanchi", 5),
    ("Kurinjipattu line 5", "kurinjipattu", 5),
    ("Mullaippattu line 5", "mullaippattu", 5),
    ("line 5 of Pattinappalai", None, None),  # a unit with no work names no reference
]


@pytest.mark.parametrize(
    ("query", "work", "number"), _LINE_REFERENCE_QUERIES
)
def test_an_explicit_line_unit_resolves_as_a_line(query, work, number):
    resolution = poem_names.resolve_reference(query)
    if work is None:
        assert resolution.state == poem_names.REFERENCE_NONE
        return
    assert resolution.state == poem_names.REFERENCE_RESOLVED
    assert resolution.reference == poem_names.WorkReference(work, number, "line_range")
    # The pair helper returns the number; the scheme is the addition.
    assert _work_reference(query) == (work, number)


def test_a_line_unit_before_the_number_is_a_line_reference():
    resolution = poem_names.resolve_reference("line 5 of Kurinjipattu")
    assert resolution.state == poem_names.REFERENCE_NONE
    assert poem_names.resolve_reference("Kurinjipattu line 5").reference == (
        poem_names.WorkReference("kurinjipattu", 5, "line_range")
    )


@pytest.mark.parametrize(
    "query",
    [
        "முல்லைப்பாட்டு 5",
        "மதுரைக்காஞ்சி 100",
        "குறுந்தொகை 100-ஆம் பாடல்",
        "Purananuru 1",
    ],
)
def test_a_bare_number_keeps_the_ordinary_locator_scheme(query):
    """Section/verse precedence is preserved: only a line unit changes it."""
    reference = poem_names.resolve_reference(query).reference
    assert reference is not None
    assert reference.scheme is None


@pytest.mark.parametrize(
    "query",
    [
        "மதுரைக்காஞ்சி 5 வரிகள்",  # plural: a line count, not a line
        "மதுரைக்காஞ்சி 5 வரிகளைக் கொண்டது",
        "முல்லைப்பாட்டு 5 அடிகள்",
    ],
)
def test_a_plural_line_count_is_not_a_line_reference(query):
    assert poem_names.resolve_reference(query).state == poem_names.REFERENCE_NONE


def test_a_line_unit_on_a_verse_numbered_work_still_names_a_line_request():
    """The resolver says "line"; whether that line exists is the caller's job."""
    reference = poem_names.resolve_reference("குறுந்தொகை 100-ஆம் வரி").reference
    assert reference == poem_names.WorkReference("kurunthokai", 100, "line_range")


# --------------------------------------------------------------------------- #
# Tri-state resolution: "no reference" and "refused" are different answers
# --------------------------------------------------------------------------- #


def test_resolve_reference_reports_none_resolved_and_refused():
    assert poem_names.resolve_reference("அருவி மலை") == poem_names.ReferenceResolution()
    resolved = poem_names.resolve_reference("குறுந்தொகை 100")
    assert resolved.state == poem_names.REFERENCE_RESOLVED
    assert [ref for ref in resolved.references] == [
        poem_names.WorkReference("kurunthokai", 100)
    ]
    refused = poem_names.resolve_reference("குறுந்தொகை 100 மற்றும் நற்றிணை 1")
    assert refused.state == poem_names.REFERENCE_REFUSED
    assert refused.reference is None
    # A refusal keeps both candidates, so a caller can apply its own existence
    # rule instead of re-parsing the text.
    assert [ref.work_id for ref in refused.references] == ["kurunthokai", "natrinai"]


def test_an_ambiguous_alias_is_refused_without_candidates(monkeypatch):
    key = poem_names.normalize_name("குறுந்தொகை")
    monkeypatch.setitem(poem_names.WORK_COLLISIONS, key, ("kurunthokai", "natrinai"))
    resolution = poem_names.resolve_reference("குறுந்தொகை 5")
    assert resolution.state == poem_names.REFERENCE_REFUSED
    assert resolution.references == ()


# --------------------------------------------------------------------------- #
# Digit-grouped collection totals
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "query",
    [
        "குறுந்தொகை 1,000 பாடல்கள்",
        "குறுந்தொகை 2,000 poems",
        "புறநானூறு 400 பாடல்கள்",
        "குறுந்தொகை 1,000 பாடல்களைக் கொண்டது",
        "Ainkurunooru 2,500 poems",
    ],
)
def test_a_digit_grouped_collection_total_names_no_verse(query):
    """1,000 is a quantity: read as verse 1 it pinned the wrong record."""
    resolution = poem_names.resolve_reference(query)
    assert resolution.state == poem_names.REFERENCE_NONE
    assert _work_reference(query) is None


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("புறநானூறு 400", ("purananooru", 400)),  # a real verse, no count word
        ("குறுந்தொகை 100", ("kurunthokai", 100)),
        ("purananooru 400", ("purananooru", 400)),
    ],
)
def test_a_legitimate_verse_number_is_not_a_collection_total(query, expected):
    assert _work_reference(query) == expected


def test_a_grouped_number_is_one_number():
    """The grouping separator is part of the number, not a second verse."""
    resolution = poem_names.resolve_reference("குறுந்தொகை 1,000")
    assert resolution.state == poem_names.REFERENCE_RESOLVED
    assert resolution.reference == poem_names.WorkReference("kurunthokai", 1000)


# --------------------------------------------------------------------------- #
# Surrounding punctuation must not block an exact reference
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "query",
    [
        "(குறுந்தொகை 100)",
        "[குறுந்தொகை 100]",
        '"குறுந்தொகை 100"',
        "‘குறுந்தொகை 100’",
        "“குறுந்தொகை 100”",
        "  குறுந்தொகை 100  ",
        "குறுந்தொகை 100.",
        "(குறுந்தொகை) 100",
    ],
)
def test_surrounding_punctuation_does_not_hide_a_reference(query):
    assert _work_reference(query) == ("kurunthokai", 100)


def test_punctuation_normalization_is_nfc_and_does_not_merge_words():
    """Only outer edges are stripped: a decomposed spelling still resolves."""
    decomposed = unicodedata.normalize("NFD", "குறுந்தொகை 100")
    assert _work_reference(decomposed) == ("kurunthokai", 100)
    # Interior punctuation is part of the alias and is untouched.
    assert _work_reference("inna-narpathu 5") == ("inna-narpathu", 5)
    # Stripping only touches the outer edge of one candidate phrase: it never
    # joins two words into a name, and a stray bracket inside a name is still a
    # different spelling (so it stays unresolved rather than matching).
    assert poem_names._match_work_phrase(["நற்றிணை", "குறுந்தொகை"]) == "kurunthokai"
    assert poem_names.resolve_work("(குறுந்)தொகை") is None
    assert poem_names.resolve_work("குறுந்தொகைநற்றிணை") is None


# --------------------------------------------------------------------------- #
# F-A1 — English line units and collection totals are case-insensitive
#
# The two rules that read the word after a number used to compare raw text while
# every other comparison went through ``normalize_name`` (casefolded), so
# "Maduraikanchi 5th Line" answered with section 5 and "400 POEMS" with verse 400.
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("query", "work", "number"),
    [
        ("Maduraikanchi 5th Line", "maduraikanchi", 5),
        ("MaDuRaIkAnChI 5Th LiNe", "maduraikanchi", 5),
        ("Mullaippattu 5TH LINE", "mullaippattu", 5),
        ("KURINJIPATTU LINE 5", "kurinjipattu", 5),
        ("Nedunalvadai 12Th Line", "nedunalvadai", 12),
    ],
)
def test_english_line_units_match_in_any_case(query, work, number):
    assert poem_names.resolve_reference(query).reference == poem_names.WorkReference(
        work, number, "line_range"
    )


@pytest.mark.parametrize(
    "query",
    [
        "புறநானூறு 400 POEMS",
        "புறநானூறு 400 Poems",
        "புறநானூறு 400 poems",
        "புறநானூறு 400 VERSES",
        "குறுந்தொகை 2,000 POEMS",
        "Maduraikanchi 5 LINES",
        "Maduraikanchi 5 Lines",
        "Maduraikanchi 5 lines",
    ],
)
def test_english_plural_counts_are_refused_in_any_case(query):
    resolution = poem_names.resolve_reference(query)
    assert resolution.state == poem_names.REFERENCE_NONE
    assert _work_reference(query) is None


# --------------------------------------------------------------------------- #
# F-A2 — only curated, locator-shaped line-unit endings resolve
#
# ``tani_tamil``'s vowel-ending set also holds யான ("consisting of") and யாக
# ("as"), which describe a count: "5 வரியான பாடல்" is a five-line poem, not line
# five. Accepting the whole set turned that description into a confident line
# locator, so the accepted endings are the five locator cases only.
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("unit", "ending"),
    [
        (unit, ending)
        for unit in ("வரி", "அடி")
        for ending in ("யில்", "யின்", "யை", "யால்", "க்கு")
    ],
)
def test_curated_line_unit_endings_resolve_as_a_line(unit, ending):
    query = f"மதுரைக்காஞ்சி 5 {unit}{ending}"
    assert poem_names.resolve_reference(query).reference == poem_names.WorkReference(
        "maduraikanchi", 5, "line_range"
    )


def test_the_curated_line_endings_are_a_subset_of_the_shared_table():
    """No private ending list: every curated case is sanctioned by ``tani_tamil``."""
    from avai.tani_tamil import INFLECTION_ENDINGS, is_inflection, noun_class

    for unit in ("வரி", "அடி"):
        for ending in poem_names._LINE_UNIT_CASE_ENDINGS:
            assert ending in INFLECTION_ENDINGS["vowel"], ending
            assert is_inflection(ending, noun_class(unit)), (unit, ending)


@pytest.mark.parametrize(
    ("unit", "ending"),
    [
        (unit, ending)
        for unit in ("வரி", "அடி")
        for ending in ("யான", "யாக", "யிடம்", "யும்", "யே", "யோடு")
    ],
)
def test_uncertain_line_unit_endings_are_refused(unit, ending):
    """Refused, and specifically *not* re-read as the section with that number."""
    query = f"மதுரைக்காஞ்சி 5 {unit}{ending}"
    assert poem_names.resolve_reference(query).state == poem_names.REFERENCE_NONE
    assert _work_reference(query) is None


@pytest.mark.parametrize(
    "query",
    [
        "மதுரைக்காஞ்சி 5 வரியான பாடல்",  # a poem of five lines
        "மதுரைக்காஞ்சி 5 அடியான செய்யுள்",  # a verse of five metrical lines
        "மதுரைக்காஞ்சி 5 வரியானது",
        "மதுரைக்காஞ்சி 5 வரியாக",
    ],
)
def test_a_count_shaped_phrase_never_names_a_line(query):
    assert poem_names.resolve_reference(query).state == poem_names.REFERENCE_NONE


# --------------------------------------------------------------------------- #
# F-A3 — a grouped number is read whole, never as its prefix
#
# The old pattern accepted only 3-digit groups, so "1,00,000 பாடல்கள்" matched the
# leading "1" and pinned verse 1. Indian grouping is a real spelling, and a
# malformed run must be refused rather than truncated.
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "query",
    [
        "குறுந்தொகை 1,00,000 பாடல்கள்",
        "குறுந்தொகை 1,00,000 poems",
        "புறநானூறு 4,00 பாடல்கள்",
        "குறுந்தொகை 12,34,567 பாடல்கள்",
        "குறுந்தொகை 1,000 பாடல்கள்",
        "குறுந்தொகை 2,500 poems",
        "குறுந்தொகை 1,000,000 பாடல்கள்",
    ],
)
def test_a_grouped_collection_total_names_no_verse(query):
    resolution = poem_names.resolve_reference(query)
    assert resolution.state == poem_names.REFERENCE_NONE
    assert _work_reference(query) is None


@pytest.mark.parametrize(
    "query",
    [
        "குறுந்தொகை 1,00,0000 பாடல்கள்",  # Indian groups, wrong final length
        "குறுந்தொகை 1,,000 பாடல்கள்",  # empty group
        "புறநானூறு 12,345,67 பாடல்கள்",  # mixed grouping
        "புறநானூறு 4,00",  # no count word: still malformed
        "குறுந்தொகை 1,0000 பாடல்கள்",  # 4-digit group
    ],
)
def test_malformed_grouping_never_produces_a_prefix_verse(query):
    assert poem_names.resolve_reference(query).state == poem_names.REFERENCE_NONE


@pytest.mark.parametrize(
    ("query", "number"),
    [
        ("குறுந்தொகை 12,34,567", 1234567),  # a complete Indian number, one token
        ("குறுந்தொகை 1,00,000", 100000),
        ("குறுந்தொகை 1,000,000", 1000000),
    ],
)
def test_a_complete_grouped_number_stays_one_number(query, number):
    reference = poem_names.resolve_reference(query).reference
    assert reference is not None
    assert (reference.work_id, reference.number) == ("kurunthokai", number)


def test_a_trailing_comma_separates_numbers_and_never_truncates_one():
    """A comma after the number is punctuation, not grouping."""
    assert _work_reference("குறுந்தொகை 100, பாடல்") == (
        "kurunthokai",
        100,
    )
    assert _work_reference("புறநானூறு 100, 200") is None


# --------------------------------------------------------------------------- #
# Wrapper punctuation between the number and its unit/total
#
# ``_LEADING_``/``_TRAILING_REFERENCE_PUNCT`` strip the reference wrappers from a
# work phrase, but the *number* tail had a narrower list, so a stray closing "»"
# hid both the line unit and the count: "மதுரைக்காஞ்சி 5» வரி" resolved to section 5
# and "புறநானூறு 400» பாடல்கள்" to verse 400.
# --------------------------------------------------------------------------- #

_WRAPPER_PUNCT = "<>«»‹›"


def test_number_tail_strips_every_wrapper_punctuation_character():
    """The three punctuation sets cannot drift apart again."""
    wrappers = set(poem_names._LEADING_REFERENCE_PUNCT) | set(
        poem_names._TRAILING_REFERENCE_PUNCT
    )
    missing = wrappers - set(poem_names._AFTER_NUMBER_PUNCT)
    assert not missing, f"wrapper punctuation missing from the number tail: {sorted(missing)}"


@pytest.mark.parametrize("punct", _WRAPPER_PUNCT)
@pytest.mark.parametrize("unit", ["வரி", "அடி"])
def test_a_wrapped_number_still_names_a_tamil_line(punct, unit):
    query = f"மதுரைக்காஞ்சி 5{punct} {unit}"
    assert poem_names.resolve_reference(query).reference == poem_names.WorkReference(
        "maduraikanchi", 5, "line_range"
    )


@pytest.mark.parametrize("punct", _WRAPPER_PUNCT)
@pytest.mark.parametrize("word", ["line", "LINE", "Line"])
def test_a_wrapped_number_still_names_an_english_line(punct, word):
    query = f"Maduraikanchi 5{punct} {word}"
    assert poem_names.resolve_reference(query).reference == poem_names.WorkReference(
        "maduraikanchi", 5, "line_range"
    )


@pytest.mark.parametrize("punct", _WRAPPER_PUNCT)
@pytest.mark.parametrize("phrase", ["பாடல்கள்", "பாடல்களைக் கொண்டது", "poems", "POEMS"])
def test_a_wrapped_number_is_still_a_collection_total(punct, phrase):
    query = f"புறநானூறு 400{punct} {phrase}"
    assert poem_names.resolve_reference(query).state == poem_names.REFERENCE_NONE
    assert _work_reference(query) is None


# --------------------------------------------------------------------------- #
# F2 — a year or an edition date is not a locator
#
# "நற்றிணை 2019 பதிப்பு" resolved as verse 2019 of Natrinai, which does not
# exist, so the empty-rather-than-a-different-poem rule emptied both tools on a
# plausible question. A number followed by a year/edition noun dates the work; it
# locates nothing.
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    ("text", "work_id", "number"),
    [
        # A year/edition supplies no reference at all...
        ("நற்றிணை 2019 பதிப்பு", None, None),
        ("நற்றிணை 2019 பதிப்பு பற்றிச் சொல்", None, None),
        ("நற்றிணை 2019 பதிப்பின் விவரம்", None, None),
        ("2020 ஆம் ஆண்டு நற்றிணை பதிப்பு", None, None),
        ("natrinai 2019 edition", None, None),
        ("natrinai 2019 years", None, None),
        # ...including the idiomatic ordinal form, which is how Tamil writes a
        # year: "2019-ஆம் ஆண்டு" was still answered as verse 2019.
        ("நற்றிணை 2019-ஆம் ஆண்டு", None, None),
        ("நற்றிணை 2019 ஆம் ஆண்டு", None, None),
        ("நற்றிணை 2019ஆம் ஆண்டு", None, None),
        ("நற்றிணை 2019-ஆம் ஆண்டுப் பதிப்பு", None, None),
        ("நற்றிணை 2019-ஆம் பதிப்பு", None, None),
        # ...while a plain number still resolves, so the rule is narrow.
        ("நற்றிணை 2019", "natrinai", 2019),
        ("நற்றிணை 100", "natrinai", 100),
    ],
)
def test_a_year_or_edition_supplies_no_reference(text, work_id, number):
    resolution = poem_names.resolve_reference(text)
    if work_id is None:
        assert resolution.state == poem_names.REFERENCE_NONE
        assert resolution.references == ()
    else:
        assert resolution.state == poem_names.REFERENCE_RESOLVED
        assert (resolution.reference.work_id, resolution.reference.number) == (
            work_id,
            number,
        )


def test_a_year_never_becomes_a_locator_that_empties_the_tools():
    """Regression guard for the recall cliff: the year is not a verse number."""
    from avai.tools.corpus import search_verses
    from avai.tools.retrieval import retrieve_passages

    # Parity with the pre-resolver behaviour: a year query is ordinary text, so
    # retrieval scores the corpus instead of returning nothing.
    assert retrieve_passages("நற்றிணை 2019 பதிப்பு")
    assert not any(r["exact_match"] for r in retrieve_passages("நற்றிணை 2019 பதிப்பு"))
    # search_verses only ever did whole-query substring matching, so it answers
    # the same thing it answered before the resolver existed: nothing, not "a
    # different poem".
    assert search_verses("நற்றிணை 2019 பதிப்பு பற்றிச் சொல்") == []

"""B1/B4 (#156): the curated தனித்தமிழ் lexicon and the instruction built from it.

Deterministic; no model calls.
"""

import json

import pytest

from avai.citation_validator import verify_tamil_purity
from avai.instructions import PURE_TAMIL_RULE
from avai.tani_tamil import LEXICON_FILE, load_lexicon, substitution_lines

_GRANTHA = set("ஜஶஷஸஹ")


@pytest.fixture(scope="module")
def raw():
    return json.loads(LEXICON_FILE.read_text(encoding="utf-8"))


def test_lexicon_loads_with_loans_and_allowed_terms():
    lexicon = load_lexicon()
    assert len(lexicon.loans) >= 50
    assert lexicon.allowed
    assert lexicon.native_review == "pending"


def test_every_loan_has_a_pure_native_replacement():
    for entry in load_lexicon().loans:
        assert entry.replacement, entry.term
        report = verify_tamil_purity(entry.replacement)
        assert report.is_pure, (entry.term, entry.replacement, report.offending_terms)


def test_loan_terms_are_unique_and_never_their_own_replacement():
    terms = [entry.term for entry in load_lexicon().loans]
    assert len(terms) == len(set(terms))
    replacements = {entry.replacement for entry in load_lexicon().loans}
    assert not replacements.intersection(terms)


def test_excluded_terms_are_not_listed_as_loans(raw):
    listed = {entry.term for entry in load_lexicon().loans}
    stems = {form for entry in load_lexicon().loans for form in entry.forms}
    for item in raw["excluded"]:
        assert item["term"] not in listed
        assert item["term"] not in stems


def test_every_entry_starts_unreviewed_until_native_sign_off(raw):
    # Flip an entry to true only with a reviewer's sign-off (#156).
    assert raw["review"]["native_review"] == "pending"
    assert load_lexicon().unreviewed_count == len(raw["loans"]) + len(raw["allowed"])


@pytest.mark.parametrize(
    "text, lemma",
    [
        ("தர்மத்தைக் காத்தான்.", "தர்மம்"),
        ("யுத்தத்தில் வென்றான்.", "யுத்தம்"),
        ("அதன் அர்த்தம் என்ன?", "அர்த்தம்"),
        ("சூரியனின் ஒளி.", "சூரியன்"),
    ],
)
def test_inflected_loans_are_caught_with_their_lemma(text, lemma):
    report = verify_tamil_purity(text)
    assert [span.lemma for span in report.loan_spans] == [lemma]
    span = report.loan_spans[0]
    assert text[span.start : span.end] == span.term


@pytest.mark.parametrize(
    "text",
    [
        "புத்தகல் ஏற்றினர்.",  # புது + அகல், not புத்தகம்
        "மெல்ல வருடினாள்.",  # வருடு, a native verb
        "பயம் கெழு பாலை.",  # பயம் in the Sangam sense
        "தினை விதைத்தனர்.",
    ],
)
def test_native_words_sharing_letters_with_loans_pass(text):
    assert verify_tamil_purity(text).is_pure


def test_loan_inside_a_word_is_not_matched():
    # A loan matches at a word start only.
    assert verify_tamil_purity("பெருந்தேசம்", loan_terms={"தேசம்": "நாடு"}).is_pure


def test_allowed_terms_are_not_flagged():
    assert verify_tamil_purity("வருணன் மேய பெருமணல் உலகம்.").is_pure
    assert verify_tamil_purity("ஜி. யு. போப் மொழிபெயர்த்தார்.").is_pure


def test_allowed_terms_can_be_passed_explicitly():
    text = "மணிமேகலை ஞானம் பேசும்."
    assert not verify_tamil_purity(text).is_pure
    assert verify_tamil_purity(text, allowed_terms=("ஞானம்",)).is_pure


def test_curated_tinai_data_is_itself_pure():
    conventions = (LEXICON_FILE.parent / "conventions.json").read_text(encoding="utf-8")
    assert verify_tamil_purity(conventions).is_pure


def test_instruction_states_the_three_markers():
    # Grantha letters, Sanskrit-where-Tamil-exists, and Latin script.
    assert "ஜ ஶ ஷ ஸ ஹ, க்ஷ" in PURE_TAMIL_RULE
    assert "வடசொல்லைப் பயன்படுத்தக் கூடாது" in PURE_TAMIL_RULE
    assert "இலத்தீன்" in PURE_TAMIL_RULE


def test_instruction_examples_come_from_the_gate_lexicon():
    lines = substitution_lines()
    assert "தர்மம் → அறம்" in lines
    assert lines in PURE_TAMIL_RULE
    assert not _GRANTHA.intersection(lines), "Grantha words are banned by rule, not listed"

"""Deterministic tests for the தனித்தமிழ் purity gate (B2).

No model calls: the gate only scans Unicode code points and a curated list.
The curated list itself is data, so these tests check the data too.
"""

import json
from pathlib import Path

from avai.citation_validator import verify_tamil_purity

LOAN_TERMS_FILE = (
    Path(__file__).resolve().parents[3] / "data" / "knowledge" / "loan_terms.json"
)


def _curated_entries() -> list[dict]:
    return json.loads(LOAN_TERMS_FILE.read_text(encoding="utf-8"))["entries"]


def test_pure_tamil_has_no_spans():
    report = verify_tamil_purity("குறிஞ்சி நிலத்தில் தலைவன் தலைவி கூடினர்.")
    assert report.is_pure
    assert report.spans == ()
    assert report.offending_terms == []


def test_grantha_letter_is_flagged():
    # ஜனம் carries the Grantha ஜ.
    report = verify_tamil_purity("ஜனம் கூடினர்.")
    assert not report.is_pure
    assert "ஜனம்" in report.offending_terms
    assert report.grantha_spans[0].kind == "grantha"


def test_kssha_ligature_is_flagged():
    report = verify_tamil_purity("க்ஷேத்திரம்.")
    assert not report.is_pure
    assert any(span.kind == "grantha" for span in report.spans)


def test_loan_word_is_flagged_with_replacement():
    report = verify_tamil_purity("தர்மம் முக்கியம்.")
    assert not report.is_pure
    loans = report.loan_spans
    assert loans and loans[0].term == "தர்மம்"
    assert loans[0].replacement == "அறம்"


def test_loan_scan_can_be_disabled():
    report = verify_tamil_purity("தர்மம் முக்கியம்.", loan_terms={})
    assert report.is_pure


def test_spans_are_ordered_by_position():
    report = verify_tamil_purity("ஜனம் தர்மம்.")
    starts = [span.start for span in report.spans]
    assert starts == sorted(starts)


def test_offsets_point_at_the_span():
    text = "ஜனம் கூடினர்."
    report = verify_tamil_purity(text)
    span = report.spans[0]
    assert text[span.start : span.end] == span.term


def test_inflected_loan_word_is_flagged_as_the_whole_word():
    # The bare term is தர்மம்; in a sentence it inflects to தர்மத்தை.
    report = verify_tamil_purity("தர்மத்தை மறந்துவிடாதே.")
    assert not report.is_pure
    span = report.loan_spans[0]
    assert span.term == "தர்மத்தை"
    assert span.replacement == "அறம்"


def test_every_curated_entry_is_complete():
    entries = _curated_entries()
    assert entries
    terms = [entry["term"] for entry in entries]
    assert len(terms) == len(set(terms)), f"duplicate loan terms: {terms}"
    for entry in entries:
        assert entry["term"], entry
        assert entry["replacement"], entry
        assert entry["source"], entry
        # B4: null until a native speaker signs that entry off.
        assert "reviewed_by" in entry, entry
        assert not any("a" <= ch.lower() <= "z" for ch in entry["term"]), entry


def test_the_gate_flags_every_curated_term():
    for entry in _curated_entries():
        report = verify_tamil_purity(entry["term"])
        assert any(
            span.replacement == entry["replacement"] for span in report.loan_spans
        ), entry


def test_every_replacement_is_itself_pure():
    # A replacement that is another loan would just move the defect.
    for entry in _curated_entries():
        report = verify_tamil_purity(entry["replacement"])
        assert report.is_pure, (entry, report.offending_terms)


def test_gold_set_answers_carry_no_grantha_letters():
    """#156 acceptance: zero Grantha letters in the answers we can ship.

    An ``expected_abstain`` case never reaches the user, so its mock text is not
    an output — its deliberate slur of a foreign name is not a purity defect.
    """
    from avai.evals.pulavar_gold_set import GOLD_SET_CASES

    shipped = [case for case in GOLD_SET_CASES if not case["expected_abstain"]]
    assert shipped
    offenders = {}
    for case in shipped:
        report = verify_tamil_purity(case["mock_response"])
        if report.grantha_spans:
            offenders[case["id"]] = report.offending_terms
    assert offenders == {}

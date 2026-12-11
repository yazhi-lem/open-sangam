"""Deterministic tests for the தனித்தமிழ் purity gate (B2).

No model calls: the gate only scans Unicode code points and a curated list.
"""

from avai.citation_validator import verify_tamil_purity


def test_pure_tamil_has_no_spans():
    report = verify_tamil_purity("குறிஞ்சி நிலத்தில் தலைவன் தலைவி கூடினர்.")
    assert report.is_pure
    assert report.spans == ()
    assert report.offending_terms == []


def test_grantha_letter_is_flagged():
    # ஜலம் carries the Grantha ஜ and is not on the loan list.
    report = verify_tamil_purity("ஜலம் ஓடியது.")
    assert not report.is_pure
    assert "ஜலம்" in report.offending_terms
    assert report.grantha_spans[0].kind == "grantha"


def test_listed_grantha_loan_is_reported_once_as_a_loan():
    # ஜனம் has a Grantha letter *and* a listed replacement: one span, with the fix.
    report = verify_tamil_purity("ஜனம் கூடினர்.")
    assert len(report.spans) == 1
    assert report.spans[0].kind == "loan"
    assert report.spans[0].replacement == "மக்கள்"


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

"""Tests for the அறம் gate (D2).

The gate is deterministic and consumes an already-validated PulavarAnswer.
"""

from avai.gates import aram_gate
from avai.harness import MuppalGate
from avai.schemas import PulavarAnswer, PulavarCitation


def _answer(
    *,
    text: str = "குறுந்தொகை 100 தலைவியின் ஏக்கம் பற்றியது.",
    text_ta: str | None = None,
    is_abstained: bool = False,
    evidence_status: str = "verified",
    citations: list[PulavarCitation] | None = None,
) -> PulavarAnswer:
    return PulavarAnswer(
        answer_text=text,
        answer_text_ta=text_ta,
        citations=citations or [],
        evidence_status=evidence_status,
        is_abstained=is_abstained,
    )


def _citation(valid: bool = True) -> PulavarCitation:
    return PulavarCitation(
        citation_id="[^c1]",
        source_id="kurunthokai_100",
        is_valid=valid,
    )


def test_gate_is_aram():
    result = aram_gate(_answer())
    assert result.gate is MuppalGate.ARAM


def test_pure_verified_answer_passes():
    result = aram_gate(_answer(citations=[_citation()]))
    assert result.passed is True
    assert result.score == 1.0
    assert "failed_checks" not in result.evidence


def test_greeting_without_citations_passes():
    result = aram_gate(_answer(text="வணக்கம், நலமா?"))
    assert result.passed is True
    assert result.evidence["citation_count"] == 0


def test_abstained_answer_fails():
    result = aram_gate(_answer(is_abstained=True, evidence_status="abstained"))
    assert result.passed is False
    assert "not_abstained" in result.evidence["failed_checks"]


def test_invalid_citation_fails():
    result = aram_gate(_answer(citations=[_citation(valid=False)]))
    assert result.passed is False
    assert "citations_valid" in result.evidence["failed_checks"]


def test_unsupported_evidence_status_fails():
    result = aram_gate(_answer(evidence_status="unsupported"))
    assert result.passed is False
    assert "evidence_status" in result.evidence["failed_checks"]


def test_grantha_in_answer_text_fails():
    result = aram_gate(_answer(text="இந்த ஜனம் தலைவியின் ஏக்கம்."))
    assert result.passed is False
    assert "tamil_pure" in result.evidence["failed_checks"]
    assert "ஜனம்" in result.evidence["impure_terms"]


def test_grantha_in_tamil_text_field_fails():
    result = aram_gate(_answer(text_ta="இந்த தர்மம் தலைவியின் ஏக்கம்."))
    assert result.passed is False
    assert "tamil_pure" in result.evidence["failed_checks"]


def test_score_is_fraction_of_checks_passed():
    result = aram_gate(_answer(is_abstained=True, evidence_status="abstained"))
    # not_abstained fails, evidence_status fails, citations_valid + tamil_pure pass.
    assert result.score == 0.5


def test_loan_terms_can_be_disabled():
    result = aram_gate(_answer(text="இந்த தர்மம் தலைவியின் ஏக்கம்."), loan_terms={})
    assert "tamil_pure" not in result.evidence.get("failed_checks", [])

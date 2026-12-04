"""Tests for the அறம் gate (D2).

The gate is deterministic and consumes an already-validated PulavarAnswer.
"""

from avai.gates import aram_gate, porul_gate
from avai.harness import MuppalGate
from avai.output_contract import attach_mupporul, run_muppal_harness
from avai.schemas import (
    MudhalPorul,
    PulavarAnswer,
    PulavarCitation,
    PulavarSourceMetadata,
)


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


def test_purity_failure_is_flagged_and_never_rewritten():
    # B3: flag, never rewrite. The gate names the offending word and leaves the
    # answer text exactly as the model produced it.
    original = "இந்த ஜனம் தலைவியின் ஏக்கம்."
    answer = _answer(text=original, citations=[_citation()])
    result = aram_gate(answer)
    assert result.passed is False
    assert result.evidence["impure_terms"] == ["ஜனம்"]
    assert answer.answer_text == original


def test_impure_answer_fails_the_harness_on_the_flag_alone():
    answer = _answer(text="இந்த தர்மம் தலைவியின் ஏக்கம்.", citations=[_citation()])
    harness = run_muppal_harness(answer)
    assert harness.aram.passed is False
    assert harness.aram.evidence["impure_terms"] == ["தர்மம்"]
    assert harness.overall is False


# --------------------------------------------------------------------------- #
# இன்பம் gate (D4)
# --------------------------------------------------------------------------- #

from avai.gates import inbam_gate  # noqa: E402


def test_inbam_gate_is_inbam():
    result = inbam_gate(_answer())
    assert result.gate is MuppalGate.INBAM


def test_natural_tamil_passes():
    result = inbam_gate(
        _answer(text="குறிஞ்சி நிலத்தில் தலைவியும் தலைவனும் கூடினர். மலையும் அருவியும் சான்று.")
    )
    assert result.passed is True
    assert result.evidence["tamil_ratio"] == 1.0


def test_english_answer_fails_tamil_ratio():
    result = inbam_gate(_answer(text="The heroine waits for the hero in the hills."))
    assert result.passed is False
    assert "tamil_ratio" in result.evidence["failed_checks"]


def test_overlong_sentence_fails():
    long_sentence = "குறிஞ்சி " * 60  # single sentence, no terminator
    result = inbam_gate(_answer(text=long_sentence))
    assert result.passed is False
    assert "sentence_length" in result.evidence["failed_checks"]


def test_repeated_ngram_fails():
    repeated = "தலைவி தலைவன் கூடினர் மலையில் அருவியில் " * 3
    result = inbam_gate(_answer(text=repeated))
    assert result.passed is False
    assert "no_repetition" in result.evidence["failed_checks"]
    assert result.evidence["repeated_ngram"]


def test_inbam_score_is_fraction():
    result = inbam_gate(_answer(text="The heroine waits."))
    # ratio fails, sentence length passes, repetition passes -> 2/3.
    assert result.score == round(2 / 3, 6) or abs(result.score - 2 / 3) < 1e-9


# --------------------------------------------------------------------------- #
# பொருள் gate (Track C)
# --------------------------------------------------------------------------- #


def _cited_answer(*, tinai: str = "kurinji", with_mupporul: bool = True) -> PulavarAnswer:
    citation = PulavarCitation(
        citation_id="[^c1]",
        source_id="kurunthokai_100",
        source=PulavarSourceMetadata(
            source_id="kurunthokai_100",
            tinai=tinai,
            verified=True,
        ),
        is_valid=True,
    )
    answer = PulavarAnswer(
        answer_text="kurunthokai_100 குறிஞ்சி திணையைச் சேர்ந்தது.",
        citations=[citation],
        evidence_status="verified",
    )
    return attach_mupporul(answer) if with_mupporul else answer


def test_porul_gate_is_porul():
    result = porul_gate(_cited_answer())
    assert result.gate is MuppalGate.PORUL


def test_porul_gate_passes_with_attached_data():
    answer = _cited_answer()
    assert answer.mupporul is not None
    assert answer.mupporul.mudhalporul.nilam
    result = porul_gate(answer)
    assert result.passed is True
    assert result.evidence["tinai"] == "kurinji"


def test_porul_gate_fails_when_mupporul_is_missing():
    result = porul_gate(_cited_answer(with_mupporul=False))
    assert result.passed is False
    assert result.evidence["failed_checks"] == ["mupporul_present"]


def test_porul_gate_fails_when_nilam_is_missing():
    answer = _cited_answer()
    answer = answer.model_copy(
        update={
            "mupporul": answer.mupporul.model_copy(
                update={
                    "mudhalporul": MudhalPorul(
                        nilam="",
                        perumpozhudhu=answer.mupporul.mudhalporul.perumpozhudhu,
                        sirupozhudhu=answer.mupporul.mudhalporul.sirupozhudhu,
                        sources=answer.mupporul.mudhalporul.sources,
                    )
                }
            )
        }
    )
    result = porul_gate(answer)
    assert result.passed is False
    assert "nilam_present" in result.evidence["failed_checks"]


def test_porul_gate_allows_greeting_and_abstention():
    greeting = PulavarAnswer(answer_text="வணக்கம், நலமா?")
    assert porul_gate(greeting).passed is True

    abstained = PulavarAnswer(
        answer_text="சான்றுகள் இல்லை",
        is_abstained=True,
        evidence_status="abstained",
    )
    assert porul_gate(abstained).passed is True

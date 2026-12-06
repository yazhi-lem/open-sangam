"""#157: user-facing Tamil reasons for the முப்பால் gates.

Deterministic; no model calls.
"""

import re

import pytest

from avai.citation_validator import ABSTENTION_MESSAGES_TA, verify_tamil_purity
from avai.evals.harness_acceptance import GOLD, RED_TEAM, evaluate_harness_acceptance, run_case
from avai.gates import aram_gate, inbam_gate, porul_gate
from avai.output_contract import HARNESS_REJECTION_TEXT
from avai.reasons_ta import ALL_TEMPLATES, ARAM_TEMPLATES, PORUL_TEMPLATES
from avai.schemas import PulavarAnswer, PulavarCitation, PulavarSourceMetadata

_SLOT = re.compile(r"\{[a-z_]+\}")


@pytest.mark.parametrize("template", ALL_TEMPLATES)
def test_reason_templates_are_pure_tamil(template):
    # A reason must not break the rule it enforces. Slots are filled at run time.
    report = verify_tamil_purity(_SLOT.sub("", template))
    assert report.is_pure, report.offending_terms


@pytest.mark.parametrize("key", sorted(ABSTENTION_MESSAGES_TA))
def test_abstention_messages_are_pure_tamil(key):
    assert verify_tamil_purity(ABSTENTION_MESSAGES_TA[key]).is_pure


def test_harness_rejection_text_is_pure_tamil():
    assert verify_tamil_purity(HARNESS_REJECTION_TEXT).is_pure


def _answer(text: str, **extra) -> PulavarAnswer:
    return PulavarAnswer(answer_text=text, evidence_status=extra.pop("evidence_status", "verified"), **extra)


def test_passing_gates_have_no_reasons():
    answer = _answer("வணக்கம், நலமா?")
    assert aram_gate(answer).reasons == ()
    assert inbam_gate(answer).reasons == ()


def test_loan_reason_names_the_word_and_its_replacement():
    result = aram_gate(_answer("இதன் அர்த்தம் புணர்தல்."))
    assert result.passed is False
    assert result.reasons == ("«அர்த்தம்» என்பது வடசொல்; «பொருள்» என்று தமிழில் எழுதுக.",)
    assert result.evidence["impure_spans"][0]["replacement"] == "பொருள்"


def test_grantha_reason_names_the_word():
    result = aram_gate(_answer("ஜலம் ஓடியது."))
    assert any("«ஜலம்»" in reason and "வடவெழுத்து" in reason for reason in result.reasons)


def test_each_impure_word_gets_its_own_reason():
    result = aram_gate(_answer("தர்மம் ஜலம் அர்த்தம்."))
    assert len(result.reasons) == 3


def test_evidence_status_reason_is_in_tamil():
    result = aram_gate(_answer("இது குறிஞ்சிப் பாடல்.", evidence_status="unsupported"))
    joined = " ".join(result.reasons)
    assert "சான்று ஆதரவு இல்லை" in joined
    assert "unsupported" not in joined


def test_verified_quote_is_shielded_from_the_purity_scan():
    quote = "ஞானம் உடையார்"
    citation = PulavarCitation(
        citation_id="[^1]",
        source_id="naladiyar_1",
        source=PulavarSourceMetadata(source_id="naladiyar_1", matched_quote=quote, verified=True),
        quote=quote,
        is_valid=True,
    )
    shielded = aram_gate(_answer(f"பாடல் «{quote}» என்கிறது [^1].", citations=[citation]))
    assert shielded.passed is True
    # The same words outside a verified quote still fail.
    assert aram_gate(_answer("அவனுக்கு ஞானம் உண்டு.")).passed is False


def test_invalid_citation_does_not_shield_its_quote():
    citation = PulavarCitation(citation_id="[^1]", source_id="x_1", quote="ஞானம்", is_valid=False)
    result = aram_gate(_answer("ஞானம் [^1].", citations=[citation]))
    assert "impure_terms" in result.evidence


def test_porul_reason_names_the_missing_element():
    citation = PulavarCitation(citation_id="[^1]", source_id="kurunthokai_100", is_valid=True)
    result = porul_gate(_answer("இது குறிஞ்சிப் பாடல் [^1].", citations=[citation]))
    assert result.reasons == (PORUL_TEMPLATES["mupporul_present"],)


def test_inbam_reason_reports_the_measured_ratio():
    result = inbam_gate(_answer("This answer is in English only."))
    assert any("0%" in reason for reason in result.reasons)


def test_aram_templates_cover_every_aram_check():
    for check in ("not_abstained", "citations_valid", "evidence_status"):
        assert check in ARAM_TEMPLATES


# --------------------------------------------------------------------------- #
# Acceptance set: gold passes, red-team fails with a reason that names the cause.
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("case", GOLD, ids=lambda case: case.case_id)
def test_gold_case_passes_the_harness(case):
    result = run_case(case)
    assert result.passed, result.detail


@pytest.mark.parametrize("case", RED_TEAM, ids=lambda case: case.case_id)
def test_red_team_case_fails_with_a_named_tamil_reason(case):
    result = run_case(case)
    assert result.passed, result.detail


def test_acceptance_report_is_clean():
    report = evaluate_harness_acceptance()
    assert report["failures"] == []
    assert report["gold"] >= 5 and report["red_team"] >= 7

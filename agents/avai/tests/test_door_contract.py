"""End-to-end door contract: ``finalize_text`` is the single decision point.

These tests exist because the post-merge audit found a gap between the citation
validator and the door: a correctly cited answer for a poem whose tiṇai is not
recorded in the corpus passed ``PulavarCitationValidator.validate_answer`` and
was then rejected by the porul gate, so the user received the
"insufficient evidence" abstention for a correct answer
(``purananooru_001``; poet null, tiṇai ``unknown``).

Every case here runs the *real* path — ``finalize_text`` — rather than calling
the validator alone. The distinction matters: the gold set used to exercise the
validator only, which is why this defect survived a green evaluation.
"""

from __future__ import annotations

import pytest

from avai.citation_validator import (
    ABSTENTION_MESSAGES_TA,
    PulavarCitationValidator,
)
from avai.gates import porul_gate
from avai.harness import MuppalGate
from avai.output_contract import HARNESS_REJECTION_TEXT, finalize_text
from avai.schemas import (
    PulavarAnswer,
    PulavarCitation,
    PulavarSourceMetadata,
)

_QUERY_URAI = (
    "புறநானூறு 1-ஆம் பாடலைப் பற்றிய தகவல்களைத் தருக. அதன் திணை, "
    "பாடிய புலவர், பாடலின் கருத்து மற்றும் ஆதாரங்களைக் குறிப்பிடுக."
)
_QUERY_TINAI = "குறுந்தொகை 100-ஆம் பாடலின் திணை மற்றும் பாடிய புலவர் யார்?"

# A cited claim about purananooru_001 that the corpus text supports. The record
# has tiṇai "unknown" and poet null; neither is asserted here.
_PURA_CITED = (
    "இப்பாடல் சிவபெருமானின் தவக்கோலத்தை விவரிக்கிறது; கொன்றை மாலை, "
    "வெள்ளைக் காளை, பிறை ஆகியவை அவன் அடையாளங்கள் [purananooru_001]."
)

# The same poem, with an assertion the corpus cannot support (it records no tiṇai
# for any Purananuru poem this answer cites).
_PURA_TINAI_CLAIM = "இப்பாடல் முல்லைத் திணையைச் சேர்ந்தது [purananooru_001]."

# A known-tiṇai poem (kurinji) that keeps the full mupporul path.
_KURI_CITED = (
    "குறுந்தொகை 100-ஆம் பாடல் குறிஞ்சித் திணையைச் சேர்ந்தது; "
    "கபிலர் பாடியது [kurunthokai_100]."
)


def _door(text: str, query: str):
    return finalize_text(text, user_query=query)


def _cited_answer(tinai: str, *, with_mupporul: bool) -> PulavarAnswer:
    """A minimal validated answer, for the porul gate in isolation."""
    citation = PulavarCitation(
        citation_id="[^c1]",
        source_id="purananooru_001",
        source=PulavarSourceMetadata(
            source_id="purananooru_001",
            tinai=tinai,
            verified=True,
        ),
        is_valid=True,
    )
    answer = PulavarAnswer(
        answer_text="இப்பாடல் இறைவனின் தவக் கோலத்தை விவரிக்கிறது.",
        citations=[citation],
        evidence_status="verified",
    )
    return answer


# --------------------------------------------------------------------------- #
# Case A — Purananuru 1: valid citation, tiṇai not recorded
# --------------------------------------------------------------------------- #


def test_a_unknown_thinai_cited_answer_is_delivered():
    """A correct, cited Purananuru answer must reach the user.

    Mupporul cannot be derived from a tiṇai the corpus does not record, so the
    porul gate must report "not applicable" instead of failing the answer.
    """
    final = _door(_PURA_CITED, _QUERY_URAI)

    assert final.blocked is False
    assert final.answer.is_abstained is False
    assert final.harness.overall is True
    assert [citation.source_id for citation in final.answer.citations] == [
        "purananooru_001"
    ]
    assert final.harness.porul.evidence["status"] == "thinai_not_recorded"
    assert final.enforcement_text == final.response_text


def test_a_unknown_thinai_is_never_reported_as_a_known_thinai():
    """The profile of the cited source is reported as unrecorded, not guessed."""
    # The citation's tiṇai comes from the corpus record itself.
    final = _door(_PURA_CITED, _QUERY_URAI)
    evidence = final.harness.porul.evidence

    assert evidence["tinai"] is None
    assert evidence["tinais"] == ["unknown"]


# --------------------------------------------------------------------------- #
# Case B — known tiṇai keeps the full mupporul path
# --------------------------------------------------------------------------- #


def test_b_known_thinai_cited_answer_is_delivered():
    final = _door(_KURI_CITED, _QUERY_TINAI)

    assert final.blocked is False
    assert final.answer.is_abstained is False
    assert final.answer.mupporul is not None
    assert final.harness.porul.passed is True
    # A recorded tiṇai takes the normal mupporul route, not the not-recorded one.
    assert final.harness.porul.evidence.get("status") != "thinai_not_recorded"


# --------------------------------------------------------------------------- #
# Case C — an unsupported tiṇai claim is still rejected
# --------------------------------------------------------------------------- #


def test_c_unsupported_thinai_claim_is_still_rejected():
    final = _door(_PURA_TINAI_CLAIM, _QUERY_URAI)

    assert final.answer.is_abstained is True
    assert final.answer.abstention_reason == "insufficient_evidence"
    assert final.enforcement_text == ABSTENTION_MESSAGES_TA["insufficient_evidence"]
    assert final.blocked is False  # an abstention is the safe outcome, not a block


# --------------------------------------------------------------------------- #
# Case D — insufficient evidence
# --------------------------------------------------------------------------- #


def test_d_uncited_answer_abstains_as_insufficient_evidence():
    final = _door(
        "இப்பாடல் சிவபெருமானின் தவக்கோலத்தை விவரிக்கிறது.", _QUERY_URAI
    )

    assert final.answer.is_abstained is True
    assert final.answer.abstention_reason == "insufficient_evidence"
    assert final.answer.citations == []


# --------------------------------------------------------------------------- #
# Case E — the validator can pass an answer the harness must still reject
# --------------------------------------------------------------------------- #


def test_e_validator_success_can_still_be_rejected_by_the_harness():
    """The door is the decision point, not the validator.

    A Grantha loan word passes citation validation and is rejected by அறம்.
    This keeps the distinction explicit: agreeing with the validator is
    necessary, never sufficient.
    """
    impure = _KURI_CITED.replace("கபிலர்", "ஸ்ரீ கபிலர்")
    validator = PulavarCitationValidator()

    validated = validator.validate_answer(impure, user_query=_QUERY_TINAI)
    assert validated.is_abstained is False  # validator: success

    final = _door(impure, _QUERY_TINAI)
    assert final.blocked is True
    assert final.answer.is_abstained is False
    assert final.harness.aram.evidence["failed_checks"] == ["tamil_pure"]
    assert final.enforcement_text == HARNESS_REJECTION_TEXT


# --------------------------------------------------------------------------- #
# Porul gate in isolation
# --------------------------------------------------------------------------- #


def test_porul_gate_passes_as_not_applicable_when_thinai_is_not_recorded():
    result = porul_gate(_cited_answer("unknown", with_mupporul=False))

    assert result.gate is MuppalGate.PORUL
    assert result.passed is True
    assert result.reasons == ()
    assert result.evidence["status"] == "thinai_not_recorded"
    assert "failed_checks" not in result.evidence


def test_porul_gate_still_fails_a_known_thinai_without_mupporul():
    """Unknown tiṇai is the only exemption; a known one still needs mupporul."""
    result = porul_gate(_cited_answer("kurinji", with_mupporul=False))

    assert result.passed is False
    assert result.evidence["failed_checks"] == ["mupporul_present"]


def test_porul_gate_still_fails_when_no_thinai_is_carried_at_all():
    """A citation with no tiṇai at all is not silently treated as "unknown"."""
    result = porul_gate(_cited_answer("", with_mupporul=False))

    assert result.passed is False
    assert result.evidence["failed_checks"] == ["mupporul_present"]


# --------------------------------------------------------------------------- #
# The gold set must score the door, not only the validator
# --------------------------------------------------------------------------- #


def test_gold_set_scores_the_complete_finalization_path(monkeypatch):
    """Regression for the evaluation gap found in the audit.

    ``evaluate_gold_set`` used to call ``PulavarCitationValidator`` directly, so
    a case the door rejects (gold_lit_03) was reported as accepted. This pins
    the evaluation to ``finalize_text``: reverting it fails here.
    """
    from avai.evals import eval_pulavar_citations as evaluator

    calls = {"count": 0}
    real_finalize = evaluator.finalize_text

    def counting_finalize(*args, **kwargs):
        calls["count"] += 1
        return real_finalize(*args, **kwargs)

    monkeypatch.setattr(evaluator, "finalize_text", counting_finalize)
    results = evaluator.evaluate_gold_set(verbose=False)

    assert calls["count"] == len(evaluator.GOLD_SET_CASES)
    assert results["overall_passed_cases"] == results["total_cases"]


# --------------------------------------------------------------------------- #
# D1 — an unrecorded tiṇai may not be classified by an explicit assertion
#
# The N/A path must deliver factual answers about these poems, but it must not
# turn "the poem's text mentions குறிஞ்சி" into "the poem is குறிஞ்சித் திணை".
# malipadukadam_17 has no recorded tiṇai and its urai mentions
# "முருகன் குறிஞ்சிக்கடவுள்", so the word is present without the classification.
# --------------------------------------------------------------------------- #

_QUERY_MALA = "மலைபடுகடாம் 17-ஆம் பாடலைப் பற்றிக் கூறுக."
_MALA_CITED = (
    "இப்பாடலில் உயர்ந்த கற்பாறை, யானை, மழை ஆகியவை விவரிக்கப்படுகின்றன "
    "[malaipadukadam_17]."
)
_MALA_TINAI_CLAIMS = (
    "இப்பாடல் குறிஞ்சித் திணையைச் சேர்ந்தது [malaipadukadam_17].",
    "இதன் திணை: குறிஞ்சி [malaipadukadam_17].",
)


@pytest.mark.parametrize("claim", _MALA_TINAI_CLAIMS)
def test_d1_classifying_an_unrecorded_tinai_is_not_delivered(claim):
    final = _door(claim, _QUERY_MALA)

    public = final.public_answer
    assert public.is_abstained is True
    assert public.abstention_reason == "insufficient_evidence"
    assert public.citations == []
    assert public.answer_text == ABSTENTION_MESSAGES_TA["insufficient_evidence"]
    assert final.blocked is False  # an abstention is the safe outcome


def test_d1_factual_answer_about_the_same_record_is_still_delivered():
    final = _door(_MALA_CITED, _QUERY_MALA)

    assert final.blocked is False
    assert final.answer.is_abstained is False
    assert final.harness.porul.evidence["status"] == "thinai_not_recorded"
    assert [c.source_id for c in final.answer.citations] == ["malaipadukadam_17"]


def test_d1_grounding_rejects_an_explicit_classification_when_unrecorded():
    from avai.citation_validator import check_claim_grounding
    from avai.tools import get_verse

    verse = get_verse("malaipadukadam_17")
    ok, note = check_claim_grounding("இப்பாடல் குறிஞ்சித் திணையைச் சேர்ந்தது", verse)

    assert ok is False
    assert note and "tiṇai" in note


def test_d1_grounding_allows_textual_discussion_of_the_same_word():
    from avai.citation_validator import check_claim_grounding
    from avai.tools import get_verse

    verse = get_verse("malaipadukadam_17")
    ok, _ = check_claim_grounding("இப்பாடலில் குறிஞ்சிக் கடவுள் போற்றப்படுகிறார்", verse)

    assert ok is True


def test_d1_grounding_still_accepts_a_recorded_classification():
    from avai.citation_validator import check_claim_grounding
    from avai.tools import get_verse

    verse = get_verse("kurunthokai_100")  # tinai: kurinji
    ok, _ = check_claim_grounding("இப்பாடல் குறிஞ்சித் திணையைச் சேர்ந்தது", verse)

    assert ok is True


# --------------------------------------------------------------------------- #
# D2 — defensive handling of a non-string tiṇai value
# --------------------------------------------------------------------------- #


def test_d2_malformed_nonstring_tinai_is_not_exempted_and_does_not_crash():
    from avai.gates import _cited_tinais

    malformed = PulavarSourceMetadata.model_construct(
        source_id="purananooru_001", tinai=7, verified=True
    )
    citation = PulavarCitation(
        citation_id="[^c1]",
        source_id="purananooru_001",
        source=malformed,
        is_valid=True,
    )
    answer = PulavarAnswer(
        answer_text="இப்பாடல் இறைவனின் தவக் கோலத்தை விவரிக்கிறது.",
        citations=[citation],
        evidence_status="verified",
    )

    assert _cited_tinais(answer) == {""}
    result = porul_gate(answer)
    assert result.passed is False
    assert result.evidence["failed_checks"] == ["mupporul_present"]


# --------------------------------------------------------------------------- #
# Exemption edges — only the corpus sentinel, only valid cited records
# --------------------------------------------------------------------------- #


def _citation(source_id: str, tinai, *, valid: bool = True, with_source: bool = True):
    source = (
        PulavarSourceMetadata(source_id=source_id, tinai=tinai, verified=True)
        if with_source
        else None
    )
    return PulavarCitation(
        citation_id=f"[^{source_id}]", source_id=source_id, source=source, is_valid=valid
    )


def _answer_with(*citations) -> PulavarAnswer:
    return PulavarAnswer(
        answer_text="இப்பாடல் இறைவனின் தவக் கோலத்தை விவரிக்கிறது.",
        citations=list(citations),
        evidence_status="verified",
    )


def test_duplicate_unknown_citations_are_exempt():
    answer = _answer_with(
        _citation("purananooru_001", "unknown"),
        _citation("purananooru_001", "unknown"),
    )
    assert porul_gate(answer).evidence["status"] == "thinai_not_recorded"


def test_mixed_known_and_unknown_citations_are_not_exempt():
    answer = _answer_with(
        _citation("purananooru_001", "unknown"),
        _citation("kurunthokai_100", "kurinji"),
    )
    result = porul_gate(answer)
    assert result.passed is False
    assert result.evidence["failed_checks"] == ["mupporul_present"]


def test_invalid_only_citations_are_not_exempt():
    result = porul_gate(_answer_with(_citation("purananooru_001", "unknown", valid=False)))
    assert result.passed is False


def test_citation_without_source_is_not_exempt():
    result = porul_gate(
        _answer_with(_citation("purananooru_001", "unknown", with_source=False))
    )
    assert result.passed is False


@pytest.mark.parametrize("tinai", [None, "", "   "])
def test_none_and_blank_tinai_are_not_exempt(tinai):
    result = porul_gate(_answer_with(_citation("purananooru_001", tinai)))
    assert result.passed is False
    assert result.evidence["failed_checks"] == ["mupporul_present"]


@pytest.mark.parametrize("tinai", [" Unknown ", "UNKNOWN", "unknown\n"])
def test_the_unknown_sentinel_is_normalised(tinai):
    result = porul_gate(_answer_with(_citation("purananooru_001", tinai)))
    assert result.passed is True
    assert result.evidence["status"] == "thinai_not_recorded"


def test_the_unrecorded_tinai_sentinel_is_exactly_unknown():
    from avai.gates import _UNRECORDED_TINAI

    assert _UNRECORDED_TINAI == frozenset({"unknown"})


def test_case_a_public_answer_is_the_delivered_answer():
    final = _door(_PURA_CITED, _QUERY_URAI)
    public = final.public_answer

    assert public is final.answer
    assert public.is_abstained is False
    assert [c.source_id for c in public.citations] == ["purananooru_001"]
    assert public.answer_text == final.response_text


def test_case_e_public_answer_is_a_safe_abstention_without_citations():
    impure = _KURI_CITED.replace("கபிலர்", "ஸ்ரீ கபிலர்")
    final = _door(impure, _QUERY_TINAI)
    public = final.public_answer

    assert final.blocked is True
    assert public.is_abstained is True
    assert public.abstention_reason == "harness_rejected"
    assert public.citations == []
    assert public.answer_text == HARNESS_REJECTION_TEXT


def test_the_exemption_does_not_fire_when_mupporul_is_present():
    from avai.output_contract import _mupporul_from_tinai

    answer = _cited_answer("unknown", with_mupporul=False).model_copy(
        update={"mupporul": _mupporul_from_tinai("kurinji")}
    )
    result = porul_gate(answer)

    assert result.passed is True
    assert result.evidence.get("status") != "thinai_not_recorded"
    assert result.evidence["checks"]["mupporul_present"] is True


# --------------------------------------------------------------------------- #
# A/B — claim-level classification guard: all sources, factual or not
#
# The per-citation guard let a claim through when it also cited a poem of the
# asserted tiṇai, and only factual claims were guarded, so a classification
# phrased as a question was delivered. The guard now evaluates the complete
# resolved set for the claim, independently of the factual-claim heuristic.
# --------------------------------------------------------------------------- #

_QUERY_MULLAI_CLAIM = "மலைபடுகடாம் 17-ஆம் பாடலின் திணை யாது?"
_MUL_KNOWN = "ainkurunooru_401"  # tinai: mullai
_MAL = "malaipadukadam_17"       # tinai: unknown


def _asserted_abstention(public) -> None:
    assert public.is_abstained is True
    assert public.abstention_reason == "insufficient_evidence"
    assert public.citations == []
    assert public.answer_text == ABSTENTION_MESSAGES_TA["insufficient_evidence"]


def test_a_classification_with_a_matching_known_citation_is_rejected():
    claim = (
        f"இப்பாடல் முல்லைத் திணையைச் சேர்ந்தது [{_MAL}] [{_MUL_KNOWN}]."
    )
    _asserted_abstention(_door(claim, _QUERY_MULLAI_CLAIM).public_answer)


def test_a_classification_with_the_known_citation_first_is_rejected():
    claim = (
        f"இப்பாடல் முல்லைத் திணையைச் சேர்ந்தது [{_MUL_KNOWN}] [{_MAL}]."
    )
    _asserted_abstention(_door(claim, _QUERY_MULLAI_CLAIM).public_answer)


def test_duplicate_unknown_citations_do_not_rescue_a_classification():
    claim = f"இப்பாடல் குறிஞ்சித் திணையைச் சேர்ந்தது [{_MAL}] [{_MAL}]."
    _asserted_abstention(_door(claim, _QUERY_MULLAI_CLAIM).public_answer)


def test_a_question_form_classification_is_rejected():
    claim = f"இப்பாடல் குறிஞ்சித் திணையைச் சேர்ந்ததா [{_MAL}]?"
    _asserted_abstention(_door(claim, _QUERY_MULLAI_CLAIM).public_answer)


def test_an_ordinary_question_about_tinai_is_not_falsely_rejected():
    claim = f"இப்பாடலின் திணை யாது [{_MAL}]?"
    final = _door(claim, _QUERY_MULLAI_CLAIM)

    assert final.public_answer.is_abstained is False
    assert final.blocked is False
    assert [c.source_id for c in final.public_answer.citations] == [_MAL]


def test_a_correct_classification_on_a_recorded_tinai_is_still_delivered():
    claim = "இப்பாடல் குறிஞ்சித் திணையைச் சேர்ந்தது [kurunthokai_100]."
    final = _door(claim, "குறுந்தொகை 100-ஆம் பாடலின் திணை யாது?")

    assert final.public_answer.is_abstained is False
    assert final.blocked is False
    assert "திணையைச் சேர்ந்தது" in final.public_answer.answer_text
    assert [c.source_id for c in final.public_answer.citations] == ["kurunthokai_100"]


def test_a_mixed_answer_drops_the_unsupported_classification():
    text = (
        _MALA_CITED
        + "\n"
        + f"இப்பாடல் குறிஞ்சித் திணையைச் சேர்ந்தது [{_MAL}]."
    )
    final = _door(text, _QUERY_MALA)
    public = final.public_answer

    assert public.is_abstained is False
    assert "திணையைச் சேர்ந்தது" not in public.answer_text
    assert "கற்பாறை" in public.answer_text
    assert [c.source_id for c in public.citations] == [_MAL]


# --------------------------------------------------------------------------- #
# Task 1 — footnote definitions cannot carry unvalidated prose
#
# Footnote targets are references, not a second body: `[^1]: verse_id` is the
# contract. A target that also contains prose was appended verbatim to the
# delivered answer, so an unsupported classification could travel there
# without ever being validated as a claim.
# --------------------------------------------------------------------------- #

_FOOTNOTE_BODY = "இப்பாடலில் கற்பாறை, யானை, மழை விவரிக்கப்படுகின்றன [^1]."
_FOOTNOTE_CLASSIFICATION = "இப்பாடல் முல்லைத் திணையைச் சேர்ந்தது."


def test_markdown_footnote_prose_cannot_smuggle_a_classification():
    text = _FOOTNOTE_BODY + "\n\n" + f"[^1]: {_MAL} {_FOOTNOTE_CLASSIFICATION}"
    public = _door(text, _QUERY_MULLAI_CLAIM).public_answer

    assert public.is_abstained is False
    assert _FOOTNOTE_CLASSIFICATION.split(".")[0] not in public.answer_text
    assert [c.source_id for c in public.citations] == [_MAL]
    assert f"[^1]: {_MAL}" in public.answer_text


def test_json_raw_footnotes_cannot_smuggle_a_classification():
    import json as _json

    proposal = _json.dumps(
        {
            "answer_text": _FOOTNOTE_BODY,
            "claims": [
                {
                    "claim_id": "c1",
                    "claim_text": _FOOTNOTE_BODY,
                    "citation_ids": ["1"],
                }
            ],
            "raw_footnotes": {
                "1": f"{_MAL} {_FOOTNOTE_CLASSIFICATION}",
            },
        },
        ensure_ascii=False,
    )
    public = _door(proposal, _QUERY_MULLAI_CLAIM).public_answer

    assert public.is_abstained is False
    assert _FOOTNOTE_CLASSIFICATION.split(".")[0] not in public.answer_text
    assert [c.source_id for c in public.citations] == [_MAL]
    assert f"[^1]: {_MAL}" in public.answer_text


def test_a_reference_only_footnote_is_still_delivered():
    text = _FOOTNOTE_BODY + "\n\n" + f"[^1]: {_MAL}"
    public = _door(text, _QUERY_MULLAI_CLAIM).public_answer

    assert public.is_abstained is False
    assert f"[^1]: {_MAL}" in public.answer_text
    assert [c.source_id for c in public.citations] == [_MAL]


def test_an_invalid_footnote_reference_is_not_a_bypass():
    text = _FOOTNOTE_BODY + "\n\n[^1]: no_such_poem_999"
    public = _door(text, _QUERY_MULLAI_CLAIM).public_answer

    assert public.is_abstained is True
    assert public.abstention_reason == "fabricated_reference"
    assert public.citations == []


# --------------------------------------------------------------------------- #
# Task 2 — a concept request is not a classification of the cited poem
# --------------------------------------------------------------------------- #

_CONCEPT_REQUEST = "குறிஞ்சி திணை பற்றிக் கூறுக [malaipadukadam_17]"


def test_a_concept_request_is_not_treated_as_a_classification():
    final = _door(_CONCEPT_REQUEST, _QUERY_MULLAI_CLAIM)
    public = final.public_answer

    assert public.is_abstained is False
    assert final.blocked is False
    assert [c.source_id for c in public.citations] == [_MAL]
    assert "பற்றிக் கூறுக" in public.answer_text


def test_a_concept_request_about_a_recorded_tinai_is_delivered():
    text = "குறிஞ்சி திணை பற்றிக் கூறுக [kurunthokai_100]"
    public = _door(text, "குறுந்தொகை 100-ஆம் பாடலின் திணை விவரிக்க.").public_answer

    assert public.is_abstained is False
    assert [c.source_id for c in public.citations] == ["kurunthokai_100"]


@pytest.mark.parametrize(
    "claim",
    [
        f"இப்பாடல் குறிஞ்சித் திணையைச் சேர்ந்தது [{_MAL}].",
        f"இப்பாடல் குறிஞ்சித் திணையைச் சேர்ந்ததா [{_MAL}]?",
        f"இதன் திணை: குறிஞ்சி [{_MAL}].",
    ],
)
def test_explicit_classifications_remain_rejected_after_the_refinement(claim):
    _asserted_abstention(_door(claim, _QUERY_MULLAI_CLAIM).public_answer)


def test_a_non_string_footnote_target_abstains_without_crashing():
    """A JSON ``raw_footnotes`` map can carry a non-string target."""
    import json as _json

    proposal = _json.dumps(
        {
            "answer_text": _FOOTNOTE_BODY,
            "claims": [
                {"claim_id": "c1", "claim_text": _FOOTNOTE_BODY, "citation_ids": ["1"]}
            ],
            "raw_footnotes": {"1": 42},
        },
        ensure_ascii=False,
    )
    public = _door(proposal, _QUERY_MULLAI_CLAIM).public_answer

    assert public.is_abstained is True
    assert public.abstention_reason == "fabricated_reference"
    assert public.citations == []

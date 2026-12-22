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
    return finalize_text(text, user_query=query, strict=True)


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
    """Round 8 reversed the all-or-nothing rule.

    ``attach_mupporul`` leaves the subject unresolved for one unrecorded
    citation exactly as it does for an unrecorded-only set, so failing a mixed
    set rejected a correct two-poem answer (one unknown, one recorded) that
    asserted no classification. The exemption now fires for *some* unrecorded
    citation, and only when mupporul could not be derived.
    """
    answer = _answer_with(
        _citation("purananooru_001", "unknown"),
        _citation("kurunthokai_100", "kurinji"),
    )
    result = porul_gate(answer)
    assert result.passed is True
    assert result.evidence["status"] == "thinai_not_recorded"
    assert result.evidence["unrecorded_tinais"] == ["unknown"]


def test_two_recorded_tinais_are_still_not_exempt():
    """The ambiguity the model must resolve: two recorded tiṇais, no mupporul."""
    answer = _answer_with(
        _citation("kurunthokai_100", "kurinji"),
        _citation("ainkurunooru_401", "mullai"),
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


# --------------------------------------------------------------------------- #
# Review round 2 — B: an unsupported poet attribution is not delivered
#
# purananooru_001 records no poet (poet: null), and every purananooru record is
# the same. ``verify_poet_attribution`` returns True when no hint is supplied,
# and a name outside ``_POET_NORMALIZATION`` supplies none, so an unknown name
# for a null-poet record used to ship as ``verified``. The claim-level guard
# reads the claim instead of the hint map.
# --------------------------------------------------------------------------- #

_PURA_POET_CLAIM = (
    "புறநானூற்றின் கடவுள் வாழ்த்துப் பாடலான முதல் பாடலைப் பாடியவர் "
    "பாரதம் பாடிய பெருந்தேவனார் ஆவார் [purananooru_001]."
)


def test_a_named_poet_for_a_null_poet_record_is_not_delivered():
    _asserted_abstention(_door(_PURA_POET_CLAIM, _QUERY_URAI).public_answer)


def test_an_unknown_poet_name_is_not_rescued_by_the_hint_map():
    """The hole was names *outside* ``_POET_NORMALIZATION`` — the hint is None."""
    claim = "இப்பாடலைப் பாடியவர் மதுரைக் கணக்காயனார் [purananooru_001]."
    _asserted_abstention(_door(claim, _QUERY_URAI).public_answer)


def test_a_poet_question_does_not_produce_an_attribution():
    """Asked, not asserted: no name may be invented, in any outcome."""
    final = _door("இப்பாடலைப் பாடியவர் யார் [purananooru_001]?", _QUERY_URAI)
    public = final.public_answer

    assert public.is_abstained is False  # a question makes no factual claim
    assert "பெருந்தேவனார்" not in public.answer_text
    assert "பாரதம்" not in public.answer_text


_PURA_CONTEXT = (
    "இப்பாடலில் சிவபெருமானின் தவக்கோலம், கொன்றை மாலை, வெள்ளைக் காளை "
    "விவரிக்கப்படுகின்றன; "
)


@pytest.mark.parametrize(
    "tail",
    [
        "இப்பாடலைப் பாடிய புலவர் தெரியவில்லை",
        "இப்பாடலைப் பாடிய புலவர் யாரெனக் கூறுக",
    ],
)
def test_a_role_word_or_admission_is_not_treated_as_an_attribution(tail):
    """The claim shares content with the poem, so only the attribution guard
    can reject it: an admission ("not known") and a request are not
    attributions."""
    text = f"{_PURA_CONTEXT}{tail} [purananooru_001]."
    public = _door(text, _QUERY_URAI).public_answer

    assert public.is_abstained is False
    assert [c.source_id for c in public.citations] == ["purananooru_001"]


def test_the_same_claim_with_a_name_is_rejected():
    """The control for the pair above: same content, one added attribution."""
    text = f"{_PURA_CONTEXT}இதைப் பாடியவர் மதுரைக் கணக்காயனார் [purananooru_001]."
    _asserted_abstention(_door(text, _QUERY_URAI).public_answer)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("இப்பாடலைப் பாடியவர் பாரதம் பாடிய பெருந்தேவனார் ஆவார்", True),
        ("இதைப் பாடியவர் மதுரைக் கணக்காயனார்", True),
        ("இப்பாடல் புலவர் பெருந்தேவனார் பாடியது", True),
        ("இப்பாடலைப் பாடியவர் யார்?", False),
        ("இப்பாடலின் பாடியவர் என்பவர் யார்", False),
        ("சங்கப் புலவர் பற்றிக் கூறுக", False),
        ("இப்பாடலில் சிவபெருமானின் தவக்கோலம் விவரிக்கப்படுகிறது", False),
    ],
)
def test_the_poet_guard_reads_the_claim_not_the_hint_map(text, expected):
    from avai.citation_validator import _asserts_poet_attribution

    assert _asserts_poet_attribution(text) is expected


# --------------------------------------------------------------------------- #
# Review round 2 — P1: a classification the corpus *contradicts* is rejected
#
# Pre-existing, but it lived in the function this PR edits: the unrecorded guard
# only fired when the record had no tiṇai, so a wrong classification of a
# recorded poem passed on the poem-name overlap and shipped as ``verified``.
# --------------------------------------------------------------------------- #

_CONTRADICTED_CLAIM = "குறுந்தொகை 100-ஆம் பாடல் முல்லைத் திணையைச் சேர்ந்தது [kurunthokai_100]."


def test_a_contradicted_classification_on_a_recorded_tinai_is_not_delivered():
    _asserted_abstention(_door(_CONTRADICTED_CLAIM, "குறுந்தொகை 100 பற்றிக் கூறுக.").public_answer)


def test_grounding_rejects_a_contradicted_recorded_classification():
    from avai.citation_validator import check_claim_grounding
    from avai.tools import get_verse

    ok, note = check_claim_grounding(
        "இப்பாடல் முல்லைத் திணையைச் சேர்ந்தது", get_verse("kurunthokai_100")
    )

    assert ok is False
    assert note and "records 'kurinji'" in note


def test_a_contradiction_with_one_of_two_citations_is_rejected():
    """The guard reads the complete resolved set, not the first citation."""
    claim = (
        "இப்பாடல் முல்லைத் திணையைச் சேர்ந்தது "
        "[kurunthokai_100] [ainkurunooru_401]."
    )
    _asserted_abstention(_door(claim, "குறுந்தொகை 100 பற்றிக் கூறுக.").public_answer)


def test_a_correct_classification_through_the_grounding_api_is_still_accepted():
    from avai.citation_validator import check_claim_grounding
    from avai.tools import get_verse

    ok, note = check_claim_grounding(
        "இப்பாடல் குறிஞ்சித் திணையைச் சேர்ந்தது", get_verse("kurunthokai_100")
    )

    assert ok is True
    assert note is None


def test_the_akam_only_vocabulary_does_not_catch_a_puram_classification():
    """Documented gap, pinned so it cannot be mistaken for coverage.

    ``_TINAI_TA`` holds the five akam names; Purananooru — whose unrecorded
    tiṇai this PR makes deliverable — is puram tiṇai. Adding
    வெட்சி/வஞ்சி/உழிஞை/தும்பை/வாகை is a reviewed vocabulary change with a
    Tolkappiyam source and native review, so it is deliberately out of scope.
    The claim below shares textual content with the poem, so generic grounding
    does not catch it either: only the missing vocabulary would.
    """
    claim = (
        "இப்பாடலில் யானை, மழை, கற்பாறை விவரிக்கப்படுகின்றன; "
        "இது வெட்சித் திணையைச் சேர்ந்தது [malaipadukadam_17]."
    )
    public = _door(claim, _QUERY_MALA).public_answer

    assert public.is_abstained is False  # the known gap
    assert [c.source_id for c in public.citations] == [_MAL]


@pytest.mark.parametrize(
    "claim",
    [
        "இப்பாடல் முல்லை திணை கூறுகிறது [malaipadukadam_17].",
        "இப்பாடல் குறிஞ்சி திணை எனக் கூறுகிறது [malaipadukadam_17].",
        "இப்பாடல் குறிஞ்சி திணை குறிப்பிடுகிறது [malaipadukadam_17].",
    ],
)
def test_an_assertion_after_the_tinai_word_is_still_a_classification(claim):
    """P2: the bare stem "கூறு" matched inside "கூறுகிறது", so word order alone
    decided the verdict — the same meaning escaped when the verb came second."""
    _asserted_abstention(_door(claim, _QUERY_MULLAI_CLAIM).public_answer)


def test_word_order_does_not_change_the_classification_verdict():
    from avai.citation_validator import _asserted_tinai_term

    assert _asserted_tinai_term("இப்பாடல் முல்லை திணை கூறுகிறது") == "mullai"
    assert _asserted_tinai_term("இப்பாடல் முல்லை திணை எனக் கூறுகிறது") == "mullai"


def test_the_unrecorded_sentinel_is_shared_with_the_gate():
    """Nit 1: one definition, and the validator's set is wider by blank only."""
    from avai.citation_validator import (
        UNRECORDED_TINAI_SENTINEL,
        _UNRECORDED_TINAI_VALUES,
    )
    from avai.gates import _UNRECORDED_TINAI

    assert _UNRECORDED_TINAI == frozenset({UNRECORDED_TINAI_SENTINEL})
    assert _UNRECORDED_TINAI_VALUES - _UNRECORDED_TINAI == {""}


# --------------------------------------------------------------------------- #
# Review note: the guards must be total over malformed corpus records
#
# ``_verse_tinai_unrecorded`` called ``.strip()`` on the raw field, so a JSON
# record carrying an int or a list in ``tinai`` raised ``AttributeError`` inside
# ``validate_answer``. The gate side already normalised a non-string to blank;
# the validator side now does the same, so a malformed record can never crash
# the door and can never earn the exemption.
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("value", [42, ["unknown"], {"a": 1}, None, "  "])
def test_a_non_string_tinai_is_missing_metadata_and_never_crashes(value):
    from avai.citation_validator import (
        _recorded_tinai_mismatch,
        _verse_tinai_unrecorded,
    )

    verse = {"id": "purananooru_001", "tinai": value}

    assert _verse_tinai_unrecorded(verse) is True
    assert _recorded_tinai_mismatch("இப்பாடல் முல்லைத் திணையைச் சேர்ந்தது", verse) is None


@pytest.mark.parametrize("value", [42, ["புலவர்"], None])
def test_a_non_string_poet_is_missing_metadata_and_never_crashes(value):
    from avai.citation_validator import _verse_poet_unrecorded

    assert _verse_poet_unrecorded({"id": "purananooru_001", "poet": value}) is True


def test_a_malformed_corpus_record_does_not_crash_the_door(monkeypatch):
    """End-to-end: the public door returns an answer either way."""
    from avai.tools.corpus import get_verse
    from avai.citation_validator import verify_source

    verse = dict(get_verse("kurunthokai_100"))
    verse["tinai"] = 42
    verse["poet"] = ["கபிலர்"]
    monkeypatch.setattr(
        "avai.citation_validator.verify_source",
        lambda sid: verify_source(sid) if sid != "kurunthokai_100" else (True, verse, None),
    )

    public = _door(
        "இப்பாடல் கற்பாறை, யானை, மழை விவரிக்கப்படுகின்றன [kurunthokai_100].",
        "குறுந்தொகை 100 பற்றிக் கூறுக.",
    ).public_answer

    # A malformed record is missing metadata, so it is not a recorded tiṇai and
    # earns no exemption; what matters here is that no guard raised.
    assert isinstance(public.answer_text, str)


# --------------------------------------------------------------------------- #
# Review note: a dropped footnote definition must take its marker with it
#
# ``_footnote_reference_only`` keeps verse ids only, and validation accepts a
# target that resolves through ``verify_source`` without matching the id regex.
# Such a definition was dropped while the inline ``[^n]`` stayed in the answer,
# i.e. the delivered text cited a footnote that does not exist.
# --------------------------------------------------------------------------- #
def test_a_dropped_footnote_definition_takes_its_inline_marker_with_it(monkeypatch):
    from avai.tools.corpus import get_verse

    verse = get_verse(_MAL)
    # A target that resolves through the corpus but carries no
    # ``<work>_<number>`` id, so ``_footnote_reference_only`` keeps nothing.
    monkeypatch.setattr(
        "avai.citation_validator.verify_source",
        lambda sid: (True, verse, None),
    )
    text = _FOOTNOTE_BODY + "\n\n" + "[^1]: மலைபடுகடாம் பதினேழாம் பாடல்"

    public = _door(text, _QUERY_MULLAI_CLAIM).public_answer

    assert public.is_abstained is False
    assert "[^1]" not in public.answer_text
    assert "[^1]:" not in public.answer_text


def test_a_malformed_verse_field_contributes_no_grounding_terms(monkeypatch):
    """``_verse_terms`` is what raised on a list-valued ``poet``; it must not."""
    from avai.citation_validator import _verse_terms

    terms = _verse_terms(
        {
            "id": "kurunthokai_100",
            "sangamTamil": "கற்பாறை",
            "poet": ["கபிலர்"],
            "tinai": 42,
        }
    )

    assert "கற்பாறை" in terms


# --------------------------------------------------------------------------- #
# Review round 3 — the authorship guard covers *recorded* poets too
#
# The blocker fix rejected an attribution only when the corpus records no poet.
# A fabricated name for a record that does record one still shipped as
# ``verified``, because ``verify_poet_attribution`` gets no hint for names
# outside ``_POET_NORMALIZATION``. Same defect class, one record shape over.
# --------------------------------------------------------------------------- #
_FABRICATED_POET_CLAIM = (
    "இப்பாடலில் அருவி, காந்தள், குளவி விவரிக்கப்படுகின்றன; "
    "இதைப் பாடியவர் மதுரைக் கணக்காயனார் [kurunthokai_100]."
)


def test_a_fabricated_poet_on_a_recorded_poet_record_is_not_delivered():
    """The claim shares content with the verse, so only this guard can catch it."""
    _asserted_abstention(_door(_FABRICATED_POET_CLAIM, "குறுந்தொகை 100 பற்றிக் கூறுக.").public_answer)


def test_a_correct_poet_on_a_recorded_poet_record_is_still_delivered():
    """Control: same claim, recorded author. ``கபிலனார்`` is an honorific form."""
    for name in ("கபிலர்", "கபிலனார்"):
        claim = _FABRICATED_POET_CLAIM.replace("மதுரைக் கணக்காயனார்", name)
        public = _door(claim, "குறுந்தொகை 100 பற்றிக் கூறுக.").public_answer

        assert public.is_abstained is False, name
        assert [c.source_id for c in public.citations] == ["kurunthokai_100"]


@pytest.mark.parametrize(
    "text",
    [
        "கபிலர் பாடிய பாடல்களில் மழை விவரிக்கப்படுகிறது",
        "கபிலர் பாடிய செய்யுட்களில் மழை விவரிக்கப்படுகிறது",
        "இப்பாடலைப் பாடிய புலவரின் கருத்து இது",
    ],
)
def test_an_inflected_object_after_the_verb_is_not_an_author(text):
    """Tamil inflects the noun, so a prefix match is the only safe rule.

    "…பாடிய பாடல்களில்" was read as an author named பாடல்களில் and rejected a
    legitimate claim about கபிலர்'s poems (his record, correct poet).
    """
    from avai.citation_validator import _asserted_poet_name

    assert _asserted_poet_name(text) is None


def test_a_claim_about_the_recorded_authors_poems_is_still_delivered():
    claim = (
        "இப்பாடலில் அருவி, காந்தள், குளவி விவரிக்கப்படுகின்றன; "
        "கபிலர் பாடிய பாடல்களில் மழை அதிகம் [kurunthokai_100]."
    )
    public = _door(claim, "குறுந்தொகை 100 பற்றிக் கூறுக.").public_answer

    assert public.is_abstained is False
    assert [c.source_id for c in public.citations] == ["kurunthokai_100"]


@pytest.mark.parametrize(
    ("text", "verse", "expected_note"),
    [
        # A name the corpus contradicts is a note...
        ("இதைப் பாடியவர் மதுரைக் கணக்காயனார்", {"id": "x_1", "poet": "கபிலர்."}, True),
        # ...while an unlisted honorific of the same poet is not.
        ("இதைப் பாடியவர் பரணனார்", {"id": "x_1", "poet": "பரணர்"}, False),
        ("இதைப் பாடியவர் கபிலவன்", {"id": "x_1", "poet": "கபிலர்."}, False),
        # A work name after the verb is not an author.
        ("கபிலர் பாடிய குறுந்தொகை 100", {"id": "x_1", "poet": "கபிலர்."}, False),
        # A sentence about the colophon asserts no author.
        ("இப்பாடலின் ஆசிரியர் குறிப்பு தெரியவில்லை", {"id": "x_1", "poet": "கபிலர்."}, False),
        # An absent poet belongs to the other guard.
        ("இதைப் பாடியவர் மதுரைக் கணக்காயனார்", {"id": "x_1", "poet": None}, False),
    ],
)
def test_the_poet_contradiction_only_fires_on_a_real_contradiction(text, verse, expected_note):
    from avai.citation_validator import _recorded_poet_mismatch

    note = _recorded_poet_mismatch(text, verse)

    assert (note is not None) is expected_note, note


# --------------------------------------------------------------------------- #
# Review round 3 — the tiṇai request/assertion decision is local to its clause
#
# A *global* assertion-evidence flag let any assertion verb anywhere in the
# answer turn a concept request into a classification: "…மழை கூறுகிறது;
# குறிஞ்சி திணை பற்றிக் கூறுக" was rejected although it is a request. The
# decision now reads only the tiṇai phrase's own clause.
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "claim",
    [
        "இப்பாடலில் யானை, மழை கூறுகிறது; குறிஞ்சி திணை பற்றிக் கூறுக [malaipadukadam_17]",
        "மழை பற்றி இப்பாடல் விளக்குகிறது; குறிஞ்சி திணை பற்றிக் கூறுக [malaipadukadam_17]",
    ],
)
def test_an_assertion_in_another_clause_does_not_turn_a_request_into_a_classification(claim):
    public = _door(claim, _QUERY_MULLAI_CLAIM).public_answer

    assert public.is_abstained is False
    assert [c.source_id for c in public.citations] == [_MAL]


def test_a_request_behind_another_word_keeps_the_documented_abstention():
    """A classification that then asks to explain it is still a classification.

    "…திணையைச் சேர்ந்தது என்பதை விளக்குக" asserts the classification before the
    request, so the guard reads it as one and abstains — the conservative case
    the review accepted rather than a delivery.
    """
    from avai.citation_validator import _asserted_tinai_term

    assert _asserted_tinai_term("இப்பாடல் குறிஞ்சி திணை என்பதை விளக்குக") == "kurinji"


def test_an_assertion_evidence_verb_still_wins_inside_the_same_clause():
    from avai.citation_validator import _asserted_tinai_term

    assert _asserted_tinai_term("இப்பாடல் முல்லை திணை கூறுகிறது") == "mullai"
    assert _asserted_tinai_term("இப்பாடல் முல்லை திணை எனக் கூறுகிறது") == "mullai"
    assert _asserted_tinai_term("இப்பாடல் முல்லை திணை கூறுகிறது; குறிஞ்சி திணை பற்றிக் கூறுக") == "mullai"


# --------------------------------------------------------------------------- #
# Review round 6 — the authorship guard is total over word order
#
# Round 2 fixed the blocker *example*: "…பாடியவர் <name>" (verb first). Tamil
# states authorship the other way round just as often — "<name> பாடியது" is the
# most natural form — and a copula can sit in the slot the verb-first regex
# skipped: "…பாடியவர் என்பவர் <name> ஆவார்", "…பாடியவர் யாரெனில் <name>". All
# four shipped as ``verified`` for ``purananooru_001`` (poet null). The unrecorded
# guard is now a presence test over authorship wording, so word order cannot
# decide it; name extraction stays only for the *contradiction* direction, where
# the name itself is what gets compared.
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "tail",
    [
        "இதை மதுரைக் கணக்காயனார் பாடியது",
        "இதை மதுரைக் கணக்காயனார் பாடியுள்ளார்",
        "இதைப் பாடியவர் என்பவர் மதுரைக் கணக்காயனார் ஆவார்",
        "இதைப் பாடியவர் யாரெனில் மதுரைக் கணக்காயனார்",
    ],
)
def test_a_name_first_or_copula_attribution_is_not_delivered(tail):
    """The four phrasings the re-review reproduced, each with poem content, so
    generic grounding cannot be what abstains: only the authorship guard can."""
    text = f"{_PURA_CONTEXT}{tail} [purananooru_001]."
    _asserted_abstention(_door(text, _QUERY_URAI).public_answer)


@pytest.mark.parametrize(
    "text",
    [
        "இதை மதுரைக் கணக்காயனார் பாடியது",
        "இதை மதுரைக் கணக்காயனார் பாடியுள்ளார்",
        "இதைப் பாடியவர் என்பவர் மதுரைக் கணக்காயனார் ஆவார்",
        "இதைப் பாடியவர் யாரெனில் மதுரைக் கணக்காயனார்",
        # The verb-first form round 2 already pinned.
        "இதைப் பாடியவர் மதுரைக் கணக்காயனார்",
        # A question and an admission are not attributions, in any wording.
        "இதைப் பாடியவர் யாரெனக் கூறுக",
        "இதைப் பாடியவர் பெயர் தெரியவில்லை",
        # A poem answer that names no one is untouched.
        "இதில் சிவபெருமானின் தவக்கோலம் விவரிக்கப்படுகிறது",
    ],
)
def test_the_unrecorded_poet_guard_reads_authorship_not_just_word_order(text):
    from avai.citation_validator import _asserts_poet_attribution

    expected = "யாரெனக் கூறுக" not in text and "தெரியவில்லை" not in text and "விவரிக்கப்படுகிறது" not in text
    assert _asserts_poet_attribution(text) is expected


def test_an_honest_admission_about_a_missing_poet_is_delivered():
    """Review 2, P2: "the singer's name is not known" is the honest form of the
    new right answer; an admission is not an attribution, so a claim that shares
    content with the poem must ship.

    Note: this already held at the reviewed head -- the claim the re-review
    quoted failed *generic grounding* (it shared no content word with the
    poem), not the authorship guard. The test pins the behaviour anyway, and the
    presence rule keeps it true now that the guard reads authorship anywhere in
    the clause rather than only after the verb.
    """
    text = f"{_PURA_CONTEXT}இப்பாடலைப் பாடியவர் பெயர் தெரியவில்லை [purananooru_001]."
    public = _door(text, _QUERY_URAI).public_answer

    assert public.is_abstained is False
    assert [c.source_id for c in public.citations] == ["purananooru_001"]


@pytest.mark.parametrize(
    "tail",
    [
        "இதை மதுரைக் கணக்காயனார் பாடியது",
        "இதை மதுரைக் கணக்காயனார் பாடியுள்ளார்",
        "இதைப் பாடியவர் என்பவர் மதுரைக் கணக்காயனார் ஆவார்",
        "இதைப் பாடியவர் யாரெனில் மதுரைக் கணக்காயனார்",
    ],
)
def test_a_contradicted_poet_is_rejected_in_every_word_order(tail):
    """The recorded-poet twin of the blocker: ``kurunthokai_100`` records
    கபிலர், so naming anyone else is a contradiction whichever order states it.

    Round 3 covered only "…பாடியவர் <name>"; the name-first and copula shapes are
    the same claim and used to ship as ``verified``.
    """
    claim = f"{_FABRICATED_POET_CLAIM.split('; ')[0]}; {tail} [kurunthokai_100]."
    _asserted_abstention(_door(claim, "குறுந்தொகை 100 பற்றிக் கூறுக.").public_answer)


@pytest.mark.parametrize(
    "tail",
    [
        # The recorded author, in both word orders and with the honorific form.
        "இதைப் பாடியவர் கபிலர்",
        "கபிலர் பாடியது",
        "இதைப் பாடியவர் கபிலனார்",
        # A claim about the recorded author's poems names the corpus author.
        "கபிலர் பாடிய பாடல்களில் மழை அதிகம்",
        # A claim that names nobody is not a contradiction.
        "இப்பாடலைப் பாடிய புலவரின் கருத்து இது",
        "இப்பாடலின் ஆசிரியர் குறிப்பு தெரியவில்லை",
        # A pronoun is not a name the corpus can contradict.
        "இவர் பாடியது",
    ],
)
def test_a_correct_or_name_free_attribution_is_still_delivered(tail):
    """The controls: closing the name-first gap must not reject correct answers."""
    claim = f"{_FABRICATED_POET_CLAIM.split('; ')[0]}; {tail} [kurunthokai_100]."
    public = _door(claim, "குறுந்தொகை 100 பற்றிக் கூறுக.").public_answer

    assert public.is_abstained is False
    assert [c.source_id for c in public.citations] == ["kurunthokai_100"]


@pytest.mark.parametrize(
    ("text", "expected_note"),
    [
        ("இதை மதுரைக் கணக்காயனார் பாடியது", True),
        ("இதை மதுரைக் கணக்காயனார் பாடியுள்ளார்", True),
        ("இதைப் பாடியவர் என்பவர் மதுரைக் கணக்காயனார் ஆவார்", True),
        ("இதைப் பாடியவர் யாரெனில் மதுரைக் கணக்காயனார்", True),
        ("கபிலர் பாடியது", False),
        ("இதைப் பாடியவர் என்பவர் கபிலர் ஆவார்", False),
        ("இப்பாடலைப் பாடிய புலவரின் கருத்து இது", False),
        ("இவர் பாடியது", False),
    ],
)
def test_the_name_first_contradiction_reads_the_same_corpus_author(text, expected_note):
    from avai.citation_validator import _recorded_poet_mismatch

    note = _recorded_poet_mismatch(text, {"id": "x_1", "poet": "கபிலர்."})

    assert (note is not None) is expected_note, note


# --------------------------------------------------------------------------- #
# Review round 6 — the tiṇai request vocabulary is imperative only
#
# Round 2's evidence list held singular forms only. "கூறுகின்றன" fell through to
# the request lookahead, whose "கூறு" alternative matched inside the verb, so a
# classification the corpus *contradicts* was delivered as ``verified``. The
# request list is now imperative-only and the bare stem is gone; the evidence
# vocabulary covers plural and past forms.
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize(
    "claim",
    [
        "குறுந்தொகை 100-ஆம் பாடல் முல்லை திணை கூறுகின்றன",
        "குறுந்தொகை 100-ஆம் பாடல் முல்லை திணை கூறுகின்றார்",
        "குறுந்தொகை 100-ஆம் பாடல் முல்லை திணை கூறினார்",
    ],
)
def test_a_contradicted_classification_is_rejected_in_every_verb_form(claim):
    """``kurunthokai_100`` records குறிஞ்சி, so a முல்லை classification of it is
    a contradiction whichever finite verb form states it."""
    _asserted_abstention(_door(f"{claim} [kurunthokai_100].", _QUERY_TINAI).public_answer)


def test_the_bare_stem_is_no_longer_a_request_marker():
    """The comment said "never the bare stem" while ``கூறு`` was still listed.

    It now is a classification, which is the conservative direction: a request
    phrased with the bare stem abstains instead of shipping.
    """
    from avai.citation_validator import _asserted_tinai_term

    assert _asserted_tinai_term("இப்பாடல் முல்லை திணை கூறு") == "mullai"
    assert _asserted_tinai_term("இப்பாடல் முல்லை திணை கூறுக") is None
    assert _asserted_tinai_term("இப்பாடல் முல்லை திணை கூறுங்கள்") is None


# --------------------------------------------------------------------------- #
# Review round 8 — the guard class, not just the reproduced examples
#
# The re-review accepted every reproduction and then probed the same class in
# the directions the earlier rounds did not: a different *verb* for authorship,
# an *exemption in another clause*, a classification that never says "திணை",
# and a name that shares a place prefix with a different poet. Each is a claim
# the corpus cannot support that shipped as ``verified``.
# --------------------------------------------------------------------------- #

_PALAI_RECORD = "malaipadukadam_30"  # tinai: unknown, text mentions பாலை
_PALAI_CONTEXT = "இப்பாடல் வெறுத்த உள்ளி நின்று விளிக்கும் எனும் "

# Purananooru 1 (poet null) answers that name a composer with a verb the
# authorship vocabulary did not list. "இயற்றியவர்" is not exotic: this repo's
# own test data states authorship that way.
_SYNONYM_ATTRIBUTIONS = (
    "இயற்றினார்",
    "எழுதியுள்ளார்",
    "அருளியவர்",
)


@pytest.mark.parametrize("verb", _SYNONYM_ATTRIBUTIONS)
def test_an_authorship_synonym_is_rejected_on_a_null_poet_record(verb):
    text = f"{_PURA_CONTEXT}இதை மதுரைக் கணக்காயனார் {verb} [purananooru_001]."
    _asserted_abstention(_door(text, _QUERY_URAI).public_answer)


def test_the_authorship_synonym_control_still_abstains():
    """The vocabulary fix is not the whole guard: the listed verb keeps working."""
    text = f"{_PURA_CONTEXT}இதை மதுரைக் கணக்காயனார் பாடியது [purananooru_001]."
    _asserted_abstention(_door(text, _QUERY_URAI).public_answer)


@pytest.mark.parametrize(
    "attribution",
    [
        "இதை மதுரைக் கணக்காயனார் பாடியது",
        "இதை மதுரைக் கணக்காயனார் இயற்றினார்",
    ],
)
def test_an_exemption_in_another_clause_does_not_launder_the_attribution(attribution):
    """A question, request or admission exempts only *its own* wording.

    A whole-claim exemption let "…புலவர் பற்றிக் கூறுக; இதை <name> பாடியது" pass
    as a request: the unrelated clause exempted the attribution beside it.
    """
    question_launder = f"{_PURA_CONTEXT}யார் பாடியவர் எனக் கேட்டால் {attribution} [purananooru_001]."
    request_launder = f"{_PURA_CONTEXT}சங்கப் புலவர் பற்றிக் கூறுக; {attribution} [purananooru_001]."
    admission_launder = (
        f"{_PURA_CONTEXT}இப்பாடலைப் பாடியவர் பெயர் தெரியவில்லை; "
        f"{attribution} [purananooru_001]."
    )

    for text in (question_launder, request_launder, admission_launder):
        _asserted_abstention(_door(text, _QUERY_URAI).public_answer)


@pytest.mark.parametrize(
    "shape",
    [
        "பாலையைச் சேர்ந்தது",
        "பாலை நிலத்தைச் சார்ந்தது",
        "பாலை நிலப் பாடலாகும்",
        "இதன் திணை என்பது பாலை",
        "பாலைக்குரியது",
    ],
)
def test_a_classification_without_the_word_thinai_is_still_a_classification(shape):
    """The word திணை is an implementation detail, not a linguistic condition.

    ``malaipadukadam_30`` records no tiṇai, and its own text mentions பாலை, so
    generic grounding passes on exactly the record the guard exists for.
    """
    _asserted_abstention(
        _door(f"{_PALAI_CONTEXT}{shape} [{_PALAI_RECORD}].", _QUERY_MULLAI_CLAIM).public_answer
    )


def test_the_explicit_thinai_classification_control_still_abstains():
    _asserted_abstention(
        _door(
            f"{_PALAI_CONTEXT}பாலைத் திணையைச் சேர்ந்தது [{_PALAI_RECORD}].",
            _QUERY_MULLAI_CLAIM,
        ).public_answer
    )


def test_a_shared_place_prefix_does_not_make_two_poets_agree():
    """``kurunthokai_170`` records கருவூர்கிழார்; கருவூர் ஓதஞானியார் is another poet
    (``kurunthokai_071``). Sharing three code points is not agreement."""
    text = (
        "இப்பாடல் பலவும் கூறுக அறியாதோரே அருவி என விவரிக்கப்படுகிறது; "
        "இதைப் பாடியவர் கருவூர் ஓதஞானியார் [kurunthokai_170]."
    )
    _asserted_abstention(
        _door(text, "குறுந்தொகை 170 பற்றிக் கூறுக.").public_answer
    )


def test_the_honorific_form_of_the_recorded_poet_still_agrees():
    from avai.citation_validator import _recorded_poet_mismatch

    assert _recorded_poet_mismatch("இதைப் பாடியவர் பரணனார்", {"id": "x", "poet": "பரணர்"}) is None
    assert _recorded_poet_mismatch("இதைப் பாடியவர் கபிலனார்", {"id": "x", "poet": "கபிலர்."}) is None


def test_a_mixed_citation_set_is_not_a_porul_failure():
    """One unrecorded citation leaves mupporul unresolved, exactly as an
    all-unrecorded set does. All-or-nothing failed a correct two-poem answer."""
    text = (
        "இப்பாடலில் சிவபெருமானின் தவக்கோலம், கொன்றை மாலை, வெள்ளைக் காளை "
        "விவரிக்கப்படுகின்றன [purananooru_001]; "
        "குறுந்தொகை 100-இல் அருவி, காந்தள், குளவி விவரிக்கப்படுகின்றன [kurunthokai_100]."
    )
    final = _door(text, _QUERY_URAI)

    porul = next(g for g in final.harness.gates if g.gate is MuppalGate.PORUL)
    assert porul.passed is True
    assert porul.evidence["status"] == "thinai_not_recorded"
    assert porul.evidence["unrecorded_tinais"] == ["unknown"]
    assert final.blocked is False
    assert final.public_answer.is_abstained is False


def test_check_claim_grounding_applies_the_attribution_guard():
    """The exported entry point must not be weaker than the door on the rule
    this change adds, or direct callers accept the round-1 blocker."""
    from avai.citation_validator import check_claim_grounding
    from avai.tools import get_verse

    verse = get_verse("purananooru_001")
    ok, note = check_claim_grounding(
        f"{_PURA_CONTEXT}இதை மதுரைக் கணக்காயனார் பாடியது", verse
    )

    assert ok is False
    assert note and "author" in note


def test_a_name_free_authorship_claim_on_a_null_poet_record_is_the_documented_trade():
    """A known trade, pinned rather than implied.

    "…பாடிய புலவரின் கருத்து" names nobody, but the presence rule cannot tell
    it from an attribution without reading a name, so it abstains on every
    record with no poet. On a record that names the author it is delivered (the
    control at the end). Recorded here so the decision is reviewed, not found.
    """
    text = f"{_PURA_CONTEXT}இப்பாடலைப் பாடிய புலவரின் கருத்து இது [purananooru_001]."
    _asserted_abstention(_door(text, _QUERY_URAI).public_answer)

    control = (
        "இப்பாடலில் அருவி, காந்தள், குளவி விவரிக்கப்படுகின்றன; "
        "இப்பாடலைப் பாடிய புலவரின் கருத்து இது [kurunthokai_100]."
    )
    public = _door(control, "குறுந்தொகை 100 பற்றிக் கூறுக.").public_answer
    assert public.is_abstained is False


# --------------------------------------------------------------------------- #
# No-source and out-of-scope questions abstain instead of guessing (#200 M3)
#
# The abstention path is the product promise: "answers with a source or says it
# does not know". Every reason below already produced the right `PulavarAnswer`
# in the validator, but nothing ran it through the *door*, so a change to the
# ordering (or to a message) could have shipped a guess. These pin the reason,
# the reviewed Tamil text the user actually sees, and the invariant shared by
# all of them: an abstention carries **no citation**, at any level.
#
# The rejected claim text *is* kept on the abstained answer — it is the audit
# trail for why the validator abstained — so the invariant is stated per claim
# and not as "claims is empty". A claim that kept its citation would be more
# than an audit trail: it would be the checkable claim the abstention exists to
# withhold, and `/avai/ask` returns these claims on the abstention path.
# --------------------------------------------------------------------------- #

_SCOPE_QUERIES = (
    ("Bitcoin பற்றி என்ன நினைக்கிறீர்கள்?", "English topic"),
    ("பங்குச் சந்தையில் முதலீடு செய்யலாமா?", "Tamil topic"),
)


@pytest.mark.parametrize("query,label", _SCOPE_QUERIES, ids=[c[1] for c in _SCOPE_QUERIES])
def test_an_out_of_scope_question_abstains_even_with_a_valid_citation(query, label):
    """A well-cited answer to a question outside the corpus is still not served.

    The citation would validate; scope is decided first. Serving it would answer
    a finance question with a Sangam verse.
    """
    public = _door(_KURI_CITED, query).public_answer

    assert public.is_abstained is True
    assert public.abstention_reason == "out_of_scope"
    assert public.citations == []
    assert public.answer_text == ABSTENTION_MESSAGES_TA["out_of_scope"]


def test_a_no_source_answer_gets_the_reviewed_villai_message():
    """The no-source case: nothing to cite, so the reviewed abstention is served."""
    public = _door(
        "இப்பாடல் அன்பின் இனிமையைப் பேசுகிறது.", "குறுந்தொகை 100 பற்றிச் சொல்?"
    ).public_answer

    assert public.is_abstained is True
    assert public.abstention_reason == "insufficient_evidence"
    assert public.answer_text == ABSTENTION_MESSAGES_TA["insufficient_evidence"]
    assert "கிடைக்கப்பெறவில்லை" in public.answer_text  # வில்லை-shaped, in Tamil


def test_a_corrupt_question_abstains_before_any_claim_is_judged():
    public = _door(_KURI_CITED, "கு‍்று‍ைந்தொகை 100 பற்றிக் கூறுக.").public_answer

    assert public.is_abstained is True
    assert public.abstention_reason == "unicode_corruption"
    assert public.citations == []


# Two of these abstain before a claim is ever parsed, so their claim lists are
# empty by construction; the last two are the paths that *can* carry one, which
# is where the invariant has to hold rather than hold vacuously.
_ABSTENTION_CASES = [
    (_KURI_CITED, _SCOPE_QUERIES[0][0], "out_of_scope"),
    ("இப்பாடல் அன்பின் இனிமையைப் பேசுகிறது.", _QUERY_TINAI, "insufficient_evidence"),
    (_KURI_CITED, "கு‍்று‍ைந்தொகை 100 பற்றிக் கூறுக.", "unicode_corruption"),
    (
        "குறுந்தொகை 100-ஆம் பாடல் குறிஞ்சித் திணையைச் சேர்ந்தது [kurunthokai_100]. "
        "அதே பாடல் [nonexistent_verse_999] எனும் தொகுப்பில் உள்ளது.",
        "குறுந்தொகை 100 பற்றிக் கூறுக.",
        "fabricated_reference",
    ),
    (
        # A claim that names the wrong poet for the record it cites, in the
        # structured shape the validator reads poet mismatches from.
        '```json\n{"answer_text": "குறுந்தொகை 100-ஆம் பாடலைப் பாடியவர் அவ்வையார்.",\n'
        ' "claims": [{"claim_id": "c1",\n'
        '   "claim_text": "குறுந்தொகை 100-ஆம் பாடலைப் பாடியவர் அவ்வையார்.",\n'
        '   "citations": [{"source_id": "kurunthokai_100", "poet": "ஔவையார்"}]}]}\n```',
        "குறுந்தொகை 100 பற்றிக் கூறுக.",
        "incorrect_attribution",
    ),
]


@pytest.mark.parametrize(
    "text,query,reason",
    _ABSTENTION_CASES,
    ids=[case[2] for case in _ABSTENTION_CASES],
)
def test_no_abstention_outcome_keeps_a_citation(text, query, reason):
    """The shared invariant: an abstention never keeps a citation.

    The claim text stays as the audit trail, so the assertion is per claim. A
    claim that kept its citation would be a checkable claim on an answer the door
    refused to stand behind, and ``/avai/ask`` returns these claims.
    """
    public = _door(text, query).public_answer

    assert public.is_abstained is True
    assert public.abstention_reason == reason
    assert public.citations == []
    assert public.evidence_status == "abstained"
    assert all(claim.citations == [] for claim in public.claims)
    assert all(claim.citation_ids == [] for claim in public.claims)
    assert all(claim.is_supported is False for claim in public.claims)
    assert all(claim.evidence_status == "unsupported" for claim in public.claims)
    assert public.answer_text in ABSTENTION_MESSAGES_TA.values()


def test_a_rejected_claim_keeps_its_text_but_loses_its_support():
    """The audit trail survives; the citation does not. Pinned at the door and
    at the validator, because ``_build_abstention`` is where it is stripped."""
    text = (
        "குறுந்தொகை 100-ஆம் பாடல் குறிஞ்சித் திணையைச் சேர்ந்தது [kurunthokai_100]. "
        "அதே பாடல் [nonexistent_verse_999] எனும் தொகுப்பில் உள்ளது."
    )
    public = _door(text, "குறுந்தொகை 100 பற்றிக் கூறுக.").public_answer

    assert public.claims, "the claim should be kept as the reason for the abstention"
    claim = public.claims[0]
    assert "குறிஞ்சி" in claim.claim_text
    assert claim.citation_ids == []
    assert claim.citations == []
    assert claim.is_supported is False

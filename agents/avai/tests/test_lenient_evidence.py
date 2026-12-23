"""Evidence honesty in personal (lenient) mode — #288 review, item 2.

The lenient path exists so a warm personal reply is never thrown away for
lacking a citation. It must not pay for that with a false claim: a reply that
cited nothing is ``conversational``, an empty reply is an abstention, a
fabricated reference is stripped out of the text, and an ID that was only
checked for existence says so instead of calling itself verified.
"""

import json

import pytest

from avai.citation_validator import PulavarCitationValidator, verify_source

VALID_VERSE = "kurunthokai_100"


@pytest.fixture(scope="module")
def validator():
    return PulavarCitationValidator()


def _lenient(validator, reply: str, query: str = "மனசுக்கு அமைதி வேணும்"):
    return validator.validate_answer(reply, user_query=query, strict=False)


def test_uncited_conversational_reply_is_not_verified(validator):
    answer = _lenient(validator, "உங்க உணர்வு புரியுதுங்க. சேர்ந்து யோசிக்கலாம்.")

    assert answer.is_abstained is False
    assert answer.citations == []
    assert answer.evidence_status == "conversational"
    assert answer.confidence_score == 0.0


def test_empty_reply_abstains_instead_of_passing_as_verified(validator):
    answer = _lenient(validator, "   ")

    assert answer.is_abstained is True
    assert answer.evidence_status == "abstained"
    assert answer.confidence_score == 0.0
    assert answer.answer_text.strip()


def test_fabricated_reference_is_stripped_and_lowers_confidence(validator):
    reply = (
        "குறிஞ்சி மலை போல மனசும் அமைதியா இருக்கும் [kurunthokai_100]. "
        "தவறான குறிப்பு [not_a_poem_999] இங்க வேண்டாம்."
    )
    answer = _lenient(validator, reply)

    assert [c.source_id for c in answer.citations] == [VALID_VERSE]
    assert "not_a_poem_999" not in answer.answer_text
    assert "[kurunthokai_100]" in answer.answer_text
    assert answer.evidence_status == "partially_verified"
    assert answer.confidence_score == pytest.approx(0.3)


def test_dangling_footnote_marker_and_its_definition_are_removed(validator):
    reply = (
        "பாடல் உங்க நிலைக்கு பொருந்தும் [^1].\n\n"
        "[^1]: not_a_poem_999"
    )
    answer = _lenient(validator, reply)

    assert "[^1]" not in answer.answer_text
    assert "not_a_poem_999" not in answer.answer_text
    assert answer.citations == []
    assert "not_a_poem_999" not in json.dumps(
        [c.model_dump() for c in answer.citations], ensure_ascii=False
    )


def test_existence_only_check_is_not_called_verified(validator):
    answer = _lenient(validator, f"இந்தப் பாடல் [^{VALID_VERSE}] உங்க நிலைக்கு பொருந்தும்.")

    assert [c.source_id for c in answer.citations] == [VALID_VERSE]
    assert answer.evidence_status == "partially_verified"
    assert answer.confidence_score == pytest.approx(0.6)
    assert "not checked" in answer.citations[0].validation_notes


def test_a_quote_the_verse_does_not_contain_drops_the_citation(validator):
    is_valid, verse, _err = verify_source(VALID_VERSE)
    assert is_valid and verse is not None

    proposal = {
        "answer_text": f"குறிஞ்சி மலையின் அழகு [^{VALID_VERSE}].",
        "claims": [
            {
                "claim_id": "claim_1",
                "claim_text": "குறிஞ்சி மலையின் அழகு",
                "citation_ids": [VALID_VERSE],
                "citations": [
                    {
                        "source_id": VALID_VERSE,
                        "quote": "இந்த வரி எந்தப் பாடலிலும் இல்லை",
                    }
                ],
            }
        ],
    }
    answer = _lenient(validator, json.dumps(proposal, ensure_ascii=False))

    assert answer.citations == []
    assert answer.evidence_status == "partially_verified"
    assert answer.confidence_score == pytest.approx(0.3)


def test_a_poet_the_verse_does_not_have_drops_the_citation(validator):
    is_valid, verse, _err = verify_source(VALID_VERSE)
    assert is_valid and verse is not None
    recorded_poet = verse.get("poet") or ""

    proposal = {
        "answer_text": f"இந்தப் பாடல் [^{VALID_VERSE}] உங்க நிலைக்கு பொருந்தும்.",
        "claims": [
            {
                "claim_id": "claim_1",
                "claim_text": "இந்தப் பாடல் பொருந்தும்",
                "citation_ids": [VALID_VERSE],
                "citations": [
                    {
                        "source_id": VALID_VERSE,
                        "poet": "கபிலர்" if "கபிலர்" not in recorded_poet else "பரணர்",
                    }
                ],
            }
        ],
    }
    answer = _lenient(validator, json.dumps(proposal, ensure_ascii=False))

    assert answer.citations == []
    assert answer.evidence_status == "partially_verified"


def test_checkable_hints_that_match_do_verify(validator):
    is_valid, verse, _err = verify_source(VALID_VERSE)
    assert is_valid and verse is not None
    line = (verse.get("lines") or [{}])[0].get("text") or ""

    proposal = {
        "answer_text": f"இந்தப் பாடல் [^{VALID_VERSE}] உங்க நிலைக்கு பொருந்தும்.",
        "claims": [
            {
                "claim_id": "claim_1",
                "claim_text": "இந்தப் பாடல் பொருந்தும்",
                "citation_ids": [VALID_VERSE],
                "citations": [
                    {
                        "source_id": VALID_VERSE,
                        "poet": verse.get("poet"),
                        "quote": line.strip(),
                    }
                ],
            }
        ],
    }
    answer = _lenient(validator, json.dumps(proposal, ensure_ascii=False))

    assert [c.source_id for c in answer.citations] == [VALID_VERSE]
    assert answer.evidence_status == "verified"
    assert answer.confidence_score == pytest.approx(1.0)

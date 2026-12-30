"""No-LLM tests for the அவை discussion mode (avai.discussion and POST /avai/discuss).

The speaker is a fake that answers from the evidence lines put in its prompt,
so every turn still goes through the real citation validator and the real
முப்பால் harness. Only the model is replaced.
"""

from __future__ import annotations

import asyncio
import re
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from avai import discussion
from avai.api import app as app_module
from avai.discussion import (
    DEFAULT_PARTICIPANTS,
    DiscussionError,
    gather_evidence,
    normalize_participants,
    own_verse_ids,
    run_discussion,
)
from avai.output_contract import HARNESS_REJECTION_TEXT
from avai.tools.corpus import _VERSE_INDEX

# A Tamil topic whose evidence for these three pulavars is akam verse with a
# tiṇai, so a faithful answer passes all three முப்பால் gates.
TOPIC = "மலை அருவி"
PASSING = ["avvaiyar", "paranar", "tholkappiyar"]

_EVIDENCE_LINE = re.compile(r"^- \[([a-z]+_\d+)\] (.+)$", re.MULTILINE)
_ALLOWED_FOR_SUMMARY = re.compile(r"இப்பாடல்களை மட்டுமே சுட்டுக: (.+)\.")


def _first_line(verse_id: str) -> str:
    return _VERSE_INDEX[verse_id]["sangamTamil"].split("\n")[0]


def _cite(verse_id: str, line: str | None = None) -> str:
    line = line or _first_line(verse_id)
    return f"\"{line}\" என்னும் வரி இப்பொருளைக் காட்டுகிறது [{verse_id}]."


def _summary_verse(prompt: str) -> str:
    return _ALLOWED_FOR_SUMMARY.search(prompt).group(1).split(", ")[0]


async def faithful_speaker(pulavar: str, prompt: str) -> str:
    """Answers from the first evidence line it was given; the convener cites the avai."""
    if pulavar == "nakkirar":
        return "அவையின் முடிவு: " + _cite(_summary_verse(prompt))
    verse_id, line = _EVIDENCE_LINE.search(prompt).groups()
    return _cite(verse_id, line)


class RecordingSpeaker:
    def __init__(self, answer=faithful_speaker):
        self.calls: list[tuple[str, str]] = []
        self._answer = answer

    async def __call__(self, pulavar: str, prompt: str) -> str:
        self.calls.append((pulavar, prompt))
        return await self._answer(pulavar, prompt)


def _run(topic=TOPIC, speak=faithful_speaker, **kwargs):
    kwargs.setdefault("strict", True)
    return asyncio.run(run_discussion(topic, speak, **kwargs))


# --------------------------------------------------------------------------- #
# Own poems and evidence
# --------------------------------------------------------------------------- #


def test_own_verse_ids_match_colophon_variants():
    avvaiyar = own_verse_ids("avvaiyar")
    assert avvaiyar, "Avvaiyar's poems should be found in the corpus"
    # Both spellings of the name in the colophons count as hers.
    poets = {_VERSE_INDEX[v]["poet"] for v in avvaiyar}
    assert any("ஒளவை" in p for p in poets) and any("ஔவை" in p for p in poets)
    for pulavar in ("kapilar", "paranar", "nakkirar"):
        ids = own_verse_ids(pulavar)
        assert ids
        assert ids.isdisjoint(avvaiyar)


def test_tholkappiyar_has_no_own_poems_and_reads_the_corpus():
    assert own_verse_ids("tholkappiyar") is None
    assert gather_evidence(TOPIC, "tholkappiyar")


def test_gather_evidence_stays_in_own_poems_and_skips_colophons():
    evidence = gather_evidence(TOPIC, "paranar")
    assert evidence
    owned = own_verse_ids("paranar")
    assert all(item.verse_id in owned for item in evidence)
    assert all(not item.text.startswith("-") for item in evidence)
    assert len({item.verse_id for item in evidence}) == len(evidence)


def test_gather_evidence_empty_topic():
    assert gather_evidence("   ", "kapilar") == []


@pytest.mark.parametrize(
    ("topic", "expected_source_ids"),
    [
        ("கண்", {"kurunthokai_015:urai", "natrinai_295:urai", "natrinai_187:urai"}),
        ("என்", {"akananooru_303:15"}),
    ],
)
def test_gather_evidence_does_not_truncate_narrow_poet_on_common_terms(
    topic, expected_source_ids
):
    evidence = gather_evidence(topic, "avvaiyar", limit=6)
    owned = own_verse_ids("avvaiyar")
    assert len(evidence) == 6
    assert all(item.verse_id in owned for item in evidence)
    assert all(not item.text.startswith("-") for item in evidence)
    assert len({item.verse_id for item in evidence}) == 6
    assert expected_source_ids <= {item.source_id for item in evidence}


# --------------------------------------------------------------------------- #
# The discussion
# --------------------------------------------------------------------------- #


def test_full_discussion_has_openings_challenges_and_a_cited_summary():
    speaker = RecordingSpeaker()
    result = _run(speak=speaker, participants=PASSING, rounds=2)

    assert result.convener == "nakkirar"
    assert result.participants == PASSING
    assert not result.is_abstained

    openings = [t for t in result.turns if t.stage == "opening"]
    challenges = [t for t in result.turns if t.stage == "challenge"]
    assert [t.pulavar for t in openings] == PASSING
    assert all(t.accepted and t.round == 1 for t in openings)
    assert len(challenges) == len(PASSING)
    assert all(t.round == 2 for t in challenges)

    # Every challenge answers someone else, in rotation.
    assert [(t.pulavar, t.responds_to) for t in challenges] == [
        ("avvaiyar", "paranar"),
        ("paranar", "tholkappiyar"),
        ("tholkappiyar", "avvaiyar"),
    ]

    summary = result.summary
    assert summary.stage == "summary" and summary.pulavar == "nakkirar"
    assert summary.round == 3
    assert summary.accepted
    assert set(summary.cited_verse_ids) <= {
        v for t in result.turns if t.accepted for v in t.cited_verse_ids
    }

    # Each accepted turn passed the muppal harness and cites a real verse.
    for turn in [*result.turns, summary]:
        assert turn.muppal["overall"] is True
        assert turn.answer.citations and all(c.is_valid for c in turn.answer.citations)

    # The convener was called once, last, with the accepted turns in the prompt.
    assert [p for p, _ in speaker.calls].count("nakkirar") == 1
    assert speaker.calls[-1][0] == "nakkirar"
    assert "ஔவையார்" in speaker.calls[-1][1]

    assert result.cited_verse_ids
    assert len(result.cited_verse_ids) == len(set(result.cited_verse_ids))


def test_one_round_is_openings_only():
    result = _run(participants=PASSING, rounds=1)
    assert {t.stage for t in result.turns} == {"opening"}
    assert result.summary.round == 2
    assert result.summary.accepted


def test_challenge_prompt_carries_the_target_answer():
    speaker = RecordingSpeaker()
    result = _run(speak=speaker, participants=PASSING, rounds=2)
    paranar_opening = next(
        t for t in result.turns if t.pulavar == "paranar" and t.stage == "opening"
    )
    avvaiyar_challenge_prompt = [
        prompt for pulavar, prompt in speaker.calls if pulavar == "avvaiyar"
    ][1]
    assert paranar_opening.answer.answer_text in avvaiyar_challenge_prompt
    assert "பரணர்" in avvaiyar_challenge_prompt


def test_citing_another_poets_verse_is_rejected():
    kapilar_verse = min(own_verse_ids("kapilar"))

    async def borrower(pulavar, prompt):
        if pulavar == "avvaiyar":
            return _cite(kapilar_verse)
        return await faithful_speaker(pulavar, prompt)

    result = _run(speak=borrower, participants=PASSING, rounds=1)
    avvaiyar = next(t for t in result.turns if t.pulavar == "avvaiyar")
    assert not avvaiyar.accepted
    assert avvaiyar.rejection == "not_own_poems"
    assert avvaiyar.answer.is_abstained
    assert avvaiyar.answer.answer_text == HARNESS_REJECTION_TEXT
    assert avvaiyar.cited_verse_ids == []
    assert kapilar_verse not in result.cited_verse_ids


def test_challenge_may_cite_a_verse_already_in_the_avai():
    async def quoter(pulavar, prompt):
        if pulavar == "avvaiyar" and "கூறினார்" in prompt:
            # Quote the target's verse alongside one of her own.
            # Pair it with one of her own verses of the same tiṇai: the பொருள்
            # gate needs a single tiṇai to attach the முப்பொருள்.
            target = re.search(r"\[([a-z]+_\d+)\]", prompt.split("உங்கள் பாடல் வரிகள்")[0]).group(1)
            tinai = _VERSE_INDEX[target]["tinai"]
            own = next(
                v for v in sorted(own_verse_ids("avvaiyar")) if _VERSE_INDEX[v]["tinai"] == tinai
            )
            return _cite(own) + " " + _cite(target)
        return await faithful_speaker(pulavar, prompt)

    result = _run(speak=quoter, participants=PASSING, rounds=2)
    challenge = next(
        t for t in result.turns if t.pulavar == "avvaiyar" and t.stage == "challenge"
    )
    assert challenge.accepted, challenge.rejection
    assert len(challenge.cited_verse_ids) == 2


def test_fabricated_citation_never_reaches_the_transcript():
    async def fabricator(pulavar, prompt):
        if pulavar == "paranar":
            return "இப்பாடல் மலையைப் பாடுகிறது [kurunthokai_999]."
        return await faithful_speaker(pulavar, prompt)

    result = _run(speak=fabricator, participants=PASSING, rounds=1)
    paranar = next(t for t in result.turns if t.pulavar == "paranar")
    assert not paranar.accepted
    assert paranar.rejection in {"abstained", "harness_rejected", "not_own_poems"}
    assert "kurunthokai_999" not in paranar.answer.answer_text
    assert "kurunthokai_999" not in result.cited_verse_ids


def test_english_answer_fails_the_harness():
    async def english(pulavar, prompt):
        if pulavar == "tholkappiyar":
            verse_id, line = _EVIDENCE_LINE.search(prompt).groups()
            return (
                f"The line \"{line}\" [{verse_id}] shows the waterfall on the mountain, "
                "and the poet describes the hills and the falling water in great detail."
            )
        return await faithful_speaker(pulavar, prompt)

    result = _run(speak=english, participants=PASSING, rounds=1)
    turn = next(t for t in result.turns if t.pulavar == "tholkappiyar")
    assert not turn.accepted
    assert turn.rejection == "harness_rejected"
    assert "inbam" in turn.muppal["failed_gates"]
    assert turn.answer.answer_text == HARNESS_REJECTION_TEXT


def test_summary_citing_outside_the_avai_is_rejected():
    outside = min(own_verse_ids("nakkirar"))

    async def wandering_convener(pulavar, prompt):
        if pulavar == "nakkirar":
            return "அவையின் முடிவு: " + _cite(outside)
        return await faithful_speaker(pulavar, prompt)

    result = _run(speak=wandering_convener, participants=PASSING, rounds=1)
    assert not result.summary.accepted
    assert result.summary.rejection == "not_own_poems"
    assert outside not in result.cited_verse_ids
    # The openings still stand, so the discussion is not abstained as a whole.
    assert not result.is_abstained


def test_no_evidence_skips_the_model_and_abstains():
    speaker = RecordingSpeaker()
    # An English topic matches no Tamil verse line of the three poets.
    result = _run(
        topic="zzzz qqqq",
        speak=speaker,
        participants=["avvaiyar", "kapilar", "paranar"],
        rounds=2,
    )
    assert speaker.calls == []
    assert all(t.rejection == "no_own_evidence" for t in result.turns)
    assert not result.summary.accepted
    assert result.is_abstained
    assert result.cited_verse_ids == []


def test_one_failing_speaker_does_not_stop_the_avai():
    async def flaky(pulavar, prompt):
        if pulavar == "paranar":
            raise RuntimeError("provider down")
        return await faithful_speaker(pulavar, prompt)

    result = _run(speak=flaky, participants=PASSING, rounds=2)
    paranar_turns = [t for t in result.turns if t.pulavar == "paranar"]
    assert all(t.rejection == "speaker_error" for t in paranar_turns)
    assert "provider down" not in paranar_turns[0].answer.answer_text
    # Nobody challenges a pulavar whose turn failed.
    assert all(t.responds_to != "paranar" for t in result.turns)
    assert result.summary.accepted


def test_every_speaker_failing_raises():
    async def down(pulavar, prompt):
        raise RuntimeError("provider down")

    with pytest.raises(DiscussionError):
        _run(speak=down, participants=PASSING, rounds=1)


def test_participants_and_rounds_are_validated():
    assert normalize_participants(None) == list(DEFAULT_PARTICIPANTS)
    assert normalize_participants(["Kapilar", "paranar", "kapilar"]) == ["kapilar", "paranar"]
    with pytest.raises(ValueError):
        normalize_participants(["kapilar"])
    with pytest.raises(ValueError):
        normalize_participants(["kapilar", "nakkirar"])  # the convener does not debate
    with pytest.raises(ValueError):
        normalize_participants(["kapilar", "valluvar"])
    with pytest.raises(ValueError):
        _run(rounds=0)
    with pytest.raises(ValueError):
        _run(rounds=discussion.MAX_ROUNDS + 1)
    with pytest.raises(ValueError):
        _run(topic="  ")


# --------------------------------------------------------------------------- #
# POST /avai/discuss
# --------------------------------------------------------------------------- #

client = TestClient(app_module.app)


class _FakeEvent:
    def __init__(self, text):
        self.content = SimpleNamespace(parts=[SimpleNamespace(text=text)])


def _patch_runners(monkeypatch, answer=faithful_speaker):
    for name in ("nakkirar", *DEFAULT_PARTICIPANTS):

        def make(pulavar):
            async def run_async(*, user_id, session_id, new_message, state_delta=None):
                yield _FakeEvent(await answer(pulavar, new_message.parts[0].text))

            return run_async

        monkeypatch.setattr(app_module._RUNNERS[name], "run_async", make(name))


def test_discuss_endpoint_returns_a_cited_transcript(monkeypatch):
    _patch_runners(monkeypatch)
    resp = client.post(
        "/avai/discuss",
        json={"topic": TOPIC, "participants": PASSING, "rounds": 2, "strict": True},
    )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    d = body["discussion"]
    assert d["participants"] == PASSING
    assert d["summary"]["accepted"] is True
    assert d["cited_verse_ids"]
    assert body["metadata"]["model_calls"] == len(PASSING) * 2 + 1


def test_discuss_endpoint_rejects_unknown_participant():
    resp = client.post(
        "/avai/discuss", json={"topic": TOPIC, "participants": ["kapilar", "valluvar"]}
    )
    assert resp.status_code == 400  # the app maps validation errors to 400


def test_discuss_endpoint_rejects_too_many_rounds():
    resp = client.post("/avai/discuss", json={"topic": TOPIC, "rounds": 9})
    assert resp.status_code == 400  # the app maps validation errors to 400


def test_discuss_endpoint_fails_visibly_when_every_model_call_fails(monkeypatch):
    async def down(pulavar, prompt):
        raise RuntimeError("provider down")

    _patch_runners(monkeypatch, down)
    resp = client.post("/avai/discuss", json={"topic": TOPIC, "participants": PASSING})
    assert resp.status_code == 502
    assert "provider down" not in resp.text

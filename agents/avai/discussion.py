"""அவை discussion mode — a topic argued by the council, not answered by one poet.

``routing.route_to_pulavar`` sends a question to one pulavar. This module runs
a discussion instead:

1. **Convene.** நக்கீரர் (the convener) puts the topic to the participants —
   by default ஔவையார், கபிலர், பரணர் and தொல்காப்பியர்.
2. **Opening round.** Each participant gets the lines of *their own poems* that
   retrieval ranks highest for the topic and answers from them, with citations.
3. **Challenge rounds.** Each participant answers another participant's
   accepted turn — agreeing, qualifying or disputing it — still from their own
   poems.
4. **Close.** நக்கீரர் summarises the accepted turns, citing only verses the
   avai has already cited.

The model proposes; Python decides. Every turn goes through
``output_contract.finalize_text`` — the same citation validator and முப்பால்
(aram/porul/inbam) harness as ``POST /avai/ask`` — and then a discussion rule:
a pulavar must cite at least one of their own verses, and may otherwise cite
only verses already cited in the avai. A turn that fails any of this is kept in
the transcript as a safe abstention with a named ``rejection``, never as text.

தொல்காப்பியர் has no poems in the corpus (தொல்காப்பியம் is not loaded), so he
speaks as the grammarian: he answers from the lines retrieval finds across the
corpus, and those lines count as his own for the rule above.

This module makes no model call itself. The caller passes a ``Speaker`` — an
async ``(pulavar_id, prompt) -> raw_text`` — so the orchestration is tested
offline and the REST door supplies the ADK runners.
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass
from typing import Awaitable, Callable, Iterable, Optional, Sequence

from . import config
from .citation_validator import ABSTENTION_MESSAGES_TA, PulavarCitationValidator
from .output_contract import HARNESS_REJECTION_TEXT, finalize_text
from .schemas import (
    AvaiDiscussion,
    DiscussionEvidence,
    DiscussionStage,
    DiscussionTurn,
    PulavarAnswer,
    TurnRejection,
)
from .tools.corpus import _VERSE_INDEX
from .tools.retrieval import _default_index

logger = logging.getLogger(__name__)

Speaker = Callable[[str, str], Awaitable[str]]

CONVENER = "nakkirar"
DEFAULT_PARTICIPANTS: tuple[str, ...] = ("avvaiyar", "kapilar", "paranar", "tholkappiyar")
MIN_ROUNDS, MAX_ROUNDS, DEFAULT_ROUNDS = 1, 3, 2
EVIDENCE_PER_TURN = 6
# How deep to read the BM25 ranking before filtering to one poet's verses. The
# ranking is over every line in the corpus, so a narrow poet needs a deep read.
_RETRIEVAL_DEPTH = 4000

PULAVAR_NAMES_TA = {
    "nakkirar": "நக்கீரர்",
    "avvaiyar": "ஔவையார்",
    "kapilar": "கபிலர்",
    "paranar": "பரணர்",
    "tholkappiyar": "தொல்காப்பியர்",
}

# Substrings of the corpus ``poet`` colophon that identify each pulavar. The
# colophons carry honorifics and punctuation ("நக்கீரனார்.", "ஒளவையார்"), so a
# stem match is the honest test. None means "no poems of their own in the
# corpus": the pulavar answers from the whole corpus.
_POET_STEMS: dict[str, Optional[tuple[str, ...]]] = {
    "nakkirar": ("நக்கீர",),
    "avvaiyar": ("ஔவை", "ஒளவை", "அவ்வை"),
    "kapilar": ("கபிலர்",),
    "paranar": ("பரணர்",),
    "tholkappiyar": None,
}

PARTICIPANT_IDS = frozenset(_POET_STEMS) - {CONVENER}


class DiscussionError(RuntimeError):
    """Every model call in the discussion failed; there is nothing to show."""


def _verse_ids_by_poet(index: dict[str, dict]) -> dict[str, frozenset[str]]:
    owned: dict[str, frozenset[str]] = {}
    for pulavar, stems in _POET_STEMS.items():
        if stems is None:
            continue
        owned[pulavar] = frozenset(
            verse_id
            for verse_id, verse in index.items()
            if any(stem in (verse.get("poet") or "") for stem in stems)
        )
    return owned


_OWN_VERSES = _verse_ids_by_poet(_VERSE_INDEX)


def own_verse_ids(pulavar: str) -> Optional[frozenset[str]]:
    """The verse ids a pulavar wrote, or None when they have no poems in the corpus."""
    return _OWN_VERSES.get(pulavar)


def gather_evidence(
    topic: str, pulavar: str, *, limit: int = EVIDENCE_PER_TURN
) -> list[DiscussionEvidence]:
    """The top-ranked verse lines for ``topic`` from this pulavar's own poems.

    Colophon lines are attribution, not verse, and are left out. At most one
    line per verse keeps the evidence spread over several poems.
    """
    if not topic.strip():
        return []
    owned = own_verse_ids(pulavar)
    index = _default_index()
    evidence: list[DiscussionEvidence] = []
    seen_verses: set[str] = set()
    for _score, i in index.search(topic, _RETRIEVAL_DEPTH):
        passage = index.passages[i]
        if passage["field"] == "colophon":
            continue
        verse_id = passage["verse_id"]
        if owned is not None and verse_id not in owned:
            continue
        if verse_id in seen_verses:
            continue
        seen_verses.add(verse_id)
        evidence.append(
            DiscussionEvidence(
                source_id=passage["source_id"],
                verse_id=verse_id,
                poem=passage.get("poem"),
                poet=passage.get("poet"),
                tinai=passage.get("tinai"),
                text=passage["text"],
            )
        )
        if len(evidence) >= limit:
            break
    return evidence


# --------------------------------------------------------------------------- #
# Prompts. DRAFT Tamil (AI-written): needs native-reviewer sign-off before
# launch, like REFLECTION_RULE in instructions.py. These are instructions to the
# model, not text shown to the user; each poet's persona instruction still
# applies on top of them.
# --------------------------------------------------------------------------- #


def _evidence_block(evidence: Sequence[DiscussionEvidence]) -> str:
    return "\n".join(f"- [{item.verse_id}] {item.text}" for item in evidence)


def _cite_rule(pulavar: str, allowed_extra: Iterable[str]) -> str:
    extra = sorted(set(allowed_extra))
    rule = (
        "ஒவ்வொரு கருத்துக்கும் பாடல் அடையாளத்தை [kurunthokai_100] என்ற வடிவில் மேற்கோள் காட்டுக. "
        "மேலே தரப்பட்ட பாடல்களில் குறைந்தது ஒன்றையேனும் கட்டாயம் மேற்கோள் காட்டுக."
    )
    if extra:
        rule += " அவையில் முன்பே சுட்டப்பட்ட இப்பாடல்களையும் சுட்டலாம்: " + ", ".join(extra) + "."
    rule += " வேறு எந்தப் பாடலையும் சுட்ட வேண்டாம்; சான்று இல்லையெனில் வெளிப்படையாக விலகுக."
    return rule


def _casual_evidence_block(evidence: Sequence[DiscussionEvidence]) -> str:
    if not evidence:
        return ""
    return (
        "\n\nவேண்டுமானால் துணையாகச் சுட்டக்கூடிய சில சங்க வரிகள் (கட்டாயம் இல்லை):\n"
        + _evidence_block(evidence)
    )


def opening_prompt(
    topic: str,
    pulavar: str,
    evidence: Sequence[DiscussionEvidence],
    *,
    strict: bool = True,
) -> str:
    name = PULAVAR_NAMES_TA[pulavar]
    if not strict:
        return (
            f"நக்கீரர் ஒரு நட்பான அவை உரையாடலைத் தொடங்கியிருக்கார். தலைப்பு: «{topic}»\n\n"
            f"{name} அவர்களே, உங்கள் தனித்துவமான பார்வையில் பயனரோடு இதமாப் பேசுங்க. "
            "தூய பேச்சுத் தமிழில் (இயல்பான அன்றாடத் தமிழ், வடசொற்கள் மற்றும் ஆங்கிலம் தவிர்த்து) "
            "2 முதல் 4 சுருக்கமான, அன்பான வாக்கியங்களில் உங்க கருத்தைச் சொல்லுங்க. "
            "பொருத்தமா இருந்தா மட்டும் சங்கப் பாடலையோ வரியையோ மேற்கோள் காட்டுங்க; "
            "எல்லா வாக்கியத்துக்கும் மேற்கோள் கட்டாயம் இல்லை."
            f"{_casual_evidence_block(evidence)}"
        )
    source = (
        "இலக்கண நோக்கில், அவைக்குக் கிடைத்த இச்சங்கப் பாடல் வரிகளைக் கொண்டு"
        if own_verse_ids(pulavar) is None
        else "உங்கள் சொந்தப் பாடல்களிலிருந்து எடுக்கப்பட்ட இவ்வரிகளைக் கொண்டு"
    )
    return (
        f"நக்கீரர் அவையைக் கூட்டியுள்ளார். அவையின் பொருள்: «{topic}»\n\n"
        f"{name} அவர்களே, {source} இப்பொருள் குறித்து உங்கள் கருத்தைச் சுருக்கமாகக் கூறுக "
        "(மூன்று முதல் ஐந்து வாக்கியங்கள்).\n\n"
        f"பாடல் வரிகள்:\n{_evidence_block(evidence)}\n\n"
        f"{_cite_rule(pulavar, ())}"
    )


def challenge_prompt(
    topic: str,
    pulavar: str,
    evidence: Sequence[DiscussionEvidence],
    target: DiscussionTurn,
    discussion_citations: Iterable[str],
    *,
    strict: bool = True,
) -> str:
    name = PULAVAR_NAMES_TA[pulavar]
    target_name = PULAVAR_NAMES_TA[target.pulavar]
    if not strict:
        return (
            f"தலைப்பு: «{topic}»\n\n"
            f"{target_name} இப்போ இப்படிச் சொன்னார்:\n«{target.answer.answer_text}»\n\n"
            f"{name} அவர்களே, {target_name} கருத்தோட உடன்படும் இடத்தையும், "
            "உங்களோட மாறுபட்ட அல்லது மேலதிகப் பார்வையையும் நட்பான தூய பேச்சுத் தமிழில் "
            "2 முதல் 4 வாக்கியங்களில் பகிர்ந்துக்கோங்க. "
            "பொருத்தமா இருந்தா மட்டும் சங்கப் பாடல் அடையாளத்தைச் சுட்டுங்க; "
            "கட்டாயம் இல்லை."
            f"{_casual_evidence_block(evidence)}"
        )
    return (
        f"அவையின் பொருள்: «{topic}»\n\n"
        f"{target_name} இவ்வாறு கூறினார்:\n«{target.answer.answer_text}»\n\n"
        f"{name} அவர்களே, {target_name} அவர்களின் கருத்தை உங்கள் பாடல்களின் சான்றுகொண்டு "
        "ஆய்க: எதை ஏற்கிறீர்கள், எதை மறுக்கிறீர்கள் அல்லது திருத்துகிறீர்கள், ஏன் என்று "
        "மூன்று முதல் ஐந்து வாக்கியங்களில் கூறுக.\n\n"
        f"உங்கள் பாடல் வரிகள்:\n{_evidence_block(evidence)}\n\n"
        f"{_cite_rule(pulavar, discussion_citations)}"
    )


def summary_prompt(
    topic: str,
    accepted: Sequence[DiscussionTurn],
    *,
    strict: bool = True,
) -> str:
    lines = []
    for turn in accepted:
        who = PULAVAR_NAMES_TA[turn.pulavar]
        if turn.responds_to:
            who += f" ({PULAVAR_NAMES_TA[turn.responds_to]} அவர்களுக்கு மறுமொழி)"
        lines.append(f"- {who}: {turn.answer.answer_text}")
    cited = sorted({verse_id for turn in accepted for verse_id in turn.cited_verse_ids})
    if not strict:
        cite_hint = (
            "\n\nவேண்டுமானால் அவையில் வந்த இந்தப் பாடல்களையும் சுட்டலாம்: "
            + ", ".join(cited) + "."
            if cited
            else ""
        )
        return (
            f"நக்கீரர் அவர்களே, பயனரோட அவை உரையாடலின் தலைப்பு: «{topic}»\n\n"
            "அவையில் புலவர்கள் பகிர்ந்த கருத்துகள்:\n" + "\n".join(lines) + "\n\n"
            "இவற்றையெல்லாம் இதமாகத் தொகுத்துப் பயனருக்கு உதவும் சுருக்கமான முடிவைத் "
            "தூய பேச்சுத் தமிழில் சொல்லுங்க: ஒத்த கருத்துகள், மாற்றுப் பார்வைகள், "
            "பயனர் அன்றாட வாழ்க்கையில் எடுத்துக்கக் கூடிய ஒரு சின்ன சிந்தனை அல்லது கேள்வி. "
            "பிற புலவர்களை மீண்டும் அழைக்க வேண்டாம்."
            f"{cite_hint}"
        )
    return (
        f"நக்கீரர் அவர்களே, அவையின் பொருள்: «{topic}»\n\n"
        "அவையில் ஏற்கப்பட்ட கருத்துகள்:\n" + "\n".join(lines) + "\n\n"
        "இவற்றைத் தொகுத்து அவையின் முடிவை உரைக்க: புலவர்கள் உடன்படும் இடங்கள், "
        "முரண்படும் இடங்கள், இன்னும் ஆய்வுக்குரிய வினாக்கள். பிற புலவர்களை அழைக்க வேண்டாம்; "
        "இக்கருத்துகளை மட்டுமே தொகுக்க.\n\n"
        "ஒவ்வொரு கருத்துக்கும் பாடல் அடையாளத்தை [kurunthokai_100] என்ற வடிவில் மேற்கோள் காட்டுக. "
        "அவையில் சுட்டப்பட்ட இப்பாடல்களை மட்டுமே சுட்டுக: " + ", ".join(cited) + "."
    )


# --------------------------------------------------------------------------- #
# One turn.
# --------------------------------------------------------------------------- #


def _abstention(reason: TurnRejection) -> PulavarAnswer:
    """A safe answer for a turn that is kept in the transcript but not accepted.

    Only already-reviewed abstention strings are used: "no evidence" for a turn
    that never reached the model, the harness rejection text otherwise.
    """
    text = (
        ABSTENTION_MESSAGES_TA["insufficient_evidence"]
        if reason == "no_own_evidence"
        else HARNESS_REJECTION_TEXT
    )
    return PulavarAnswer(
        answer_text=text,
        answer_text_ta=text,
        claims=[],
        citations=[],
        evidence_status="abstained",
        is_abstained=True,
        abstention_reason="insufficient_evidence" if reason == "no_own_evidence" else "harness_rejected",
        abstention_message_ta=text,
        confidence_score=0.0,
    )


_VERSE_ID_RE = re.compile(r"^[a-z]+_\d{1,4}$")


def _valid_verse_ids(answer: PulavarAnswer) -> list[str]:
    ids: list[str] = []
    for citation in answer.citations:
        if not citation.is_valid:
            continue
        verse_id = (citation.source.source_id if citation.source else citation.source_id).lower()
        verse_id = verse_id.split(":", 1)[0]
        if _VERSE_ID_RE.match(verse_id) and verse_id not in ids:
            ids.append(verse_id)
    return ids


@dataclass
class _TurnSpec:
    round: int
    stage: DiscussionStage
    pulavar: str
    prompt: str
    evidence: list[DiscussionEvidence]
    own: frozenset[str]  # verse ids that count as this speaker's own
    may_also_cite: frozenset[str]  # verse ids already cited in the avai
    responds_to: Optional[str] = None


def _rejected(spec: _TurnSpec, reason: TurnRejection, muppal: Optional[dict] = None) -> DiscussionTurn:
    return DiscussionTurn(
        round=spec.round,
        stage=spec.stage,
        pulavar=spec.pulavar,
        responds_to=spec.responds_to,
        answer=_abstention(reason),
        accepted=False,
        rejection=reason,
        cited_verse_ids=[],
        evidence=spec.evidence,
        muppal=muppal,
    )


async def _run_turn(
    spec: _TurnSpec,
    *,
    topic: str,
    speak: Speaker,
    validator: Optional[PulavarCitationValidator],
    strict: bool = True,
) -> tuple[DiscussionTurn, bool]:
    """Run one turn. Returns the turn and whether the model call itself failed."""
    try:
        raw = await speak(spec.pulavar, spec.prompt)
    except Exception:
        logger.exception("avai discussion: speaker failed for pulavar=%s", spec.pulavar)
        return _rejected(spec, "speaker_error"), True

    final = finalize_text(raw, user_query=topic, validator=validator, strict=strict)
    muppal = final.harness.to_dict()
    if strict and final.blocked:
        return _rejected(spec, "harness_rejected", muppal), False
    if final.answer.is_abstained:
        return _rejected(spec, "abstained", muppal), False

    cited = _valid_verse_ids(final.answer)
    if strict:
        own_cited = [verse_id for verse_id in cited if verse_id in spec.own]
        outside = [
            verse_id for verse_id in cited if verse_id not in spec.own and verse_id not in spec.may_also_cite
        ]
        if not own_cited or outside:
            return _rejected(spec, "not_own_poems", muppal), False

    return (
        DiscussionTurn(
            round=spec.round,
            stage=spec.stage,
            pulavar=spec.pulavar,
            responds_to=spec.responds_to,
            answer=final.answer,
            accepted=True,
            rejection="none",
            cited_verse_ids=cited,
            evidence=spec.evidence,
            muppal=muppal,
        ),
        False,
    )


def _own_for(pulavar: str, evidence: Sequence[DiscussionEvidence]) -> frozenset[str]:
    owned = own_verse_ids(pulavar)
    if owned is not None:
        return owned
    # No poems of their own: the lines put in front of them are theirs to cite.
    return frozenset(item.verse_id for item in evidence)


def _challenge_target(
    pulavar: str, order: Sequence[str], round_number: int, previous: dict[str, DiscussionTurn]
) -> Optional[DiscussionTurn]:
    """Who this pulavar answers in this round: deterministic rotation.

    Round 2 answers the next participant in order, round 3 the one after, so the
    same pair does not argue every round. Only accepted turns can be challenged.
    """
    start = order.index(pulavar)
    for step in range(1, len(order)):
        candidate = order[(start + (round_number - 2) + step) % len(order)]
        if candidate != pulavar and candidate in previous:
            return previous[candidate]
    return None


def _ordered_unique(ids: Iterable[str]) -> list[str]:
    return list(dict.fromkeys(ids))


def normalize_participants(participants: Optional[Sequence[str]]) -> list[str]:
    """Validate a caller's participant list; default to the four specialists."""
    if not participants:
        return list(DEFAULT_PARTICIPANTS)
    chosen = _ordered_unique(p.strip().lower() for p in participants)
    unknown = [p for p in chosen if p not in PARTICIPANT_IDS]
    if unknown:
        raise ValueError(f"unknown participants: {unknown}")
    if len(chosen) < 2:
        raise ValueError("a discussion needs at least two participants")
    return chosen


async def run_discussion(
    topic: str,
    speak: Speaker,
    *,
    participants: Optional[Sequence[str]] = None,
    rounds: int = DEFAULT_ROUNDS,
    validator: Optional[PulavarCitationValidator] = None,
    strict: Optional[bool] = None,
) -> AvaiDiscussion:
    """Run an அவை discussion on ``topic`` and return the full transcript.

    When ``strict`` is omitted it follows :func:`avai.config.is_strict_mode`
    (default ``False`` — lenient personal Agam/Puram wellness discussions where
    pulavars can speak freely even without matching corpus hits, and any real
    verse IDs they cite are verified as helpful references).

    When ``strict=True``, enforces own-poem retrieval, mandatory citations, and
    blocking முப்பால் gates on every turn.
    """
    effective_strict = config.is_strict_mode() if strict is None else strict
    topic = topic.strip()
    if not topic:
        raise ValueError("topic is required")
    if not MIN_ROUNDS <= rounds <= MAX_ROUNDS:
        raise ValueError(f"rounds must be {MIN_ROUNDS}..{MAX_ROUNDS}")
    order = normalize_participants(participants)

    evidence = {pulavar: gather_evidence(topic, pulavar) for pulavar in order}
    turns: list[DiscussionTurn] = []
    calls = 0
    failures = 0

    async def run_round(specs: list[_TurnSpec]) -> list[DiscussionTurn]:
        nonlocal calls, failures
        results = await asyncio.gather(
            *(
                _run_turn(
                    spec,
                    topic=topic,
                    speak=speak,
                    validator=validator,
                    strict=effective_strict,
                )
                for spec in specs
            )
        )
        calls += len(results)
        failures += sum(1 for _, failed in results if failed)
        return [turn for turn, _ in results]

    def discussion_citations() -> frozenset[str]:
        return frozenset(v for turn in turns if turn.accepted for v in turn.cited_verse_ids)

    # Round 1 — opening statements.
    opening: list[_TurnSpec] = []
    for pulavar in order:
        spec = _TurnSpec(
            round=1,
            stage="opening",
            pulavar=pulavar,
            prompt=opening_prompt(topic, pulavar, evidence[pulavar], strict=effective_strict),
            evidence=evidence[pulavar],
            own=_own_for(pulavar, evidence[pulavar]),
            may_also_cite=frozenset(),
        )
        if effective_strict and not evidence[pulavar]:
            turns.append(_rejected(spec, "no_own_evidence"))
        else:
            opening.append(spec)
    turns.extend(await run_round(opening))
    turns.sort(key=lambda t: order.index(t.pulavar))

    # Rounds 2..n — each pulavar answers another's accepted turn.
    previous = {t.pulavar: t for t in turns if t.accepted}
    for round_number in range(2, rounds + 1):
        cited_so_far = discussion_citations()
        specs: list[_TurnSpec] = []
        for pulavar in order:
            if effective_strict and not evidence[pulavar]:
                continue
            target = _challenge_target(pulavar, order, round_number, previous)
            if target is None:
                continue
            specs.append(
                _TurnSpec(
                    round=round_number,
                    stage="challenge",
                    pulavar=pulavar,
                    prompt=challenge_prompt(
                        topic,
                        pulavar,
                        evidence[pulavar],
                        target,
                        cited_so_far,
                        strict=effective_strict,
                    ),
                    evidence=evidence[pulavar],
                    own=_own_for(pulavar, evidence[pulavar]),
                    may_also_cite=cited_so_far,
                    responds_to=target.pulavar,
                )
            )
        if not specs:
            break
        round_turns = await run_round(specs)
        turns.extend(round_turns)
        previous = {t.pulavar: t for t in round_turns if t.accepted} or previous

    # Close — நக்கீரர் summarises what the avai accepted.
    accepted = [t for t in turns if t.accepted]
    summary_round = rounds + 1
    cited = discussion_citations()
    summary_spec = _TurnSpec(
        round=summary_round,
        stage="summary",
        pulavar=CONVENER,
        prompt=summary_prompt(topic, accepted, strict=effective_strict) if accepted else "",
        evidence=[],
        own=cited,  # the convener's "own" evidence is what the avai cited
        may_also_cite=cited,
    )
    if accepted:
        summary, failed = await _run_turn(
            summary_spec,
            topic=topic,
            speak=speak,
            validator=validator,
            strict=effective_strict,
        )
        calls += 1
        failures += int(failed)
    else:
        summary = _rejected(summary_spec, "no_own_evidence")

    if calls and failures == calls:
        raise DiscussionError("every model call in the discussion failed")

    return AvaiDiscussion(
        topic=topic,
        convener=CONVENER,
        participants=order,
        rounds=rounds,
        turns=turns,
        summary=summary,
        cited_verse_ids=_ordered_unique(v for t in [*turns, summary] if t.accepted for v in t.cited_verse_ids),
        is_abstained=not accepted and not summary.accepted,
    )


__all__ = [
    "CONVENER",
    "DEFAULT_PARTICIPANTS",
    "DEFAULT_ROUNDS",
    "MAX_ROUNDS",
    "MIN_ROUNDS",
    "PARTICIPANT_IDS",
    "PULAVAR_NAMES_TA",
    "DiscussionError",
    "Speaker",
    "gather_evidence",
    "normalize_participants",
    "own_verse_ids",
    "run_discussion",
]

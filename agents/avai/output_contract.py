"""Shared output contract for both Avai doors (REST and ADK).

The model proposes; Python decides. This module is the one place that turns a
raw model string into a validated :class:`PulavarAnswer` and then runs the Track D
முப்பால் harness over it. ``api/app.py`` and the ADK ``after_agent`` callback both
call :func:`finalize_text`, so the REST door and ``adk web`` cannot validate an
answer differently.

The module is deliberately model-free. It performs no I/O and no model calls;
the citation validator is deterministic and the gates are pure Python.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from . import config, safety
from .citation_validator import (
    ABSTENTION_MESSAGES_TA,
    PulavarCitationValidator,
)
from .gates import aram_gate, inbam_gate, porul_gate
from .harness import HarnessResult, run_harness
from .instructions import QUESTION_LABEL_TA
from .schemas import (
    MudhalPorul,
    Mupporul,
    MupporulKaru,
    PulavarAnswer,
    Urpporul,
)
from .tools.tinai import get_tinai_context

_DEFAULT_VALIDATOR = PulavarCitationValidator()

# Reuse an already-reviewed abstention string rather than adding a new Tamil
# sentence that has not passed native-speaker review.
HARNESS_REJECTION_TEXT = ABSTENTION_MESSAGES_TA["insufficient_evidence"]


@dataclass(frozen=True)
class FinalAnswer:
    """A validated answer plus the contract verdict for this turn.

    ``response_text`` is what the REST door returns today (the validator's
    answer text). ``enforcement_text`` is what an enforcing door must emit: the
    abstention message when the harness rejects a non-abstained answer.
    ``blocked`` is true only for a rejected *answer*, never for a legitimate
    abstention — an abstention is already the safe outcome.
    """

    answer: PulavarAnswer
    harness: HarnessResult
    response_text: str
    enforcement_text: str
    blocked: bool
    output_safety: safety.SafetyResult
    sanitized: bool

    @property
    def is_abstained(self) -> bool:
        return self.answer.is_abstained

    @property
    def public_answer(self) -> PulavarAnswer:
        """The answer a door may return.

        A rejected answer is never exposed: the caller gets a safe abstention
        with no claims and no citations, while ``muppal`` still records which
        gates failed.
        """
        if not self.blocked:
            return self.answer
        return PulavarAnswer(
            answer_text=HARNESS_REJECTION_TEXT,
            answer_text_ta=HARNESS_REJECTION_TEXT,
            claims=[],
            citations=[],
            evidence_status="abstained",
            is_abstained=True,
            abstention_reason="harness_rejected",
            abstention_message_ta=HARNESS_REJECTION_TEXT,
            confidence_score=0.0,
        )


# Tholkappiyar's second step turns prose into Scenario JSON for other code. A
# reader has already received the prose, so the JSON is never part of an answer.
_STRUCTURED_AUTHORS = frozenset({"_tholkappiyar_formatter"})


def reader_text(parts: list[tuple[str, str]]) -> str:
    """Join one turn's ``(author, text)`` events into the text a reader sees.

    Leaves out structured helper output, and an earlier text that a later one
    repeats in full (Paranar's painter quotes the researcher's whole scene).
    """
    texts = [text for author, text in parts if author not in _STRUCTURED_AUTHORS]
    if not any(text.strip() for text in texts):
        texts = [text for _, text in parts]
    # "One moment, let me look" before a tool call is not the answer: once a later
    # text restates the question, everything before it was narration.
    opens = [i for i, t in enumerate(texts) if t.lstrip("* \n").startswith(QUESTION_LABEL_TA)]
    if opens:
        texts = texts[opens[-1] :]
    kept = [
        text
        for i, text in enumerate(texts)
        if not text.strip() or not any(text.strip() in later for later in texts[i + 1 :])
    ]
    return "".join(kept)


def question_in_tamil(answer_text: str) -> Optional[str]:
    """Return the reader's question as the answer's first line states it in Tamil.

    ``None`` when the line is missing or holds no Tamil: the caller then shows
    nothing rather than a guess.
    """
    lines = (answer_text or "").strip().splitlines()
    first = lines[0].replace("*", "").strip() if lines else ""
    if not first.startswith(QUESTION_LABEL_TA):
        return None
    question = first[len(QUESTION_LABEL_TA) :].strip()
    has_tamil = any("\u0b80" <= char <= "\u0bff" for char in question)
    return question if has_tamil else None


def _mupporul_from_tinai(tinai: str):
    """Build the Track C data object for one tiṇai, or None when incomplete."""
    context = get_tinai_context(tinai)
    if not context or "error" in context:
        return None
    try:
        return Mupporul(
            mudhalporul=MudhalPorul(**context["mudhalporul"]),
            karupporul=MupporulKaru(**context["karupporul"]),
            uripporul=Urpporul(**context["uripporul"]),
        )
    except (KeyError, TypeError, ValueError):
        return None


def attach_mupporul(answer: PulavarAnswer) -> PulavarAnswer:
    """Attach the cited tiṇai's முப்பொருள் when the model did not supply one.

    The validator already verified the citation against the corpus; its
    ``source.tinai`` is therefore the authoritative key into the Track C data.
    Multiple tiṇais in one answer are left unresolved rather than guessing.

    A poem whose tiṇai the corpus does not record (``unknown``) yields no
    mupporul here, and that is correct: nothing may be invented. ``porul_gate``
    then reports ``thinai_not_recorded`` as *not applicable* instead of failing
    the answer, and அறம் still rejects any tiṇai the cited text does not
    support.
    """
    if answer.is_abstained or answer.mupporul is not None:
        return answer
    tinais = {
        citation.source.tinai
        for citation in answer.citations
        if citation.is_valid and citation.source and citation.source.tinai
    }
    if len(tinais) != 1:
        return answer
    mupporul = _mupporul_from_tinai(next(iter(tinais)))
    if mupporul is None:
        return answer
    return answer.model_copy(update={"mupporul": mupporul})


def run_muppal_harness(answer: PulavarAnswer) -> HarnessResult:
    """Run the three Track D gates over an already-validated answer.

    Kept as a named function so the ADK callback and REST door call exactly the
    same composition, and so tests can prove the callback reached it.
    """
    return run_harness(
        aram=lambda: aram_gate(answer),
        porul=lambda: porul_gate(answer),
        inbam=lambda: inbam_gate(answer),
    )


def finalize_text(
    raw_text: str,
    *,
    user_query: str = "",
    validator: Optional[PulavarCitationValidator] = None,
    conversation_in_scope: bool = False,
    strict: Optional[bool] = None,
) -> FinalAnswer:
    """Validate ``raw_text`` once, then run the Track D harness once.

    When ``strict`` is omitted it follows :func:`avai.config.is_strict_mode`
    (default ``False`` — personal Agam/Puram wellness & discussion mode).

    In lenient mode:
    - Output safety (secret redaction, script-injection neutralization) and
      Unicode / prompt-injection checks always run.
    - Real verse IDs that appear are verified and enriched with ``mupporul``
      when unambiguous; fabricated IDs are dropped without nuking the reply.
    - The முப்பால் harness still runs and reports advisory quality signals,
      but never replaces a warm conversational reply with an abstention.

    In strict mode (``strict=True`` or ``AVAI_STRICT_MODE=1``):
    - Full scholarly citation, scope, mupporul, தனித்தமிழ் purity, and
      readability gates enforce blocking abstention.
    """
    effective_strict = config.is_strict_mode() if strict is None else strict
    candidate = (raw_text or "").strip()

    output_safety = safety.inspect_output(candidate)
    sanitized = False
    if not output_safety.allowed:
        candidate = safety.sanitize_output(candidate)
        sanitized = True

    answer = (validator or _DEFAULT_VALIDATOR).validate_answer(
        candidate,
        user_query=user_query,
        conversation_in_scope=conversation_in_scope,
        strict=effective_strict,
    )
    answer = attach_mupporul(answer)
    harness = run_muppal_harness(answer)

    blocked = effective_strict and not harness.overall and not answer.is_abstained
    enforcement_text = answer.answer_text
    if blocked:
        enforcement_text = HARNESS_REJECTION_TEXT

    return FinalAnswer(
        answer=answer,
        harness=harness,
        response_text=answer.answer_text,
        enforcement_text=enforcement_text,
        blocked=blocked,
        output_safety=output_safety,
        sanitized=sanitized,
    )


__all__ = [
    "FinalAnswer",
    "HARNESS_REJECTION_TEXT",
    "attach_mupporul",
    "finalize_text",
    "question_in_tamil",
    "reader_text",
    "run_muppal_harness",
]

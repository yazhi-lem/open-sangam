"""முப்பால் gate implementations.

D2 implements the அறம் gate here. பொருள் (D3) and இன்பம் (D4) follow.

The gates consume the *already validated* ``PulavarAnswer`` that
``PulavarCitationValidator.validate_answer`` produced. They do not re-run the
model or re-parse raw output — the REST door and the ADK door both validate
first, and the gate is the second, deterministic read of that result.

User-facing Tamil ``reasons`` are deliberately left empty until B3 decides the
failure mode and a native speaker reviews the wording. ``evidence`` carries the
structured detail so the caller can render or log it without guessing.
"""

from __future__ import annotations

from typing import Mapping, Optional

from .citation_validator import verify_tamil_purity
from .harness import GateResult, MuppalGate
from .schemas import PulavarAnswer

# The validator only reaches these statuses when the answer is safe to show.
_ACCEPTED_EVIDENCE_STATUSES = frozenset({"verified", "partially_verified"})


def aram_gate(
    answer: PulavarAnswer,
    *,
    loan_terms: Optional[Mapping[str, str]] = None,
) -> GateResult:
    """அறம் gate — evidence integrity and தனித்தமிழ் purity.

    Passes only when all of these hold:

    1. the answer did not abstain,
    2. every citation present is valid (the validator already rejects fabricated
       sources, wrong attribution, and unsupported factual claims),
    3. the evidence status is ``verified`` or ``partially_verified``,
    4. both ``answer_text`` and ``answer_text_ta`` are Grantha-free.

    A greeting with no citations still passes: the validator only leaves a
    non-abstained answer when its factual claims are supported, so "no
    citations" is not the same as "no evidence".
    """
    checks: list[tuple[str, bool]] = []
    evidence: dict[str, object] = {}

    # 1. Abstention.
    checks.append(("not_abstained", not answer.is_abstained))
    if answer.is_abstained:
        evidence["abstention_reason"] = answer.abstention_reason

    # 2. Citations, if any, must all be valid.
    citations = list(answer.citations)
    invalid = [c.citation_id for c in citations if not c.is_valid]
    checks.append(("citations_valid", not invalid))
    evidence["citation_count"] = len(citations)
    if invalid:
        evidence["invalid_citations"] = invalid

    # 3. Evidence status.
    checks.append(
        ("evidence_status", answer.evidence_status in _ACCEPTED_EVIDENCE_STATUSES)
    )
    evidence["evidence_status"] = answer.evidence_status

    # 4. தனித்தமிழ் purity on both text fields.
    texts = [answer.answer_text]
    if answer.answer_text_ta:
        texts.append(answer.answer_text_ta)
    impure: set[str] = set()
    for text in texts:
        report = verify_tamil_purity(text, loan_terms=loan_terms)
        impure.update(report.offending_terms)
    checks.append(("tamil_pure", not impure))
    if impure:
        evidence["impure_terms"] = sorted(impure)

    failed = [name for name, ok in checks if not ok]
    passed = not failed
    evidence["checks"] = {name: ok for name, ok in checks}
    if failed:
        evidence["failed_checks"] = failed

    return GateResult(
        gate=MuppalGate.ARAM,
        passed=passed,
        score=sum(1 for _, ok in checks if ok) / len(checks),
        reasons=(),
        evidence=evidence,
    )


__all__ = ["aram_gate"]

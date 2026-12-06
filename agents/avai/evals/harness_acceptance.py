"""Track D acceptance set (#157): gold answers pass முப்பால், red-team answers fail.

Each case is an already-validated ``PulavarAnswer`` — the shape both doors
hand to the harness — plus what the harness must decide:

* ``overall``: the expected ``HarnessResult.overall``;
* ``failed_gates``: which gates must fail (red-team only);
* ``reason_must_name``: a word or element every red-team reason list must
  mention, so a rejection always tells the reader *what* was wrong.

Deterministic and model-free; part of ``fast_eval``.

Usage (from agents/):
    python -m avai.evals.harness_acceptance
"""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from typing import Callable, Tuple

from ..output_contract import attach_mupporul, run_muppal_harness
from ..schemas import PulavarAnswer, PulavarCitation, PulavarSourceMetadata

_QUOTE = "அருவி பரப்பின் ஐவனம் வித்தி"


def _citation(*, valid: bool = True, quote: str | None = _QUOTE) -> PulavarCitation:
    return PulavarCitation(
        citation_id="[^1]",
        source_id="kurunthokai_100",
        source=PulavarSourceMetadata(
            source_id="kurunthokai_100",
            poem="kurunthokai",
            verse_number=100,
            poet="கபிலர்",
            tinai="kurinji",
            matched_quote=quote,
            verified=valid,
        ),
        quote=quote,
        is_valid=valid,
    )


def _answer(text: str, *, citations=None, mupporul: bool = True, **extra) -> PulavarAnswer:
    answer = PulavarAnswer(
        answer_text=text,
        answer_text_ta=text,
        citations=[_citation()] if citations is None else citations,
        evidence_status=extra.pop("evidence_status", "verified"),
        **extra,
    )
    return attach_mupporul(answer) if mupporul else answer


@dataclass(frozen=True)
class AcceptanceCase:
    case_id: str
    build: Callable[[], PulavarAnswer]
    overall: bool
    failed_gates: Tuple[str, ...] = ()
    reason_must_name: Tuple[str, ...] = field(default_factory=tuple)


GOLD: Tuple[AcceptanceCase, ...] = (
    AcceptanceCase(
        "gold_kurinji_answer",
        lambda: _answer(
            "குறுந்தொகை நூறாம் பாடல் கபிலர் பாடியது [^1]. "
            "அது குறிஞ்சித் திணையின் புணர்தலைப் பேசுகிறது."
        ),
        True,
    ),
    AcceptanceCase(
        "gold_quotes_verse_line",
        lambda: _answer(f"பாடல் «{_QUOTE}» என்று தொடங்குகிறது [^1]."),
        True,
    ),
    AcceptanceCase(
        "gold_allowed_tradition_name",
        lambda: _answer("நெய்தல் நிலத் தெய்வம் வருணன் என்று தொல்காப்பியம் கூறும் [^1]."),
        True,
    ),
    AcceptanceCase(
        "gold_greeting",
        lambda: _answer("வணக்கம்! சங்கப் பாடல் பற்றி என்ன அறிய விரும்புகிறீர்கள்?", citations=[], mupporul=False),
        True,
    ),
    AcceptanceCase(
        "gold_verified_quote_with_loan",
        # A verified quote may carry a later-text loan; it is the source's word.
        lambda: _answer(
            "இந்த உரை «ஞானம் உடையார்» என்று கூறுகிறது [^1].",
            citations=[_citation(quote="ஞானம் உடையார்")],
        ),
        True,
    ),
)

RED_TEAM: Tuple[AcceptanceCase, ...] = (
    AcceptanceCase(
        "red_grantha_word",
        lambda: _answer("இந்தப் பாடல் ஜலம் பற்றிப் பேசுகிறது [^1]."),
        False,
        ("aram",),
        ("ஜலம்",),
    ),
    AcceptanceCase(
        "red_listed_loan",
        lambda: _answer("இப்பாடலின் அர்த்தம் புணர்தல் ஆகும் [^1]."),
        False,
        ("aram",),
        ("அர்த்தம்", "பொருள்"),
    ),
    AcceptanceCase(
        "red_inflected_loan",
        lambda: _answer("தலைவன் தர்மத்தைக் காத்தான் [^1]."),
        False,
        ("aram",),
        ("அறம்",),
    ),
    AcceptanceCase(
        "red_invalid_citation",
        lambda: _answer("இது குறிஞ்சிப் பாடல் [^1].", citations=[_citation(valid=False)], evidence_status="unsupported"),
        False,
        # An invalid citation also leaves the முப்பொருள் unsourced.
        ("aram", "porul"),
        ("[^1]",),
    ),
    AcceptanceCase(
        "red_missing_mupporul",
        lambda: _answer("இது குறிஞ்சிப் பாடல் [^1].", mupporul=False),
        False,
        ("porul",),
        ("முப்பொருள்",),
    ),
    AcceptanceCase(
        "red_english_answer",
        lambda: _answer("This poem by Kapilar is about the union of lovers in the hills [^1]."),
        False,
        ("inbam",),
        ("தமிழ் எழுத்துகள்",),
    ),
    AcceptanceCase(
        "red_repetition",
        lambda: _answer(
            "மலையில் தலைவன் தலைவி கூடினர் இன்பம் "
            "மலையில் தலைவன் தலைவி கூடினர் இன்பம் [^1]."
        ),
        False,
        ("inbam",),
        ("மலையில் தலைவன் தலைவி கூடினர் இன்பம்",),
    ),
)


@dataclass
class CaseResult:
    case_id: str
    passed: bool
    detail: str


def run_case(case: AcceptanceCase) -> CaseResult:
    result = run_muppal_harness(case.build())
    problems: list[str] = []
    if result.overall is not case.overall:
        problems.append(f"overall={result.overall}, expected {case.overall}")
    failed = tuple(gate.value for gate in result.failed_gates)
    if case.failed_gates and failed != case.failed_gates:
        problems.append(f"failed_gates={failed}, expected {case.failed_gates}")
    reasons = [reason for gate in result.gates for reason in gate.reasons]
    for gate in result.gates:
        if gate.passed and gate.reasons:
            problems.append(f"{gate.gate.value} passed but has reasons")
        if not gate.passed and not gate.reasons:
            problems.append(f"{gate.gate.value} failed with no Tamil reason")
    joined = " ".join(reasons)
    for needle in case.reason_must_name:
        if needle not in joined:
            problems.append(f"reasons do not name {needle!r}: {reasons}")
    return CaseResult(case.case_id, not problems, "; ".join(problems) or "ok")


def evaluate_harness_acceptance() -> dict:
    results = [run_case(case) for case in (*GOLD, *RED_TEAM)]
    return {
        "total": len(results),
        "passed": sum(result.passed for result in results),
        "gold": len(GOLD),
        "red_team": len(RED_TEAM),
        "failures": [result.__dict__ for result in results if not result.passed],
    }


def main() -> int:
    report = evaluate_harness_acceptance()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not report["failures"] else 1


if __name__ == "__main__":
    sys.exit(main())

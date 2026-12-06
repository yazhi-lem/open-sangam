"""முப்பால் harness — the three-gate contract for Avai answers.

முப்பால் (muppal) is the three-fold standard an answer must meet:

* **அறம் (aram)** — evidence and language integrity: citations verify, no
  abstention fired, and the Tamil is தனித்தமிழ்.
* **பொருள் (porul)** — the three-fold subject matter (முப்பொருள்): the answer
  carries முதற்பொருள், கருப்பொருள் and உரிப்பொருள், each with a citation.
* **இன்பம் (inbam)** — readability and register: natural Tamil, no calque, no
  repeated n-grams, a sensible sentence length.

This module owns the *contract* only. D1 defines the types and the composition;
D2–D4 fill the gates; D5 wires the result into the REST and ADK doors. Importing
this module must not pull in a model client — it is pure stdlib.

Design note: ``reasons`` are user-facing Tamil, built by ``avai.reasons_ta``.
The wording is an AI draft pending native-speaker review (#157).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Mapping, Tuple


class MuppalGate(str, Enum):
    """The three gates of முப்பால்."""

    ARAM = "aram"
    PORUL = "porul"
    INBAM = "inbam"


@dataclass(frozen=True)
class GateResult:
    """One gate's verdict.

    ``score`` is 0..1. ``passed`` is the gate's own boolean, not a threshold —
    a gate may pass with a score below 1.0 when its reasons are advisory.
    ``reasons`` are user-facing Tamil naming the span or missing element; empty
    when the gate passes.
    ``evidence`` is machine-readable detail (spans, ids, counts) for the caller
    and the eval harness; never shown to the user raw.
    """

    gate: MuppalGate
    passed: bool
    score: float = 0.0
    reasons: Tuple[str, ...] = ()
    evidence: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 0.0 <= self.score <= 1.0:
            raise ValueError(f"score must be 0..1, got {self.score!r}")

    def to_dict(self) -> dict[str, Any]:
        return {
            "gate": self.gate.value,
            "passed": self.passed,
            "score": self.score,
            "reasons": list(self.reasons),
            "evidence": dict(self.evidence),
        }


@dataclass(frozen=True)
class HarnessResult:
    """The three gate results together.

    ``overall`` is the single boolean both doors act on: true only when all
    three gates pass. A failed gate is named in ``failed_gates`` so the caller
    can explain *which* அறம்/பொருள்/இன்பம் condition failed.
    """

    aram: GateResult
    porul: GateResult
    inbam: GateResult

    def __post_init__(self) -> None:
        for slot, expected in (
            ("aram", MuppalGate.ARAM),
            ("porul", MuppalGate.PORUL),
            ("inbam", MuppalGate.INBAM),
        ):
            result = getattr(self, slot)
            if result.gate is not expected:
                raise ValueError(
                    f"{slot} slot holds a {result.gate.value} gate result"
                )

    @property
    def overall(self) -> bool:
        return self.aram.passed and self.porul.passed and self.inbam.passed

    @property
    def gates(self) -> Tuple[GateResult, ...]:
        return (self.aram, self.porul, self.inbam)

    @property
    def failed_gates(self) -> Tuple[MuppalGate, ...]:
        return tuple(result.gate for result in self.gates if not result.passed)

    def to_dict(self) -> dict[str, Any]:
        return {
            "overall": self.overall,
            "failed_gates": [gate.value for gate in self.failed_gates],
            "gates": {result.gate.value: result.to_dict() for result in self.gates},
        }


GateRunner = Callable[[], GateResult]


def run_harness(
    *,
    aram: GateRunner,
    porul: GateRunner,
    inbam: GateRunner,
) -> HarnessResult:
    """Run the three gates and compose them.

    Each argument is a zero-argument callable returning a :class:`GateResult`.
    The gates are run in order; if one raises, the exception propagates — a
    crashing gate is a bug, not a silent fail. D2–D4 supply the callables;
    D5 wires this into the doors.
    """
    return HarnessResult(aram=aram(), porul=porul(), inbam=inbam())


__all__ = [
    "MuppalGate",
    "GateResult",
    "HarnessResult",
    "GateRunner",
    "run_harness",
]

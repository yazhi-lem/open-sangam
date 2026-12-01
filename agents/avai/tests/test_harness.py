"""Contract tests for the முப்பால் harness skeleton (D1).

No model calls, no gate logic: these lock the types and the composition so
D2–D4 can fill gates without changing the contract.
"""

import pytest

from avai.harness import (
    GateResult,
    HarnessResult,
    MuppalGate,
    run_harness,
)


def _pass(gate: MuppalGate, score: float = 1.0) -> GateResult:
    return GateResult(gate=gate, passed=True, score=score)


def _fail(gate: MuppalGate, score: float = 0.0) -> GateResult:
    return GateResult(gate=gate, passed=False, score=score)


def _all_pass() -> HarnessResult:
    return HarnessResult(
        aram=_pass(MuppalGate.ARAM),
        porul=_pass(MuppalGate.PORUL),
        inbam=_pass(MuppalGate.INBAM),
    )


def test_gate_enum_values():
    assert {gate.value for gate in MuppalGate} == {"aram", "porul", "inbam"}


def test_score_out_of_range_is_rejected():
    with pytest.raises(ValueError):
        GateResult(gate=MuppalGate.ARAM, passed=True, score=1.5)
    with pytest.raises(ValueError):
        GateResult(gate=MuppalGate.ARAM, passed=True, score=-0.1)


def test_overall_true_only_when_all_pass():
    assert _all_pass().overall is True


@pytest.mark.parametrize(
    "slot, gate",
    [
        ("aram", MuppalGate.ARAM),
        ("porul", MuppalGate.PORUL),
        ("inbam", MuppalGate.INBAM),
    ],
)
def test_overall_false_when_any_gate_fails(slot, gate):
    kwargs = {
        "aram": _pass(MuppalGate.ARAM),
        "porul": _pass(MuppalGate.PORUL),
        "inbam": _pass(MuppalGate.INBAM),
    }
    kwargs[slot] = _fail(gate)
    result = HarnessResult(**kwargs)
    assert result.overall is False
    assert result.failed_gates == (gate,)


def test_failed_gates_names_every_failure():
    result = HarnessResult(
        aram=_fail(MuppalGate.ARAM),
        porul=_pass(MuppalGate.PORUL),
        inbam=_fail(MuppalGate.INBAM),
    )
    assert result.failed_gates == (MuppalGate.ARAM, MuppalGate.INBAM)


def test_slot_and_gate_must_match():
    with pytest.raises(ValueError):
        HarnessResult(
            aram=_pass(MuppalGate.PORUL),
            porul=_pass(MuppalGate.PORUL),
            inbam=_pass(MuppalGate.INBAM),
        )


def test_run_harness_calls_each_gate_once():
    calls = []

    def gate(name):
        def runner():
            calls.append(name)
            return _pass(MuppalGate(name))

        return runner

    result = run_harness(
        aram=gate("aram"),
        porul=gate("porul"),
        inbam=gate("inbam"),
    )
    assert calls == ["aram", "porul", "inbam"]
    assert result.overall is True


def test_to_dict_round_trips_the_contract():
    result = HarnessResult(
        aram=_pass(MuppalGate.ARAM),
        porul=_fail(MuppalGate.PORUL, score=0.25),
        inbam=_pass(MuppalGate.INBAM),
    )
    payload = result.to_dict()
    assert payload["overall"] is False
    assert payload["failed_gates"] == ["porul"]
    assert payload["gates"]["porul"]["passed"] is False
    assert payload["gates"]["porul"]["score"] == 0.25

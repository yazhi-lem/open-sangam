"""Tests for avai/evals/citation_gate.py — the mechanical half of #200's M3 gate.

The real corpus is used for the verse ids (``kurunthokai_100`` exists,
``kurunthokai_9999`` does not), because whether a citation resolves is the whole
point of the "invented citation" check. Everything else is synthetic.

Run from ``agents/``:

    pytest avai/tests/test_citation_gate.py
"""

import json
from types import SimpleNamespace

import pytest

from avai.evals import citation_gate as gate

REAL_VERSE = "kurunthokai_100"
MISSING_VERSE = "kurunthokai_9999"

CITED_ANSWER = f"குறுந்தொகை 100 குறிஞ்சித் திணை; கபிலர் பாடியது [{REAL_VERSE}]."
UNCITED_ANSWER = "இப்பாடல் அன்பின் இனிமையைப் பேசுகிறது."


def _row(**kwargs) -> gate.Row:
    base = {"id": "q1", "question": "குறுந்தொகை 100 பற்றிச் சொல்?", "answer": CITED_ANSWER}
    base.update(kwargs)
    return gate.Row(**base)


def test_a_cited_answer_is_counted_as_cited():
    row = gate.classify(_row())

    assert row.verdict == gate.CITED
    assert row.citation_ids == [REAL_VERSE]


def test_an_answer_with_no_citable_source_abstains_rather_than_delivering_uncited():
    """The door's own preference, pinned: it abstains instead of shipping a guess.

    The uncited verdict still exists for answers that *do* get delivered with
    nothing to check, which is why the gate fails on it below.
    """
    row = gate.classify(_row(answer=UNCITED_ANSWER))

    assert row.verdict == "abstained:insufficient_evidence"
    assert row.citation_ids == []


def test_a_citation_to_a_record_the_corpus_lacks_is_never_counted_as_cited():
    """Through the door, which abstains before this guard is reached.

    The door resolves every citation it returns, so this case shows the outcome
    a reader gets; ``test_the_corpus_guard_is_door_independent`` exercises the
    guard itself.
    """
    answer = f"இப்பாடல் குறிஞ்சித் திணை [{MISSING_VERSE}]."
    row = gate.classify(_row(answer=answer))

    assert row.verdict.startswith("abstained:")
    assert row.verdict != gate.CITED


def test_the_fabricated_attempt_is_visible_as_a_reason_not_a_plain_abstention():
    row = gate.classify(_row(answer=f"இப்பாடல் குறிஞ்சித் திணை [{MISSING_VERSE}]."))

    assert row.reason == "fabricated_reference"
    assert row.fabricated_attempt is True


@pytest.mark.parametrize(
    "question,answer,reason",
    [("", CITED_ANSWER, "missing_question"), ("கேள்வி?", "", "missing_answer")],
    ids=["no-question", "no-answer"],
)
def test_an_unusable_row_is_reported_and_never_counted_as_a_pass(question, answer, reason):
    row = gate.classify(_row(question=question, answer=answer))

    assert row.verdict == gate.UNUSABLE
    assert row.reason == reason


def test_the_corpus_guard_is_door_independent(monkeypatch):
    """If a door ever returns an unresolvable citation, it is not counted as cited.

    Normally unreachable — this is the belt-and-braces branch, proved by driving
    a stub door rather than by trusting the comment.
    """
    citation = SimpleNamespace(source_id=MISSING_VERSE)
    public = SimpleNamespace(is_abstained=False, abstention_reason="none", citations=[citation])
    monkeypatch.setattr(
        gate,
        "finalize_text",
        lambda text, user_query, **kwargs: SimpleNamespace(public_answer=public),
    )

    row = gate.classify(_row())

    assert row.verdict == gate.UNCITED
    assert row.reason == "citation_outside_corpus"


def test_the_cited_rate_excludes_abstentions_by_definition():
    """A correct abstention must not drag the cited rate down; a delivered
    uncited answer is the only thing the rate is about."""
    rows = [
        gate.classify(_row(id="cited")),
        gate.classify(_row(id="no-source", answer=UNCITED_ANSWER)),  # abstains
        gate.classify(_row(id="off-topic", question="Bitcoin பற்றி?", answer=CITED_ANSWER)),
    ]

    totals = gate.counts(rows)

    assert totals["answers"] == 3
    assert totals["abstained"] == 2
    assert totals["delivered"] == 1
    assert totals["cited"] == 1
    assert totals["cited_rate"] == 1.0
    assert totals["abstention_reasons"] == {
        "insufficient_evidence": 1,
        "out_of_scope": 1,
    }


def test_load_rejects_a_malformed_line_without_a_partial_record(tmp_path):
    path = tmp_path / "answers.jsonl"
    path.write_text('{"id": "a", "question": "q", "answer": "a"}\n{not json}\n', encoding="utf-8")

    with pytest.raises(SystemExit) as excinfo:
        gate.load(path)

    assert "not JSON" in str(excinfo.value)


def test_the_command_writes_the_table_and_exits_zero_when_every_answer_is_cited(tmp_path, capsys):
    path = tmp_path / "answers.jsonl"
    record = {"id": "q1", "question": _row().question, "answer": CITED_ANSWER}
    path.write_text(json.dumps(record) + "\n", encoding="utf-8")
    out = tmp_path / "record.md"

    assert gate.main([str(path), "--out", str(out)]) == 0

    record = out.read_text(encoding="utf-8")
    assert "| `q1` | cited |" in record
    assert "_(unfilled)_" in record  # the reviewer's column is the human's half


def test_a_batch_that_delivered_nothing_is_not_a_pass(tmp_path):
    """Five unusable rows, or all-abstained: the run proves nothing, so exit 1."""
    path = tmp_path / "answers.jsonl"
    path.write_text(
        "\n".join(json.dumps({"id": f"u{i}", "question": "", "answer": ""}) for i in range(5)) + "\n",
        encoding="utf-8",
    )

    assert gate.main([str(path)]) == 1


def test_one_unusable_row_fails_the_run_even_alongside_a_cited_answer(tmp_path):
    """99 unusable rows and 1 cited one used to exit 0 and print a 100% rate.

    A status line quoting that rate would be describing a 1-answer batch as the
    100-answer gate, so an unusable row is a failed run, matching the doc's
    "never counted as a pass".
    """
    path = tmp_path / "answers.jsonl"
    rows = [
        json.dumps({"id": "good", "question": _row().question, "answer": CITED_ANSWER}),
        json.dumps({"id": "broken", "question": "", "answer": ""}),
    ]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")

    assert gate.main([str(path)]) == 1


def test_a_short_batch_is_named_rather_than_silently_passing(tmp_path, capsys):
    """The shortfall is printed so a dry run cannot be mistaken for the gate."""
    path = tmp_path / "answers.jsonl"
    path.write_text(
        json.dumps({"id": "q1", "question": _row().question, "answer": CITED_ANSWER}) + "\n",
        encoding="utf-8",
    )

    assert gate.main([str(path)]) == 0

    out = capsys.readouterr().out
    assert "short of the gate: 1 of 100 expected answers" in out


def test_the_command_exits_one_when_an_answer_is_delivered_uncited(tmp_path, monkeypatch):
    path = tmp_path / "answers.jsonl"
    record = {"id": "q1", "question": _row().question, "answer": UNCITED_ANSWER}
    path.write_text(json.dumps(record) + "\n", encoding="utf-8")
    # Force the uncited branch: the door abstains on this text today, which is
    # the right behaviour but not the case under test.
    def uncited(row):
        return gate.Row(**_row().__dict__ | {"verdict": gate.UNCITED})

    monkeypatch.setattr(gate, "classify", uncited)

    assert gate.main([str(path)]) == 1

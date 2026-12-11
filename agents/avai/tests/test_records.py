"""Research records: one durable, citable, annotatable record per session.

No LLM and no API: the store is exercised directly. Each test gets its own
SQLite file, so the suite never touches data/generated/avai_records.sqlite3.
"""

import pytest

from avai.store import records


@pytest.fixture(autouse=True)
def _isolated_records(tmp_path, monkeypatch):
    monkeypatch.setenv("AVAI_RECORDS_DATABASE_URL", f"sqlite:///{tmp_path / 'records.sqlite3'}")
    monkeypatch.delenv("AVAI_RECORDS", raising=False)
    records.reset_engine()
    yield
    records.reset_engine()

CITATION = {
    "verse_id": "kurunthokai_100",
    "poem": "kurunthokai",
    "tinai": "kurinji",
    "poet": "kapilar",
    "quote": "மலை",
}


def _turn(session_id="s-0001-abcd", **overrides):
    values = dict(
        session_id=session_id,
        user_id="researcher-1",
        question="குறிஞ்சித் திணையில் மலை எப்படிப் பாடப்படுகிறது?",
        pulavar="kapilar",
        workflow="search",
        answer="kurunthokai_100 குறிஞ்சி.",
        citations=[CITATION],
        is_abstained=False,
        evidence_status="verified",
        model="test:model",
    )
    values.update(overrides)
    records.record_turn(**values)


def test_first_turn_creates_record_and_topic():
    _turn()
    _turn(question="பரணர் என்ன சொல்கிறார்?", pulavar="paranar", workflow="imagery", citations=[])

    record = records.get_record("s-0001-abcd")

    assert record["topic"].startswith("குறிஞ்சித்")
    assert [t["seq"] for t in record["turns"]] == [1, 2]
    assert record["summary"]["pulavars"] == ["kapilar", "paranar"]
    assert record["summary"]["cited_verse_count"] == 1
    assert record["summary"]["works"] == [{"poem": "kurunthokai", "count": 1}]
    assert record["cited_verses"][0]["turns"] == [1]
    assert record["record_id"].startswith("avai-") and record["record_id"].endswith("-s0001abc")
    assert record["record_id"] in record["cite_as"]
    assert record["url"].endswith("/s-0001-abcd")


def test_records_survive_a_new_engine(tmp_path, monkeypatch):
    """A restart drops the engine; the record must still be there."""
    _turn()
    records.reset_engine()

    assert records.get_record("s-0001-abcd")["summary"]["turn_count"] == 1


def test_abstained_turns_are_counted_not_cited():
    _turn(is_abstained=True, evidence_status="abstained", citations=[])

    summary = records.get_record("s-0001-abcd")["summary"]

    assert summary["abstained_turns"] == 1
    assert summary["answered_turns"] == 0
    assert summary["cited_verse_count"] == 0


def test_missing_record_raises():
    with pytest.raises(records.RecordNotFound):
        records.get_record("nope")


def test_annotation_validation():
    _turn()

    note = records.add_annotation("s-0001-abcd", note="ஒப்பிடுக: நற்றிணை", author="ra", turn=1)
    assert note["turn"] == 1
    records.add_annotation("s-0001-abcd", note="verse note", verse_id="KURUNTHOKAI_100")

    with pytest.raises(records.InvalidAnnotation):
        records.add_annotation("s-0001-abcd", note="   ")
    with pytest.raises(records.InvalidAnnotation):
        records.add_annotation("s-0001-abcd", note="x", turn=5)
    with pytest.raises(records.InvalidAnnotation):
        records.add_annotation("s-0001-abcd", note="x", verse_id="natrinai_001")
    with pytest.raises(records.RecordNotFound):
        records.add_annotation("missing", note="x")

    annotations = records.get_record("s-0001-abcd")["annotations"]
    assert [a["verse_id"] for a in annotations] == [None, "kurunthokai_100"]


def test_list_records_is_scoped_by_user():
    _turn(session_id="a-1")
    _turn(session_id="b-1", user_id="someone-else")

    assert [r["session_id"] for r in records.list_records("researcher-1")] == ["a-1"]


def test_storage_failure_never_raises(monkeypatch):
    def boom():
        raise RuntimeError("db down")

    monkeypatch.setattr(records, "_engine", boom)
    _turn()  # must not raise


def test_disabled_records_write_nothing(monkeypatch):
    monkeypatch.setenv("AVAI_RECORDS", "off")
    _turn()
    monkeypatch.delenv("AVAI_RECORDS")

    with pytest.raises(records.RecordNotFound):
        records.get_record("s-0001-abcd")


def test_exports():
    _turn()
    records.add_annotation("s-0001-abcd", note="கவனிக்க", author="ra", turn=1)
    records.add_annotation("s-0001-abcd", note="பொது", author="ra")
    record = records.get_record("s-0001-abcd")

    md = records.to_markdown(record)
    assert md.startswith("---\nrecord_id: avai-")
    assert "cited_verses: [kurunthokai_100]" in md
    assert "**Note (ra," in md and "கவனிக்க" in md
    assert "## Annotations" in md and "பொது" in md

    bib = records.to_bibtex(record)
    assert bib.startswith("@misc{avai_")
    assert "kurunthokai\\_100" in bib
    assert bib.count("{") == bib.count("}")


def test_bibtex_escapes_braces_in_topic():
    _turn(question="a {b} & 50% _x")
    bib = records.to_bibtex(records.get_record("s-0001-abcd"))
    assert "a \\{b\\} \\& 50\\% \\_x" in bib


def test_describe_reports_durability(monkeypatch):
    assert records.describe()["durable"] is True  # conftest sets an explicit URL
    monkeypatch.delenv("AVAI_RECORDS_DATABASE_URL")
    monkeypatch.delenv("AVAI_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert records.describe()["durable"] is False
    monkeypatch.setenv("AVAI_RECORDS", "off")
    assert records.describe() == {"enabled": False, "durable": False}

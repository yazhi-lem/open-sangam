"""Research records: one durable, citable, annotatable record per session.

No LLM and no API: the store is exercised directly. tests/conftest.py gives
each test its own SQLite file. The HTTP routes are in test_records_api.py.
"""

import pytest

from avai.store import records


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
    described = records.describe()
    assert described["durable"] is True  # conftest sets an explicit URL
    assert described["durable_via"] == "AVAI_RECORDS_DATABASE_URL"
    assert described["reachable"] is True
    monkeypatch.delenv("AVAI_RECORDS_DATABASE_URL")
    monkeypatch.delenv("AVAI_DATABASE_URL", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    assert records.describe()["durable"] is False
    assert records.describe()["durable_via"] is None
    monkeypatch.setenv("AVAI_RECORDS", "off")
    assert records.describe() == {"enabled": False, "durable": False}


def test_describe_names_the_variable_that_made_records_durable(monkeypatch, tmp_path):
    """All three resolution steps, each with the name of the variable that won.

    Step 2 is the ADK session database, so a deploy that sets it for sessions
    gets durable records too. A check that only asked "is it durable" would
    blame the records secret for a revision the records secret never touched.
    """
    monkeypatch.delenv("AVAI_RECORDS_DATABASE_URL")
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("AVAI_DATABASE_URL", f"sqlite:///{tmp_path}/sessions.sqlite3")
    records.reset_engine()
    via_session_db = records.describe()
    assert via_session_db["durable"] is True
    assert via_session_db["durable_via"] == "AVAI_DATABASE_URL"

    monkeypatch.delenv("AVAI_DATABASE_URL")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/shared.sqlite3")
    records.reset_engine()
    assert records.describe()["durable_via"] == "DATABASE_URL"

    # Step 1 wins over both, which is what the deploy relies on.
    monkeypatch.setenv("AVAI_RECORDS_DATABASE_URL", f"sqlite:///{tmp_path}/records.sqlite3")
    records.reset_engine()
    assert records.describe()["durable_via"] == "AVAI_RECORDS_DATABASE_URL"


def test_describe_separates_configured_from_reachable(monkeypatch):
    """A URL that no database answers on is durable and not reachable.

    That is the Cloud Run case with no socket or VPC route: every write is
    dropped by ``record_turn``'s never-raise guard, so the capability has to
    say so instead of implying the store works.
    """

    def unreachable():
        raise RuntimeError("connection refused")

    monkeypatch.setattr(records, "_engine", unreachable)

    described = records.describe()

    assert described["durable"] is True
    assert described["durable_via"] == "AVAI_RECORDS_DATABASE_URL"
    assert described["reachable"] is False
    assert records.probe() is False


def test_describe_never_echoes_the_password(monkeypatch):
    def unreachable():
        raise RuntimeError("connection refused")

    monkeypatch.setenv(
        "AVAI_RECORDS_DATABASE_URL", "postgresql://avai:s3cret@db.invalid:5432/avai"
    )
    monkeypatch.setattr(records, "_engine", unreachable)
    records.reset_engine()

    described = records.describe()

    assert described["driver"] == "postgresql"
    assert described["reachable"] is False
    assert "s3cret" not in str(described)

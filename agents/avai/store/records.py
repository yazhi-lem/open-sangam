"""Citable research records: one durable record per Avai session.

An Avai session (one ``session_id`` across several ``/avai/ask`` turns) is the
unit a researcher wants to keep: the topic they raised, which pulavar answered,
which verses were cited, and their own notes. ADK's session state is a model
transcript, not a research artifact, and the default in-memory service loses it
on every restart. ``store.artifacts`` keeps a JSONL training dataset, which is
per-turn and not addressable by a reader. This module is the third thing: a
small relational store keyed by session that can be listed, exported and
annotated.

Storage is SQLAlchemy Core, so the same code runs on the local SQLite file
(default, no setup) and on Postgres in a deploy. URL resolution order:

1. ``AVAI_RECORDS_DATABASE_URL``
2. ``AVAI_DATABASE_URL`` / ``DATABASE_URL`` (the durable ADK session DB)
3. ``sqlite:///data/generated/avai_records.sqlite3``

Cloud Run disk is ephemeral, so a production deploy must set one of the first
two for records to survive a restart. ``describe()`` reports which one won
(``durable_via``) and whether the database behind it actually answers
(``reachable``): a configured URL is necessary for deploy-durable records, not
sufficient, because a revision with no route to the database drops every write
without failing a turn. ``AVAI_RECORDS=off`` disables recording entirely.

The summary is derived, not generated: counts, poets, works and tiṇai come from
the validated citations, so a record never states something the harness did
not accept.
"""

from __future__ import annotations

import json
import logging
import os
import threading
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    func,
    insert,
    select,
    text,
    update,
)
from sqlalchemy.engine import Engine

from .. import persistence

logger = logging.getLogger(__name__)

DEFAULT_DB_FILE = (
    Path(__file__).resolve().parents[3] / "data" / "generated" / "avai_records.sqlite3"
)
RECORDS_URL_ENV = "AVAI_RECORDS_DATABASE_URL"
CITE_BASE_URL_ENV = "AVAI_RECORDS_CITE_BASE_URL"
DEFAULT_CITE_BASE_URL = "https://sangam.yazhi.dev/avai/records"
PUBLISHER = "Open Sangam · Yazhi"

# Cloud Run gives a revision no route to a Cloud SQL instance unless the deploy
# asked for one, and a TCP connect to an unreachable host otherwise blocks for
# the OS timeout (~2 min). ``describe()`` answers ``/avai/capabilities``, so the
# probe below has to be bounded rather than merely attempted.
CONNECT_TIMEOUT_SECONDS = 5

MAX_NOTE_CHARS = 4000

metadata = MetaData()

records_table = Table(
    "avai_research_records",
    metadata,
    Column("session_id", String(128), primary_key=True),
    Column("user_id", String(128), nullable=False, index=True),
    Column("topic", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)

turns_table = Table(
    "avai_research_turns",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column(
        "session_id",
        String(128),
        ForeignKey("avai_research_records.session_id"),
        nullable=False,
        index=True,
    ),
    Column("seq", Integer, nullable=False),
    Column("question", Text, nullable=False),
    Column("pulavar", String(64), nullable=False),
    Column("workflow", String(32), nullable=False),
    Column("answer", Text, nullable=False),
    Column("is_abstained", Boolean, nullable=False, default=False),
    Column("evidence_status", String(32), nullable=False, default="verified"),
    Column("citations_json", Text, nullable=False, default="[]"),
    Column("model", String(128), nullable=False, default=""),
    Column("created_at", DateTime(timezone=True), nullable=False),
)

annotations_table = Table(
    "avai_research_annotations",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column(
        "session_id",
        String(128),
        ForeignKey("avai_research_records.session_id"),
        nullable=False,
        index=True,
    ),
    Column("turn", Integer, nullable=True),
    Column("verse_id", String(64), nullable=True),
    Column("author", String(128), nullable=False),
    Column("note", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)


class RecordNotFound(LookupError):
    pass


class InvalidAnnotation(ValueError):
    pass


_ENGINE: Engine | None = None
_ENGINE_URL: str | None = None
_ENGINE_LOCK = threading.Lock()


def enabled() -> bool:
    return os.getenv("AVAI_RECORDS", "on").strip().lower() not in {"0", "off", "false", "no"}


def database_url() -> str:
    explicit = os.getenv(RECORDS_URL_ENV)
    if explicit:
        return explicit
    shared = persistence.database_url()
    if shared:
        return shared
    return f"sqlite:///{DEFAULT_DB_FILE}"


def durable_via() -> str | None:
    """The environment variable whose URL the store is using, or ``None``.

    ``None`` means the local SQLite file, i.e. not durable across a deploy.
    The *name* matters: resolution step 2 is the ADK session database, so a
    deploy that sets ``AVAI_DATABASE_URL`` for sessions gets deploy-durable
    records as a side effect. A capability check that only asked "is it
    durable" would then blame the wrong variable.
    """
    if os.getenv(RECORDS_URL_ENV):
        return RECORDS_URL_ENV
    for name in persistence.DEFAULT_DB_ENV_VARS:
        if os.getenv(name):
            return name
    return None


def _engine() -> Engine:
    """Lazily create (and re-create on URL change, for tests) the engine."""
    global _ENGINE, _ENGINE_URL
    url = database_url()
    # libpq's connect_timeout: a Postgres host that is unroutable fails in
    # seconds instead of holding the request for the OS TCP timeout.
    connect_args = (
        {"connect_timeout": CONNECT_TIMEOUT_SECONDS}
        if url.startswith(("postgresql://", "postgres://"))
        else {}
    )
    with _ENGINE_LOCK:
        if _ENGINE is None or _ENGINE_URL != url:
            if url.startswith("sqlite:///"):
                Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
            engine = create_engine(
                url, future=True, pool_pre_ping=True, connect_args=connect_args
            )
            metadata.create_all(engine)
            if _ENGINE is not None:
                _ENGINE.dispose()
            _ENGINE, _ENGINE_URL = engine, url
        return _ENGINE


def reset_engine() -> None:
    """Drop the cached engine (tests switch databases between cases)."""
    global _ENGINE, _ENGINE_URL
    with _ENGINE_LOCK:
        if _ENGINE is not None:
            _ENGINE.dispose()
        _ENGINE, _ENGINE_URL = None, None


def probe() -> bool:
    """True when the store answers ``SELECT 1`` right now. Never raises.

    ``durable`` says a URL is configured; this says the database behind it is
    reachable. They are different failures: a revision with no Cloud SQL socket
    or VPC route has a perfectly valid ``durable`` URL that it cannot connect
    to, and ``record_turn`` would drop every record one log line at a time.
    """
    if not enabled():
        return False
    try:
        with _engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception as exc:  # noqa: BLE001 - a probe must not fail the response
        # Class name only: driver messages can carry the DSN, and the DSN has
        # the password in it.
        logger.warning("Research record store unreachable (%s)", type(exc).__name__)
        return False


def describe() -> dict[str, Any]:
    """Health/capability description without credentials."""
    if not enabled():
        return {"enabled": False, "durable": False}
    url = database_url()
    driver = url.split("://", 1)[0] if "://" in url else "unknown"
    local_default = url == f"sqlite:///{DEFAULT_DB_FILE}"
    via = durable_via()
    return {
        "enabled": True,
        "driver": driver,
        # A configured URL survives a new container; the local SQLite file
        # survives a process restart only.
        "durable": not local_default,
        "durable_via": via,
        "reachable": probe(),
        "detail": (
            "local SQLite file; set AVAI_RECORDS_DATABASE_URL for deploy-durable records"
            if local_default
            else "database"
        ),
    }


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(value: datetime | None) -> str | None:
    if value is None:
        return None
    if value.tzinfo is None:  # SQLite drops tzinfo; stored values are UTC.
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def record_turn(
    *,
    session_id: str,
    user_id: str,
    question: str,
    pulavar: str,
    workflow: str,
    answer: str,
    citations: list[dict[str, Any]],
    is_abstained: bool,
    evidence_status: str,
    model: str,
) -> None:
    """Append one turn to the session's record, creating the record on the
    first turn. Never raises: a storage failure must not fail the answer."""
    if not enabled():
        return
    now = _now()
    try:
        with _engine().begin() as conn:
            exists = conn.execute(
                select(records_table.c.session_id).where(
                    records_table.c.session_id == session_id
                )
            ).first()
            if exists is None:
                conn.execute(
                    insert(records_table).values(
                        session_id=session_id,
                        user_id=user_id,
                        topic=question,
                        created_at=now,
                        updated_at=now,
                    )
                )
            else:
                conn.execute(
                    update(records_table)
                    .where(records_table.c.session_id == session_id)
                    .values(updated_at=now)
                )
            seq = (
                conn.execute(
                    select(func.count())
                    .select_from(turns_table)
                    .where(turns_table.c.session_id == session_id)
                ).scalar_one()
                + 1
            )
            conn.execute(
                insert(turns_table).values(
                    session_id=session_id,
                    seq=seq,
                    question=question,
                    pulavar=pulavar,
                    workflow=workflow,
                    answer=answer,
                    is_abstained=is_abstained,
                    evidence_status=evidence_status,
                    citations_json=json.dumps(citations, ensure_ascii=False),
                    model=model,
                    created_at=now,
                )
            )
    except Exception:
        # Log the session only; never the question or answer text.
        logger.exception("Failed to persist research record turn for session %s", session_id)


def add_annotation(
    session_id: str,
    *,
    note: str,
    author: str = "anonymous",
    turn: int | None = None,
    verse_id: str | None = None,
) -> dict[str, Any]:
    """Attach a researcher note to a record, a turn, or a cited verse."""
    note = (note or "").strip()
    if not note:
        raise InvalidAnnotation("note must not be empty")
    if len(note) > MAX_NOTE_CHARS:
        raise InvalidAnnotation(f"note must be at most {MAX_NOTE_CHARS} characters")
    record = get_record(session_id)  # raises RecordNotFound
    if turn is not None and not 1 <= turn <= len(record["turns"]):
        raise InvalidAnnotation(f"turn {turn} does not exist in this record")
    if verse_id is not None:
        verse_id = verse_id.strip().lower()
        if verse_id not in {v["verse_id"] for v in record["cited_verses"]}:
            raise InvalidAnnotation(f"verse {verse_id} is not cited in this record")
    now = _now()
    with _engine().begin() as conn:
        result = conn.execute(
            insert(annotations_table).values(
                session_id=session_id,
                turn=turn,
                verse_id=verse_id,
                author=(author or "anonymous").strip()[:128] or "anonymous",
                note=note,
                created_at=now,
            )
        )
        conn.execute(
            update(records_table)
            .where(records_table.c.session_id == session_id)
            .values(updated_at=now)
        )
        annotation_id = result.inserted_primary_key[0]
    return {
        "id": annotation_id,
        "turn": turn,
        "verse_id": verse_id,
        "author": (author or "anonymous").strip()[:128] or "anonymous",
        "note": note,
        "created_at": _iso(now),
    }


def record_id_for(session_id: str, created_at: datetime) -> str:
    """Stable, human-citable id: avai-YYYYMMDD-<first 8 of session>."""
    stamp = created_at.strftime("%Y%m%d")
    short = "".join(ch for ch in session_id if ch.isalnum())[:8].lower()
    return f"avai-{stamp}-{short}"


def _cite_url(session_id: str) -> str:
    base = os.getenv(CITE_BASE_URL_ENV, DEFAULT_CITE_BASE_URL).rstrip("/")
    return f"{base}/{session_id}"


def _summarize(turns: list[dict[str, Any]], cited: list[dict[str, Any]]) -> dict[str, Any]:
    poets = list(dict.fromkeys(t["pulavar"] for t in turns))
    works = Counter(v["poem"] for v in cited if v.get("poem"))
    tinai = Counter(v["tinai"] for v in cited if v.get("tinai"))
    return {
        "turn_count": len(turns),
        "answered_turns": sum(1 for t in turns if not t["is_abstained"]),
        "abstained_turns": sum(1 for t in turns if t["is_abstained"]),
        "pulavars": poets,
        "cited_verse_count": len(cited),
        "works": [{"poem": k, "count": n} for k, n in works.most_common()],
        "tinai": [{"tinai": k, "count": n} for k, n in tinai.most_common()],
    }


def get_record(session_id: str) -> dict[str, Any]:
    with _engine().connect() as conn:
        row = conn.execute(
            select(records_table).where(records_table.c.session_id == session_id)
        ).mappings().first()
        if row is None:
            raise RecordNotFound(session_id)
        turn_rows = conn.execute(
            select(turns_table)
            .where(turns_table.c.session_id == session_id)
            .order_by(turns_table.c.seq)
        ).mappings().all()
        note_rows = conn.execute(
            select(annotations_table)
            .where(annotations_table.c.session_id == session_id)
            .order_by(annotations_table.c.id)
        ).mappings().all()

    turns = []
    cited: dict[str, dict[str, Any]] = {}
    for t in turn_rows:
        citations = json.loads(t["citations_json"] or "[]")
        turns.append(
            {
                "seq": t["seq"],
                "question": t["question"],
                "pulavar": t["pulavar"],
                "workflow": t["workflow"],
                "answer": t["answer"],
                "is_abstained": bool(t["is_abstained"]),
                "evidence_status": t["evidence_status"],
                "citations": citations,
                "model": t["model"],
                "created_at": _iso(t["created_at"]),
            }
        )
        for c in citations:
            vid = c.get("verse_id")
            if not vid:
                continue
            entry = cited.setdefault(
                vid,
                {
                    "verse_id": vid,
                    "poem": c.get("poem"),
                    "tinai": c.get("tinai"),
                    "poet": c.get("poet"),
                    "quote": c.get("quote"),
                    "turns": [],
                },
            )
            if t["seq"] not in entry["turns"]:
                entry["turns"].append(t["seq"])
            if not entry.get("quote") and c.get("quote"):
                entry["quote"] = c["quote"]

    created_at = row["created_at"]
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    cited_list = list(cited.values())
    record = {
        "record_id": record_id_for(session_id, created_at),
        "session_id": session_id,
        "user_id": row["user_id"],
        "topic": row["topic"],
        "created_at": _iso(created_at),
        "updated_at": _iso(row["updated_at"]),
        "url": _cite_url(session_id),
        "publisher": PUBLISHER,
        "summary": _summarize(turns, cited_list),
        "turns": turns,
        "cited_verses": cited_list,
        "annotations": [
            {
                "id": n["id"],
                "turn": n["turn"],
                "verse_id": n["verse_id"],
                "author": n["author"],
                "note": n["note"],
                "created_at": _iso(n["created_at"]),
            }
            for n in note_rows
        ],
    }
    record["cite_as"] = cite_as(record)
    return record


def list_records(user_id: str, limit: int = 50) -> list[dict[str, Any]]:
    """Newest-first record headers for one user (no turn bodies)."""
    with _engine().connect() as conn:
        rows = conn.execute(
            select(records_table)
            .where(records_table.c.user_id == user_id)
            .order_by(records_table.c.updated_at.desc())
            .limit(limit)
        ).mappings().all()
    out = []
    for r in rows:
        created_at = r["created_at"]
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=timezone.utc)
        out.append(
            {
                "record_id": record_id_for(r["session_id"], created_at),
                "session_id": r["session_id"],
                "topic": r["topic"],
                "created_at": _iso(created_at),
                "updated_at": _iso(r["updated_at"]),
                "url": _cite_url(r["session_id"]),
            }
        )
    return out


# --- export -----------------------------------------------------------------


def cite_as(record: dict[str, Any]) -> str:
    """Plain-text citation, author-date style."""
    date = record["created_at"][:10]
    year = date[:4]
    return (
        f"{PUBLISHER}. ({year}). சங்க அவை research record {record['record_id']}: "
        f"“{_one_line(record['topic'], 120)}” [{date}]. {record['url']}"
    )


def _one_line(text: str, limit: int) -> str:
    flat = " ".join((text or "").split())
    return flat if len(flat) <= limit else flat[: limit - 1].rstrip() + "…"


def _bibtex_escape(text: str) -> str:
    return (
        text.replace("\\", "\\textbackslash{}")
        .replace("{", "\\{")
        .replace("}", "\\}")
        .replace("%", "\\%")
        .replace("&", "\\&")
        .replace("$", "\\$")
        .replace("#", "\\#")
        .replace("_", "\\_")
    )


def to_bibtex(record: dict[str, Any]) -> str:
    date = record["created_at"][:10]
    key = record["record_id"].replace("-", "_")
    poets = ", ".join(record["summary"]["pulavars"])
    verses = ", ".join(v["verse_id"] for v in record["cited_verses"])
    fields = [
        ("title", _one_line(record["topic"], 200)),
        ("author", "{" + PUBLISHER + "}"),
        ("year", date[:4]),
        ("date", date),
        ("howpublished", "சங்க அவை (Sangam Avai) research record"),
        ("url", record["url"]),
        ("note", f"Record {record['record_id']}; pulavars: {poets}; cited verses: {verses}"),
    ]
    body = ",\n".join(
        f"  {name} = {{{value if name in ('url', 'author') else _bibtex_escape(value)}}}"
        for name, value in fields
    )
    return f"@misc{{{key},\n{body}\n}}\n"


def to_markdown(record: dict[str, Any]) -> str:
    s = record["summary"]
    lines = [
        "---",
        f"record_id: {record['record_id']}",
        f"session_id: {record['session_id']}",
        f"created_at: {record['created_at']}",
        f"updated_at: {record['updated_at']}",
        f"url: {record['url']}",
        f"pulavars: [{', '.join(s['pulavars'])}]",
        f"cited_verses: [{', '.join(v['verse_id'] for v in record['cited_verses'])}]",
        "---",
        "",
        f"# {_one_line(record['topic'], 200)}",
        "",
        f"> {record['cite_as']}",
        "",
        "## Summary",
        "",
        f"- Turns: {s['turn_count']} ({s['answered_turns']} answered, {s['abstained_turns']} abstained)",
        f"- Pulavars: {', '.join(s['pulavars']) or '—'}",
        f"- Cited verses: {s['cited_verse_count']}",
    ]
    if s["works"]:
        lines.append(
            "- Works: " + ", ".join(f"{w['poem']} ({w['count']})" for w in s["works"])
        )
    if s["tinai"]:
        lines.append(
            "- Tiṇai: " + ", ".join(f"{t['tinai']} ({t['count']})" for t in s["tinai"])
        )
    lines += ["", "## Assembly", ""]
    notes_by_turn: dict[int, list[dict[str, Any]]] = {}
    for n in record["annotations"]:
        if n["turn"] is not None:
            notes_by_turn.setdefault(n["turn"], []).append(n)
    for t in record["turns"]:
        lines += [
            f"### {t['seq']}. {t['pulavar']} · {t['workflow']}",
            "",
            f"**Question.** {t['question']}",
            "",
            t["answer"].strip(),
            "",
        ]
        if t["citations"]:
            lines.append("Cited: " + ", ".join(f"`{c['verse_id']}`" for c in t["citations"]))
            lines.append("")
        for n in notes_by_turn.get(t["seq"], []):
            lines += [f"> **Note ({n['author']}, {n['created_at'][:10]}).** {n['note']}", ""]
    if record["cited_verses"]:
        lines += ["## Cited verses", ""]
        for v in record["cited_verses"]:
            meta = " · ".join(x for x in (v.get("poem"), v.get("tinai"), v.get("poet")) if x)
            lines.append(f"- `{v['verse_id']}` {meta} (turns {', '.join(map(str, v['turns']))})")
            if v.get("quote"):
                lines.append(f"  > {_one_line(v['quote'], 300)}")
        lines.append("")
    general = [n for n in record["annotations"] if n["turn"] is None]
    if general:
        lines += ["## Annotations", ""]
        for n in general:
            target = f" on `{n['verse_id']}`" if n["verse_id"] else ""
            lines.append(f"- **{n['author']}**{target} ({n['created_at'][:10]}): {n['note']}")
        lines.append("")
    return "\n".join(lines)


__all__ = [
    "InvalidAnnotation",
    "RecordNotFound",
    "add_annotation",
    "cite_as",
    "database_url",
    "describe",
    "durable_via",
    "enabled",
    "get_record",
    "list_records",
    "probe",
    "record_id_for",
    "record_turn",
    "reset_engine",
    "to_bibtex",
    "to_markdown",
]

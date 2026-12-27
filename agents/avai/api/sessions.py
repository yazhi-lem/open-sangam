"""In-memory session bookkeeping for the /avai/ask REST API.

MVP session store: conversation state itself lives inside ADK's
`InMemorySessionService` (one instance per process, created in app.py). This
module only tracks which session ids exist and when they were last touched,
so a request can tell "reuse this session" apart from "first turn", and idle
sessions can be pruned. It does not survive a process restart and does not
scale past a single instance — swap for Redis/Postgres before that matters
(see docs/api/avai-ask-prd.md §Phase 5, Session Persistence).
"""

import os
import time
from dataclasses import dataclass, field

APP_NAME = "avai-ask-api"


def _ttl_seconds() -> int:
    return int(os.getenv("AVAI_SESSION_TTL_SECONDS", "3600"))


@dataclass
class _SessionRecord:
    user_id: str
    last_touched: float = field(default_factory=time.time)
    # True once a turn in this session asked about the corpus. A follow-up names
    # nothing of its own, so the scope rule needs the conversation to know the
    # subject (#250).
    in_scope: bool = False
    # Whether the latest turn was a literature question, so a short follow-up
    # ("ஏன்?") keeps the same citation rule.
    literature: bool = False


_sessions: dict[tuple[str, str], _SessionRecord] = {}


def touch(session_id: str, user_id: str) -> None:
    """Record that `(user_id, session_id)` was just used (creating or refreshing it)."""
    key = (user_id, session_id)
    record = _sessions.get(key)
    if record is None:
        _sessions[key] = _SessionRecord(user_id=user_id)
        return
    record.last_touched = time.time()


def mark_in_scope(session_id: str | None, user_id: str | None = None) -> None:
    """Note that a turn in this session asked about the corpus."""
    if not session_id:
        return
    if user_id is not None:
        record = _sessions.get((user_id, session_id))
        if record is not None:
            record.in_scope = True
        return
    for (_, sid), record in _sessions.items():
        if sid == session_id:
            record.in_scope = True


def conversation_in_scope(session_id: str | None, user_id: str | None = None) -> bool:
    """True when a turn in this session has already been about the corpus."""
    if not session_id:
        return False
    if user_id is not None:
        record = _sessions.get((user_id, session_id))
        return bool(record and record.in_scope)
    return any(
        record.in_scope for (_, sid), record in _sessions.items() if sid == session_id
    )


def set_literature(session_id: str, user_id: str, value: bool) -> None:
    """Remember whether this session's latest turn was a literature question."""
    record = _sessions.get((user_id, session_id))
    if record is not None:
        record.literature = value


def is_literature(session_id: str | None, user_id: str) -> bool:
    record = _sessions.get((user_id, session_id)) if session_id else None
    return bool(record and record.literature)


def exists(session_id: str, user_id: str | None = None) -> bool:
    """Return True if the session is tracked (scoped to `user_id` when given)."""
    if user_id is not None:
        return (user_id, session_id) in _sessions
    return any(sid == session_id for _, sid in _sessions)


def pop_expired(ttl_seconds: int | None = None) -> list[tuple[str, str]]:
    """Drop and return `(user_id, session_id)` pairs idle past `ttl_seconds`.

    Defaults to the AVAI_SESSION_TTL_SECONDS env var (see .env.example),
    re-read on each call so tests/deployments can override it without a
    process restart. Callers should also delete each returned pair from the
    underlying ADK session service so `InMemorySessionService` does not leak.
    """
    if ttl_seconds is None:
        ttl_seconds = _ttl_seconds()
    now = time.time()
    expired = [
        key for key, rec in _sessions.items() if now - rec.last_touched > ttl_seconds
    ]
    for key in expired:
        del _sessions[key]
    return expired


def prune_expired(ttl_seconds: int | None = None) -> int:
    """Drop bookkeeping for sessions idle past `ttl_seconds`; returns count pruned."""
    return len(pop_expired(ttl_seconds))

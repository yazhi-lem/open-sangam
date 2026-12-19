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


_sessions: dict[str, _SessionRecord] = {}


def touch(session_id: str, user_id: str) -> None:
    """Record that `session_id` was just used (creating or refreshing it)."""
    record = _sessions.get(session_id)
    if record is None:
        _sessions[session_id] = _SessionRecord(user_id=user_id)
        return
    record.last_touched = time.time()
    record.user_id = user_id


def mark_in_scope(session_id: str | None) -> None:
    """Note that a turn in this session asked about the corpus."""
    record = _sessions.get(session_id or "")
    if record is not None:
        record.in_scope = True


def conversation_in_scope(session_id: str | None) -> bool:
    """True when a turn in this session has already been about the corpus."""
    record = _sessions.get(session_id or "")
    return bool(record and record.in_scope)


def exists(session_id: str) -> bool:
    return session_id in _sessions


def prune_expired(ttl_seconds: int = None) -> int:
    """Drop bookkeeping for sessions idle past `ttl_seconds`; returns count pruned.

    Defaults to the AVAI_SESSION_TTL_SECONDS env var (see .env.example),
    re-read on each call so tests/deployments can override it without a
    process restart. This does not evict the underlying ADK session (no
    public eviction API on InMemorySessionService) — it only stops
    /avai/ask from treating a stale session id as continuable, so a pruned
    id starts a fresh conversation on next use rather than silently
    resuming ancient context.
    """
    if ttl_seconds is None:
        ttl_seconds = _ttl_seconds()
    now = time.time()
    expired = [sid for sid, rec in _sessions.items() if now - rec.last_touched > ttl_seconds]
    for sid in expired:
        del _sessions[sid]
    return len(expired)

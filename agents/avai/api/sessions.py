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


_sessions: dict[tuple[str, str], _SessionRecord] = {}


def touch(session_id: str, user_id: str) -> None:
    """Record that `(user_id, session_id)` was just used (creating or refreshing it)."""
    _sessions[(user_id, session_id)] = _SessionRecord(
        user_id=user_id, last_touched=time.time()
    )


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

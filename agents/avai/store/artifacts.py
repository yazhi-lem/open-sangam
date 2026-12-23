"""Continuous dataset of agent response artifacts — Avai as a content
generator for the Adhan Tamil SLM.

Every /avai/ask turn is appended as one JSON line to
data/generated/agent_artifacts.jsonl — a growing, replayable record of what
was asked, which pulavar answered, what it said, and what it cited. This is
the raw material for future eval sets, fine-tuning data, and usage analytics;
agents/avai/store/interaction_graph.py derives the live knowledge-graph layer
from the same citations.

The `id` / `text` / `source` / `tier` / `quality_score` fields mirror the
shape adhan/data/raw/thirukkural/thirukkural_corpus.jsonl already uses, so a
future adhan-side ingestion step (see adhan/scripts/cron_yazhi_one_ingest.sh,
which already takes a --sangam-path) can pick this file up the same way.
`swaram_aksharas` pre-segments `text` with the vendored Layer A tokenizer
(store/swaram.py) so Adhan's pipeline can skip straight to Layer B BPE.

Not committed to git (see .gitignore) — it accumulates live user input, so it
stays a local/deployment-scoped runtime artifact rather than checked-in data.
"""

import json
import logging
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any

from .swaram import segment_aksharas

logger = logging.getLogger(__name__)

DATASET_FILE = Path(__file__).resolve().parents[3] / "data" / "generated" / "agent_artifacts.jsonl"

SOURCE = "avai-agent-swarm"
# AI-generated, corpus-grounded conversational content — one tier below the
# tier-1 primary/classical sources (e.g. thirukkural-classical).
TIER = 2
DEFAULT_MAX_BYTES = 50 * 1024 * 1024  # 50 MiB cap for ephemeral Cloud Run tmpfs

_LOCK = threading.Lock()
_COUNT_CACHE: tuple[tuple[str, int, int, int], int] | None = None


def _max_bytes() -> int:
    raw = os.getenv("AVAI_ARTIFACTS_MAX_BYTES")
    if raw is None or not raw.strip():
        return DEFAULT_MAX_BYTES
    try:
        return max(0, int(raw))
    except ValueError:
        return DEFAULT_MAX_BYTES


def _trim_if_needed(path: Path, incoming_bytes: int, max_bytes: int) -> None:
    """Trim oldest JSONL lines when appending would exceed `max_bytes`."""
    if max_bytes <= 0 or not path.exists():
        return
    try:
        current_size = path.stat().st_size
    except OSError:
        return
    if current_size + incoming_bytes <= max_bytes:
        return

    target_bytes = max(0, (max_bytes // 2) - incoming_bytes)
    lines = path.read_bytes().splitlines(keepends=True)
    kept: list[bytes] = []
    kept_size = 0
    for line in reversed(lines):
        if kept_size + len(line) > target_bytes:
            break
        kept.append(line)
        kept_size += len(line)
    kept.reverse()

    tmp = path.with_suffix(".jsonl.tmp")
    tmp.write_bytes(b"".join(kept))
    tmp.replace(path)


def record_artifact(
    *,
    session_id: str,
    user_id: str,
    workflow: str,
    pulavar: str,
    message: str,
    response_text: str,
    citations: list[dict[str, Any]],
    model: str,
    elapsed_ms: int,
    mode: str = "scholar",
    session_focus: str = "auto",
    evidence_status: str = "verified",
) -> dict[str, Any]:
    """Append one agent-response artifact to the dataset. Never raises —
    a storage hiccup should not fail the API response it is recording.

    ``mode`` / ``session_focus`` / ``evidence_status`` are part of the record on
    purpose (#288 review, item 2): without them a stored personal-mode reply that
    cited nothing is indistinguishable from a corpus-verified scholarly answer
    once it is out of the request that produced it.
    """
    aksharas = segment_aksharas(response_text) if response_text.strip() else []
    record = {
        "id": str(uuid.uuid4()),
        "text": response_text,
        "source": SOURCE,
        "tier": TIER,
        # Grounded (cites real verses) scores higher than free-form chat —
        # a cheap proxy until adhan's own validation pass scores it properly.
        "quality_score": 1.0 if citations else 0.6,
        "timestamp": time.time(),
        "session_id": session_id,
        "user_id": user_id,
        "workflow": workflow,
        "pulavar": pulavar,
        "message": message,
        "response_text": response_text,
        "citations": citations,
        "model": model,
        "elapsed_ms": elapsed_ms,
        "mode": mode,
        "session_focus": session_focus,
        "evidence_status": evidence_status,
        "swaram_aksharas": aksharas,
        "akshara_count": len(aksharas),
    }
    line = json.dumps(record, ensure_ascii=False) + "\n"
    line_bytes = line.encode("utf-8")
    try:
        with _LOCK:
            DATASET_FILE.parent.mkdir(parents=True, exist_ok=True)
            _trim_if_needed(DATASET_FILE, len(line_bytes), _max_bytes())
            with DATASET_FILE.open("ab") as f:
                f.write(line_bytes)
    except OSError:
        logger.exception("Failed to persist agent artifact %s", record["id"])
    return record


def count_artifacts() -> int:
    """Line count for /avai/dataset/stats, cached by file identity + size + mtime."""
    global _COUNT_CACHE
    try:
        st = DATASET_FILE.stat()
    except OSError:
        return 0
    key = (str(DATASET_FILE), st.st_ino, st.st_size, st.st_mtime_ns)
    if _COUNT_CACHE is not None and _COUNT_CACHE[0] == key:
        return _COUNT_CACHE[1]
    with _LOCK:
        try:
            with DATASET_FILE.open("r", encoding="utf-8") as f:
                count = sum(1 for _ in f)
        except OSError:
            return 0
        _COUNT_CACHE = (key, count)
        return count


def iter_artifacts():
    """Yield recorded artifacts oldest-first, for offline analysis/export."""
    if not DATASET_FILE.exists():
        return
    with DATASET_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)

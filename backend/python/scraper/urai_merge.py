"""Never let a failed commentary extraction delete a stored urai (#186).

Four urai scrapers assigned ``poem_data["urai"] = None`` whenever a page came
back empty or failed its match check. A re-scrape that hit a broken source
therefore erased commentary a reader was already seeing. ``merge_urai`` is the
one place that decides what a record's ``urai`` becomes, and it never lowers a
stored commentary to None.

The three outcomes are returned rather than swallowed so each caller can count
and log them:

- ``UPDATED``   — a fresh non-empty extraction was stored;
- ``PRESERVED`` — the scrape gave nothing and the stored commentary was kept;
- ``MISSING``   — neither exists, so the field is set to None (the old
  behaviour for a verse that never had commentary).
"""

from __future__ import annotations

from typing import Optional

UPDATED = "updated"
PRESERVED = "preserved"
MISSING = "missing"


def merge_urai(record: dict, extracted: Optional[str]) -> str:
    """Store *extracted* into ``record["urai"]`` without erasing a stored one.

    Scholar-verified records (``record.get("verified")``) with a non-empty
    stored commentary are always preserved untouched, even when *extracted*
    is non-empty (#186).

    Args:
        record: The normalized verse record, updated in place.
        extracted: Commentary text from this scrape, or None/empty when the
            source gave nothing.

    Returns:
        ``UPDATED``, ``PRESERVED`` or ``MISSING`` (see the module docstring).
    """
    stored = record.get("urai")
    has_stored = bool(stored and str(stored).strip())
    if record.get("verified") and has_stored:
        return PRESERVED
    if extracted and str(extracted).strip():
        record["urai"] = extracted
        return UPDATED
    if has_stored:
        return PRESERVED
    record["urai"] = None
    return MISSING

"""corpus_write.py — write `data/texts/` without losing what a scrape cannot rebuild.

Three scrape writers (`scrape_pathinen`, `scrape_wikisource`,
`scrape_pathinen_minor`) rebuild `normalized/` from scratch. That is how a
re-scrape used to erase scholar sign-offs, poets, translations, provenance and
word annotations before `normalize_all` ever ran (#172). This module gives all
three the same three rules:

1. **merge** — the stored record is carried into the fresh one through
   `merge_generated_fields()`, so nothing curated is re-derived or dropped;
2. **preflight** — a stored record that would disappear (an orphan) while it
   still carries curated data refuses the run; the run writes nothing. Bare
   orphans are only deleted when the caller explicitly allows it, and a record
   that cannot be parsed aborts the run instead of being overwritten;
3. **atomic write** — every output is staged to a temp file, then replaced, so
   a failed write leaves the corpus exactly as it was.

Used by the scrapers; `normalize_all` keeps its own merge path.
"""

from __future__ import annotations

import json
import os
import tempfile
from collections.abc import Mapping
from pathlib import Path

from normalizer.normalize_all import merge_generated_fields

# A field a scrape cannot re-derive: curated by a human or authored by an AI run.
# Losing any of them is data loss even when the verse is still there.
CURATED_KEYS = (
    "verified",
    "needs_review",
    "annotationsNeedReview",
    "etymologyStale",
    "etymologyMeta",
    "english",
    "englishMeta",
    "yazhi_urai",
    "yazhi_uraiMeta",
    "urai",
    "poet",
    "culturalNotes",
)

WORD_FIELDS = ("root", "urichol", "etymology", "gloss")


class CorpusWriteError(RuntimeError):
    """The run would lose or corrupt stored data, so nothing was written."""


class CorruptRecordError(CorpusWriteError):
    """A stored record cannot be parsed; never overwrite it silently."""

    def __init__(self, path: Path, reason: object) -> None:
        super().__init__(f"{path}: unreadable stored record ({reason}); fix or remove it first")
        self.path = path


class RollbackError(CorpusWriteError):
    """The write failed and at least one file could not be restored.

    `failed` lists every path left in the failed state; `backups` maps each of
    them to a file holding its original bytes, written beside it as
    `<name>.rollback.bak`. A file with no backup could not be recovered at all —
    its original was absent (a file the run created), or the backup write failed
    too; the message names both cases.
    """

    def __init__(
        self,
        failed: list[Path],
        backups: dict[Path, Path],
        cause: BaseException,
    ) -> None:
        kept = ", ".join(
            f"{path.name} -> {backups[path].name}"
            if path in backups
            else f"{path.name} (no backup)"
            for path in failed
        )
        super().__init__(
            f"write failed ({cause}) and {len(failed)} file(s) could not be restored: "
            f"{kept}. The corpus is NOT consistent; restore or delete those files by hand "
            "before re-running."
        )
        self.failed = failed
        self.backups = backups


class CuratedOrphanError(CorpusWriteError):
    """Stored records would disappear from the corpus while they carry curated data."""

    def __init__(self, orphans: list[Path]) -> None:
        names = ", ".join(path.name for path in orphans)
        super().__init__(
            "refusing to rebuild: stored record(s) no longer in the scrape but still "
            f"carrying curated data: {names}. Resolve them by hand (move, re-merge or "
            "delete deliberately), then re-run; nothing was written."
        )
        self.orphans = orphans


def load_stored(norm_dir: Path, record_id: str) -> dict | None:
    """The stored record for `record_id`, or None when there is none.

    A file that exists but cannot be parsed raises: treating it as "nothing
    stored" would overwrite whatever it held.
    """
    path = norm_dir / f"{record_id}.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise CorruptRecordError(path, exc) from exc


def merge_existing(norm_dir: Path, records: list[dict]) -> list[dict]:
    """Carry every stored field forward, one record at a time."""
    return [
        merge_generated_fields(dict(record), load_stored(norm_dir, record["id"]))
        for record in records
    ]


def carries_curated_data(record: dict) -> bool:
    """Whether this record holds anything the scrape cannot rebuild."""
    if any(record.get(key) for key in CURATED_KEYS):
        return True
    for line in record.get("lines") or []:
        for word in line.get("words") or []:
            if any(word.get(field) for field in WORD_FIELDS):
                return True
    return False


def preflight(
    norm_dir: Path, records: list[dict], *, allow_orphan_drop: bool = False
) -> tuple[list[Path], list[Path]]:
    """Decide what may happen to stored records the scrape no longer produces.

    Returns `(kept, dropped)`: bare orphans (nothing curated inside) that the
    caller should keep, and the ones it may delete. Raises `CuratedOrphanError`
    when any orphan carries curated data, whatever `allow_orphan_drop` says.
    """
    if not norm_dir.exists():
        return [], []

    keep = {record["id"] for record in records}
    curated: list[Path] = []
    bare: list[Path] = []
    for path in sorted(norm_dir.glob("*.json")):
        if path.stem in keep:
            continue
        try:
            stored = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise CorruptRecordError(path, exc) from exc
        (curated if carries_curated_data(stored) else bare).append(path)

    if curated:
        raise CuratedOrphanError(curated)
    return ([], bare) if allow_orphan_drop else (bare, [])


def _newline_for(original: bytes | None) -> str:
    """The line ending to write: whatever the file on disk already uses.

    A CRLF file stays CRLF and an LF file stays LF, so a rewrite on Windows does
    not re-end every line. A file that does not exist yet is written with LF.
    """
    return "\r\n" if original and b"\r\n" in original else "\n"


def _restore(path: Path, original: bytes | None) -> None:
    """Put `original` back at `path`, or delete a file the run created."""
    if original is None:
        path.unlink(missing_ok=True)
    else:
        path.write_bytes(original)


def _rollback(
    staged: list[tuple[Path, Path]], originals: dict[Path, bytes | None]
) -> tuple[list[Path], dict[Path, Path]]:
    """Undo a failed write. Returns the files that could not be restored."""
    for tmp, _ in staged:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass

    failed: list[Path] = []
    backups: dict[Path, Path] = {}
    for path, original in originals.items():
        try:
            _restore(path, original)
        except OSError:
            failed.append(path)
            if original is not None:
                backup = path.with_name(path.name + ".rollback.bak")
                try:
                    backup.write_bytes(original)
                    backups[path] = backup
                except OSError:
                    pass
    return failed, backups


def write_files(files: Mapping[Path, str]) -> None:
    """Stage every output, then replace each one; undo the set if one fails.

    `os.replace` is atomic **per file**, not across the set: a multi-file update
    has no transaction, so this function stages every file first (a failure while
    staging leaves the corpus untouched), then replaces them one at a time, and
    restores the originals if a replace fails part-way.

    Restoration is best effort. If it fails too, `RollbackError` names every file
    left in the failed state, and the original bytes of each are written beside
    it as `<name>.rollback.bak` so nothing is lost.
    """
    staged: list[tuple[Path, Path]] = []
    originals: dict[Path, bytes | None] = {}
    try:
        for path, text in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            original = path.read_bytes() if path.exists() else None
            originals[path] = original
            newline = _newline_for(original)
            handle_fd, tmp_name = tempfile.mkstemp(
                dir=path.parent, prefix=path.name + ".", suffix=".tmp"
            )
            tmp = Path(tmp_name)
            staged.append((tmp, path))
            with os.fdopen(handle_fd, "w", encoding="utf-8", newline="") as handle:
                handle.write(text.replace("\r\n", "\n").replace("\n", newline))
                handle.flush()
                os.fsync(handle.fileno())
        for tmp, path in staged:
            os.replace(tmp, path)
    except BaseException as exc:
        failed, backups = _rollback(staged, originals)
        if failed:
            raise RollbackError(failed, backups, exc) from exc
        raise

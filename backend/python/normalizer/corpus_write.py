"""corpus_write.py — write `data/texts/` without losing what a scrape cannot rebuild.

Three scrape writers (`scrape_pathinen`, `scrape_wikisource`,
`scrape_pathinen_minor`) rebuild `normalized/` from scratch. That is how a
re-scrape used to erase scholar sign-offs, poets, translations, provenance and
word annotations before `normalize_all` ever ran (#172). This module gives all
three the same three rules:

1. **merge** — the stored record is carried into the fresh one through
   `merge_generated_fields()`, so nothing curated is re-derived or dropped;
2. **freeze the verse text** — a fresh record whose `sangamTamil`/`lines`
   differs from the stored one stops the run before anything is written, naming
   each record with a short diff. `--allow-text-change` is the operator saying
   they have read it (#180);
3. **preflight** — a stored record that would disappear (an orphan) refuses the
   run, and the run writes nothing: always when it still carries curated data,
   and by default when it carries none. `--allow-orphan-drop` is the operator
   saying they have reviewed a bare orphan, and only then is it deleted — the
   alternative is worse, because a file left in `normalized/` while the combined
   file stops listing it hides a record from every reader. A record that cannot
   be parsed aborts the run instead of being overwritten;
4. **atomic write** — every output is staged to a temp file, then replaced, and
   the reviewed orphans are deleted in the same step, so a failed run leaves the
   corpus exactly as it was: no file is written and no orphan is removed unless
   the whole set landed.

Used by the scrapers; `normalize_all` keeps its own merge path.
"""

from __future__ import annotations

import difflib
import json
import os
import tempfile
from collections.abc import Iterable, Mapping
from pathlib import Path

from normalizer.errors import CorpusWriteError
from normalizer.normalize_all import WORD_ANNOTATION_FIELDS, merge_generated_fields

# A field a scrape cannot re-derive: curated by a human or authored by an AI run.
# Losing any of them is data loss even when the verse is still there.
#
# This is the mirror of what `merge_generated_fields()` carries forward, and the
# two must move together: a field the merge preserves but this tuple forgets
# makes a record that carries nothing else look *bare*, so `--allow-orphan-drop`
# deletes data the merge would have kept. `test_curated_keys_cover_the_merge`
# pins the pair.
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


# `CorpusWriteError` is imported above and re-exported: callers keep using
# `corpus_write.CorpusWriteError`, and `normalize_all` subclasses it from the
# leaf module without a cycle.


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


class BareOrphanError(CorpusWriteError):
    """Stored records with nothing curated inside would disappear from the corpus.

    Refused by default because there is no safe half-state: keeping the files
    while the combined file drops them hides records from the reader and the
    manifest, and deleting them without review is still a deletion. The message
    names both routes out — review them and pass `--allow-orphan-drop`, or
    resolve them by hand.
    """

    def __init__(self, orphans: list[Path]) -> None:
        names = ", ".join(path.name for path in orphans)
        super().__init__(
            f"refusing to rebuild: {len(orphans)} stored record(s) are no longer in the "
            f"scrape: {names}. Keeping them would hide them from the combined corpus, and "
            "deleting them is a deletion. Review them, then re-run with "
            "--allow-orphan-drop (bare records only), or resolve them by hand; nothing "
            "was written."
        )
        self.orphans = orphans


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


# --------------------------------------------------------------------------- #
# Verse text: a scrape may not replace what the corpus already holds (#180)
# --------------------------------------------------------------------------- #

def verse_lines(record: dict) -> list[str]:
    """The verse's lines as text, whichever shape the record uses.

    A stored record carries `lines`; a fresh parse carries `sangamTamil` (and
    `lines` once `normalize_record()` has run). Both are the same text, so the
    comparison goes through this one accessor and cannot report a false change
    just because one side has not been normalized yet.
    """
    lines = record.get("lines")
    if lines:
        return [
            (line.get("text") or "").strip()
            for line in lines
            if (line.get("text") or "").strip()
        ]
    return [line.strip() for line in (record.get("sangamTamil") or "").splitlines() if line.strip()]


def verse_text(record: dict) -> str:
    """The verse's text, newline-joined — the value a text change is about."""
    return "\n".join(verse_lines(record))


SNIPPET_CHARS = 42


def _snippet(text: str) -> str:
    return text if len(text) <= SNIPPET_CHARS else text[:SNIPPET_CHARS] + "…"


def _format_change(tag, old, new, i1, i2, j1, j2) -> list[str]:
    """One readable line per changed line, with enough text to recognise it."""
    out: list[str] = []
    if tag == "replace":
        for offset in range(max(i2 - i1, j2 - j1)):
            before = old[i1 + offset] if i1 + offset < i2 else None
            after = new[j1 + offset] if j1 + offset < j2 else None
            if before is not None and after is not None:
                out.append(
                    f'  line {i1 + offset + 1}: "{_snippet(before)}" → "{_snippet(after)}"'
                )
            elif before is not None:
                out.append(f'  - line {i1 + offset + 1}: "{_snippet(before)}"')
            else:
                out.append(f'  + line {j1 + offset + 1}: "{_snippet(after)}"')
    elif tag == "delete":
        for index in range(i1, i2):
            out.append(f'  - line {index + 1}: "{_snippet(old[index])}"')
    elif tag == "insert":
        for index in range(j1, j2):
            out.append(f'  + line {index + 1}: "{_snippet(new[index])}"')
    return out


def describe_text_change(record_id: str, stored: dict, fresh: dict) -> str:
    """A short diff of one record's verse text, or "" when it did not change."""
    old = verse_lines(stored)
    new = verse_lines(fresh)
    if old == new:
        return ""
    lines = [f"{record_id} ({len(old)} → {len(new)} line(s)):"]
    matcher = difflib.SequenceMatcher(a=old, b=new, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag != "equal":
            lines.extend(_format_change(tag, old, new, i1, i2, j1, j2))
    return "\n".join(lines)


class TextChangeError(CorpusWriteError):
    """A scrape disagrees with the stored verse text for at least one record.

    Refused by default because the stored text may be the reviewed edition: a
    site page that dropped a line, renumbered a verse or replaced a line with a
    lacuna marker would otherwise silently overwrite it. `--allow-text-change`
    is the operator saying they have read this diff; the merge then carries the
    annotations of every word that survived, as always.
    """

    def __init__(self, changes: list[str]) -> None:
        header = (
            f"refusing to rebuild: the scrape disagrees with the stored verse text for "
            f"{len(changes)} record(s); nothing was written.\n"
        )
        footer = (
            "\nRead every diff above. If the source correction is wanted, re-run with "
            "--allow-text-change — word annotations are then kept for every word that "
            "survives, and any that do not are parked in etymologyStale."
        )
        super().__init__(header + "\n".join(changes) + footer)
        self.changes = changes


def text_changes(norm_dir: Path, records: list[dict]) -> list[str]:
    """Every stored record whose verse text the fresh records would replace."""
    changes: list[str] = []
    for record in records:
        record_id = record.get("id")
        if not record_id:
            continue
        stored = load_stored(norm_dir, record_id)
        if stored is None:
            continue  # a new record cannot contradict a text that is not there
        described = describe_text_change(record_id, stored, record)
        if described:
            changes.append(described)
    return changes


def check_text_changes(
    norm_dir: Path, records: list[dict], *, allow_text_change: bool = False
) -> list[str]:
    """Refuse unless the operator has allowed the reviewed text change.

    Returns the diffs so the caller can print them (they are the record of what
    the run was allowed to do). Raises `TextChangeError` — before anything is
    written — when a change exists and was not allowed.
    """
    changes = text_changes(norm_dir, records)
    if changes and not allow_text_change:
        raise TextChangeError(changes)
    return changes


def carries_curated_data(record: dict) -> bool:
    """Whether this record holds anything the scrape cannot rebuild."""
    if any(record.get(key) for key in CURATED_KEYS):
        return True
    for line in record.get("lines") or []:
        for word in line.get("words") or []:
            if any(word.get(field) for field in WORD_ANNOTATION_FIELDS):
                return True
    return False


def preflight(
    norm_dir: Path, records: list[dict], *, allow_orphan_drop: bool = False
) -> list[Path]:
    """Decide what may happen to stored records the scrape no longer produces.

    Returns the bare orphans to delete (empty unless the caller passed
    `allow_orphan_drop`). Raises `CuratedOrphanError` when any orphan carries
    curated data — whatever `allow_orphan_drop` says — and `BareOrphanError`
    when bare orphans exist and the operator has not allowed dropping them.

    There is no "kept orphan" answer: a file left in `normalized/` while the
    combined file stops listing it is a record hidden from every reader.
    """
    if not norm_dir.exists():
        return []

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
    if bare and not allow_orphan_drop:
        raise BareOrphanError(bare)
    return bare


def _newline_for(original: bytes | None) -> str:
    """The line ending to write: whatever the file on disk already uses.

    A CRLF file stays CRLF and an LF file stays LF, so a rewrite on Windows does
    not re-end every line. A file that does not exist yet is written with LF.
    """
    return "\r\n" if original and b"\r\n" in original else "\n"


def _remove(path: Path) -> None:
    """Delete `path` if it is there."""
    path.unlink(missing_ok=True)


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


def write_files(
    files: Mapping[Path, str], *, remove: Iterable[Path] = ()
) -> None:
    """Stage every output, then replace and delete; undo the set if one fails.

    `os.replace` is atomic **per file**, not across the set: a multi-file update
    has no transaction, so this function stages every file first (a failure while
    staging leaves the corpus untouched), then replaces and deletes them one at a
    time, and restores the originals if any of those steps fails part-way.

    `remove` is the reviewed orphans. It is part of the same transaction on
    purpose: a deletion done after this call (as the writers used to) can leave
    the combined file naming N records while `normalized/` still holds N+1 — the
    half-state the merge exists to prevent. The bytes of every path in `remove`
    are kept before the deletes run, so a failure part-way through deletions puts
    the set back the way it was.

    Restoration is best effort. If it fails too, `RollbackError` names every file
    left in the failed state, and the original bytes of each are written beside
    it as `<name>.rollback.bak` so nothing is lost.
    """
    removals = list(remove)
    overlap = set(files) & set(removals)
    if overlap:
        names = ", ".join(sorted(path.name for path in overlap))
        raise ValueError(f"cannot write and remove the same file(s): {names}")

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
        # Read the removals' bytes before anything changes, so the rollback can
        # put a half-deleted set back together.
        for path in removals:
            originals[path] = path.read_bytes() if path.exists() else None
        for tmp, path in staged:
            os.replace(tmp, path)
        for path in removals:
            _remove(path)
    except BaseException as exc:
        failed, backups = _rollback(staged, originals)
        if failed:
            raise RollbackError(failed, backups, exc) from exc
        raise

"""manifest.py — a fingerprint of the corpus, and a guard against silent loss.

Records, in one small JSON file, the numbers a bad pipeline run would quietly
shrink: verses per poem, total verses, distinct poets, per-poem poet coverage,
scholar sign-offs, word-annotation counts, knowledge-graph size, the hash of the
two curated files (`conventions.json` and
`poet-aliases.json`), and the hash of the generated knowledge files and every
normalized poem file. Compare two manifests to detect a regression.

Everything here is derived by reading committed data — no scraping, no network,
no writes outside the manifest path you pass.

Scope note: this guard reads the files on disk. It does not stop a writer that
overwrites `data/texts/<poem>/normalized/` without going through
`normalizer.normalize_all.merge_generated_fields()` (the `scraper.scrape_*`
`write_work()` paths do exactly that). What it does instead is make the damage
visible afterwards: a dropped verse count, or a dropped sign-off count, is a
hard failure.

Usage (from backend/python/):

    python -m pipeline.manifest --out data/pipeline/manifest.json
    python -m pipeline.manifest --compare before.json after.json

`--compare` fails (exit 1) on data loss or a curated-file change. A poem whose
verse count held while its **verse text** changed is a hard failure too: that is
a re-scrape replacing a reviewed line, and no count can see it (#180). Any other
per-poem content change — an annotation run, a `urai` correction — is a
WARNING and still exits 0, because that is editorial work. Same for a
poet-count drop that comes with a changed `poet-aliases.json`: merging two
spellings is curation, and the alias hash is what tells the two cases apart.

A legitimate text change is blessed by regenerating the baseline in the same
change; see docs/data/pipeline-scripts.md.

Exit codes: 0 clean, 1 regression detected, 2 usage or I/O error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from normalizer.corpus_write import verse_text
from normalizer.poet_alias import ALIASES_PATH, canonical_poet

REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = REPO_ROOT / "data"
TEXTS_DIR = DATA_DIR / "texts"
KNOWLEDGE_DIR = DATA_DIR / "knowledge"
DEFAULT_OUT = DATA_DIR / "pipeline" / "manifest.json"

SCHEMA_VERSION = 1

# Word fields an annotation run fills in. They cannot be rebuilt from `raw/`, so
# losing them is data loss even when every verse is still there (#176).
# `urichol` is authored by the same run as the rest, so it is counted too.
ANNOTATION_FIELDS = ("etymology", "root", "gloss", "urichol")


def sha256_file(path: Path) -> str | None:
    """Hex digest of a file's content with CRLF folded to LF, or None if absent.

    Git materialises one blob as CRLF on a `core.autocrlf=true` checkout and as
    LF on Linux. Hashing raw bytes therefore pins the manifest to whichever
    platform wrote it: the committed baseline would not reproduce on CI. Fold
    the newlines first so the digest describes the text, not the checkout.
    """
    if not path.exists():
        return None
    digest = hashlib.sha256()
    carry = b""
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            data = carry + chunk
            if data.endswith(b"\r"):  # a chunk can split a CRLF pair
                carry, data = b"\r", data[:-1]
            else:
                carry = b""
            digest.update(data.replace(b"\r\n", b"\n"))
    if carry:
        digest.update(carry)
    return digest.hexdigest()


def poem_files(texts_dir: Path) -> dict[str, Path]:
    """The combined normalized file per poem: data/texts/<poem>/<poem>.json."""
    found: dict[str, Path] = {}
    if not texts_dir.exists():
        return found
    for poem_dir in sorted(p for p in texts_dir.iterdir() if p.is_dir()):
        combined = poem_dir / f"{poem_dir.name}.json"
        if combined.exists():
            found[poem_dir.name] = combined
    return found


def verse_text_digest(records: list[dict]) -> str:
    """One hash over a poem's verse texts, order-independent.

    `normalizedFiles` already hashes the whole JSON, so it moves when anything
    about a record moves — an added annotation, a reordered key, a translation.
    This one moves only when the verse text does, which is the change a scrape
    can cause and the corpus must not accept silently (#180).
    """
    digest = hashlib.sha256()
    for text in sorted(verse_text(record) for record in records):
        digest.update(text.encode("utf-8"))
        digest.update(b"\x00")
    return digest.hexdigest()


def _load_graph_size(knowledge_dir: Path) -> dict[str, int | None]:
    graph_path = knowledge_dir / "graph.json"
    if not graph_path.exists():
        return {"nodes": None, "edges": None}
    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    meta = graph.get("meta", {})
    return {
        "nodes": meta.get("nodes", len(graph.get("nodes", []))),
        "edges": meta.get("edges", len(graph.get("edges", []))),
    }


def _resolve_path(path: Path) -> Path:
    """Repo-relative paths mean "from the repo root", not from the cwd.

    The module always runs from backend/python/ (that is where the package
    lives), so a bare `--texts data/texts` would otherwise resolve to
    backend/python/data/texts — which does not exist, and used to produce a
    plausible-looking empty manifest.
    """
    return path if path.is_absolute() else REPO_ROOT / path


def build_manifest(texts_dir: Path = TEXTS_DIR, knowledge_dir: Path = KNOWLEDGE_DIR) -> dict[str, Any]:
    """Fingerprint the corpus as it stands on disk."""
    verses_per_poem: dict[str, int] = {}
    signed_off_per_poem: dict[str, int] = {}
    poet_coverage_per_poem: dict[str, dict[str, int]] = {}
    annotations_per_poem: dict[str, dict[str, int]] = {}
    normalized_files: dict[str, str | None] = {}
    verse_text_sha: dict[str, str] = {}
    poets: set[str] = set()

    for poem, path in poem_files(texts_dir).items():
        records = json.loads(path.read_text(encoding="utf-8"))
        records = [r for r in records if isinstance(r, dict)]
        verses_per_poem[poem] = len(records)
        signed_off_per_poem[poem] = sum(1 for r in records if r.get("verified"))
        normalized_files[poem] = sha256_file(path)
        verse_text_sha[poem] = verse_text_digest(records)
        # Per poem, because `poets` is a distinct-name count: a name that also
        # exists in another work keeps that count intact while a whole work
        # loses its attribution (#175).
        poet_coverage_per_poem[poem] = {
            "withPoet": sum(1 for record in records if canonical_poet(record.get("poet"))),
            "records": len(records),
        }
        annotations = dict.fromkeys(ANNOTATION_FIELDS, 0)
        for record in records:
            for line in record.get("lines") or []:
                for word in line.get("words") or []:
                    for field in ANNOTATION_FIELDS:
                        if word.get(field):
                            annotations[field] += 1
            # Annotations parked in `etymologyStale` are still on disk and still
            # ours (#176). Counting only the in-place ones would make a safe
            # preservation read as the very loss the guard exists to catch.
            for entry in record.get("etymologyStale") or []:
                for field in ANNOTATION_FIELDS:
                    if entry.get(field):
                        annotations[field] += 1
        annotations_per_poem[poem] = annotations
        for record in records:
            # canonical_poet() already returns None for anonymous/lost-attribution
            # names, which is the same convention knowledge/build_graph.py uses.
            poet = canonical_poet(record.get("poet"))
            if poet:
                poets.add(poet)

    graph = _load_graph_size(knowledge_dir)

    return {
        "schema": SCHEMA_VERSION,
        "generatedFrom": "data/texts/<poem>/<poem>.json",
        "versesPerPoem": dict(sorted(verses_per_poem.items())),
        "totalVerses": sum(verses_per_poem.values()),
        "poets": len(poets),
        "poetCoveragePerPoem": dict(sorted(poet_coverage_per_poem.items())),
        "annotationsPerPoem": dict(sorted(annotations_per_poem.items())),
        "signedOff": sum(signed_off_per_poem.values()),
        "signedOffPerPoem": dict(sorted(signed_off_per_poem.items())),
        "graph": graph,
        # `poets` is derived from this table, so it is part of the fingerprint:
        # a canonicalize_poets merge lowers the count without losing a verse.
        "poetAliasesSha256": sha256_file(ALIASES_PATH),
        "conventionsSha256": sha256_file(knowledge_dir / "conventions.json"),
        "tinaiContextSha256": sha256_file(knowledge_dir / "tinai_context.json"),
        "graphSha256": sha256_file(knowledge_dir / "graph.json"),
        "normalizedFiles": dict(sorted(normalized_files.items())),
        # The verse text itself, sorted so a pure reordering does not read as a
        # change. This is the fingerprint that catches a re-scrape replacing a
        # reviewed line while every count holds (#180).
        "verseTextSha256PerPoem": dict(sorted(verse_text_sha.items())),
    }


def write_manifest(manifest: dict[str, Any], out: Path) -> None:
    """Write atomically: a unique temp file in the same directory, then os.replace.

    mkstemp keeps the temp name unique per call, so two runs writing the same
    --out cannot interleave into one file; the temp file is removed if the
    replace never happens.
    """
    out.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(manifest, ensure_ascii=False, indent=1) + "\n"
    handle_fd, tmp_name = tempfile.mkstemp(dir=out.parent, prefix=out.name + ".", suffix=".tmp")
    tmp = Path(tmp_name)
    try:
        with os.fdopen(handle_fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, out)
    except BaseException:
        tmp.unlink(missing_ok=True)
        raise


def _load_manifest(path: Path) -> dict[str, Any]:
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or "versesPerPoem" not in manifest:
        raise ValueError(f"{path}: not a corpus manifest")
    return manifest


def compare_manifests(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """Return one message per regression. An empty list means the corpus is safe.

    Growth is allowed — a poem gaining verses, or a new poem, is normal
    growth. Anything shrinking is a regression worth stopping the run for.

    `schema` stays 1 through the additions in this PR because the format has
    never shipped; a future shape change must bump it, since it is compared here.
    A manifest without `signedOffPerPoem`, `poetCoveragePerPoem` or
    `annotationsPerPoem` is treated as unknown, not as zero.
    """
    problems: list[str] = []

    if before.get("schema") != after.get("schema"):
        problems.append(
            f"manifest schema: {before.get('schema')} -> {after.get('schema')} "
            "(the two files describe different formats; regenerate the baseline)"
        )

    before_poems = before.get("versesPerPoem", {})
    after_poems = after.get("versesPerPoem", {})
    for poem, count in sorted(before_poems.items()):
        now = after_poems.get(poem)
        if now is None:
            problems.append(f"poem '{poem}' disappeared (was {count} verses)")
        elif now < count:
            problems.append(f"poem '{poem}': {count} -> {now} verses ({now - count:+d})")

    was_total, now_total = before.get("totalVerses"), after.get("totalVerses")
    if was_total is not None and now_total is not None and now_total < was_total:
        problems.append(f"total verses: {was_total} -> {now_total} ({now_total - was_total:+d})")

    # The verse text is the one thing a re-scrape replaces while every count
    # holds: same poem, same number of verses, different words. `normalizedFiles`
    # cannot be used for this — it moves for an added annotation too — so the
    # manifest carries a text-only hash per poem (#180).
    #
    # An absent hash means an older baseline, which is unknown, not a change.
    # The blessing procedure is to regenerate data/pipeline/manifest.json in the
    # same change that accepts the new text (see docs/data/pipeline-scripts.md).
    before_text = before.get("verseTextSha256PerPoem") or {}
    after_text = after.get("verseTextSha256PerPoem") or {}
    for poem, was in sorted(before_text.items()):
        now = after_text.get(poem)
        if now is None or now == was:
            continue
        was_count = before_poems.get(poem, 0)
        now_count = after_poems.get(poem, 0)
        if now_count != was_count:
            # A poem that gained a verse necessarily has a different text hash,
            # and growth is allowed; a poem that lost one already failed above.
            continue
        problems.append(
            f"poem '{poem}' verse text changed ({was[:12]} -> {now[:12]}, "
            f"verses {was_count} -> {now_count}): the stored text was replaced "
            "while every count held. Read the diff; if the new text is wanted, "
            "regenerate data/pipeline/manifest.json in the same change to bless it"
        )

    # A poet-count drop is the one count that can be curation rather than loss:
    # `poets` is derived from data/library/poet-aliases.json, so merging two
    # spellings removes a canonical poet with no verse touched. Only a changed
    # alias table makes that reading available; see manifest_warnings().
    if _poets_dropped(before, after) and not _poet_aliases_changed(before, after):
        problems.append(
            f"poets: {before['poets']} -> {after['poets']} "
            f"({after['poets'] - before['poets']:+d})"
        )

    # A scholar sign-off is curated data. A writer that rebuilds normalized/
    # without merge_generated_fields() (the scraper write_work() paths) resets
    # verified to False, leaving counts intact — so this is the only signal.
    before_signed = before.get("signedOffPerPoem") or {}
    after_signed = after.get("signedOffPerPoem") or {}
    for poem, count in sorted(before_signed.items()):
        now = after_signed.get(poem)
        if now is None:
            continue  # key absent means unknown, not zero sign-offs
        if now < count:
            problems.append(
                f"poem '{poem}' lost scholar sign-offs: {count} -> {now} verified records"
            )
    was_signed, now_signed = before.get("signedOff"), after.get("signedOff")
    if was_signed is not None and now_signed is not None and now_signed < was_signed:
        problems.append(f"verified records: {was_signed} -> {now_signed} ({now_signed - was_signed:+d})")

    # Word annotations are authored by a run and cannot be rebuilt from raw/, so a
    # drop is loss (#176). Only report it when the poem's verses held or grew: a
    # lost verse is already the hard failure above, and one cause should not
    # produce two.
    before_annotations = before.get("annotationsPerPoem") or {}
    after_annotations = after.get("annotationsPerPoem") or {}
    for poem, before_entry in sorted(before_annotations.items()):
        after_entry = after_annotations.get(poem)
        if after_entry is None:
            continue  # key absent means unknown, not zero annotations
        if after_poems.get(poem, 0) < before_poems.get(poem, 0):
            continue  # already reported as lost verses
        for field in ANNOTATION_FIELDS:
            # Absent means unknown here too: an entry carrying only some of the
            # counts is not evidence that the rest dropped to zero.
            was = (before_entry or {}).get(field)
            now = (after_entry or {}).get(field)
            if was is not None and now is not None and now < was:
                problems.append(f"poem '{poem}' lost word annotations: {field} {was} -> {now}")

    # Poet attribution can be destroyed one poem at a time while `poets` holds,
    # because that count is a distinct set of names (#175). Coverage is the
    # signal; an absent key means unknown, not "no poets", exactly like the
    # sign-off map above.
    before_coverage = before.get("poetCoveragePerPoem") or {}
    after_coverage = after.get("poetCoveragePerPoem") or {}
    for poem, before_entry in sorted(before_coverage.items()):
        after_entry = after_coverage.get(poem)
        if after_entry is None:
            continue  # key absent means unknown, not zero
        # The same rule one level down: a `withPoet` that is not there is
        # unknown, not "no record has a poet" — so it never reads as a drop.
        was = (before_entry or {}).get("withPoet")
        now = (after_entry or {}).get("withPoet")
        if was is not None and now is not None and now < was:
            problems.append(
                f"poem '{poem}' lost poet attribution: {was} -> {now} records with a poet"
            )

    before_graph = before.get("graph") or {}
    after_graph = after.get("graph") or {}
    for key in ("nodes", "edges"):
        was, now = before_graph.get(key), after_graph.get(key)
        if was is None or now is None:
            continue
        if now < was:
            problems.append(f"graph {key}: {was} -> {now} ({now - was:+d})")

    before_sha = before.get("conventionsSha256")
    after_sha = after.get("conventionsSha256")
    if before_sha != after_sha:
        problems.append(
            "conventionsSha256 changed: "
            f"{before_sha or '(missing)'} -> {after_sha or '(missing)'} "
            "(data/knowledge/conventions.json is curated, not generated)"
        )

    return problems


def _poets_dropped(before: dict[str, Any], after: dict[str, Any]) -> bool:
    was, now = before.get("poets"), after.get("poets")
    return was is not None and now is not None and now < was


def _poet_aliases_changed(before: dict[str, Any], after: dict[str, Any]) -> bool:
    """Whether the curated alias table moved between the two manifests.

    Both hashes must be present. A baseline written before `poetAliasesSha256`
    existed carries None, and "no hash" is not evidence of curation — that case
    falls through to the hard failure, whose fix is to regenerate the baseline.
    """
    was, now = before.get("poetAliasesSha256"), after.get("poetAliasesSha256")
    return was is not None and now is not None and was != now


def manifest_warnings(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """Non-fatal changes worth printing: content moved without a verse shrinking.

    A per-poem file hash changing while its verse count stays the same or grows
    means the verse text or its metadata was edited — normal editorial work, and
    not a reason to fail a run. A poem that lost verses is already a hard
    failure in compare_manifests(), so it is not repeated here.
    """
    warnings: list[str] = []

    # A merge in the curated alias table: fewer canonical poets, no verse lost.
    if _poets_dropped(before, after) and _poet_aliases_changed(before, after):
        was_sha = before.get("poetAliasesSha256") or ""
        now_sha = after.get("poetAliasesSha256") or ""
        warnings.append(
            f"poets: {before['poets']} -> {after['poets']} "
            f"({after['poets'] - before['poets']:+d}) with poetAliasesSha256 changed "
            f"({was_sha[:12]} -> {now_sha[:12]}): curated alias merge, not lost attribution"
        )

    before_files = before.get("normalizedFiles") or {}
    after_files = after.get("normalizedFiles") or {}
    before_counts = before.get("versesPerPoem") or {}
    after_counts = after.get("versesPerPoem") or {}
    before_text = before.get("verseTextSha256PerPoem") or {}
    after_text = after.get("verseTextSha256PerPoem") or {}

    for poem, sha in sorted(before_files.items()):
        now_sha = after_files.get(poem)
        if now_sha is None or now_sha == sha:
            continue  # disappeared or unchanged: nothing to warn about
        was = before_counts.get(poem, 0)
        now = after_counts.get(poem, 0)
        if now < was:
            continue  # counted as a regression, not a warning
        # A changed verse text is already a hard failure, so warning about the
        # same poem's file hash would report one cause twice. Absent hashes mean
        # an older baseline: unknown, so fall through to the warning.
        if (
            was == now
            and before_text.get(poem) is not None
            and after_text.get(poem) not in (None, before_text[poem])
        ):
            continue
        warnings.append(
            f"poem '{poem}' content changed (sha256 {sha[:12]} -> {(now_sha or '')[:12]}, "
            f"verses {was} -> {now})"
        )

    # Generated knowledge files: a hash change with the same counts means the
    # generator's output moved (sample verses, weights, curated blocks) without
    # the corpus changing. Suspicious, but generated data is rebuildable.
    counts_moved = before.get("totalVerses") != after.get("totalVerses")
    for key, label in (("tinaiContextSha256", "tinai_context.json"),
                       ("graphSha256", "graph.json")):
        was, now = before.get(key), after.get(key)
        if counts_moved or was == now:
            continue
        warnings.append(f"{label} content changed with the corpus unchanged ({was} -> {now})")

    return warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m pipeline.manifest",
        description="Fingerprint the corpus, or compare two manifests for regressions.",
    )
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT,
                        help="where to write the manifest; relative paths are resolved "
                             f"from the repo root (default: {DEFAULT_OUT})")
    parser.add_argument("--texts", type=Path, default=TEXTS_DIR,
                        help="corpus directory of per-poem combined files "
                             "(relative paths resolve from the repo root)")
    parser.add_argument("--knowledge", type=Path, default=KNOWLEDGE_DIR,
                        help="directory holding graph.json, tinai_context.json and "
                             "conventions.json (relative paths resolve from the repo root)")
    parser.add_argument("--compare", nargs=2, type=Path, metavar=("BEFORE", "AFTER"),
                        help="compare two manifests and exit non-zero on regression "
                             "(relative paths resolve from the repo root)")
    args = parser.parse_args(argv)

    if args.compare:
        before_path, after_path = (_resolve_path(p) for p in args.compare)
        try:
            before = _load_manifest(before_path)
            after = _load_manifest(after_path)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

        problems = compare_manifests(before, after)
        warnings = manifest_warnings(before, after)
        if problems:
            print(f"REGRESSION: {after_path} is smaller or different from {before_path}:")
            for problem in problems:
                print(f"  - {problem}")
            for warning in warnings:
                print(f"  ~ warning: {warning}")
            return 1

        for warning in warnings:
            print(f"WARNING: {warning}")
        print(
            "OK: no regression "
            f"({after.get('totalVerses')} verses, {after.get('poets')} poets, "
            f"{after.get('graph', {}).get('nodes')} nodes, "
            f"{after.get('graph', {}).get('edges')} edges)"
        )
        return 0

    texts = _resolve_path(args.texts)
    knowledge = _resolve_path(args.knowledge)
    out = _resolve_path(args.out)

    try:
        manifest = build_manifest(texts, knowledge)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    # A wrong path must not yield a valid-looking empty baseline.
    if not manifest["versesPerPoem"]:
        print(
            f"error: no corpus files under {texts} "
            "(expected data/texts/<poem>/<poem>.json); refusing to write an empty manifest",
            file=sys.stderr,
        )
        return 2
    if manifest["graph"]["nodes"] is None:
        print(
            f"error: {knowledge / 'graph.json'} is missing; "
            "run `python -m knowledge.build_graph` first",
            file=sys.stderr,
        )
        return 2

    try:
        write_manifest(manifest, out)
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    print(
        f"wrote {out}: {len(manifest['versesPerPoem'])} poems, "
        f"{manifest['totalVerses']} verses, {manifest['poets']} poets, "
        f"{manifest['signedOff']} verified, "
        f"graph {manifest['graph']['nodes']}n/{manifest['graph']['edges']}e"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""
normalize_all.py
----------------
Normalizes raw scraped files for every poem in the registry to:
  1. Canonical per-record JSON files in  data/texts/{poem_id}/normalized/
  2. Combined                            data/texts/{poem_id}/{poem_id}.json
  3. Frictionless Data Package (OKF)     data/texts/{poem_id}/datapackage.json

Every record is rebuilt from data/texts/{poem_id}/raw/ — which holds ONLY the
scraped source, never AI output. A re-run therefore merges each new record
against whatever normalized file already exists for that id (see
merge_generated_fields()), so earlier machine-drafted english/urai fields,
word glossaries, and the authored idyll `poet` names (added to the data
directly in #96, not AI output) survive a re-normalize instead of silently
reverting to null. See docs/data/pipeline-scripts.md.

Usage:
    python -m normalizer.normalize_all [--poem natrinai|all]
"""

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

from scraper.registry import POEM_BY_ID, POEMS

from normalizer.errors import CorpusWriteError
from normalizer.poet_alias import canonical_poet

DATA_BASE = Path(__file__).parents[3] / "data" / "texts"


def tokenize_line(line: str) -> list[dict]:
    return [
        {"form": w, "root": None, "urichol": None, "etymology": None, "gloss": None}
        for w in line.split() if w
    ]


def normalize_record(raw: dict, poem: dict) -> dict:
    """Produce a canonical record regardless of verse vs section format."""
    sangam = raw.get("sangamTamil", "")
    lines_text = [ln for ln in sangam.splitlines() if ln.strip()]

    poem_id = raw.get("poem", poem["id"])
    num = raw.get("sectionNumber") or raw.get("number", 0)
    generated_id = raw.get("id") or f"{poem_id}_{num:0{poem['num_digits']}d}"

    base = {
        "id": generated_id,
        "poem": poem_id,
        "tinai": raw.get("tinai", "unknown"),
        "sangamTamil": sangam,
        "urai": raw.get("urai"),
        "yazhi_urai": raw.get("yazhi_urai"),
        "english": raw.get("english"),
        "lines": [
            {"lineNumber": i + 1, "text": ln, "words": tokenize_line(ln)}
            for i, ln in enumerate(lines_text)
        ],
        "culturalNotes": [],
        "audioUrl": None,
        "source": raw.get("source", ""),
        "verified": raw.get("verified", False),
    }

    if poem["collection"] == "8thokai":
        base["number"] = raw.get("number", 0)
        base["poet"] = canonical_poet(raw.get("poet"))
    else:
        base["sectionNumber"] = raw.get("sectionNumber", 0)
        base["title"] = raw.get("title", "")
        base["lineStart"] = raw.get("lineStart", 0)
        base["lineEnd"] = raw.get("lineEnd", 0)

    return base


def load_existing(norm_dir: Path, record_id: str) -> dict | None:
    path = norm_dir / f"{record_id}.json"
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


# What a `verified` sign-off actually covers: the source text and the place it
# is cited as occupying in the edition (verse number for anthologies, or the
# section and its line range for idylls). A change to any of these revokes it.
CITATION_FIELDS = ("sangamTamil", "number", "sectionNumber", "lineStart", "lineEnd")


def citation_changes(record: dict, existing: dict) -> list[str]:
    """Citation fields that differ between the fresh record and the stored one."""
    return [field for field in CITATION_FIELDS if record.get(field) != existing.get(field)]


# Fields an annotation run writes onto a word. `urichol` travels with the rest:
# it is authored the same way, and losing it is the same data loss (#176).
WORD_ANNOTATION_FIELDS = ("root", "urichol", "etymology", "gloss")


def record_words(record: dict) -> list[dict]:
    return [word for line in record.get("lines", []) for word in line.get("words", [])]


def carries_annotation(word: dict) -> bool:
    return any(word.get(field) for field in WORD_ANNOTATION_FIELDS)


def merge_word_annotations(record: dict, existing: dict) -> None:
    """Copy word annotations forward by surface form, not by position.

    A source-text correction can insert, drop or rewrite words, so a positional
    `zip` cannot be trusted — but discarding the verse's annotations because the
    counts differ destroys values that are still correct for the words that did
    not move (#176). Match on the word's own text, consuming repeats in order so
    the second identical form takes the second annotation, and keep anything
    that found no match in `etymologyStale` instead of erasing it.

    The parked entries are candidates too, so a word that comes back to the
    verse re-absorbs the annotation parked for it instead of leaving a second
    copy behind. Matching and parking are computed in one pass: whatever is
    still unmatched is the new side field, and an empty queue clears the flag.

    Annotations cannot be re-derived from `raw/`, so they are only ever moved:
    a re-run may leave a word unannotated, never un-annotate one.
    """
    new_words = record_words(record)
    old_words = record_words(existing)
    previous_stale = [dict(entry) for entry in (existing.get("etymologyStale") or [])]
    meta = dict(existing.get("etymologyMeta") or {})
    unmatched: list[dict] = []

    same_forms = [word.get("form") for word in new_words] == [
        word.get("form") for word in old_words
    ]
    if same_forms and not previous_stale:
        # Same words in the same order and nothing parked: position is exact, so
        # keep the old behaviour and the old provenance untouched.
        for new_word, old_word in zip(new_words, old_words):
            for field in WORD_ANNOTATION_FIELDS:
                new_word[field] = old_word.get(field)
    else:
        # Candidates per surface form, best first: a word that is already
        # annotated in place, then a parked annotation of the same form, then a
        # word with nothing to carry.
        by_form: dict[str, dict[str, list[dict]]] = defaultdict(
            lambda: {"annotated": [], "bare": [], "parked": []}
        )
        for old_word in old_words:
            slot = by_form[old_word.get("form")]
            slot["annotated" if carries_annotation(old_word) else "bare"].append(old_word)
        for entry in previous_stale:
            by_form[entry.get("form")]["parked"].append(entry)

        for new_word in new_words:
            slot = by_form.get(new_word.get("form"))
            if slot is None:
                continue
            if slot["annotated"]:
                source = slot["annotated"].pop(0)
                for field in WORD_ANNOTATION_FIELDS:
                    new_word[field] = source.get(field)
                # A fresh annotation of this word supersedes the parked copy,
                # so it is consumed rather than left behind as a duplicate; only
                # the fields the fresh run left empty are taken from it.
                if slot["parked"]:
                    superseded = slot["parked"].pop(0)
                    for field in WORD_ANNOTATION_FIELDS:
                        if not new_word.get(field):
                            new_word[field] = superseded.get(field)
            elif slot["parked"]:
                source = slot["parked"].pop(0)
                for field in WORD_ANNOTATION_FIELDS:
                    new_word[field] = source.get(field)
            elif slot["bare"]:
                source = slot["bare"].pop(0)
                for field in WORD_ANNOTATION_FIELDS:
                    new_word[field] = source.get(field)

        # Only words that actually carry an annotation are worth preserving (and
        # worth a human's time); the rest are nulls with nothing to lose.
        unmatched = [
            word
            for slot in by_form.values()
            for word in slot["parked"] + slot["annotated"]
            if carries_annotation(word)
        ]
        if not same_forms:
            # The run that produced this provenance annotated an earlier text.
            meta["stale"] = True

    if meta:
        record["etymologyMeta"] = meta

    # The side field and the flag describe what is still out of place, so they
    # are rewritten from this run's leftovers: an empty queue clears both, which
    # is how a returning word or a fresh annotation closes the review.
    if unmatched:
        record["etymologyStale"] = unmatched
        record["annotationsNeedReview"] = True


def reconcile_review_queue(record: dict) -> None:
    """Retire parked annotations whose word carries one again (#186).

    A fill run writes a word's four fields straight into `lines`, but the record
    can still list that word's previous annotation in `etymologyStale` from an
    earlier text correction (#176). Nothing recomputed the queue afterwards, so
    it never emptied, `annotationsNeedReview` stayed on forever, and a reviewer
    was sent back to a word that is already annotated.

    This applies `merge_word_annotations`' own rule to the outcome of that fill,
    keeping the module's promise that an annotation is only ever *moved*: the
    parked copy backfills the fields the fresh run left empty, then leaves the
    queue. An entry whose word is still bare stays queued — that word is still
    waiting for a human — and an empty queue clears both fields together, because
    `merge_word_annotations` only ever writes them as a pair and clearing one
    would leave the record looking unfinished.
    """
    parked = [dict(entry) for entry in (record.get("etymologyStale") or [])]
    if not parked:
        return

    by_form: dict[str, list[dict]] = defaultdict(list)
    for word in record_words(record):
        by_form[word.get("form")].append(word)

    remaining: list[dict] = []
    consumed: set[int] = set()
    for entry in parked:
        # The schema requires a non-empty `form`, so an entry without one is
        # malformed. It cannot be matched, and grouping it under `None` would
        # pair it with a word that also has no form and absorb onto it.
        if not entry.get("form"):
            remaining.append(entry)
            continue
        target = next(
            (
                word
                for word in by_form.get(entry.get("form")) or []
                # Only a word that already carries an annotation is the one the
                # fresh run meant; a duplicate occurrence that is still bare
                # must not absorb an annotation meant for its twin.
                if carries_annotation(word) and id(word) not in consumed
            ),
            None,
        )
        if target is None:
            remaining.append(entry)
            continue
        consumed.add(id(target))
        for field in WORD_ANNOTATION_FIELDS:
            if not target.get(field) and entry.get(field):
                target[field] = entry.get(field)

    if remaining:
        record["etymologyStale"] = remaining
        record["annotationsNeedReview"] = True
        return
    record.pop("etymologyStale", None)
    record.pop("annotationsNeedReview", None)


def merge_generated_fields(record: dict, existing: dict | None) -> dict:
    """Carry forward what raw/ never contains, so a rebuild cannot erase it.

    `record` was just rebuilt from raw/ and so has english=None, all-null word
    fields, and verified=False regardless of any prior AI run — raw/ only ever
    holds the scraped source. Without this merge, re-running the normalizer
    would silently discard every machine-drafted field already stored.

    That includes one field that is not AI output at all: the idyll `poet`
    names are authored data, added to the tree directly (#96). Against that
    default, a scraped non-anonymous name still wins — see the field comment.
    """
    if existing is None:
        return record

    # english, yazhi_urai: never present in raw/, so always the existing draft.
    for field in ("english", "yazhi_urai"):
        if not record.get(field) and existing.get(field):
            record[field] = existing[field]
            meta_key = f"{field}Meta"
            if existing.get(meta_key):
                record[meta_key] = existing[meta_key]

    # urai: prefer a fresh non-empty scrape (a genuine source correction);
    # otherwise keep what's there, which may be an AI draft raw/ never had.
    if not record.get("urai") and existing.get("urai"):
        record["urai"] = existing["urai"]

    # `poet` is authored data for the Ten Idylls: normalize_record() sets it only
    # on the 8thokai branch, and the 10paddu scraper writes none into raw/ — the
    # names were added to the data directly (#96). A rebuild cannot re-derive
    # them, so it must not erase them (#175).
    #
    # The guard is "the rebuilt record carries no name", which also covers an
    # anonymous marker: preserving is the safe default, because the alternative
    # loses an attribution the corpus cannot recover. A scraped non-anonymous
    # 8thokai name still wins over the stored one. Correcting a name *to*
    # anonymous is therefore a manual edit of the data, followed by regenerating
    # data/pipeline/manifest.json in the same change — otherwise --compare reads
    # the intended drop as a regression.
    if not record.get("poet") and existing.get("poet"):
        record["poet"] = existing["poet"]

    # verified is a scholar's call, never a scrape's — but it signs off one
    # specific text at one specific place. If raw/ now disagrees with the stored
    # citation, the old sign-off no longer covers what we hold: revoke it and
    # hand the record to a human instead of carrying the sign-off forward.
    if existing.get("verified"):
        if citation_changes(record, existing):
            record["verified"] = False
            record["needs_review"] = True
        else:
            record["verified"] = True
            if existing.get("needs_review"):
                # Contradictory but reachable: a human re-instated the sign-off
                # and left the review flag on. Never drop a review signal.
                record["needs_review"] = True
    elif existing.get("needs_review"):
        # A revoked sign-off stays revoked until a human clears the flag.
        record["needs_review"] = True

    # culturalNotes is curated: a rebuild starts from an empty list, and only a
    # human adds notes, so keep what is stored until someone replaces it.
    if not record.get("culturalNotes") and existing.get("culturalNotes"):
        record["culturalNotes"] = existing["culturalNotes"]

    # Word-level annotations are matched by surface form, never by position: a
    # source-text correction that changes the word list moves annotations with
    # the words that survived and parks the rest in `etymologyStale` (#176).
    # The gate is the annotations themselves, not the provenance: a record can
    # carry word fields without an `etymologyMeta` block (a manual annotation,
    # an older run), and those must not be dropped because provenance is absent.
    if (
        existing.get("etymologyMeta")
        or existing.get("etymologyStale")
        or any(carries_annotation(word) for word in record_words(existing))
    ):
        merge_word_annotations(record, existing)

    return record


class LineRangeError(CorpusWriteError):
    """Repairing section line ranges would move a record a scholar signed off.

    A sign-off covers one text at one place in the edition. Renumbering the
    sections around a source correction moves that place, so the safe answer is
    to stop and let a human decide, not to revoke the sign-off as a side effect.

    Subclasses `CorpusWriteError` so every corpus CLI turns it into exit 2, the
    same way a scrape refusal is reported — an uncaught traceback and exit 1 is
    not an operator-facing refusal.
    """

    def __init__(self, blocked: list[str], moved: list[str]) -> None:
        super().__init__(
            "refusing to renumber section line ranges: the repair would move "
            f"{len(blocked)} verified record(s): {', '.join(blocked)} "
            f"(all records it would move: {', '.join(moved)}). "
            "Re-read those verses against the source, clear `verified` by hand if "
            "the citation really moved, then re-run. Nothing was written for this "
            "poem; under `--poem all`, poems normalized before it are already on "
            "disk — the guarantee is per poem, not per batch."
        )
        self.blocked = blocked
        self.moved = moved


def repair_line_ranges(records: list[dict]) -> list[str]:
    """Make idyll section ranges contiguous again after the text changed.

    A section's range is `lineStart`..`lineEnd` in the edition. When a source
    correction adds or drops a line, every later section's numbering shifts, and
    the headings the site prints are frequently stale by exactly that much — the
    dry run on mullaippattu produced four overlapping sections this way. Walking
    the sections in order and re-anchoring each one after the previous one ends
    restores the invariant `validate_corpus.check_section_continuity()` enforces,
    while preserving each section's line count.

    A poem whose ranges are already contiguous is left byte-identical, which is
    what keeps a re-normalize of an unchanged corpus a no-op. Returns the ids of
    the records it moved, or raises `LineRangeError` when a verified record would
    move.
    """
    ranged = [
        record
        for record in records
        if record.get("lineStart") is not None and record.get("lineEnd") is not None
    ]
    if not ranged:
        return []

    ordered = sorted(
        ranged,
        key=lambda record: (record.get("sectionNumber") or 0, record.get("id") or ""),
    )

    planned: list[tuple[dict, int, int]] = []
    expected = ordered[0].get("lineStart") or 1
    for record in ordered:
        count = len(record.get("lines") or [])
        if count == 0:
            count = max(record["lineEnd"] - record["lineStart"] + 1, 0)
        if count <= 0:
            # A record with no lines has no span to re-anchor. Planning it from
            # `expected` while keeping its stale `lineEnd` can emit
            # `lineStart > lineEnd`, so leave it for validate_corpus to report.
            continue
        new_start = expected
        new_end = expected + count - 1
        if record["lineStart"] != new_start or record["lineEnd"] != new_end:
            planned.append((record, new_start, new_end))
        expected = new_end + 1

    if not planned:
        return []

    blocked = [record["id"] for record, _start, _end in planned if record.get("verified")]
    if blocked:
        raise LineRangeError(blocked, [record["id"] for record, _s, _e in planned])

    for record, start, end in planned:
        record["lineStart"] = start
        record["lineEnd"] = end
    return [record["id"] for record, _start, _end in planned]


def build_datapackage(poem: dict, records: list[dict]) -> dict:
    p = poem
    has_urai = sum(1 for r in records if r.get("urai"))
    total_items = len(records)

    if p["collection"] == "8thokai":
        desc_extra = f"{total_items} individual poems"
        extra_fields = [
            {"name": "number", "type": "integer", "description": "Poem number"},
            {"name": "poet",   "type": "string",  "description": "Poet name in Tamil"},
        ]
    else:
        last_line = max((r.get("lineEnd", 0) for r in records), default=0)
        desc_extra = f"{total_items} sections, {last_line} lines"
        extra_fields = [
            {"name": "sectionNumber", "type": "integer"},
            {"name": "title",         "type": "string", "description": "Section title in Tamil"},
            {"name": "lineStart",     "type": "integer"},
            {"name": "lineEnd",       "type": "integer"},
            # Preserved from the data by merge_generated_fields() (#175), so the
            # OKF schema has to describe it on this branch too.
            {"name": "poet",          "type": "string", "description": "Poet name in Tamil"},
        ]

    return {
        "name": f"open-sangam-{p['id']}",
        "title": f"{p['title_ta']} — {p['title_en']}",
        "description": f"{p['title_en']} ({p['title_ta']}), {p['collection']} — {desc_extra}.",
        "version": "0.1.0",
        "licenses": [{"name": "odc-pddl", "title": "Open Data Commons Public Domain Dedication and Licence"}],
        "sources": [{"title": "sangathamizh.com", "path": p["index_url"]}],
        "contributors": [{"title": "Open Sangam Project", "role": "wrangler"}],
        "keywords": ["Tamil", "Sangam", "classical literature", p["title_en"], p["collection"]],
        "resources": [
            {
                "name": p["id"],
                "path": f"{p['id']}.json",
                "mediatype": "application/json",
                "encoding": "utf-8",
                "schema": {
                    "fields": [
                        {"name": "id",          "type": "string"},
                        {"name": "poem",        "type": "string"},
                        {"name": "tinai",       "type": "string"},
                        {"name": "sangamTamil", "type": "string"},
                        {"name": "urai",        "type": "string", "description": "Modern Tamil prose (scraped)"},
                        {"name": "english",     "type": "string", "description": "English translation; null until generated"},
                        {"name": "verified",    "type": "boolean"},
                        {"name": "needs_review", "type": "boolean", "description": "A scholar sign-off was revoked by a source-text or citation change; re-review required"},
                        {"name": "annotationsNeedReview", "type": "boolean", "description": "Word annotations had to be preserved out of place after a source-text change; re-review recommended"},
                        {"name": "etymologyStale", "type": "array", "description": "Old word annotations that no longer match any word in this verse, kept instead of erased"},
                        *extra_fields,
                    ]
                },
            }
        ],
        "stats": {
            "records": total_items,
            "withUrai": has_urai,
            "withEnglish": sum(1 for r in records if r.get("english")),
            "withYazhiUrai": sum(1 for r in records if r.get("yazhi_urai")),
        },
    }


def normalize_poem(poem: dict) -> None:
    poem_id = poem["id"]
    raw_dir = DATA_BASE / poem_id / "raw"

    if not raw_dir.exists():
        print(f"  ⚠ {poem_id}: raw dir missing — run scrape_poem first")
        return

    raw_files = sorted(raw_dir.glob("*.json"))
    if not raw_files:
        print(f"  ⚠ {poem_id}: no raw files found")
        return

    poem_dir = DATA_BASE / poem_id
    norm_dir = poem_dir / "normalized"
    norm_dir.mkdir(parents=True, exist_ok=True)

    records = []
    preserved = 0
    for f in raw_files:
        raw = json.loads(f.read_text(encoding="utf-8"))
        record = normalize_record(raw, poem)
        existing = load_existing(norm_dir, record["id"])
        merged = merge_generated_fields(record, existing)
        if merged.get("english") or merged.get("etymologyMeta"):
            preserved += 1
        records.append(merged)

    # After the merge, so a sign-off carried forward is still visible here: the
    # repair must refuse rather than move a citation a scholar signed off (#180).
    moved = repair_line_ranges(records)
    if moved:
        print(f"  · renumbered section line ranges: {', '.join(moved)}")

    for rec in records:
        out = norm_dir / f"{rec['id']}.json"
        out.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")

    combined = poem_dir / f"{poem_id}.json"
    combined.write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding="utf-8")

    dp = build_datapackage(poem, records)
    dp_path = poem_dir / "datapackage.json"
    dp_path.write_text(json.dumps(dp, ensure_ascii=False, indent=2), encoding="utf-8")

    suffix = f", {preserved} record(s) kept AI-generated content" if preserved else ""
    print(f"  ✓ {poem_id}: {len(records)} records → {combined.name} + datapackage.json{suffix}")


def main_from_cli(args) -> int:
    """Run from an already-parsed argparse Namespace (see cli.py)."""
    if args.poem == "all":
        targets = POEMS
    elif args.poem in POEM_BY_ID:
        targets = [POEM_BY_ID[args.poem]]
    else:
        print(f"Error: Unknown poem '{args.poem}'")
        return 2

    print(f"Normalizing {len(targets)} poem(s)…")
    for poem in targets:
        try:
            normalize_poem(poem)
        except CorpusWriteError as exc:
            # A refusal is an operator-facing stop, not a crash: exit 2 like the
            # scrape writers, so `cli.py normalize` and CI see the same code.
            print(f"\n✗ {poem['id']}: {exc}", file=sys.stderr)
            return 2
    print("Done.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="Normalize all scraped poems to OKF data packages")
    parser.add_argument("--poem", default="all", help="Poem ID or 'all'")
    args = parser.parse_args()
    raise SystemExit(main_from_cli(args))


if __name__ == "__main__":
    main()

"""Corpus tools: load and search the normalized Sangam verse corpus.
"""

import json
import re
from pathlib import Path
from typing import Optional

from ..poem_names import REFERENCE_REFUSED, REFERENCE_RESOLVED, resolve_reference, tamil_work_name

DATA_TEXTS = Path(__file__).resolve().parents[3] / "data" / "texts"

MAX_SEARCH_RESULTS = 10
_TINAI_IDS = {
    "குறிஞ்சி": "kurinji",
    "முல்லை": "mullai",
    "மருதம்": "marutam",
    "நெய்தல்": "neytal",
    "பாலை": "palai",
}
MAX_FIELD_CHARS = 1_200
_TRIMMED_FIELDS = ("id", "poem", "number", "poet", "tinai", "sangamTamil", "urai", "english")


def _load_index() -> dict[str, dict]:
    index: dict[str, dict] = {}
    for normalized_dir in DATA_TEXTS.glob("*/normalized"):
        for verse_file in normalized_dir.glob("*.json"):
            verse = json.loads(verse_file.read_text(encoding="utf-8"))
            verse_id = verse.get("id")
            if verse_id is None:
                continue
            index[verse_id] = verse
    return index


_VERSE_INDEX = _load_index()


# Every normalized record says which part of its work it is in one of three
# ways. ``tools/collection.py`` describes the same three schemes from the
# editorial side (``_NUMBERING_SCHEMES``); tests/test_corpus.py asserts the field
# sets stay in step so the two cannot drift. The order here is *lookup*
# precedence: the record's own verse number, then its section number, then a line
# that falls inside its line range. (The profile lists ``line_range`` before
# ``section`` because it describes boundary verification; a record's own locator
# is its section, which is what a lookup needs.)
_LOCATOR_SCHEMES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("verse", ("number",)),
    ("section", ("sectionNumber",)),
    ("line_range", ("lineStart", "lineEnd")),
)


def _is_locator(value) -> bool:
    """True for a locator integer. ``bool`` is an ``int`` subclass, so exclude it."""
    return isinstance(value, int) and not isinstance(value, bool)


def _records_by_work(index: dict[str, dict]) -> dict[str, list[dict]]:
    """Group an index by work, in a deterministic record order."""
    records_by_work: dict[str, list[dict]] = {}
    for verse_id in sorted(index):
        verse = index[verse_id]
        poem = verse.get("poem")
        if poem:
            records_by_work.setdefault(poem, []).append(verse)
    return records_by_work


def _build_locators(records_by_work: dict[str, list[dict]]):
    """Index every record by the locator its work actually stores.

    Returns ``(by_locator, line_spans, scheme_by_work, conflicts)``:

    * ``by_locator`` — ``{(scheme, poem, n): record}`` for the verse-number and
      section-number schemes;
    * ``line_spans`` — ``{poem: [(lineStart, lineEnd, record), ...]}`` sorted, so
      the record covering a line is found deterministically;
    * ``scheme_by_work`` — the first scheme *every* record of the work carries,
      or ``"none"``. A work is only given a scheme when all its records agree,
      the same rule ``tools/collection.py`` applies;
    * ``conflicts`` — ``{(scheme, poem, n): (record_id, ...)}`` for a locator key
      that more than one record claims, so a clash can never be hidden. The
      first record (records arrive sorted by id) keeps the key, which keeps a
      lookup deterministic, but the key is listed here instead of being dropped
      by ``setdefault``. A line span that starts before the previous one ends is
      reported the same way, keyed by the first line both spans claim.

    Pure over its argument: the tests feed it a controlled duplicate to prove the
    count guards fail when one is introduced, without touching the corpus.
    """
    claims: dict[tuple[str, str, int], list[dict]] = {}
    line_spans: dict[str, list[tuple[int, int, dict]]] = {}
    scheme_by_work: dict[str, str] = {}
    for poem in sorted(records_by_work):
        records = records_by_work[poem]
        scheme = "none"
        for candidate, fields in _LOCATOR_SCHEMES:
            if all(all(_is_locator(record.get(field)) for field in fields) for record in records):
                scheme = candidate
                break
        scheme_by_work[poem] = scheme
        for record in records:
            for name, field in (("verse", "number"), ("section", "sectionNumber")):
                value = record.get(field)
                if _is_locator(value):
                    claims.setdefault((name, poem, value), []).append(record)
            start, end = record.get("lineStart"), record.get("lineEnd")
            if _is_locator(start) and _is_locator(end):
                line_spans.setdefault(poem, []).append((start, end, record))

    by_locator = {key: records[0] for key, records in claims.items()}
    conflicts: dict[tuple[str, str, int], tuple[str, ...]] = {
        key: tuple(sorted(str(record.get("id")) for record in records))
        for key, records in claims.items()
        if len(records) > 1
    }
    for poem, spans in line_spans.items():
        spans.sort(key=lambda span: (span[0], span[1], span[2].get("id") or ""))
        for previous, current in zip(spans, spans[1:]):
            if current[0] <= previous[1]:  # overlapping spans claim the same line
                shared = current[0]
                conflicts[("line_range", poem, shared)] = tuple(
                    sorted(
                        str(span[2].get("id")) for span in (previous, current)
                    )
                )
    return by_locator, line_spans, scheme_by_work, conflicts


_BY_LOCATOR, _LINE_SPANS, _SCHEME_BY_WORK, _LOCATOR_CONFLICTS = _build_locators(
    _records_by_work(_VERSE_INDEX)
)


def numbering_scheme(poem: str) -> str:
    """How a work locates its records: ``verse``, ``section``, ``line_range`` or ``none``."""
    return _SCHEME_BY_WORK.get(poem, "none")


def _record_for_line(poem: str, line: int) -> Optional[dict]:
    """The record whose ``lineStart``..``lineEnd`` span contains ``line``, if any."""
    for start, end, record in _LINE_SPANS.get(poem, ()):
        if start <= line <= end:
            return record
        if start > line:
            break
    return None


def get_verse_by_number(poem: str, number: int, scheme: Optional[str] = None) -> dict:
    """Return the record for a work and a verse/section/line number, or an error dict.

    ``number`` is resolved against what the work actually stores, in this order:

    * its verse number (``number``), for the 26 numbered works;
    * its section number (``sectionNumber``), for the 13 line/section-numbered
      works — the section is that record's canonical locator;
    * a line inside the record's ``lineStart``..``lineEnd`` span, so a line
      reference past the last section ("மதுரைக்காஞ்சி 100") still lands on the
      record that contains it.

    Pass ``scheme`` to force one reading (``"verse"``, ``"section"`` or
    ``"line_range"``); the default tries them in order. An explicit line
    reference ("முல்லைப்பாட்டு 5-ஆம் வரி", "Kurinjipattu line 5") arrives as
    ``scheme="line_range"`` from ``poem_names.resolve_reference``, so section
    precedence can never answer it with a different record; such a reference is
    only resolved when the work stores line ranges, and otherwise errors instead
    of landing on a section.

    Use this instead of building ``f"{poem}_{number}"``: nine works drop the
    hyphen in their ids (``innanarpathu_005`` for ``inna-narpathu``) and thirteen
    store no verse number at all, so the stored id and the number are not the
    same string. The returned record is the corpus record itself, so
    ``record["id"]`` is the real, existing identifier.
    """
    try:
        number = int(number)
    except (TypeError, ValueError):
        return {"error": f"பாடல் எண் தவறானது: {number!r}"}
    for name in ("verse", "section", "line_range") if scheme is None else (scheme,):
        if name == "line_range":
            verse = _record_for_line(poem, number)
        else:
            verse = _BY_LOCATOR.get((name, poem, number))
        if verse is not None:
            return verse
    return {"error": f"பாடலைக் கண்டுபிடிக்க முடியவில்லை: {poem!r} {number}"}


def _excerpt(text: str, query: str) -> str:
    """Whole lines of ``text`` around the first match, up to MAX_FIELD_CHARS."""
    found = text.lower().find(query.lower()) if query else -1
    start = 0
    if found > MAX_FIELD_CHARS // 2:
        start = text.rfind("\n", 0, found - MAX_FIELD_CHARS // 4) + 1
        if found - start > MAX_FIELD_CHARS // 2:
            start = found - MAX_FIELD_CHARS // 4  # one very long line
    end = start + MAX_FIELD_CHARS
    if end < len(text):
        line_end = text.rfind("\n", start, end)
        end = line_end if line_end > max(found, start) else end
    return text[start:end]


def _trim(verse: dict, query: str = "") -> dict:
    """Search-result view of a verse. Long texts are cut and marked.

    Some records hold a whole canto (up to 455,000 characters); ``get_verse``
    still returns the full text.
    """
    trimmed = {field: verse.get(field) for field in _TRIMMED_FIELDS}
    # Given only "ainkurunooru", the model called it அகநானூறு.
    trimmed["poem_ta"] = tamil_work_name(verse.get("poem"))
    for field in ("sangamTamil", "urai", "english"):
        text = trimmed[field]
        if isinstance(text, str) and len(text) > MAX_FIELD_CHARS:
            trimmed[field] = _excerpt(text, query)
            trimmed["truncated"] = True
    return trimmed


_STORED_ID_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]*_\d{1,4}")


def _stored_id_verses(text: str) -> list[dict]:
    """The distinct corpus records whose stored ids appear in ``text``.

    A stored id is an exact reference, so it is looked up verbatim instead of
    being resolved as a work spelling: nine works drop the hyphen in their ids
    ("innanarpathu_005" belongs to "inna-narpathu"), and reading that prefix as
    a work name finds nothing. Only a token that is a real record in the index
    counts, so this can never point at a fabricated id.
    """
    found: dict[str, dict] = {}
    for run in _STORED_ID_RE.findall(text or ""):
        verse = _VERSE_INDEX.get(run.lower())
        if verse is not None:
            found[verse["id"]] = verse
    return list(found.values())


def _verse_for_stored_id(text: str) -> Optional[dict]:
    """The one record a stored verse id in ``text`` names, or ``None``.

    ``None`` covers both "no id" and "more than one id", because two ids name
    two verses and choosing one of them is the one-sided hint the tri-state
    refusal exists to prevent.
    """
    verses = _stored_id_verses(text)
    return verses[0] if len(verses) == 1 else None


def get_verse(verse_id: str) -> dict:
    """சங்கப் பாடல் அடையாளத்தைக் (e.g. 'kurunthokai_100' அல்லது 'kurunthokai_40') கொண்டு முழுப் பாடலையும் தரவுத்தளத்திலிருந்து பெற்றுத் தரும் கருவி.
    """
    clean_id = verse_id.strip().lower()
    verse = _VERSE_INDEX.get(clean_id)
    if verse is None and "_" in clean_id:
        parts = clean_id.split("_")
        poem, num_str = parts[0], parts[1]
        if num_str.isdigit():
            num = int(num_str)
            for candidate in [
                f"{poem}_{num:03d}",
                f"{poem}_{num:02d}",
                f"{poem}_{num:04d}",
                f"{poem}_{num}",
            ]:
                if candidate in _VERSE_INDEX:
                    return _VERSE_INDEX[candidate]

    if verse is None:
        return {"error": f"பாடலைக் கண்டுபிடிக்க முடியவில்லை: {verse_id!r}"}
    return verse


# Tool signatures use Optional[...] rather than `str | None`: google-adk 1.18's
# function-declaration parser rejects PEP 604 unions, which failed every agent
# run before the model was even called (see tests/test_tool_declarations.py).
def search_verses(
    query: str,
    tinai: Optional[str] = None,
    poem: Optional[str] = None,
    limit: int = 10,
) -> list[dict]:
    """தமிழ் மூலப் பாடல், உரை அல்லது பொருண்மை அடிப்படையில் சங்கப் பாடல்களைத் தேடும் கருவி.

    A query that names a poem and number ("புறநானூறு 1", "Kurunthokai 100",
    "மதுரைக்காஞ்சி 5") — or that *is* a stored verse id ("purananooru_001",
    "innanarpathu_005") — returns that record first with
    ``exact_match: True`` — the stored id, resolved by verse number, section
    number or line, never a reconstructed string — and substring matches follow
    with ``exact_match: False``. If the named locator does not exist, or the
    ``poem``/``tinai`` filter conflicts with it, the result is empty rather than
    a different poem. An empty ``poem``/``tinai`` string means "no filter".

    An explicit line reference ("முல்லைப்பாட்டு 5-ஆம் வரி", "Maduraikanchi 5th
    line", "Kurinjipattu line 5") is read as a *line*, never as the section that
    carries the same number, and is only answered when the work stores line
    ranges; otherwise the result is empty. There is no scoped substring fallback
    here (unlike ``retrieve_passages``): an unplaceable locator returns nothing.

    ``limit <= 0`` returns nothing: ask for a positive limit. A larger limit is
    cut to ``MAX_SEARCH_RESULTS``: 50 results are ~630,000 characters, more than
    a 128K-token context window holds.

    The exact-match policy is the same one ``retrieve_passages`` applies, with a
    deliberately different fallback: this tool answers an unplaceable locator
    with nothing, that one keeps the ask inside the named work using BM25. Both
    are documented at their call site rather than shared, because collapsing
    them would silently change one tool's recall.
    """
    limit = min(int(limit), MAX_SEARCH_RESULTS)
    if limit <= 0:
        return []
    poem = poem or None
    tinai = _TINAI_IDS.get((tinai or "").strip(), tinai) or None
    query_lower = query.lower()
    results = []
    exact_verse = None
    resolution = resolve_reference(query)
    if resolution.state == REFERENCE_RESOLVED:
        reference = resolution.reference
        if poem and poem != reference.work_id:
            return []
        exact_verse = get_verse_by_number(
            reference.work_id, reference.number, reference.scheme
        )
        if "error" in exact_verse:
            return []
        if tinai and exact_verse.get("tinai") != tinai:
            return []
        if [v for v in _stored_id_verses(query) if v["id"] != exact_verse["id"]]:
            # A stored id for a *different* verse elsewhere in the query names a
            # second verse, so this is a two-verse question: no exact match.
            exact_verse = None
        else:
            results.append({**_trim(exact_verse), "exact_match": True})
    elif resolution.state != REFERENCE_REFUSED:
        # No "<work> <number>" reference, so the query may still *be* a stored
        # id ("innanarpathu_005"). A refusal is left alone: the text names more
        # than one verse, so picking one would be the one-sided hint the
        # tri-state refusal exists to prevent.
        stored = _verse_for_stored_id(query)
        if stored is not None:
            if poem and poem != stored.get("poem"):
                return []
            if tinai and stored.get("tinai") != tinai:
                return []
            exact_verse = stored
            results.append({**_trim(stored), "exact_match": True})
    for verse in _VERSE_INDEX.values():
        # The limit is an invariant of the result list, not something to check
        # after appending: an exact match is already in ``results``, so a
        # post-append check could return ``limit + 1``.
        if len(results) >= limit:
            break
        if exact_verse is not None and verse.get("id") == exact_verse.get("id"):
            continue
        if tinai and verse.get("tinai") != tinai:
            continue
        if poem and verse.get("poem") != poem:
            continue
        haystack = " ".join(
            str(verse.get(field, "") or "")
            for field in ("sangamTamil", "urai", "english")
        )
        cultural_notes = verse.get("culturalNotes") or []
        haystack += " " + " ".join(str(note) for note in cultural_notes)
        if query_lower in haystack.lower():
            results.append({**_trim(verse, query_lower), "exact_match": False})
    return results


def corpus_stats() -> dict:
    """Return lightweight corpus counts for health checks and capability discovery.

    Reads only already-loaded state plus the normalized directory names, so a
    readiness probe stays cheap even on a cold Cloud Run instance.
    """
    poem_ids = sorted(
        normalized_dir.parent.name
        for normalized_dir in DATA_TEXTS.glob("*/normalized")
    )
    return {"verses": len(_VERSE_INDEX), "poems": len(poem_ids), "poem_ids": poem_ids}


def list_poems() -> list[dict]:
    """சங்க இலக்கியத் தொகுப்புகளின் பட்டியல் மற்றும் பாடல் எண்ணிக்கையைப் பெற்றுத் தரும் கருவி.
    """
    poems = []
    for normalized_dir in sorted(DATA_TEXTS.glob("*/normalized")):
        poem_id = normalized_dir.parent.name
        verse_count = sum(1 for _ in normalized_dir.glob("*.json"))
        poems.append({"poem": poem_id, "verseCount": verse_count})
    return poems

"""Guards poet-name canonicalisation.

The corpus was scraped from several sources, so the same poet appeared under
different spacing and with trailing punctuation. `normalizer/canonicalize_poets.py`
collapses those variants using the tamil.wiki poet list
(`data/library/tamilwiki-poets.json`) as the spelling authority, and writes
`data/library/poet-aliases.json`. Without a gate, one careless edit to a scraped
file resurrects a duplicate `Poet -` note and splits the graph node.

These tests are pure local checks: no network, no writes.
"""

import json
from collections import Counter, defaultdict

import pytest

from normalizer import validate_corpus as vc
from normalizer.poet_alias import ALIASES_PATH, canonical_poet, clean_poet, name_key


@pytest.fixture(scope="module")
def corpus_poets() -> Counter:
    counts: Counter = Counter()
    for path in sorted((vc.REPO_ROOT / "data" / "texts").glob("*/*.json")):
        if "raw" in path.parts:
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            continue
        for record in data:
            poet = record.get("poet")
            if poet:
                counts[poet] += 1
    return counts


@pytest.fixture(scope="module")
def aliases() -> dict[str, str]:
    assert ALIASES_PATH.exists(), "run: python -m normalizer.canonicalize_poets --write"
    return json.loads(ALIASES_PATH.read_text(encoding="utf-8"))["aliases"]


def test_no_two_spellings_of_the_same_poet(corpus_poets):
    groups = defaultdict(list)
    for spelling in corpus_poets:
        groups[name_key(spelling)].append(spelling)
    duplicates = {key: found for key, found in groups.items() if len(found) > 1}
    assert not duplicates, f"duplicate poet spellings: {duplicates}"


def test_poet_strings_carry_no_scrape_artefacts(corpus_poets):
    for spelling in corpus_poets:
        assert spelling == clean_poet(spelling), f"{spelling!r} is not a clean name"


def test_alias_targets_are_not_themselves_aliased(aliases):
    for raw, canonical in aliases.items():
        assert raw != canonical
        assert canonical not in aliases, f"alias chain: {raw!r} → {canonical!r} → …"


def test_alias_targets_exist_in_the_corpus(corpus_poets, aliases):
    for canonical in set(aliases.values()):
        assert canonical in corpus_poets, f"alias target {canonical!r} is not in the corpus"


def test_canonical_poet_resolves_aliases_and_artefacts(aliases):
    if aliases:
        raw, canonical = next(iter(aliases.items()))
        assert canonical_poet(raw) == canonical
    # trailing punctuation and tabs are scrape noise, not part of a name
    assert canonical_poet("கபிலர்.") == "கபிலர்"
    assert canonical_poet("கபிலர்\t") == "கபிலர்"


def test_anonymous_markers_are_not_poets():
    for marker in ("அறியப்படவில்லை", "பெயர் தெரியவில்லை", "unknown", ""):
        assert canonical_poet(marker) is None


def test_authority_index_is_names_only():
    path = vc.REPO_ROOT / "data" / "library" / "tamilwiki-poets.json"
    if not path.exists():
        pytest.skip("authority index not committed")
    doc = json.loads(path.read_text(encoding="utf-8"))
    assert doc["source"].startswith("https://tamil.wiki")
    assert "CC BY-SA 4.0" in doc["source"]
    for entry in doc["poets"]:
        assert set(entry) == {"ta", "roles", "bytes", "url"}, "authority must not carry article text"


# --------------------------------------------------------------------------- #
# `canonicalize_poets --write` must not churn the table it did not change (#180)
# --------------------------------------------------------------------------- #


def _write_corpus(texts, poets):
    work = texts / "mullaippattu"
    work.mkdir(parents=True, exist_ok=True)
    records = [
        {"id": f"mullaippattu_{i:02d}", "poem": "mullaippattu", "poet": poet}
        for i, poet in enumerate(poets, start=1)
    ]
    (work / "mullaippattu.json").write_text(
        json.dumps(records, ensure_ascii=False), encoding="utf-8"
    )
    return records


@pytest.fixture
def canon(tmp_path, monkeypatch):
    """A tiny corpus and a tmp alias table, so --write never touches real data."""
    from normalizer import canonicalize_poets

    texts = tmp_path / "texts"
    texts.mkdir()
    aliases = tmp_path / "poet-aliases.json"
    monkeypatch.setattr(canonicalize_poets, "TEXTS", texts)
    monkeypatch.setattr(canonicalize_poets, "ALIASES_PATH", aliases)
    monkeypatch.setattr(canonicalize_poets, "load_authority", lambda: {})
    return canonicalize_poets, texts, aliases


def test_second_write_leaves_the_alias_table_byte_identical(canon):
    canonicalize_poets, texts, aliases = canon
    # Two spellings of one poet, so the first run has a real alias to write.
    _write_corpus(texts, ["கபிலர்", "கபிலர்", "கபில ர்"])

    assert canonicalize_poets.main(["--write"]) == 0
    first = aliases.read_bytes()

    assert canonicalize_poets.main(["--write"]) == 0

    assert aliases.read_bytes() == first


def test_a_no_op_run_does_not_bump_the_updated_date(canon):
    canonicalize_poets, texts, aliases = canon
    _write_corpus(texts, ["கபிலர்"])

    canonicalize_poets.main(["--write"])
    first = json.loads(aliases.read_text(encoding="utf-8"))

    # Pretend the table was written last year, then run again with nothing to do.
    first["updated"] = "2020-01-01"
    aliases.write_text(json.dumps(first, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    canonicalize_poets.main(["--write"])

    assert json.loads(aliases.read_text(encoding="utf-8"))["updated"] == "2020-01-01"


def test_a_real_alias_change_still_writes(canon):
    canonicalize_poets, texts, aliases = canon
    _write_corpus(texts, ["கபிலர்"])
    canonicalize_poets.main(["--write"])
    first = aliases.read_bytes()

    # A new spelling appears in a later scrape; the table must pick it up.
    _write_corpus(texts, ["கபிலர்", "கபில ர்"])
    canonicalize_poets.main(["--write"])

    assert aliases.read_bytes() != first
    table = json.loads(aliases.read_text(encoding="utf-8"))["aliases"]
    assert table.get("கபில ர்") == "கபிலர்"


def test_a_no_op_alias_write_still_hints_when_poets_were_rewritten(canon, capsys):
    """The early return must not hide that `poet` fields moved on disk.

    A placeholder colophon rewritten to `poet: null` changes the corpus without
    changing the alias map, so the alias file is (correctly) left alone — but
    build_graph/export_obsidian are now stale and the operator has to be told.
    """
    canonicalize_poets, texts, aliases = canon
    aliases.write_text(
        json.dumps(
            {
                "schemaVersion": 1,
                "description": "d",
                "generatedBy": "g",
                "updated": "2020-01-01",
                "stats": {},
                "aliases": {},
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    _write_corpus(texts, ["ஆசிரியர் அறியப்படவில்லை."])

    assert canonicalize_poets.main(["--write"]) == 0

    out = capsys.readouterr().out
    assert "aliases unchanged" in out
    assert "Now rebuild derived data" in out
    # The table itself did not move, so its timestamp must not either.
    assert json.loads(aliases.read_text(encoding="utf-8"))["updated"] == "2020-01-01"

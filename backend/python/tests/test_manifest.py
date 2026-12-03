"""Tests for pipeline/manifest.py — the corpus fingerprint and its regression guard.

Pure local: a synthetic corpus under tmp_path, no real data written, no network.
Run from backend/python/:

    pytest tests/test_manifest.py
"""

import hashlib
import json
from pathlib import Path

import pytest

from pipeline import manifest as m


def write_poem(texts, poem, poets):
    poem_dir = texts / poem
    poem_dir.mkdir(parents=True, exist_ok=True)
    records = [
        {
            "id": f"{poem}_{i:03d}",
            "poem": poem,
            "number": i,
            "poet": poet,
            "sangamTamil": "தமிழ் வரி",
            "source": "sangathamizh.com",
            "verified": False,
            "lines": [],
        }
        for i, poet in enumerate(poets, start=1)
    ]
    path = poem_dir / f"{poem}.json"
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    return path


@pytest.fixture
def corpus(tmp_path):
    """Two poems, four verses, two known poets plus one anonymous attribution."""
    texts = tmp_path / "texts"
    knowledge = tmp_path / "knowledge"
    knowledge.mkdir()
    write_poem(texts, "natrinai", ["கபிலர்", "பெயர் தெரியவில்லை", "ஔவையார்"])
    write_poem(texts, "kurunthokai", ["கபிலர்"])
    (knowledge / "graph.json").write_text(
        json.dumps({"meta": {"nodes": 12, "edges": 34}, "nodes": [], "edges": []}),
        encoding="utf-8",
    )
    (knowledge / "conventions.json").write_text(
        json.dumps({"curated": True}, ensure_ascii=False), encoding="utf-8"
    )
    return {"texts": texts, "knowledge": knowledge, "root": tmp_path}


def manifest_for(corpus):
    return m.build_manifest(corpus["texts"], corpus["knowledge"])


# --------------------------------------------------------------------------- #
# build_manifest
# --------------------------------------------------------------------------- #


def test_manifest_records_counts_hashes_and_graph_size(corpus):
    result = manifest_for(corpus)

    assert result["versesPerPoem"] == {"kurunthokai": 1, "natrinai": 3}
    assert result["totalVerses"] == 4
    assert result["poets"] == 2  # anonymous attribution is not a known poet
    assert result["graph"] == {"nodes": 12, "edges": 34}

    conventions = corpus["knowledge"] / "conventions.json"
    assert result["conventionsSha256"] == hashlib.sha256(conventions.read_bytes()).hexdigest()

    for poem in ("natrinai", "kurunthokai"):
        path = corpus["texts"] / poem / f"{poem}.json"
        assert result["normalizedFiles"][poem] == hashlib.sha256(path.read_bytes()).hexdigest()


def test_manifest_records_missing_conventions_as_null(corpus):
    (corpus["knowledge"] / "conventions.json").unlink()
    assert manifest_for(corpus)["conventionsSha256"] is None


def test_write_manifest_is_atomic_and_leaves_no_tmp(corpus, tmp_path):
    out = tmp_path / "manifest.json"
    m.write_manifest(manifest_for(corpus), out)

    assert json.loads(out.read_text(encoding="utf-8"))["totalVerses"] == 4
    assert not (tmp_path / "manifest.json.tmp").exists()
    assert sorted(p.name for p in tmp_path.iterdir() if p.name.startswith("manifest")) == [
        "manifest.json"
    ]


def test_relative_out_resolves_from_the_repo_root(tmp_path):
    # The module is run from backend/python/, so a bare --out must not land in
    # backend/python/data/ (which does not exist).
    assert m._resolve_out(Path("data/pipeline/manifest.json")) == (
        m.REPO_ROOT / "data" / "pipeline" / "manifest.json"
    )
    assert m._resolve_out(tmp_path / "m.json") == tmp_path / "m.json"


# --------------------------------------------------------------------------- #
# compare_manifests — the clean case and every failure the guard must catch
# --------------------------------------------------------------------------- #


def test_compare_clean_pass(corpus):
    assert m.compare_manifests(manifest_for(corpus), manifest_for(corpus)) == []


def test_compare_allows_growth(corpus):
    before = manifest_for(corpus)

    write_poem(
        corpus["texts"],
        "natrinai",
        ["கபிலர்", "பெயர் தெரியவில்லை", "ஔவையார்", "கபிலர்", "ஔவையார்"],
    )
    write_poem(corpus["texts"], "ainkurunooru", ["கபிலர்"])
    (corpus["knowledge"] / "graph.json").write_text(
        json.dumps({"meta": {"nodes": 20, "edges": 40}}), encoding="utf-8"
    )
    after = manifest_for(corpus)

    assert after["totalVerses"] > before["totalVerses"]
    assert m.compare_manifests(before, after) == []


def test_compare_flags_a_poem_losing_verses(corpus):
    before = manifest_for(corpus)
    write_poem(corpus["texts"], "natrinai", ["கபிலர்"])  # 3 -> 1
    problems = m.compare_manifests(before, manifest_for(corpus))

    assert any("natrinai" in p and "3 -> 1" in p for p in problems)


def test_compare_flags_a_poem_disappearing(corpus):
    before = manifest_for(corpus)
    (corpus["texts"] / "kurunthokai" / "kurunthokai.json").unlink()
    problems = m.compare_manifests(before, manifest_for(corpus))

    assert any("kurunthokai" in p and "disappeared" in p for p in problems)


def test_compare_flags_total_verses_dropping(corpus):
    before = manifest_for(corpus)
    after = json.loads(json.dumps(before))
    after["versesPerPoem"] = {"kurunthokai": 1, "natrinai": 3}
    after["totalVerses"] = 3

    problems = m.compare_manifests(before, after)
    assert any("total verses" in p and "4 -> 3" in p for p in problems)


def test_compare_flags_poet_count_dropping(corpus):
    before = manifest_for(corpus)
    after = json.loads(json.dumps(before))
    after["poets"] = 1

    problems = m.compare_manifests(before, after)
    assert any("poets: 2 -> 1" in p for p in problems)


def test_compare_flags_graph_nodes_dropping(corpus):
    before = manifest_for(corpus)
    after = json.loads(json.dumps(before))
    after["graph"] = {"nodes": 11, "edges": 34}

    problems = m.compare_manifests(before, after)
    assert any("graph nodes: 12 -> 11" in p for p in problems)


def test_compare_flags_graph_edges_dropping(corpus):
    before = manifest_for(corpus)
    after = json.loads(json.dumps(before))
    after["graph"] = {"nodes": 12, "edges": 33}

    problems = m.compare_manifests(before, after)
    assert any("graph edges: 34 -> 33" in p for p in problems)


def test_compare_flags_conventions_hash_changing(corpus, tmp_path):
    before = manifest_for(corpus)
    out = tmp_path / "conventions-edited.json"
    (corpus["knowledge"] / "conventions.json").write_text(
        json.dumps({"curated": "edited"}), encoding="utf-8"
    )
    after = manifest_for(corpus)

    problems = m.compare_manifests(before, after)
    assert any("conventionsSha256 changed" in p for p in problems)
    assert not out.exists()


def test_compare_flags_conventions_vanishing(corpus):
    before = manifest_for(corpus)
    (corpus["knowledge"] / "conventions.json").unlink()

    problems = m.compare_manifests(before, manifest_for(corpus))
    assert any("conventionsSha256 changed" in p and "(missing)" in p for p in problems)


# --------------------------------------------------------------------------- #
# Per-poem content changes are warnings, not failures — unless verses are lost
# --------------------------------------------------------------------------- #


def test_content_change_with_same_verse_count_is_a_warning_not_a_failure(corpus, tmp_path, capsys):
    before = manifest_for(corpus)

    # Same three verses in natrinai, one verse text edited.
    path = corpus["texts"] / "natrinai" / "natrinai.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    records[0]["sangamTamil"] = "திருத்திய வரி"
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")

    after = manifest_for(corpus)
    assert m.compare_manifests(before, after) == []
    warnings = m.manifest_warnings(before, after)
    assert len(warnings) == 1
    assert "natrinai" in warnings[0] and "3 -> 3" in warnings[0]

    before_path = tmp_path / "before.json"
    after_path = tmp_path / "after.json"
    m.write_manifest(before, before_path)
    m.write_manifest(after, after_path)

    assert m.main(["--compare", str(before_path), str(after_path)]) == 0
    out = capsys.readouterr().out
    assert "WARNING: poem 'natrinai' content changed" in out
    assert "OK: no regression" in out


def test_content_change_with_growing_verse_count_is_a_warning(corpus):
    before = manifest_for(corpus)
    write_poem(
        corpus["texts"],
        "natrinai",
        ["கபிலர்", "பெயர் தெரியவில்லை", "ஔவையார்", "கபிலர்"],
    )

    after = manifest_for(corpus)
    assert m.compare_manifests(before, after) == []
    assert any("3 -> 4" in w for w in m.manifest_warnings(before, after))


def test_content_change_with_lost_verses_is_a_failure_not_a_warning(corpus):
    before = manifest_for(corpus)
    write_poem(corpus["texts"], "natrinai", ["கபிலர்", "ஔவையார்"])

    after = manifest_for(corpus)
    assert m.compare_manifests(before, after)
    assert m.manifest_warnings(before, after) == []


def test_unchanged_content_produces_no_warnings(corpus):
    assert m.manifest_warnings(manifest_for(corpus), manifest_for(corpus)) == []


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #


def test_cli_writes_manifest(corpus, tmp_path, capsys):
    out = tmp_path / "out" / "manifest.json"
    code = m.main(["--out", str(out), "--texts", str(corpus["texts"]),
                   "--knowledge", str(corpus["knowledge"])])

    assert code == 0
    assert out.exists()
    assert "4 verses" in capsys.readouterr().out


def test_cli_compare_clean_exits_zero(corpus, tmp_path, capsys):
    path = tmp_path / "manifest.json"
    m.write_manifest(manifest_for(corpus), path)

    assert m.main(["--compare", str(path), str(path)]) == 0
    assert "OK: no regression" in capsys.readouterr().out


def test_cli_compare_regression_exits_nonzero_with_message(corpus, tmp_path, capsys):
    before_path = tmp_path / "before.json"
    after_path = tmp_path / "after.json"
    m.write_manifest(manifest_for(corpus), before_path)
    write_poem(corpus["texts"], "natrinai", ["கபிலர்"])
    m.write_manifest(manifest_for(corpus), after_path)

    code = m.main(["--compare", str(before_path), str(after_path)])
    out = capsys.readouterr().out

    assert code == 1
    assert "REGRESSION" in out
    assert "natrinai" in out and "3 -> 1" in out


def test_cli_compare_missing_file_exits_two(tmp_path, capsys):
    code = m.main(["--compare", str(tmp_path / "nope.json"), str(tmp_path / "nope2.json")])

    assert code == 2
    assert "error:" in capsys.readouterr().err


def test_cli_compare_rejects_non_manifest_json(tmp_path, capsys):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"unrelated": True}), encoding="utf-8")

    assert m.main(["--compare", str(bad), str(bad)]) == 2
    assert "not a corpus manifest" in capsys.readouterr().err

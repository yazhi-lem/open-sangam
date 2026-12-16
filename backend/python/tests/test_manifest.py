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


def test_manifest_records_the_poet_alias_hash(corpus, tmp_path, monkeypatch):
    # `poets` is derived from this curated table, so the fingerprint has to cover
    # it — otherwise a canonicalize_poets merge looks like lost attribution.
    aliases = tmp_path / "poet-aliases.json"
    aliases.write_text(json.dumps({"aliases": {"a": "b"}}), encoding="utf-8")
    monkeypatch.setattr(m, "ALIASES_PATH", aliases)
    assert manifest_for(corpus)["poetAliasesSha256"] == hashlib.sha256(
        aliases.read_bytes()
    ).hexdigest()

    aliases.unlink()
    assert manifest_for(corpus)["poetAliasesSha256"] is None


def test_manifest_records_poet_coverage_per_poem(corpus):
    # #175: `poets` is a distinct-name count, so losing a name that exists in
    # another work leaves it unchanged. Coverage is per poem, like verses and
    # scholar sign-offs, and anonymous markers are not attribution.
    result = manifest_for(corpus)

    assert result["poetCoveragePerPoem"]["natrinai"] == {"withPoet": 2, "records": 3}
    assert result["poetCoveragePerPoem"]["kurunthokai"] == {"withPoet": 1, "records": 1}


def test_write_manifest_is_atomic_and_leaves_no_tmp(corpus, tmp_path):
    out = tmp_path / "manifest.json"
    m.write_manifest(manifest_for(corpus), out)

    assert json.loads(out.read_text(encoding="utf-8"))["totalVerses"] == 4
    assert not (tmp_path / "manifest.json.tmp").exists()
    assert sorted(p.name for p in tmp_path.iterdir() if p.name.startswith("manifest")) == [
        "manifest.json"
    ]


def test_relative_paths_resolve_from_the_repo_root(tmp_path):
    # The module is run from backend/python/, so a bare --texts data/texts must
    # not resolve to backend/python/data/texts (which does not exist and used to
    # produce a plausible-looking empty baseline). Same rule for --compare: the
    # CI step in #173 passes repo-relative manifest paths.
    for argument in ("data/pipeline/manifest.json", "data/texts", "data/knowledge"):
        assert m._resolve_path(Path(argument)) == m.REPO_ROOT / argument
    assert m._resolve_path(tmp_path / "m.json") == tmp_path / "m.json"


def test_cli_compare_resolves_relative_paths_from_the_repo_root(monkeypatch, capsys):
    # Run from backend/python/ — where the module has to live — and compare two
    # repo-relative paths. Before _resolve_path() covered --compare, these
    # resolved to backend/python/data/pipeline/... and the guard exited 2, which
    # is exactly what the CI step would have tripped on.
    monkeypatch.chdir(m.REPO_ROOT / "backend" / "python")
    assert not (Path.cwd() / "data" / "pipeline" / "manifest.json").exists()

    code = m.main(["--compare", "data/pipeline/manifest.json", "data/pipeline/manifest.json"])

    assert code == 0
    assert "OK: no regression" in capsys.readouterr().out


def test_hash_is_independent_of_line_endings(tmp_path):
    # Git hands the same blob to a CRLF checkout and an LF one; the fingerprint
    # must describe the text, not the platform.
    lf = tmp_path / "lf.json"
    crlf = tmp_path / "crlf.json"
    lf.write_bytes(b'{\n "ta": "\xe0\xae\xa4\xe0\xae\xae\xe0\xae\xbf\xe0\xae\xb4\xe0\xaf\x8d",\n "n": 1\n}\n')
    crlf.write_bytes(lf.read_bytes().replace(b"\n", b"\r\n"))

    assert m.sha256_file(lf) == m.sha256_file(crlf)
    assert m.sha256_file(tmp_path / "missing.json") is None


def test_hash_survives_a_crlf_split_across_chunks(tmp_path):
    # sha256_file() streams 1 MiB at a time, so the payload has to be larger than
    # that for the boundary to happen at all. Put one CRLF pair exactly across it:
    # CR is the last byte of chunk 1 and LF the first byte of chunk 2. The carry
    # has to hold the CR back so the pair folds once — not zero times (a stray CR
    # in the digest) and not twice.
    boundary = 1024 * 1024
    head, tail = b"a" * (boundary - 1), b"b" * 5000
    path = tmp_path / "big.json"
    path.write_bytes(head + b"\r\n" + tail)

    assert path.stat().st_size > boundary  # the split is real, not theoretical
    assert m.sha256_file(path) == hashlib.sha256(head + b"\n" + tail).hexdigest()


def test_hash_keeps_a_lone_trailing_cr(tmp_path):
    # Only CRLF pairs fold. A bare CR at end of file is data and must survive,
    # including when it is the last byte of the final chunk.
    path = tmp_path / "lone-cr.json"
    path.write_bytes(b'{"ta": "\xe0\xae\xa4"}\r')

    assert m.sha256_file(path) == hashlib.sha256(b'{"ta": "\xe0\xae\xa4"}\r').hexdigest()


# --------------------------------------------------------------------------- #
# The committed baseline must reproduce on any checkout
# --------------------------------------------------------------------------- #


def test_committed_baseline_matches_the_tree():
    """data/pipeline/manifest.json must equal a fresh build of this checkout.

    This is the guard on the guard: it fails if the baseline was generated from a
    checkout with different line endings, or if the corpus moved without the
    baseline being refreshed.
    """
    baseline = json.loads(m.DEFAULT_OUT.read_text(encoding="utf-8"))
    fresh = m.build_manifest()

    assert m.compare_manifests(baseline, fresh) == []
    assert m.manifest_warnings(baseline, fresh) == []
    assert baseline == fresh
    # The guard on the guard: the committed baseline must actually carry the
    # per-poem coverage map, or the #175 regression stays invisible to --compare.
    assert baseline["poetCoveragePerPoem"]
    # Same for the annotation counts (#176).
    assert baseline["annotationsPerPoem"]


def test_ci_runs_the_guard_against_the_committed_baseline():
    """#173: a guard CI never runs is a guard that does not hold.

    `corpus-and-python` must generate a manifest of the checkout and compare it
    with `data/pipeline/manifest.json`; removing either step would let a
    data-shrinking PR merge green again. The job runs from `backend/python`,
    which is why the compare operand is the repo-root-relative path the module
    resolves from the repo root.
    """
    workflow = m.REPO_ROOT / ".github" / "workflows" / "ci.yml"
    text = workflow.read_text(encoding="utf-8")
    assert "python -m pipeline.manifest --out /tmp/manifest-after.json" in text
    assert (
        "python -m pipeline.manifest --compare data/pipeline/manifest.json"
        " /tmp/manifest-after.json"
    ) in text


def test_poet_coverage_covers_exactly_the_poems_that_exist(corpus):
    # A poem missing from the coverage map is invisible to the #175 guard, so
    # the map's key set has to track versesPerPoem exactly — in a build from a
    # corpus, and in the committed baseline that --compare reads.
    built = manifest_for(corpus)
    assert set(built["poetCoveragePerPoem"]) == set(built["versesPerPoem"])

    baseline = json.loads(m.DEFAULT_OUT.read_text(encoding="utf-8"))
    assert set(baseline["poetCoveragePerPoem"]) == set(baseline["versesPerPoem"])


def test_write_manifest_leaves_no_temp_file_when_the_replace_fails(corpus, tmp_path, monkeypatch):
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    out = out_dir / "manifest.json"
    out.write_text('{"old": true}', encoding="utf-8")

    def boom(src, dst):
        raise OSError("disk full")

    monkeypatch.setattr(m.os, "replace", boom)
    with pytest.raises(OSError):
        m.write_manifest(manifest_for(corpus), out)

    assert out.read_text(encoding="utf-8") == '{"old": true}'  # untouched
    assert [p.name for p in out_dir.iterdir()] == ["manifest.json"]  # no stray .tmp


def test_write_manifest_uses_a_unique_temp_name_per_call(corpus, tmp_path, monkeypatch):
    # A fixed `manifest.json.tmp` lets two concurrent runs interleave into one
    # file, so the survivor can be a mix of both.
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    seen = []
    real_replace = m.os.replace

    def spy(src, dst):
        seen.append(Path(src).name)
        real_replace(src, dst)

    monkeypatch.setattr(m.os, "replace", spy)
    m.write_manifest(manifest_for(corpus), out_dir / "manifest.json")
    m.write_manifest(manifest_for(corpus), out_dir / "manifest.json")

    assert len(seen) == 2
    assert seen[0] != seen[1]  # unique per call
    assert all(name.startswith("manifest.json.") for name in seen)
    assert [p.name for p in out_dir.iterdir()] == ["manifest.json"]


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
    assert m.manifest_warnings(before, after) == []


def test_poet_drop_with_a_changed_alias_table_is_a_warning(corpus, tmp_path, capsys):
    # normalizer.canonicalize_poets merged two spellings: one fewer canonical
    # poet, no verse lost, and the curated table it derives from moved. That is
    # curation, not a regression. The counts alone cannot tell the two apart.
    before = manifest_for(corpus)
    before["poetAliasesSha256"] = "a" * 64
    after = json.loads(json.dumps(before))
    after["poets"] = 1
    after["poetAliasesSha256"] = "b" * 64

    assert m.compare_manifests(before, after) == []
    warnings = m.manifest_warnings(before, after)
    assert len(warnings) == 1
    assert "poets: 2 -> 1" in warnings[0] and "curated" in warnings[0]

    before_path = tmp_path / "before.json"
    after_path = tmp_path / "after.json"
    m.write_manifest(before, before_path)
    m.write_manifest(after, after_path)

    assert m.main(["--compare", str(before_path), str(after_path)]) == 0
    out = capsys.readouterr().out
    assert "WARNING: poets: 2 -> 1" in out
    assert "OK: no regression" in out


def test_poet_drop_with_the_alias_table_unchanged_is_a_failure(corpus):
    # Same table, fewer poets: attribution really was lost, e.g. a writer that
    # reset `poet` to null. Must stay a hard failure.
    before = manifest_for(corpus)
    before["poetAliasesSha256"] = "a" * 64
    after = json.loads(json.dumps(before))
    after["poets"] = 1

    problems = m.compare_manifests(before, after)
    assert any("poets: 2 -> 1" in p for p in problems)
    assert m.manifest_warnings(before, after) == []


def test_poet_drop_against_a_manifest_without_an_alias_hash_is_a_failure(corpus):
    # An older baseline carries no poetAliasesSha256. Curation cannot be proven,
    # so the safe answer is the hard failure that tells you to regenerate it.
    before = manifest_for(corpus)
    before.pop("poetAliasesSha256", None)
    after = json.loads(json.dumps(before))
    after["poets"] = 1
    after["poetAliasesSha256"] = "b" * 64

    assert any("poets: 2 -> 1" in p for p in m.compare_manifests(before, after))
    assert m.manifest_warnings(before, after) == []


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


def test_compare_flags_conventions_hash_changing(corpus):
    before = manifest_for(corpus)
    (corpus["knowledge"] / "conventions.json").write_text(
        json.dumps({"curated": "edited"}), encoding="utf-8"
    )
    after = manifest_for(corpus)

    problems = m.compare_manifests(before, after)
    assert any("conventionsSha256 changed" in p for p in problems)


def test_compare_flags_lost_scholar_sign_offs(corpus):
    # A writer that rebuilds normalized/ without merge_generated_fields() (the
    # scraper write_work() paths) sets verified back to False and leaves the
    # verse count alone. The sign-off count is the only signal.
    path = corpus["texts"] / "natrinai" / "natrinai.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    for record in records:
        record["verified"] = True
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    before = manifest_for(corpus)
    assert before["signedOff"] == 3

    for record in records:
        record["verified"] = False
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    after = manifest_for(corpus)

    assert after["totalVerses"] == before["totalVerses"]  # counts unchanged
    problems = m.compare_manifests(before, after)
    assert any("lost scholar sign-offs: 3 -> 0" in p for p in problems)
    assert any("verified records: 3 -> 0" in p for p in problems)


def test_compare_skips_an_absent_signed_off_map_in_either_direction():
    # A manifest predating the sign-off counts, or any manifest that simply does
    # not carry the key, means "unknown" — not "zero sign-offs".
    current = {
        "schema": 1,
        "versesPerPoem": {"p": 1},
        "totalVerses": 1,
        "poets": 1,
        "signedOff": 1,
        "signedOffPerPoem": {"p": 1},
        "graph": {"nodes": 1, "edges": 1},
        "conventionsSha256": "x",
        "normalizedFiles": {"p": "a"},
    }
    older = {k: v for k, v in current.items() if not k.startswith("signedOff")}

    assert m.compare_manifests(older, current) == []
    assert m.compare_manifests(current, older) == []

    # ...but a key that is present and lower is still a regression.
    dropped = json.loads(json.dumps(current))
    dropped["signedOffPerPoem"] = {"p": 0}
    dropped["signedOff"] = 0
    assert m.compare_manifests(current, dropped)


def test_compare_flags_lost_poet_coverage_when_the_global_poet_count_holds(corpus):
    # The #175 replay: three idylls lose the field on re-normalize, but every
    # one of those names also appears in another work, so `poets` does not move
    # and the old guard stays silent.
    for poem, count in (("kurinjipattu", 3), ("maduraikanchi", 2), ("pattinappalai", 2)):
        write_poem(corpus["texts"], poem, ["கபிலர்"] * count)
    before = manifest_for(corpus)
    assert before["poetCoveragePerPoem"]["kurinjipattu"] == {"withPoet": 3, "records": 3}

    for poem in ("kurinjipattu", "maduraikanchi", "pattinappalai"):
        path = corpus["texts"] / poem / f"{poem}.json"
        records = json.loads(path.read_text(encoding="utf-8"))
        for record in records:
            del record["poet"]
        path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    after = manifest_for(corpus)

    assert after["poets"] == before["poets"]  # every name still exists elsewhere
    assert after["totalVerses"] == before["totalVerses"]

    problems = m.compare_manifests(before, after)
    assert not any(problem.startswith("poets:") for problem in problems)
    assert sum("lost poet attribution" in problem for problem in problems) == 3
    assert any("'kurinjipattu' lost poet attribution: 3 -> 0" in p for p in problems)


def test_compare_allows_poet_coverage_to_grow(corpus):
    path = corpus["texts"] / "natrinai" / "natrinai.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    before = manifest_for(corpus)

    for record in records:
        # "பெயர் தெரியவில்லை" is stored text but not attribution, so target the
        # canonical reading the manifest itself uses.
        if m.canonical_poet(record.get("poet")) is None:
            record["poet"] = "கபிலர்"  # attribution recovered for a lost name
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    after = manifest_for(corpus)

    assert after["poetCoveragePerPoem"]["natrinai"] == {"withPoet": 3, "records": 3}
    assert m.compare_manifests(before, after) == []


def test_compare_skips_an_absent_poet_coverage_map():
    # Same rule as signedOffPerPoem: a manifest written before the key existed
    # means "unknown", not "zero records have a poet".
    current = {
        "schema": 1,
        "versesPerPoem": {"p": 1},
        "totalVerses": 1,
        "poets": 1,
        "signedOff": 0,
        "signedOffPerPoem": {"p": 0},
        "poetCoveragePerPoem": {"p": {"withPoet": 1, "records": 1}},
        "graph": {"nodes": 1, "edges": 1},
        "conventionsSha256": "x",
        "normalizedFiles": {"p": "a"},
    }
    older = {k: v for k, v in current.items() if k != "poetCoveragePerPoem"}

    assert m.compare_manifests(older, current) == []
    assert m.compare_manifests(current, older) == []

    # ...but a key that is present and lower is still a regression.
    dropped = json.loads(json.dumps(current))
    dropped["poetCoveragePerPoem"]["p"]["withPoet"] = 0
    assert m.compare_manifests(current, dropped)


def test_compare_skips_a_coverage_entry_whose_withPoet_is_absent():
    # "Absent means unknown" has to hold one level down too: an entry that
    # exists but carries no `withPoet` (a hand-edited baseline, a future shape)
    # must not be read as zero records with a poet, in either direction.
    current = {
        "schema": 1,
        "versesPerPoem": {"p": 1},
        "totalVerses": 1,
        "poets": 1,
        "signedOff": 0,
        "signedOffPerPoem": {"p": 0},
        "poetCoveragePerPoem": {"p": {"withPoet": 1, "records": 1}},
        "graph": {"nodes": 1, "edges": 1},
        "conventionsSha256": "x",
        "normalizedFiles": {"p": "a"},
    }
    without_with_poet = json.loads(json.dumps(current))
    without_with_poet["poetCoveragePerPoem"]["p"] = {"records": 1}

    assert m.compare_manifests(without_with_poet, current) == []
    assert m.compare_manifests(current, without_with_poet) == []


def test_compare_flags_schema_version_mismatch(corpus):
    before = manifest_for(corpus)
    after = json.loads(json.dumps(before))
    after["schema"] = before["schema"] + 1

    problems = m.compare_manifests(before, after)
    assert any("manifest schema: 1 -> 2" in p for p in problems)


def test_generated_knowledge_change_is_a_warning_when_counts_hold(corpus):
    (corpus["knowledge"] / "tinai_context.json").write_text(
        json.dumps({"kurinji": {"attested": []}}), encoding="utf-8"
    )
    before = manifest_for(corpus)
    (corpus["knowledge"] / "tinai_context.json").write_text(
        json.dumps({"kurinji": {"attested": ["changed"]}}), encoding="utf-8"
    )
    after = manifest_for(corpus)

    assert m.compare_manifests(before, after) == []
    assert any("tinai_context.json content changed" in w for w in m.manifest_warnings(before, after))


def test_compare_flags_conventions_vanishing(corpus):
    before = manifest_for(corpus)
    (corpus["knowledge"] / "conventions.json").unlink()

    problems = m.compare_manifests(before, manifest_for(corpus))
    assert any("conventionsSha256 changed" in p and "(missing)" in p for p in problems)


# --------------------------------------------------------------------------- #
# Verse text: a same-count edit is a hard failure. Any other per-poem content
# change stays a warning — unless verses are lost.
# --------------------------------------------------------------------------- #


def test_a_verse_text_change_with_holding_counts_is_a_hard_failure(corpus, tmp_path, capsys):
    """The #180 regression: same poem, same verse count, different words.

    This used to be a warning, which is exactly how a re-scrape replaced four
    mullaippattu verses and exited 0. Counts cannot see it; the text hash can.
    """
    before = manifest_for(corpus)

    path = corpus["texts"] / "natrinai" / "natrinai.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    records[0]["sangamTamil"] = "திருத்திய வரி"
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")

    after = manifest_for(corpus)
    problems = m.compare_manifests(before, after)
    assert any("natrinai" in p and "verse text changed" in p for p in problems)
    # One cause, one report: no soft warning for the same poem on top.
    assert m.manifest_warnings(before, after) == []

    before_path = tmp_path / "before.json"
    after_path = tmp_path / "after.json"
    m.write_manifest(before, before_path)
    m.write_manifest(after, after_path)

    assert m.main(["--compare", str(before_path), str(after_path)]) == 1
    out = capsys.readouterr().out
    assert "REGRESSION" in out and "verse text changed" in out
    assert "regenerate data/pipeline/manifest.json" in out


def test_content_change_with_growing_verse_count_is_a_warning(corpus):
    """Growth changes the text hash by definition, so it must not hard-fail."""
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


def test_cli_refuses_an_empty_corpus(corpus, tmp_path, capsys):
    # A wrong --texts path used to write a valid-looking 0-poem baseline.
    code = m.main(["--out", str(tmp_path / "m.json"),
                   "--texts", str(corpus["root"] / "no-such-corpus"),
                   "--knowledge", str(corpus["knowledge"])])

    assert code == 2
    assert "refusing to write an empty manifest" in capsys.readouterr().err
    assert not (tmp_path / "m.json").exists()


def test_cli_refuses_a_missing_graph(corpus, tmp_path, capsys):
    (corpus["knowledge"] / "graph.json").unlink()
    code = m.main(["--out", str(tmp_path / "m.json"),
                   "--texts", str(corpus["texts"]),
                   "--knowledge", str(corpus["knowledge"])])

    assert code == 2
    assert "graph.json" in capsys.readouterr().err
    assert not (tmp_path / "m.json").exists()


def test_cli_compare_missing_file_exits_two(tmp_path, capsys):
    code = m.main(["--compare", str(tmp_path / "nope.json"), str(tmp_path / "nope2.json")])

    assert code == 2
    assert "error:" in capsys.readouterr().err


def test_cli_compare_rejects_non_manifest_json(tmp_path, capsys):
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"unrelated": True}), encoding="utf-8")

    assert m.main(["--compare", str(bad), str(bad)]) == 2
    assert "not a corpus manifest" in capsys.readouterr().err


# --------------------------------------------------------------------------- #
# annotationsPerPoem — word annotations are data too (#176)
# --------------------------------------------------------------------------- #


def write_annotations(path, records: int = 1, **counts: int) -> None:
    """Give the first `records` records a verse with `counts` annotated words."""
    data = json.loads(path.read_text(encoding="utf-8"))
    for index, record in enumerate(data):
        words = []
        if index < records:
            for field, count in counts.items():
                for _ in range(count):
                    word = {
                        "form": "சொல்",
                        "root": None,
                        "urichol": None,
                        "etymology": None,
                        "gloss": None,
                    }
                    word[field] = "annotated"
                    words.append(word)
        # The line text stays the verse text: `lines` is derived from
        # `sangamTamil` by the normalizer, so a fixture where the two disagree
        # would be a record the pipeline cannot produce (and would read as a
        # verse-text change to the manifest).
        record["lines"] = (
            [{"lineNumber": 1, "text": record.get("sangamTamil") or "", "words": words}]
            if words
            else []
        )
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


def test_manifest_records_annotation_counts_per_poem(corpus):
    write_annotations(
        corpus["texts"] / "natrinai" / "natrinai.json", etymology=2, root=1, gloss=3
    )

    result = manifest_for(corpus)

    assert result["annotationsPerPoem"]["natrinai"] == {
        "etymology": 2,
        "root": 1,
        "gloss": 3,
        "urichol": 0,
    }
    assert result["annotationsPerPoem"]["kurunthokai"] == {
        "etymology": 0,
        "root": 0,
        "gloss": 0,
        "urichol": 0,
    }


def test_manifest_counts_urichol_and_flags_its_loss(corpus):
    # `urichol` is authored by the same run as root/etymology/gloss, so losing it
    # is the same data loss and the guard has to count it (#176 review).
    path = corpus["texts"] / "natrinai" / "natrinai.json"
    write_annotations(path, urichol=2)
    before = manifest_for(corpus)
    assert before["annotationsPerPoem"]["natrinai"]["urichol"] == 2

    data = json.loads(path.read_text(encoding="utf-8"))
    for word in data[0]["lines"][0]["words"]:
        word["urichol"] = None
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    after = manifest_for(corpus)

    problems = m.compare_manifests(before, after)
    assert any("urichol" in problem for problem in problems)


def test_compare_flags_lost_word_annotations_while_verses_hold(corpus):
    # The #176 failure shape: the source text changes, the merge throws every
    # annotation away, and the verse count does not move.
    path = corpus["texts"] / "natrinai" / "natrinai.json"
    write_annotations(path, etymology=2, root=2, gloss=2)
    before = manifest_for(corpus)

    write_annotations(path)  # rebuilt with no annotations at all
    after = manifest_for(corpus)

    assert after["totalVerses"] == before["totalVerses"]
    problems = m.compare_manifests(before, after)
    assert any(
        "'natrinai' lost word annotations: etymology 2 -> 0" in problem
        for problem in problems
    )


def test_compare_flags_a_partial_annotation_loss(corpus):
    # Four of eighteen records lost everything in #176; the totals dropped but
    # the work still has annotations, which is the shape a ratio would hide.
    path = corpus["texts"] / "natrinai" / "natrinai.json"
    write_annotations(path, records=2, etymology=2)
    before = manifest_for(corpus)
    assert before["annotationsPerPoem"]["natrinai"]["etymology"] == 4

    write_annotations(path, records=1, etymology=2)
    after = manifest_for(corpus)

    problems = m.compare_manifests(before, after)
    assert any(
        "'natrinai' lost word annotations: etymology 4 -> 2" in problem
        for problem in problems
    )


def test_compare_allows_annotation_counts_to_grow(corpus):
    path = corpus["texts"] / "natrinai" / "natrinai.json"
    before = manifest_for(corpus)

    write_annotations(path, etymology=3, root=3, gloss=3)
    after = manifest_for(corpus)

    assert m.compare_manifests(before, after) == []


def test_compare_skips_a_missing_annotation_field_in_either_direction():
    # "Absent means unknown" holds per field too: an entry carrying only some of
    # the counts must not be read as zero for the rest, in either direction.
    current = {
        "schema": 1,
        "versesPerPoem": {"p": 1},
        "totalVerses": 1,
        "poets": 1,
        "signedOff": 0,
        "signedOffPerPoem": {"p": 0},
        "annotationsPerPoem": {"p": {"etymology": 2, "root": 2, "gloss": 2, "urichol": 2}},
        "graph": {"nodes": 1, "edges": 1},
        "conventionsSha256": "x",
        "normalizedFiles": {"p": "a"},
    }
    partial = json.loads(json.dumps(current))
    partial["annotationsPerPoem"]["p"] = {"etymology": 2, "gloss": 2}

    assert m.compare_manifests(partial, current) == []
    assert m.compare_manifests(current, partial) == []

    # ...but a field that is present and lower is still a regression.
    dropped = json.loads(json.dumps(current))
    dropped["annotationsPerPoem"]["p"]["root"] = 0
    assert any("root" in problem for problem in m.compare_manifests(current, dropped))


def test_annotation_counts_cover_exactly_the_poems_that_exist(corpus):
    # A poem missing from the map is invisible to the guard, so the key set has
    # to track versesPerPoem exactly — in a build, and in the committed baseline
    # that --compare reads.
    built = manifest_for(corpus)
    assert set(built["annotationsPerPoem"]) == set(built["versesPerPoem"])

    baseline = json.loads(m.DEFAULT_OUT.read_text(encoding="utf-8"))
    assert set(baseline["annotationsPerPoem"]) == set(baseline["versesPerPoem"])


def test_compare_skips_an_absent_annotation_map():
    # Same rule as signedOffPerPoem and poetCoveragePerPoem: an older manifest
    # means "unknown", not "no annotations".
    current = {
        "schema": 1,
        "versesPerPoem": {"p": 1},
        "totalVerses": 1,
        "poets": 1,
        "poetCoveragePerPoem": {"p": {"withPoet": 1, "records": 1}},
        "annotationsPerPoem": {"p": {"etymology": 2, "root": 2, "gloss": 2}},
        "signedOff": 0,
        "signedOffPerPoem": {"p": 0},
        "graph": {"nodes": 1, "edges": 1},
        "conventionsSha256": "x",
        "normalizedFiles": {"p": "a"},
    }
    older = {k: v for k, v in current.items() if k != "annotationsPerPoem"}

    assert m.compare_manifests(older, current) == []
    assert m.compare_manifests(current, older) == []

    dropped = json.loads(json.dumps(current))
    dropped["annotationsPerPoem"]["p"]["etymology"] = 0
    assert m.compare_manifests(current, dropped)


def test_compare_does_not_report_annotations_when_the_verses_dropped_too(corpus):
    # A lost verse is already a hard failure; the annotation counts it carried
    # are a consequence, not a second regression to report.
    path = corpus["texts"] / "natrinai" / "natrinai.json"
    write_annotations(path, etymology=2)
    before = manifest_for(corpus)

    data = json.loads(path.read_text(encoding="utf-8"))[:-1]  # drop a record
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    after = manifest_for(corpus)

    problems = m.compare_manifests(before, after)
    assert any("verses" in problem for problem in problems)
    assert not any("lost word annotations" in problem for problem in problems)


def test_manifest_counts_parked_annotations_as_present(corpus):
    # A re-normalize that could not place an annotation moves it to
    # `etymologyStale` instead of erasing it. Counting only lines[].words would
    # make that safe preservation look like the loss it exists to prevent.
    path = corpus["texts"] / "natrinai" / "natrinai.json"
    write_annotations(path, etymology=2)
    before = manifest_for(corpus)
    assert before["annotationsPerPoem"]["natrinai"]["etymology"] == 2

    data = json.loads(path.read_text(encoding="utf-8"))
    record = data[0]
    record["etymologyStale"] = [dict(word) for word in record["lines"][0]["words"]]
    record["annotationsNeedReview"] = True
    record["lines"] = []
    path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    after = manifest_for(corpus)

    assert after["annotationsPerPoem"]["natrinai"]["etymology"] == 2
    assert m.compare_manifests(before, after) == []


# --------------------------------------------------------------------------- #
# Per-poem verse text (#180)
# --------------------------------------------------------------------------- #


def write_poem_texts(texts, poem, texts_by_id):
    poem_dir = texts / poem
    poem_dir.mkdir(parents=True, exist_ok=True)
    records = [
        {
            "id": record_id,
            "poem": poem,
            "number": index,
            "sangamTamil": text,
            "verified": False,
            "lines": [{"lineNumber": 1, "text": line, "words": []} for line in text.splitlines()],
        }
        for index, (record_id, text) in enumerate(sorted(texts_by_id.items()), start=1)
    ]
    path = poem_dir / f"{poem}.json"
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    return path


def test_verse_text_hash_is_order_insensitive(tmp_path):
    a = tmp_path / "a"
    b = tmp_path / "b"
    write_poem_texts(a, "p", {"p_01": "one", "p_02": "two"})
    write_poem_texts(b, "p", {"p_01": "one", "p_02": "two"})

    assert m.build_manifest(a, tmp_path)["verseTextSha256PerPoem"] == (
        m.build_manifest(b, tmp_path)["verseTextSha256PerPoem"]
    )


def test_verse_text_hash_changes_when_a_verse_rewritten(tmp_path):
    before_dir = tmp_path / "before"
    after_dir = tmp_path / "after"
    write_poem_texts(before_dir, "p", {"p_01": "one", "p_02": "two"})
    write_poem_texts(after_dir, "p", {"p_01": "one", "p_02": "TWO"})

    before = m.build_manifest(before_dir, tmp_path)
    after = m.build_manifest(after_dir, tmp_path)

    assert before["versesPerPoem"] == after["versesPerPoem"]  # counts hold
    assert before["verseTextSha256PerPoem"] != after["verseTextSha256PerPoem"]


def test_a_text_change_with_holding_counts_is_a_hard_failure(tmp_path):
    before_dir = tmp_path / "before"
    after_dir = tmp_path / "after"
    write_poem_texts(before_dir, "p", {"p_01": "one", "p_02": "two"})
    write_poem_texts(after_dir, "p", {"p_01": "one", "p_02": "TWO"})

    before = m.build_manifest(before_dir, tmp_path)
    after = m.build_manifest(after_dir, tmp_path)

    problems = m.compare_manifests(before, after)
    assert any("verse text" in problem for problem in problems)
    # The same cause must not also be reported as a soft warning.
    assert not any("content changed" in warning for warning in m.manifest_warnings(before, after))


def test_a_metadata_only_change_is_still_only_a_warning(tmp_path):
    """An added annotation is editorial work, not a text change: keep it soft."""
    before_dir = tmp_path / "before"
    after_dir = tmp_path / "after"
    write_poem_texts(before_dir, "p", {"p_01": "one"})
    write_poem_texts(after_dir, "p", {"p_01": "one"})

    # Same text, but the stored file differs (an annotation run touched it).
    path = after_dir / "p" / "p.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    records[0]["lines"][0]["words"] = [{"form": "one", "root": "r", "gloss": None}]
    path.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")

    before = m.build_manifest(before_dir, tmp_path)
    after = m.build_manifest(after_dir, tmp_path)

    assert m.compare_manifests(before, after) == []
    assert any("content changed" in warning for warning in m.manifest_warnings(before, after))


def test_an_old_baseline_without_the_text_hash_is_unknown_not_a_regression(tmp_path):
    """A baseline written before this field existed must still compare cleanly."""
    texts = tmp_path / "texts"
    write_poem_texts(texts, "p", {"p_01": "one"})
    after = m.build_manifest(texts, tmp_path)

    before = {k: v for k, v in after.items() if k != "verseTextSha256PerPoem"}

    assert m.compare_manifests(before, after) == []
    assert m.manifest_warnings(before, after) == []


def test_the_committed_baseline_carries_the_text_hash():
    baseline = json.loads(m.DEFAULT_OUT.read_text(encoding="utf-8"))
    assert baseline["verseTextSha256PerPoem"]
    assert set(baseline["verseTextSha256PerPoem"]) == set(baseline["versesPerPoem"])

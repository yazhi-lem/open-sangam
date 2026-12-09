"""Phase 2A — collection metadata foundation.

These tests pin the corpus-derived facts for the four Phase 2 target collections,
the separation of corpus counts from editorial canonical counts, the honest
handling of missing poet attribution, and the cross-check against the generated
manifest/datapackage/graph artefacts.

No model call and no network access: everything is deterministic Python over the
committed corpus.
"""

import functools
import json
import unicodedata

import pytest

import avai.poem_names as poem_names
from avai.tools import collection as collection_mod
from avai.tools import get_collection_profile, get_verse, list_poets

TARGETS = ("kurunthokai", "natrinai", "ainkurunooru", "purananooru")
TINAI_KEYS = {"kurinji", "mullai", "marutam", "neytal", "palai"}
UNKNOWN_MARKERS = collection_mod._UNKNOWN_AUTHOR_MARKERS
EXPECTED_UNKNOWN_MARKERS = (
    "தெரியவில்லை",
    "தெரியாத",
    "தெரியாது",
    "அறியப்படவில்லை",
    "அறியப்படாத",
    "அறியப்படாது",
    "கிடைக்கவில்லை",
    "கிடைக்காத",
    "கிடைக்காது",
    "அறியோம்",
)
EXPECTED_UNKNOWN_SENTINELS = frozenset(
    {"unknown", "unknown author", "author unknown", "unknown poet"}
)
TARGET_POET_COVERAGE = {
    "kurunthokai": {
        "withPoet": 388,
        "explicitUnknown": 10,
        "noPoet": 2,
        "authorTextFields": 398,
        "records": 400,
    },
    "natrinai": {
        "withPoet": 340,
        "explicitUnknown": 60,
        "noPoet": 0,
        "authorTextFields": 400,
        "records": 400,
    },
    "ainkurunooru": {
        "withPoet": 500,
        "explicitUnknown": 0,
        "noPoet": 0,
        "authorTextFields": 500,
        "records": 500,
    },
    "purananooru": {
        "withPoet": 0,
        "explicitUnknown": 0,
        "noPoet": 400,
        "authorTextFields": 0,
        "records": 400,
    },
}
CORPUS_POET_KIND_COUNTS = {"named": 3801, "unknown": 77, "none": 2289}


# --------------------------------------------------------------------------- #
# Corpus-derived counts
# --------------------------------------------------------------------------- #

def test_kurunthokai_profile():
    profile = get_collection_profile("kurunthokai")
    assert profile["poem"] == "kurunthokai"
    assert profile["corpusCount"] == 400
    assert profile["numberRange"] == {"min": 1, "max": 401}
    assert profile["missingNumbers"] == [320]
    assert profile["canonicalCount"] is None
    assert profile["reviewStatus"] == "unreviewed"
    assert profile["collection"] == "8thokai"
    assert profile["display"]["ta"] == "குறுந்தொகை"


def test_natrinai_profile():
    profile = get_collection_profile("natrinai")
    assert profile["corpusCount"] == 400
    assert profile["numberRange"] == {"min": 1, "max": 400}
    assert profile["missingNumbers"] == []
    assert profile["canonicalCount"] is None


def test_ainkurunooru_tinai_counts():
    profile = get_collection_profile("ainkurunooru")
    assert profile["corpusCount"] == 500
    assert set(profile["tinaiCounts"]) == TINAI_KEYS
    assert profile["tinaiCounts"] == {
        "kurinji": 100,
        "marutam": 100,
        "mullai": 100,
        "neytal": 100,
        "palai": 100,
    }


@pytest.mark.parametrize("work", TARGETS)
def test_tinai_counts_are_corpus_derived(work):
    profile = get_collection_profile(work)
    assert sum(profile["tinaiCounts"].values()) == profile["corpusCount"]


# --------------------------------------------------------------------------- #
# Poet attribution
# --------------------------------------------------------------------------- #

def test_purananooru_poet_coverage_is_explicitly_unavailable():
    profile = get_collection_profile("purananooru")
    poet_index = profile["poetIndex"]
    assert poet_index["available"] is False
    assert poet_index["reason"] == "corpus_attribution_absent"
    assert poet_index["distinct"] == 0
    assert poet_index["coverage"] == {
        "withPoet": 0,
        "explicitUnknown": 0,
        "noPoet": 400,
        "authorTextFields": 0,
        "records": 400,
    }
    assert poet_index["top"] == []

    listed = list_poets("புறநானூறு")
    assert listed["available"] is False
    assert listed["poets"] == []
    assert listed["coverage"]["withPoet"] == 0
    assert listed["coverage"]["records"] == 400


def test_unknown_author_sentinels_are_not_counted_as_poets():
    for work in ("kurunthokai", "natrinai"):
        profile = get_collection_profile(work)
        poets = list_poets(work)["poets"]
        assert poets, work
        assert not any(
            marker in entry["poet"] for entry in poets for marker in UNKNOWN_MARKERS
        ), work
        coverage = profile["poetIndex"]["coverage"]
        assert coverage["explicitUnknown"] > 0
        assert (
            coverage["withPoet"] + coverage["explicitUnknown"] + coverage["noPoet"]
            == coverage["records"]
        )


@pytest.mark.parametrize("work", TARGETS)
def test_poet_checks_compare_like_with_like(work):
    """Poet cross-checks must not compare a raw author-text count to a named count.

    The manifest's ``withPoet`` counts *any* author text (including "author
    unknown" sentences stored as text in the combined JSON), while the profile's
    ``withPoet`` counts named attributions only. Each check therefore uses the
    matching counterpart:

    * ``manifest_poet_coverage``  — manifest ``withPoet`` vs combined raw author text
    * ``combined_poet_attribution`` — combined named vs normalized named
    """
    manifest = json.loads(collection_mod.MANIFEST_FILE.read_text(encoding="utf-8"))
    profile = get_collection_profile(work)
    checks = {check["source"]: check for check in profile["consistency"]["checks"]}

    ledger = checks["manifest_poet_coverage"]
    assert ledger["value"] == manifest["poetCoveragePerPoem"][work]["withPoet"]
    assert ledger["value"] == ledger["expected"]
    assert ledger["status"] == "match"

    attribution = checks["combined_poet_attribution"]
    assert attribution["value"] == profile["poetIndex"]["coverage"]["withPoet"]
    assert attribution["status"] == "match"

    assert profile["consistency"]["consistent"] is True, profile["consistency"]["discrepancies"]


# --------------------------------------------------------------------------- #
# Editorial counts stay separate from corpus counts
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("work", TARGETS)
def test_canonical_count_stays_null_without_a_reviewed_source(work):
    profile = get_collection_profile(work)
    assert profile["canonicalCount"] is None
    assert profile["countSource"] is None
    assert profile["reviewStatus"] == "unreviewed"


def test_curated_file_contains_no_canonical_totals_yet():
    facts = json.loads(collection_mod.FACTS_FILE.read_text(encoding="utf-8"))
    for work in TARGETS:
        entry = facts["works"][work]
        assert entry["canonicalCount"] is None
        assert entry["countSource"] is None
        assert entry["reviewStatus"] == "unreviewed"


def test_editorial_metadata_is_not_in_generated_artefacts():
    """Editorial fields live only in the curated file, never in datapackage.json."""
    for work in TARGETS:
        package = json.loads(
            (collection_mod.DATA_TEXTS / work / "datapackage.json").read_text(encoding="utf-8")
        )
        stats = package.get("stats") or {}
        assert "canonicalCount" not in stats
        assert "reviewStatus" not in stats


# --------------------------------------------------------------------------- #
# Resolution and rejection
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize(
    "alias,expected",
    [
        ("குறுந்தொகை", "kurunthokai"),
        ("kurunthogai", "kurunthokai"),
        ("நற்றிணை", "natrinai"),
        ("ஐங்குறுநூறு", "ainkurunooru"),
        ("புறநானூறு", "purananooru"),
    ],
)
def test_tamil_and_romanised_names_resolve(alias, expected):
    assert get_collection_profile(alias)["poem"] == expected
    assert list_poets(alias)["poem"] == expected


def test_unknown_work_is_rejected():
    profile = get_collection_profile("nosuchwork")
    assert "error" in profile
    assert profile["reason"] == "unresolved_argument"
    assert profile["expected"]

    assert "error" in list_poets("nosuchwork")


def test_ambiguous_work_is_rejected(monkeypatch):
    monkeypatch.setitem(poem_names._WORK_INDEX, poem_names.normalize_name("sharedwork"), None)
    monkeypatch.setitem(
        poem_names.WORK_COLLISIONS, poem_names.normalize_name("sharedwork"), ("kurunthokai", "natrinai")
    )
    profile = get_collection_profile("sharedwork")
    assert "error" in profile
    assert profile["reason"] == "ambiguous_alias"


def test_list_poets_respects_limit_and_orders_by_count():
    full = list_poets("kurunthokai")
    limited = list_poets("kurunthokai", limit=3)
    assert len(limited["poets"]) == 3
    assert limited["poets"] == full["poets"][:3]
    counts = [entry["count"] for entry in full["poets"]]
    assert counts == sorted(counts, reverse=True)
    assert list_poets("kurunthokai", limit=0)["poets"]  # clamped to at least one


# --------------------------------------------------------------------------- #
# Provenance, inconsistency handling, determinism
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("work", TARGETS)
def test_provenance_labels_mark_generated_and_editorial_sources(work):
    provenance = get_collection_profile(work)["provenance"]
    assert provenance["corpus"]["derivation"] == "corpus_derived"
    assert provenance["manifest"]["derivation"] == "generated"
    assert provenance["graph"]["derivation"] == "generated"
    assert provenance["editorial"]["derivation"] == "editorial"
    assert provenance["editorial"]["file"] == "data/knowledge/collection_facts.json"
    # Agent-generated research briefs are never a source for these facts.
    for source in provenance.values():
        assert "avai-research" not in source["file"]


def test_missing_metadata_is_reported_not_raised(monkeypatch):
    monkeypatch.setattr(collection_mod, "_MANIFEST", {})
    monkeypatch.setattr(collection_mod, "_EDITORIAL", {})
    profile = get_collection_profile("kurunthokai")
    assert profile["corpusCount"] == 400
    assert profile["canonicalCount"] is None
    assert profile["reviewStatus"] == "not_curated"
    statuses = {check["source"]: check["status"] for check in profile["consistency"]["checks"]}
    assert statuses["manifest"] == "unavailable"
    assert statuses["editorial"] == "unavailable"


def test_canonical_count_without_source_is_flagged(monkeypatch):
    monkeypatch.setitem(
        collection_mod._EDITORIAL,
        "works",
        {"kurunthokai": {"canonicalCount": 401, "countSource": None, "reviewStatus": "unreviewed"}},
    )
    profile = get_collection_profile("kurunthokai")
    assert profile["canonicalCount"] == 401
    assert profile["consistency"]["consistent"] is False
    assert any(
        check["source"] == "editorial" for check in profile["consistency"]["discrepancies"]
    )


def test_profiles_are_deterministic():
    for work in TARGETS:
        assert get_collection_profile(work) == get_collection_profile(work)
        assert list_poets(work) == list_poets(work)


# --------------------------------------------------------------------------- #
# C1 — every unknown-author phrasing is classified as an absence of attribution
# --------------------------------------------------------------------------- #

UNKNOWN_AUTHOR_PHRASES = (
    "ஆசிரியர் பெயர் தெரியவில்லை.",
    "பாடியவர் பெயர் தெரியவில்லை.",
    "ஆசிரியர் அறியப்படவில்லை.",
    "ஆசிரியர் அறியப்படவில்லை..",
    "பாடியவர் பெயர் கிடைக்கவில்லை.",
    "ஆசிரியர் பெயர் தெரியாது.",
    "பாடியவர் பெயர் தெரியாது",
    "ஆசிரியர் யாரென்று அறியோம்.",
    "பாடியவர் அறியப்படாது.",
    "ஆசிரியர் பெயர் கிடைக்காது.",
)


@pytest.mark.parametrize("phrase", UNKNOWN_AUTHOR_PHRASES)
def test_all_unknown_author_phrasings_are_classified_as_unknown(phrase):
    assert collection_mod._poet_kind(phrase) == "unknown"
    assert collection_mod._poet_kind(phrase) != "named"


def test_unknown_author_marker_inventory_is_exact_and_nfc():
    assert collection_mod._UNKNOWN_AUTHOR_MARKERS == EXPECTED_UNKNOWN_MARKERS
    assert len(set(EXPECTED_UNKNOWN_MARKERS)) == len(EXPECTED_UNKNOWN_MARKERS)
    for marker in EXPECTED_UNKNOWN_MARKERS:
        assert unicodedata.normalize("NFC", marker) == marker


@pytest.mark.parametrize("marker", EXPECTED_UNKNOWN_MARKERS)
def test_each_unknown_author_marker_is_classified_unknown(marker):
    assert collection_mod._poet_kind(marker) == "unknown"
    assert collection_mod._poet_kind(f"ஆசிரியர் பெயர் {marker}.") == "unknown"


def test_english_unknown_author_sentinels_are_exact():
    assert collection_mod._UNKNOWN_AUTHOR_SENTINELS == EXPECTED_UNKNOWN_SENTINELS


@pytest.mark.parametrize(
    "value",
    [
        "unknown",
        "Unknown",
        "UNKNOWN",
        "unknown author",
        "author unknown",
        "unknown poet",
        "unknown.",
        "  Unknown  ",
    ],
)
def test_english_unknown_author_sentinels_are_classified_unknown(value):
    assert collection_mod._poet_kind(value) == "unknown"


@pytest.mark.parametrize(
    "value",
    [
        "Unknown poet name",
        "the unknown poet",
        "unknown-author",
        "N/A",
        "anonymous",
    ],
)
def test_english_unknown_author_sentinels_are_not_substring_matches(value):
    assert collection_mod._poet_kind(value) == "named"


def test_marker_inside_a_longer_name_is_not_an_absence_suffix():
    assert collection_mod._poet_kind("தெரியாதநம்பியார்") == "named"


@pytest.mark.parametrize(
    "value", ["பல புலவர்கள்", "மதுரைக் காஞ்சிப் புலவர்."]
)
def test_collective_and_title_like_attributions_remain_named(value):
    assert collection_mod._poet_kind(value) == "named"


def test_named_and_degenerate_author_values_are_not_misclassified():
    assert collection_mod._poet_kind("கபிலர்.") == "named"
    assert collection_mod._poet_kind("பரணர்") == "named"
    assert collection_mod._poet_kind("அம்மூவனார்") == "named"
    assert collection_mod._poet_kind("திருவள்ளுவர்") == "named"
    assert collection_mod._poet_kind("அறிவுடை நம்பியார்.") == "named"
    assert collection_mod._poet_kind(".") == "none"
    assert collection_mod._poet_kind("..") == "none"
    assert collection_mod._poet_kind("") == "none"
    assert collection_mod._poet_kind(None) == "none"


def _carries_marker(entry: dict) -> bool:
    return any(marker in entry["poet"] for marker in UNKNOWN_MARKERS)


def test_kurunthokai_kidaikkavillai_record_is_not_a_poet():
    """kurunthokai_201 stores "பாடியவர் பெயர் கிடைக்கவில்லை." — not a poet."""
    verse = get_verse("kurunthokai_201")
    assert "கிடைக்கவில்லை" in (verse.get("poet") or "")

    # The tool caps one result at ``_MAX_POETS``, so it cannot return all 240
    # distinct poets in a single call. Assert on every entry the cap does
    # return, then on the full derived index for the entries the cap hides.
    listed = list_poets("kurunthokai", limit=10_000)["poets"]
    assert len(listed) == collection_mod._MAX_POETS
    assert [entry for entry in listed if _carries_marker(entry)] == []

    _, all_poets = collection_mod._poet_facts("kurunthokai")
    assert len(all_poets) > collection_mod._MAX_POETS, "the cap must really truncate"
    assert [entry for entry in all_poets if _carries_marker(entry)] == []

    # The load-bearing assertion: the coverage counts are derived from *all*
    # records, so they prove the classification independently of the cap.
    coverage = get_collection_profile("kurunthokai")["poetIndex"]["coverage"]
    assert coverage["explicitUnknown"] == 10
    assert coverage["withPoet"] == 388
    assert coverage["noPoet"] == 2
    assert coverage["authorTextFields"] == coverage["withPoet"] + coverage["explicitUnknown"]
    assert get_collection_profile("kurunthokai")["poetIndex"]["distinct"] == 240


# --------------------------------------------------------------------------- #
# C1 — corpus-wide guard: a new absence phrasing must not become a poet
# --------------------------------------------------------------------------- #

# The four absence sentences the corpus actually contains, after normalisation.
# A new one must be added here *and* to ``_UNKNOWN_AUTHOR_MARKERS``.
CORPUS_UNKNOWN_AUTHOR_PHRASES = {
    "ஆசிரியர் பெயர் தெரியவில்லை",
    "பாடியவர் பெயர் தெரியவில்லை",
    "ஆசிரியர் அறியப்படவில்லை",
    "பாடியவர் பெயர் கிடைக்கவில்லை",
}


@functools.lru_cache(maxsize=1)
def _corpus_author_strings() -> tuple[tuple[str, str], ...]:
    """Every non-empty ``poet`` value in the corpus, as ``(verse id, value)``.

    Read once per session: the guards below each need the full sweep, and the
    normalized records are the only place the raw author text survives.
    """
    values = []
    for path in sorted(collection_mod.DATA_TEXTS.glob("*/normalized/*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        value = record.get("poet")
        if value and str(value).strip():
            values.append((path.stem, str(value)))
    return tuple(values)


@functools.lru_cache(maxsize=1)
def _corpus_poet_kind_counts() -> dict[str, int]:
    """Classify every normalized record, including empty author fields."""
    counts = {"named": 0, "unknown": 0, "none": 0}
    for path in sorted(collection_mod.DATA_TEXTS.glob("*/normalized/*.json")):
        record = json.loads(path.read_text(encoding="utf-8"))
        counts[collection_mod._poet_kind(record.get("poet"))] += 1
    return counts


def test_corpus_poet_classification_counts_are_unchanged():
    assert _corpus_poet_kind_counts() == CORPUS_POET_KIND_COUNTS


@pytest.mark.parametrize("work", TARGETS)
def test_target_work_poet_counts_are_unchanged(work):
    coverage = get_collection_profile(work)["poetIndex"]["coverage"]
    assert coverage == TARGET_POET_COVERAGE[work]


def _has_absence_suffix(value: str) -> bool:
    """Independent guard predicate using the classifier's suffix policy."""
    normalised = collection_mod._normalise_poet(value).rstrip(" .!?…")
    return any(normalised.endswith(marker) for marker in UNKNOWN_MARKERS)


def test_midstring_marker_is_not_an_absence_suffix_for_the_corpus_guard():
    assert _has_absence_suffix("தெரியாதநம்பியார்") is False


def test_every_absence_shaped_author_string_in_the_corpus_is_unknown():
    """Catch a new absence phrasing that the suffix list would miss.

    Select every normalized author string ending in any documented marker; a
    marker inside a longer name is not an absence suffix. Every such value must
    already be classified ``unknown``; if a future absence form is not covered,
    this guard fails and forces a deliberate marker addition.
    """
    absence_shaped = [
        (verse_id, value)
        for verse_id, value in _corpus_author_strings()
        if _has_absence_suffix(value)
    ]
    assert len(absence_shaped) >= 77
    assert [
        (verse_id, value)
        for verse_id, value in absence_shaped
        if collection_mod._poet_kind(value) != "unknown"
    ] == []


def test_corpus_unknown_author_phrasings_are_the_pinned_set():
    """A new classified phrasing must be recorded here deliberately."""
    classified = {
        collection_mod._normalise_poet(value)
        for _, value in _corpus_author_strings()
        if collection_mod._poet_kind(value) == "unknown"
    }
    assert classified == CORPUS_UNKNOWN_AUTHOR_PHRASES


def test_no_named_author_string_in_the_corpus_carries_an_absence_marker():
    assert [
        (verse_id, value)
        for verse_id, value in _corpus_author_strings()
        if collection_mod._poet_kind(value) == "named" and _has_absence_suffix(value)
    ] == []


# --------------------------------------------------------------------------- #
# Tamil display metadata — present, absent, never invented
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize("work", TARGETS)
def test_works_with_tamil_display_metadata_report_it(work):
    display = get_collection_profile(work)["display"]
    assert display["ta"], work
    assert display["taAvailable"] is True
    assert display["taReason"] is None
    assert display["en"] == work
    assert list_poets(work)["display"] == display


def test_works_without_tamil_display_metadata_are_marked_unavailable():
    """Thirukkural has no curated Tamil alias: report absence, do not invent one."""
    display = get_collection_profile("thirukkural")["display"]
    assert display["ta"] is None
    assert display["taAvailable"] is False
    assert display["taReason"] == "tamil_display_unavailable"
    assert display["en"] == "thirukkural"
    assert list_poets("thirukkural")["display"] == display


def test_tamil_display_names_are_never_invented():
    """Only curated aliases become display names; every other work stays null."""
    curated = {work for _, work in poem_names.TAMIL_WORK_ALIASES}
    for work in poem_names.CANONICAL_WORK_IDS:
        display = get_collection_profile(work)["display"]
        assert display["taAvailable"] is (work in curated), work
        if work in curated:
            assert display["ta"], work
            assert display["taReason"] is None, work
        else:
            assert display["ta"] is None, work
            assert display["taReason"] == "tamil_display_unavailable", work


# --------------------------------------------------------------------------- #
# C3 — datapackage provenance reflects real file availability
# --------------------------------------------------------------------------- #


def _write_datapackage(root, content: str) -> None:
    directory = root / "kurunthokai"
    directory.mkdir(exist_ok=True)
    (directory / "datapackage.json").write_text(content, encoding="utf-8")


def test_datapackage_provenance_tracks_file_availability(monkeypatch, tmp_path):
    real = get_collection_profile("kurunthokai")["provenance"]
    assert real["datapackage"]["available"] is True
    assert real["combined"]["available"] is True

    # A curated work whose generated files are absent must report unavailable,
    # even though an editorial entry exists for it.
    (tmp_path / "kurunthokai").mkdir()
    monkeypatch.setattr(collection_mod, "DATA_TEXTS", tmp_path)
    missing = get_collection_profile("kurunthokai")["provenance"]
    assert missing["editorial"]["available"] is True
    assert missing["datapackage"]["available"] is False
    assert missing["combined"]["available"] is False


def test_datapackage_provenance_reports_a_valid_file(monkeypatch, tmp_path):
    _write_datapackage(tmp_path, json.dumps({"stats": {"records": 400}}))
    monkeypatch.setattr(collection_mod, "DATA_TEXTS", tmp_path)

    profile = get_collection_profile("kurunthokai")
    assert profile["provenance"]["datapackage"] == {
        "file": "data/texts/kurunthokai/datapackage.json",
        "derivation": "generated",
        "exists": True,
        "readable": True,
        "available": True,
    }
    check = {c["source"]: c for c in profile["consistency"]["checks"]}["datapackage"]
    assert check["value"] == 400
    assert check["status"] == "match"


def test_datapackage_provenance_reports_a_missing_file(monkeypatch, tmp_path):
    monkeypatch.setattr(collection_mod, "DATA_TEXTS", tmp_path)
    profile = get_collection_profile("kurunthokai")
    provenance = profile["provenance"]["datapackage"]
    assert (provenance["exists"], provenance["readable"], provenance["available"]) == (
        False,
        False,
        False,
    )
    check = {c["source"]: c for c in profile["consistency"]["checks"]}["datapackage"]
    assert check["status"] == "unavailable"
    assert check["value"] is None


@pytest.mark.parametrize(
    "content,readable",
    [
        ("", False),  # empty file
        ("{", False),  # truncated JSON
        ("[]", False),  # wrong top-level type
        ("null", False),  # wrong top-level type
        ('{"stats": {}}', True),  # parses, but carries no records
    ],
)
def test_datapackage_provenance_separates_readability_from_availability(
    monkeypatch, tmp_path, content, readable
):
    _write_datapackage(tmp_path, content)
    monkeypatch.setattr(collection_mod, "DATA_TEXTS", tmp_path)
    provenance = get_collection_profile("kurunthokai")["provenance"]["datapackage"]
    assert provenance["exists"] is True
    assert provenance["readable"] is readable
    assert provenance["available"] is False


@pytest.mark.parametrize(
    "content",
    [None, "", "{", "[]", "null", '{"stats": {}}', '{"stats": {"records": 400}}'],
)
def test_datapackage_provenance_cannot_contradict_its_check(monkeypatch, tmp_path, content):
    """``available`` and the check's ``unavailable`` status must always agree."""
    if content is not None:
        _write_datapackage(tmp_path, content)
    monkeypatch.setattr(collection_mod, "DATA_TEXTS", tmp_path)
    profile = get_collection_profile("kurunthokai")
    provenance = profile["provenance"]["datapackage"]
    check = {c["source"]: c for c in profile["consistency"]["checks"]}["datapackage"]
    assert provenance["available"] is (check["status"] != "unavailable")


@pytest.mark.parametrize("content", [None, "", "{", "[]", "null", "[{}]"])
def test_combined_provenance_cannot_contradict_its_check(monkeypatch, tmp_path, content):
    if content is not None:
        directory = tmp_path / "kurunthokai"
        directory.mkdir(exist_ok=True)
        (directory / "kurunthokai.json").write_text(content, encoding="utf-8")
    monkeypatch.setattr(collection_mod, "DATA_TEXTS", tmp_path)
    profile = get_collection_profile("kurunthokai")
    provenance = profile["provenance"]["combined"]
    check = {c["source"]: c for c in profile["consistency"]["checks"]}[
        "combined_poet_attribution"
    ]
    assert provenance["available"] is (check["status"] != "unavailable")


# --------------------------------------------------------------------------- #
# C4 — a wrong generated count must be reported, not silently accepted
# --------------------------------------------------------------------------- #


def test_wrong_manifest_count_is_reported_as_a_discrepancy(monkeypatch):
    manifest = json.loads(collection_mod.MANIFEST_FILE.read_text(encoding="utf-8"))
    manifest["versesPerPoem"]["kurunthokai"] = 399
    monkeypatch.setattr(collection_mod, "_MANIFEST", manifest)

    profile = get_collection_profile("kurunthokai")
    assert profile["corpusCount"] == 400
    assert profile["consistency"]["consistent"] is False
    discrepancy = next(
        check for check in profile["consistency"]["discrepancies"] if check["source"] == "manifest"
    )
    assert discrepancy["value"] == 399
    assert discrepancy["expected"] == 400
    assert discrepancy["status"] == "discrepancy"

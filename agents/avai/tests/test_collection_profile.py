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
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

import pytest

import avai.poem_names as poem_names
from avai.tests import poet_kind_baseline as baseline_mod
from avai.tools import collection as collection_mod
from avai.tools import graph as graph_mod
from avai.tools import get_collection_profile, get_verse, list_poets
from avai.tests.poet_kind_baseline import ABSENT_SYMBOL, CLASS_SYMBOLS

AGENTS_ROOT = Path(__file__).resolve().parents[2]

# A path no test writes. Used where a case needs the manifest to be *missing*,
# which is what a runtime image without ``data/pipeline/`` actually ships.
MISSING_MANIFEST = AGENTS_ROOT.parent / "data" / "pipeline" / "no-such-manifest.json"

# Runs in a fresh interpreter: every ``Path.read_text`` the package performs while
# it is imported is counted, so the number below is a measurement, not an
# inference from module structure.
_READ_COUNTER = """
import collections, json, pathlib
reads = collections.Counter()
_orig = pathlib.Path.read_text
def _counting(self, *args, **kwargs):
    reads[self.name] += 1
    return _orig(self, *args, **kwargs)
pathlib.Path.read_text = _counting
import avai.tools  # noqa: F401
pathlib.Path.read_text = _orig
print("READS:" + json.dumps(reads))
"""


def _import_time_read_counts() -> dict:
    """Count every file ``avai.tools`` reads while it is being imported."""
    completed = subprocess.run(
        [sys.executable, "-c", _READ_COUNTER],
        cwd=AGENTS_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    line = next(
        l for l in completed.stdout.splitlines() if l.startswith("READS:")
    )
    return json.loads(line[len("READS:"):])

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
# Growth-safe classification baseline. An aggregate whole-corpus count (the
# previous shape of this guard) fails whenever the corpus legitimately grows —
# a new work, a backfilled verse, or verse 320 returning all change the total.
#
# These are per-work FLOORS on each class. A floor detects every transition of an
# existing record (named->unknown, unknown->named, named->none, unknown->none,
# none->named, none->unknown) because each transition lowers the class it leaves.
# Additions only raise a class, so new records and new works stay green. A work
# absent from this map is not checked.
#
# When a corpus change is intentional, update the affected entry in the same PR —
# the same convention `pipeline/manifest.json` already follows for its baseline.
PINNED_WORK_POET_COUNTS = {
    "acharakkovai": {"named": 0, "unknown": 0, "none": 97},
    "ainkurunooru": {"named": 500, "unknown": 0, "none": 0},
    "ainthinai-aimpathu": {"named": 0, "unknown": 0, "none": 49},
    "ainthinai-ezhupathu": {"named": 0, "unknown": 0, "none": 65},
    "akananooru": {"named": 397, "unknown": 3, "none": 0},
    "elathi": {"named": 0, "unknown": 0, "none": 80},
    "iniyavai-narpathu": {"named": 0, "unknown": 0, "none": 40},
    "inna-narpathu": {"named": 0, "unknown": 0, "none": 40},
    "kaar-narpathu": {"named": 0, "unknown": 0, "none": 40},
    "kainnilai": {"named": 0, "unknown": 0, "none": 60},
    "kalavazhi-narpathu": {"named": 0, "unknown": 0, "none": 40},
    "kalithokai": {"named": 149, "unknown": 0, "none": 0},
    "kurinjipattu": {"named": 25, "unknown": 0, "none": 0},
    "kurunthokai": {"named": 388, "unknown": 10, "none": 2},
    "maduraikanchi": {"named": 63, "unknown": 0, "none": 0},
    "malaipadukadam": {"named": 45, "unknown": 0, "none": 0},
    "manimekalai": {"named": 0, "unknown": 0, "none": 31},
    "mullaippattu": {"named": 18, "unknown": 0, "none": 0},
    "muthumozhikkanchi": {"named": 0, "unknown": 0, "none": 100},
    "naladiyar": {"named": 400, "unknown": 0, "none": 0},
    "nanmanikkadikai": {"named": 0, "unknown": 0, "none": 106},
    "natrinai": {"named": 340, "unknown": 60, "none": 0},
    "nedunalvadai": {"named": 17, "unknown": 0, "none": 0},
    "paripadal": {"named": 19, "unknown": 4, "none": 0},
    "pathitrupathu": {"named": 80, "unknown": 0, "none": 0},
    "pattinappalai": {"named": 30, "unknown": 0, "none": 0},
    "pazhamozhi-nanuru": {"named": 0, "unknown": 0, "none": 395},
    "perumpanatrupadai": {"named": 0, "unknown": 0, "none": 41},
    "perunkathai": {"named": 0, "unknown": 0, "none": 99},
    "porunaratrupadai": {"named": 0, "unknown": 0, "none": 21},
    "purananooru": {"named": 0, "unknown": 0, "none": 400},
    "ramavataram": {"named": 0, "unknown": 0, "none": 125},
    "sirupanatrupadai": {"named": 0, "unknown": 0, "none": 25},
    "sirupanjamulam": {"named": 0, "unknown": 0, "none": 98},
    "thinaimalai-nurraimpathu": {"named": 0, "unknown": 0, "none": 153},
    "thinaimozhi-aimpathu": {"named": 0, "unknown": 0, "none": 50},
    "thirikadugam": {"named": 0, "unknown": 0, "none": 100},
    "thirukkural": {"named": 1330, "unknown": 0, "none": 0},
    "thirumurugatrupadai": {"named": 0, "unknown": 0, "none": 32},
}

# Second guard: correctness for records the floors cannot see (i.e. NEW records).
# An author string containing an absence verb root is never a poet, whatever its
# ending — this catches `தெரியாது`, `அறியோம்` and `யாரும் அறியார்`, which the
# suffix marker list in collection.py does not cover. An author string with no
# Tamil script at all is never a Tamil poet either (`N/A`, `na`, `-`).
ABSENCE_VERB_ROOTS = ("தெரிய", "அறிய", "கிடைக்க")
TAMIL_SCRIPT_RE = re.compile("[\u0B80-\u0BFF]")

# Deliberate escape hatch: a genuine name that contains an absence root must be
# added here with a citation, never silently exempted.
KNOWN_NAME_CONTAINS_ABSENCE_ROOT: frozenset[str] = frozenset()


# --------------------------------------------------------------------------- #
# Corpus-derived counts
# --------------------------------------------------------------------------- #

def test_kurunthokai_profile():
    profile = get_collection_profile("kurunthokai")
    assert profile["poem"] == "kurunthokai"
    assert profile["corpusCount"] == 400
    assert profile["numberRange"] == {"min": 1, "max": 401}
    assert profile["missingNumbers"] == [320]
    # Canonical 401, held 400: the one verse the corpus source omits (#197).
    assert profile["canonicalCount"] == 401
    assert profile["canonical"]["delta"] == 1
    assert profile["canonical"]["note"], "the gap must be explained, not just stated"
    assert profile["collection"] == "8thokai"
    assert profile["display"]["ta"] == "குறுந்தொகை"


def test_natrinai_profile():
    profile = get_collection_profile("natrinai")
    assert profile["corpusCount"] == 400
    assert profile["numberRange"] == {"min": 1, "max": 400}
    assert profile["missingNumbers"] == []
    assert profile["canonicalCount"] == 400
    assert profile["canonical"]["delta"] == 0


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
# A record is not a poem: placeholder records hold the numbering, not the text
# --------------------------------------------------------------------------- #

# The records whose whole verse text is a "poem not available" sentence. A new
# one must be added here deliberately — and, if the phrasing is new, to
# ``_PLACEHOLDER_TEXTS`` so it stays classified.
PLACEHOLDER_RECORDS = {
    "kurunthokai": [],
    "natrinai": [],
    "ainkurunooru": [129, 130],
    "purananooru": [267, 268],
}


@pytest.mark.parametrize("work", TARGETS)
def test_placeholder_records_are_counted_apart_from_held_text(work):
    """A placeholder keeps the record, not the poem: 500 records, 498 texts."""
    profile = get_collection_profile(work)
    assert profile["placeholderNumbers"] == PLACEHOLDER_RECORDS[work]
    assert profile["heldTexts"] == profile["corpusCount"] - len(
        profile["placeholderNumbers"]
    )
    assert profile["canonical"]["heldTexts"] == profile["heldTexts"]


@pytest.mark.parametrize("work", TARGETS)
def test_the_whole_corpus_placeholders_are_the_pinned_set(work):
    """Corpus-wide guard: a placeholder must be a whole-field sentence match."""
    records = collection_mod._RECORDS_BY_WORK[work]
    found = sorted(
        record["number"] for record in records if collection_mod._is_placeholder(record)
    )
    assert found == PLACEHOLDER_RECORDS[work]


def test_a_real_verse_mentioning_absence_is_not_a_placeholder():
    """Kurunthokai 201 ends with a poet line, not with a placeholder sentence.

    That is why the classifier matches the *whole* verse field: a substring rule
    would drop a real poem from ``heldTexts``.
    """
    verse = get_verse("kurunthokai_201")
    assert "கிடைக்கவில்லை" in verse["sangamTamil"]
    assert verse["number"] not in get_collection_profile("kurunthokai")["placeholderNumbers"]
    assert get_collection_profile("kurunthokai")["heldTexts"] == 400


@pytest.mark.parametrize(
    "value",
    [
        # sangathamizh spelling, with the பாடல் prefix (in use: 4 corpus records).
        "பாடல் கிடைக்கவில்லை",
        "பாடல் கிடைக்கவில்லை!",
        "  பாடல் கிடைக்கவில்லை.  ",
        "பாடல் கிடைத்தில",
        "பாடல் கிடைக்காத பாடல்",
        "பாடல் கிடைக்காது",
        # The cited editions' own spelling, without the prefix (#219 audit).
        "கிடைக்காத பாடல்",  # pmuni0028, ainkurunooru 129-130
        "கிடைத்தில",  # pmuni0057, purananooru 267-268
        " கிடைத்தில ",
    ],
)
def test_placeholder_phrasings_are_recognised(value):
    assert collection_mod._is_placeholder({"sangamTamil": value})


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "செங்களம் படக் கொன்ற அவுணர்த் தேய்த்த\n- திப்புத் தோளார்.",
        # A real verse may *contain* the words; only the whole field counts.
        "கிடைக்கவில்லை எனக் கூறி வருந்தும் தலைவி",
        # A lost-poem sentence with a further clause is a new phrasing, not this
        # one: it must be added deliberately rather than silently swept in.
        "பாடல் கிடைக்கவில்லை எனினும் உரை கிடைக்கும்",
    ],
)
def test_filled_or_empty_text_is_not_a_placeholder(value):
    assert not collection_mod._is_placeholder({"sangamTamil": value})


@pytest.mark.parametrize("value", [None, [], {"text": "பாடல் கிடைக்கவில்லை"}, 7])
def test_a_non_string_verse_field_is_never_a_placeholder(value):
    """Missing or malformed text is a record defect, not a lost poem."""
    assert not collection_mod._is_placeholder({"sangamTamil": value})


@pytest.mark.parametrize("work", TARGETS)
def test_placeholder_matching_is_independent_of_the_padal_prefix(work):
    """Both source spellings classify, so re-ingesting from either cannot inflate
    ``heldTexts`` by silently counting a lost poem as held (audit finding 1)."""
    record = collection_mod._RECORDS_BY_WORK[work][0]
    for spelling in ("பாடல் கிடைக்கவில்லை", "கிடைக்கவில்லை", "கிடைத்தில", "பாடல் கிடைத்தில"):
        assert collection_mod._is_placeholder({**record, "sangamTamil": spelling}), spelling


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
def test_canonical_totals_are_recorded_with_a_documented_edition(work):
    """A non-null total must name a document this repository can point at."""
    profile = get_collection_profile(work)
    assert isinstance(profile["canonicalCount"], int), work
    assert profile["countSource"], work
    assert profile["countSource"] == profile["canonical"]["source"]
    assert profile["countSourceUrl"].startswith("https://"), work


@pytest.mark.parametrize("work", TARGETS)
def test_canonical_count_is_not_copied_from_the_corpus(work):
    """The total is cited from the edition, never derived from ``corpusCount``.

    Kurunthokai is the load-bearing case: canonical 401 against 400 held. If the
    total were derived, the two numbers would be equal and the missing verse
    would be silently blessed.
    """
    profile = get_collection_profile(work)
    if work == "kurunthokai":
        assert profile["canonicalCount"] != profile["corpusCount"]
    assert profile["canonical"]["explained"] is True
    facts = json.loads(collection_mod.FACTS_FILE.read_text(encoding="utf-8"))
    assert facts["works"][work]["countSourceUrl"].startswith("https://")


def test_curated_file_records_every_target_work():
    facts = json.loads(collection_mod.FACTS_FILE.read_text(encoding="utf-8"))
    assert facts["schemaVersion"] == 2
    for work in TARGETS:
        assert work in facts["works"], work
        assert set(facts["works"][work]) >= {
            "canonicalCount",
            "countSource",
            "countSourceUrl",
            "reviewStatus",
            "reviewer",
            "reviewedOn",
        }


@pytest.mark.parametrize("work", TARGETS)
def test_signed_totals_are_reported_as_reviewed(work):
    """All four target works now carry a named sign-off, so the derived status is
    ``reviewed`` and nothing is reported as still missing. The unsigned case is
    covered by the monkeypatched sign-off tests below, which do not depend on
    the committed editorial file."""
    review = get_collection_profile(work)["review"]
    assert review["status"] == "reviewed"
    assert review["signed"] is True
    assert isinstance(review["reviewer"], str) and review["reviewer"].strip()
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", review["reviewedOn"])
    assert review["reviewedOnValid"] is True
    assert review["blockers"] == []


@pytest.mark.parametrize("work", TARGETS)
def test_the_reported_review_state_follows_the_signoff_fields(work):
    """Recording a source is not a sign-off, and signing is not a test edit.

    The derived status follows the curated ``reviewer`` / ``reviewedOn`` fields
    in either state (#230): an entry with no named reviewer or no real
    ``YYYY-MM-DD`` date stays ``source_recorded`` and lists what is missing,
    and the day a native reviewer signs the same derivation must report
    ``reviewed`` with no blocker. This reads the fields instead of assuming they
    are still empty, so the sign-off itself cannot fail the suite.
    """
    facts = json.loads(collection_mod.FACTS_FILE.read_text(encoding="utf-8"))
    entry = facts["works"][work]
    review = get_collection_profile(work)["review"]

    raw_reviewer = entry.get("reviewer")
    raw_date = entry.get("reviewedOn")
    reviewer = collection_mod._clean_text(raw_reviewer)
    reviewed_on = collection_mod._parse_review_date(collection_mod._clean_text(raw_date))
    signed = reviewer is not None and reviewed_on is not None

    assert review["signed"] is signed, work
    assert review["reviewer"] == reviewer, work
    assert review["reviewedOnValid"] is (reviewed_on is not None), work
    assert review["status"] == ("reviewed" if signed else "source_recorded"), work

    signoff_blockers = {
        blocker
        for blocker in review["blockers"]
        if blocker.startswith("reviewer_") or blocker.startswith("reviewed_on_")
    }
    expected = set()
    if reviewer is None:
        expected.add(
            "reviewer_invalid" if collection_mod._is_malformed(raw_reviewer) else "reviewer_missing"
        )
    if reviewed_on is None:
        expected.add(
            "reviewed_on_invalid"
            if collection_mod._clean_text(raw_date) is not None
            or collection_mod._is_malformed(raw_date)
            else "reviewed_on_missing"
        )
    assert signoff_blockers == expected, work


def test_editorial_metadata_is_not_in_generated_artefacts():
    """Editorial fields live only in the curated file, never in a pipeline artefact."""
    for work in TARGETS:
        package = json.loads(
            (collection_mod.DATA_TEXTS / work / "datapackage.json").read_text(encoding="utf-8")
        )
        stats = package.get("stats") or {}
        for field in ("canonicalCount", "countSource", "reviewStatus", "reviewer"):
            assert field not in stats
            assert field not in package

        # Read the file, not a module-level helper: the graph tools are being
        # reworked in #217 (``static_graph`` is going away), and this test is
        # about the artefact content, not about how the tools load it.
        graph = json.loads(
            (collection_mod.DATA_ROOT / "knowledge" / "graph.json").read_text(
                encoding="utf-8"
            )
        )
        graph_node = next(
            (n for n in graph.get("nodes", []) if n.get("id") == f"poem:{work}"), None
        )
        assert graph_node is not None

        manifest = json.loads(collection_mod.MANIFEST_FILE.read_text(encoding="utf-8"))
        # Editorial entries never appear in a pipeline output, in any shape.
        for artefact in (manifest, graph):
            blob = json.dumps(artefact, ensure_ascii=False)
            for field in (
                "canonicalCount",
                "countSource",
                "countSourceUrl",
                "divergenceNote",
                "reviewStatus",
                "reviewedOn",
            ):
                assert field not in blob, field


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


@pytest.mark.parametrize(
    "bad_limit",
    [None, "notanumber", "", [50], {}, float("nan"), float("inf"), float("-inf")],
)
def test_list_poets_falls_back_to_the_documented_default(bad_limit):
    """A malformed limit must degrade to the default value, never raise.

    Asserting the exact count matters: a regression that clamped unusable limits
    to 1 (or to anything else inside the range) would still satisfy a
    ``1 <= len <= 200`` assertion. ``kurunthokai`` has 240 distinct poets, so the
    default of 50 is observable.
    """
    result = list_poets("kurunthokai", limit=bad_limit)
    assert len(result["poets"]) == collection_mod._DEFAULT_POET_LIMIT


def test_list_poets_says_when_the_tail_is_unreachable():
    """A capped list must not read as the full list. (#203 review S1)

    ``kurunthokai`` has 240 distinct poets and the cap is 200, so 40 are
    unaddressable; there is no cursor, so the answer has to say so.
    """
    assert list_poets("kurunthokai", limit=5)["truncated"] is True
    assert list_poets("kurunthokai", limit=10_000)["truncated"] is True
    assert list_poets("kurunthokai")["distinct"] > collection_mod._MAX_POETS
    # A work with no attribution is empty, not truncated.
    assert list_poets("purananooru")["truncated"] is False


def test_list_poets_treats_true_as_a_numeric_limit_of_one():
    """``True`` is an ``int`` subclass, so it coerces to 1 rather than falling back.

    Documented behaviour, pinned separately so the fallback test above keeps its
    single meaning.
    """
    assert len(list_poets("kurunthokai", limit=True)["poets"]) == 1


@pytest.mark.parametrize(
    "good_limit,expected",
    [(1, 1), (3, 3), ("50", 50), (3.7, 3), (-5, 1), (0, 1), (10_000, 200), (10**9, 200)],
)
def test_list_poets_clamps_numeric_limits(good_limit, expected):
    assert len(list_poets("kurunthokai", limit=good_limit)["poets"]) == expected


def test_list_poets_never_returns_more_than_it_has():
    listed = list_poets("purananooru", limit=10_000)
    assert listed["distinct"] == 0
    assert listed["poets"] == []


# --------------------------------------------------------------------------- #
# Numbering scheme and honest boundary reporting
# --------------------------------------------------------------------------- #

# The three numbering schemes present in the corpus. The epics matter: they are
# section-numbered and carry NO line range, so "no integer verse number" alone
# must never be read as line numbering.
LINE_NUMBERED_WORKS = (
    "kurinjipattu",
    "maduraikanchi",
    "malaipadukadam",
    "mullaippattu",
    "nedunalvadai",
    "pattinappalai",
    "perumpanatrupadai",
    "porunaratrupadai",
    "sirupanatrupadai",
    "thirumurugatrupadai",
)
SECTION_NUMBERED_WORKS = ("manimekalai", "perunkathai", "ramavataram")


def test_numbering_scheme_taxonomy_is_exhaustive():
    """Every work resolves to one of three schemes; the split is 26 / 10 / 3."""
    schemes = {work: get_collection_profile(work)["numbering"]["scheme"] for work in poem_names.CANONICAL_WORK_IDS}
    by_scheme = {
        scheme: sorted(work for work, value in schemes.items() if value == scheme)
        for scheme in ("verse", "line_range", "section", "none")
    }
    assert len(by_scheme["verse"]) == 26
    assert by_scheme["line_range"] == sorted(LINE_NUMBERED_WORKS)
    assert by_scheme["section"] == sorted(SECTION_NUMBERED_WORKS)
    assert by_scheme["none"] == [], "no committed work should be unnumbered"


@pytest.mark.parametrize("work", SECTION_NUMBERED_WORKS)
def test_section_numbered_epics_are_not_reported_as_line_numbered(work):
    """These carry sectionNumber only — labelling them line_range would be a lie."""
    numbering = get_collection_profile(work)["numbering"]
    assert numbering["scheme"] == "section"
    assert numbering["available"] is True
    assert numbering["observedRange"] is None


@pytest.mark.parametrize("work", LINE_NUMBERED_WORKS)
def test_line_numbered_idylls_report_line_range(work):
    numbering = get_collection_profile(work)["numbering"]
    assert numbering["scheme"] == "line_range"
    assert numbering["available"] is True
    assert numbering["observedRange"] is None


@pytest.mark.parametrize("work", TARGETS)
def test_verse_numbered_works_report_an_observed_number_range(work):
    numbering = get_collection_profile(work)["numbering"]
    assert numbering["scheme"] == "verse"
    assert numbering["observedRange"] == get_collection_profile(work)["numberRange"]


def test_mixed_locator_fields_degrade_to_none():
    """A work whose records disagree must not borrow a scheme from one record."""
    records = [{"lineStart": 1, "lineEnd": 2}, {"number": 7}]
    numbering = collection_mod._numbering_facts(records, None)
    assert numbering["scheme"] == "none"
    assert numbering["available"] is False
    assert numbering["reason"] == "no_numbering_field"


def test_partial_line_range_on_every_record_is_line_range():
    """A consistent shared locator is enough; a record may carry extra fields."""
    records = [{"number": 1, "lineStart": 1, "lineEnd": 2}, {"lineStart": 5, "lineEnd": 9}]
    assert collection_mod._numbering_facts(records, None)["scheme"] == "line_range"


def test_scheme_precedence_is_verse_then_line_range_then_section():
    """When several locators agree on every record, the first in order wins."""
    both = [
        {"number": 1, "lineStart": 1, "lineEnd": 2, "sectionNumber": 1},
        {"number": 2, "lineStart": 3, "lineEnd": 4, "sectionNumber": 2},
    ]
    assert collection_mod._numbering_facts(both, None)["scheme"] == "verse"
    no_verse = [
        {"lineStart": 1, "lineEnd": 2, "sectionNumber": 1},
        {"lineStart": 3, "lineEnd": 4, "sectionNumber": 2},
    ]
    assert collection_mod._numbering_facts(no_verse, None)["scheme"] == "line_range"


def test_empty_work_reports_no_records():
    numbering = collection_mod._numbering_facts([], None)
    assert numbering == {
        "scheme": "none",
        "available": False,
        "reason": "no_records",
        "observedRange": None,
        "boundaryCheck": "unknown",
        "reviewedRange": None,
    }


@pytest.mark.parametrize("work", poem_names.CANONICAL_WORK_IDS)
def test_boundaries_are_unknown_until_an_explicit_review_exists(work):
    """No committed work has a reviewed range, so nothing may claim verification."""
    numbering = get_collection_profile(work)["numbering"]
    assert numbering["boundaryCheck"] == "unknown"
    assert numbering["reviewedRange"] is None


def _set_editorial(monkeypatch, entry, work: str = "kurunthokai", schema_version: int = 2):
    """Install a one-entry editorial file, with the schema the tool implements."""
    monkeypatch.setattr(
        collection_mod,
        "_EDITORIAL",
        {"schemaVersion": schema_version, "works": {work: entry}},
    )


def _signed_entry(**overrides) -> dict:
    """A complete, signed editorial entry, for tests that are not about gaps."""
    entry = {
        "canonicalCount": 401,
        "countSource": "Documented edition",
        "countSourceUrl": "https://example.org/edition",
        "divergenceNote": "The edition carries verse 320; this corpus does not.",
        "reviewStatus": "reviewed",
        "reviewer": "Named native reviewer",
        "reviewedOn": "2026-12-11",
    }
    entry.update(overrides)
    return entry


def test_reviewed_range_is_used_when_signed_with_a_range(monkeypatch):
    _set_editorial(monkeypatch, _signed_entry(reviewedNumberRange={"min": 1, "max": 401}))
    profile = get_collection_profile("kurunthokai")
    assert profile["review"]["status"] == "reviewed"
    assert profile["review"]["blockers"] == []
    assert profile["numbering"]["reviewedRange"] == {"min": 1, "max": 401}
    assert profile["numbering"]["boundaryCheck"] == "verified"


@pytest.mark.parametrize(
    "status",
    ["unreviewed", "pending_signoff", "not_curated", None, "reviewed_ish"],
)
def test_range_without_an_explicit_review_status_is_not_trusted(monkeypatch, status):
    """A range alone proves nothing: the sign-off status gates it."""
    _set_editorial(
        monkeypatch,
        {"reviewStatus": status, "reviewedNumberRange": {"min": 1, "max": 401}},
    )
    numbering = get_collection_profile("kurunthokai")["numbering"]
    assert numbering["boundaryCheck"] == "unknown"
    assert numbering["reviewedRange"] is None


def test_self_declared_reviewed_status_does_not_verify_a_range(monkeypatch):
    """#197: the file cannot vouch for itself. ``reviewStatus: "reviewed"``
    without a named reviewer and a date is a stale declaration, not evidence."""
    _set_editorial(
        monkeypatch,
        {"reviewStatus": "reviewed", "reviewedNumberRange": {"min": 1, "max": 401}},
    )
    profile = get_collection_profile("kurunthokai")
    assert profile["review"]["signed"] is False
    assert profile["review"]["status"] == "unreviewed"
    assert profile["numbering"]["reviewedRange"] is None
    assert profile["numbering"]["boundaryCheck"] == "unknown"


@pytest.mark.parametrize(
    "signoff",
    [
        {"reviewer": "Named native reviewer", "reviewedOn": None},
        {"reviewer": None, "reviewedOn": "2026-12-11"},
        {"reviewer": "   ", "reviewedOn": "2026-12-11"},
    ],
)
def test_half_a_signoff_is_not_a_signoff(monkeypatch, signoff):
    entry = _signed_entry(reviewedNumberRange={"min": 1, "max": 401}, **signoff)
    _set_editorial(monkeypatch, entry)
    profile = get_collection_profile("kurunthokai")
    assert profile["review"]["signed"] is False
    assert profile["review"]["status"] == "source_recorded"
    assert "reviewer_missing" in profile["review"]["blockers"] or (
        "reviewed_on_missing" in profile["review"]["blockers"]
    )
    assert profile["numbering"]["reviewedRange"] is None


@pytest.mark.parametrize(
    "bad_range",
    [
        None,
        [],
        "1-401",
        {},
        {"min": 1},
        {"max": 401},
        {"min": 0, "max": 401},
        {"min": 401, "max": 1},
        {"min": "1", "max": "401"},
        {"min": True, "max": 401},
    ],
)
def test_malformed_reviewed_range_is_rejected(monkeypatch, bad_range):
    """An invalid range must leave the boundaries unverified, not crash."""
    _set_editorial(monkeypatch, _signed_entry(reviewedNumberRange=bad_range))
    numbering = get_collection_profile("kurunthokai")["numbering"]
    assert numbering["boundaryCheck"] == "unknown"
    assert numbering["reviewedRange"] is None


def test_missing_boundary_verse_is_a_discrepancy_against_a_reviewed_range(monkeypatch):
    """The blind spot this block exists for: min/max cannot see a lost first verse."""
    _set_editorial(monkeypatch, _signed_entry(reviewedNumberRange={"min": 1, "max": 401}))
    records = collection_mod._RECORDS_BY_WORK["kurunthokai"]
    without_first = [record for record in records if record.get("number") != 1]
    monkeypatch.setitem(collection_mod._RECORDS_BY_WORK, "kurunthokai", without_first)

    profile = get_collection_profile("kurunthokai")
    assert profile["missingNumbers"] == [320], "interior-gap semantics must not change"
    assert profile["numbering"]["observedRange"]["min"] == 2
    assert profile["numbering"]["boundaryCheck"] == "discrepancy"


def test_missing_numbers_semantics_are_unchanged():
    assert get_collection_profile("kurunthokai")["missingNumbers"] == [320]
    assert get_collection_profile("kurunthokai")["numberRange"] == {"min": 1, "max": 401}
    assert get_collection_profile("natrinai")["missingNumbers"] == []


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


def test_graph_json_is_not_parsed_twice_at_import():
    """One parse of the 216 KB graph at import, never two. (#203 review F7)

    ``tools/graph.py`` and ``tools/collection.py`` read the same file. Collection
    reads it through the graph tool's cache, so there is one copy instead of two.
    The bound is ``<= 1`` rather than ``== 1`` on purpose: a call-time loader that
    performs no import-time read (the shape #194 wants) satisfies it too, while a
    second private read in the same package fails it.
    """
    reads = _import_time_read_counts()
    count = reads.get("graph.json", 0)
    assert count <= 1, f"graph.json read {count}x at import"
    assert not hasattr(collection_mod, "_GRAPH")
    assert not hasattr(collection_mod, "GRAPH_FILE")
    # The provenance block still reports the file it is cross-checked against.
    assert get_collection_profile("kurunthokai")["provenance"]["graph"]["file"] == (
        "data/knowledge/graph.json"
    )


def test_a_source_that_cannot_be_read_makes_the_verdict_partial(monkeypatch):
    """Agreement and coverage are separate facts. (#203 review M1)

    The runtime image ships no ``data/pipeline/``, so the manifest is absent in
    production. Two checks then cannot run, and a bare ``consistent: true`` would
    read as "all six cross-checks agree" when four did.
    """
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", MISSING_MANIFEST)
    consistency = get_collection_profile("kurunthokai")["consistency"]
    assert consistency["verdict"] == "partial"
    assert consistency["complete"] is False
    assert consistency["consistent"] is True, "the checks that ran still agree"
    assert consistency["unavailable"] == [
        {"source": "manifest", "reason": "absent"},
        {"source": "manifest_poet_coverage", "reason": "absent"},
    ]


def test_a_damaged_file_is_distinguishable_from_a_missing_one(monkeypatch, tmp_path):
    """The reason, not just the source, must survive. (#203 review B2)

    A lost ``data/pipeline/`` and a datapackage that never carried ``stats`` used
    to read identically. They do not any more: ``absent`` vs ``unreadable`` vs
    ``missing_field`` name the cause.
    """
    _write_datapackage(tmp_path, "{")
    monkeypatch.setattr(collection_mod, "DATA_TEXTS", tmp_path)
    damaged = get_collection_profile("kurunthokai")["consistency"]
    assert {"source": "datapackage", "reason": "unreadable"} in damaged["unavailable"]

    monkeypatch.setattr(
        collection_mod, "DATA_TEXTS", collection_mod.DATA_TEXTS.parents[0] / "nope"
    )
    missing = get_collection_profile("kurunthokai")["consistency"]
    assert {"source": "datapackage", "reason": "absent"} in missing["unavailable"]


def test_every_check_running_is_reported_as_complete():
    consistency = get_collection_profile("kurunthokai")["consistency"]
    assert consistency["verdict"] == "consistent"
    assert consistency["complete"] is True
    assert consistency["unavailable"] == []
    assert consistency["absent"] == []


SIX_SOURCES = {
    "manifest",
    "datapackage",
    "graph",
    "manifest_poet_coverage",
    "combined_poet_attribution",
    "editorial",
}
UNAVAILABLE_REASONS = {"absent", "unreadable", "missing_field"}


@pytest.fixture(scope="module")
def consistency_by_work() -> dict:
    """One profile per work, built once: 39 works x two reads is not cheap."""
    return {
        work: get_collection_profile(work)["consistency"]
        for work in poem_names.CANONICAL_WORK_IDS
    }


@pytest.mark.parametrize("work", poem_names.CANONICAL_WORK_IDS)
def test_consistency_is_coherent_for_every_work(work, consistency_by_work):
    """The three fields must agree with each other on all 39 works. (#203 B3)

    A regression that made every work ``partial``, dropped a check from
    ``checks``, or reported ``complete`` while a source was unusable passes the
    single-work test above; this one is parametrised over the whole corpus.
    """
    consistency = consistency_by_work[work]
    checks = consistency["checks"]
    statuses = {check["source"]: check["status"] for check in checks}
    unavailable = consistency["unavailable"]

    assert set(statuses) == SIX_SOURCES, work
    assert set(statuses.values()) <= {"match", "discrepancy", "unavailable", "absent"}
    assert all(set(entry) == {"source", "reason"} for entry in unavailable), work
    assert all(entry["reason"] in UNAVAILABLE_REASONS for entry in unavailable), work
    assert [entry["source"] for entry in unavailable] == [
        check["source"] for check in checks if check["status"] == "unavailable"
    ], work
    # A reason belongs to a check that could not run, and to no other.
    for check in checks:
        assert (check["reason"] is None) is (check["status"] in {"match", "discrepancy"}), (
            work,
            check["source"],
        )

    assert consistency["complete"] is (not unavailable), work
    assert consistency["consistent"] is (not consistency["discrepancies"]), work
    expected = (
        "inconsistent"
        if consistency["discrepancies"]
        else ("partial" if unavailable else "consistent")
    )
    assert consistency["verdict"] == expected, work


def test_the_committed_corpus_is_only_partly_complete(consistency_by_work):
    """Pin the real completeness split, so prose cannot outrun the data. (#203 B1)

    On the committed tree 19 datapackages are metadata-only (no ``stats`` block,
    so ``stats.records`` cannot be compared), which is the only thing that still
    makes a profile incomplete. 35 works have no editorial entry; that is #197's
    job, reported as ``absent`` and not counted against completeness, so 20 of 39
    works are complete. These numbers move when the pipeline writes ``stats`` or
    #197 lands: update them with the data, never to make the suite pass.
    """
    profiles = consistency_by_work
    assert sum(1 for c in profiles.values() if c["complete"]) == 20
    assert sum(
        1 for c in profiles.values() if any(e["source"] == "editorial" for e in c["absent"])
    ) == 35
    assert all(c["verdict"] != "inconsistent" for c in profiles.values())
    missing_field = [
        entry
        for c in profiles.values()
        for entry in c["unavailable"]
        if entry["reason"] == "missing_field"
    ]
    assert len(missing_field) == 19, "19 datapackages carry no stats.records"
    # An uncurated work is reported, but it is not a defect in the data layer.
    assert all(
        [entry["source"] for entry in c["absent"]] in ([], ["editorial"])
        for c in profiles.values()
    )


def test_missing_metadata_is_reported_not_raised(monkeypatch):
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", MISSING_MANIFEST)
    monkeypatch.setattr(collection_mod, "_EDITORIAL", {})
    profile = get_collection_profile("kurunthokai")
    assert profile["corpusCount"] == 400
    assert profile["canonicalCount"] is None
    assert profile["reviewStatus"] == "not_curated"
    statuses = {check["source"]: check["status"] for check in profile["consistency"]["checks"]}
    assert statuses["manifest"] == "unavailable"
    assert statuses["editorial"] == "unavailable"


def _editorial_check(profile: dict) -> dict:
    return {c["source"]: c for c in profile["consistency"]["checks"]}["editorial"]


def test_canonical_count_without_source_is_flagged(monkeypatch):
    monkeypatch.setitem(
        collection_mod._EDITORIAL,
        "works",
        {"kurunthokai": {"canonicalCount": 401, "countSource": None, "reviewStatus": "unreviewed"}},
    )
    profile = get_collection_profile("kurunthokai")
    assert profile["canonicalCount"] == 401
    assert profile["reviewStatus"] == "source_recorded"
    assert profile["consistency"]["consistent"] is False
    assert _editorial_check(profile)["reason"] == "incomplete_editorial_pair"
    assert any(
        check["source"] == "editorial" for check in profile["consistency"]["discrepancies"]
    )


def test_a_source_without_a_total_is_flagged(monkeypatch):
    _set_editorial(
        monkeypatch,
        {"countSource": "Documented edition", "countSourceUrl": "https://example.org/e"},
    )
    profile = get_collection_profile("kurunthokai")
    assert profile["canonicalCount"] is None
    assert profile["consistency"]["consistent"] is False
    assert _editorial_check(profile)["reason"] == "incomplete_editorial_pair"


def test_a_total_without_a_link_is_flagged(monkeypatch):
    """Naming an edition in prose is not enough: the link makes it checkable."""
    _set_editorial(
        monkeypatch,
        {"canonicalCount": 401, "countSource": "Documented edition", "divergenceNote": "one"},
    )
    profile = get_collection_profile("kurunthokai")
    assert "count_source_url_missing" in profile["review"]["blockers"]
    assert profile["consistency"]["consistent"] is False
    assert _editorial_check(profile)["reason"] == "count_source_url_missing"


def test_an_unexplained_divergence_is_flagged(monkeypatch):
    """Canonical 401 against 400 held must explain the missing verse (#197)."""
    entry = _signed_entry(divergenceNote=None)
    _set_editorial(monkeypatch, entry)
    profile = get_collection_profile("kurunthokai")
    assert profile["canonical"]["delta"] == 1
    assert profile["canonical"]["explained"] is False
    assert "divergence_unexplained" in profile["review"]["blockers"]
    assert _editorial_check(profile)["reason"] == "divergence_unexplained"


def test_a_divergence_note_is_not_needed_when_the_counts_agree(monkeypatch):
    entry = _signed_entry(canonicalCount=400, divergenceNote=None)
    _set_editorial(monkeypatch, entry)
    profile = get_collection_profile("kurunthokai")
    assert profile["canonical"]["delta"] == 0
    assert profile["canonical"]["explained"] is True
    assert profile["review"]["blockers"] == []


@pytest.mark.parametrize("work", ["ainkurunooru", "purananooru"])
def test_placeholder_works_hold_fewer_poems_than_the_canon(work):
    """The count can match while the text does not — so both are reported."""
    profile = get_collection_profile(work)
    assert profile["canonicalCount"] == profile["corpusCount"]
    assert profile["heldTexts"] < profile["canonicalCount"]
    assert profile["canonical"]["note"], work


@pytest.mark.parametrize("work", ["ainkurunooru", "purananooru"])
def test_records_delta_hides_a_gap_that_texts_delta_shows(work):
    """A placeholder keeps its record, so ``recordsDelta`` cannot see the gap.

    The audit's finding 6: 500 - 500 = 0 reads as "nothing is missing" next to
    two absent poems. ``textsDelta`` is the number to quote.
    """
    profile = get_collection_profile(work)
    canonical = profile["canonical"]
    assert canonical["recordsDelta"] == 0
    assert canonical["textsDelta"] == len(profile["placeholderNumbers"]) == 2
    assert canonical["delta"] == canonical["recordsDelta"], "delta stays the records alias"
    assert canonical["explained"] is True


def test_a_real_gap_is_reported_by_both_deltas():
    canonical = get_collection_profile("kurunthokai")["canonical"]
    assert canonical["recordsDelta"] == 1
    assert canonical["textsDelta"] == 1


def test_a_fragment_counts_as_held_text_but_not_as_complete():
    """Natrinai 385 survives only up to its lost half and is still held.

    So ``heldTexts`` means "text in full or in part" (audit finding 4), and the
    profile must not be read as a count of complete poems.
    """
    profile = get_collection_profile("natrinai")
    verse = get_verse("natrinai_385")
    assert verse["sangamTamil"].rstrip().endswith("ஆசிரியர் அறியப்படவில்லை.")
    assert 385 not in profile["placeholderNumbers"]
    assert profile["heldTexts"] == profile["corpusCount"] == 400


def test_placeholder_records_require_a_note_even_when_counts_match(monkeypatch):
    _set_editorial(
        monkeypatch,
        _signed_entry(canonicalCount=500, divergenceNote=None),
        work="ainkurunooru",
    )
    profile = get_collection_profile("ainkurunooru")
    assert profile["canonical"]["delta"] == 0
    assert profile["placeholderNumbers"] == [129, 130]
    assert profile["canonical"]["explained"] is False
    assert _editorial_check(profile)["reason"] == "divergence_unexplained"


def test_a_stale_or_unknown_declared_status_is_flagged(monkeypatch):
    """The file may not declare a state the evidence does not support."""
    _set_editorial(monkeypatch, _signed_entry(reviewStatus="unreviewed"))
    profile = get_collection_profile("kurunthokai")
    assert profile["reviewStatus"] == "reviewed"
    assert profile["review"]["declaredStatus"] == "unreviewed"
    assert _editorial_check(profile)["reason"] == "review_status_stale"

    _set_editorial(monkeypatch, _signed_entry(reviewStatus="approved"))
    profile = get_collection_profile("kurunthokai")
    assert _editorial_check(profile)["reason"] == "unknown_review_status"


def test_a_missing_declared_status_is_missing_not_unknown(monkeypatch):
    """Absent and invalid are different defects and must read differently."""
    entry = _signed_entry()
    entry.pop("reviewStatus")
    _set_editorial(monkeypatch, entry)
    profile = get_collection_profile("kurunthokai")
    assert profile["reviewStatus"] == "reviewed"
    assert profile["review"]["declaredStatus"] is None
    assert "review_status_missing" in profile["review"]["blockers"]
    assert _editorial_check(profile)["reason"] == "review_status_missing"


def test_a_bare_source_url_is_an_incomplete_pair(monkeypatch):
    """A link with nothing linked to it is half a fact, not a curated one."""
    _set_editorial(monkeypatch, {"countSourceUrl": "https://example.org/e"})
    profile = get_collection_profile("kurunthokai")
    assert profile["reviewStatus"] == "unreviewed"
    assert _editorial_check(profile)["reason"] == "incomplete_editorial_pair"
    assert profile["consistency"]["consistent"] is False


def test_a_signoff_needs_three_fields_updated_together(monkeypatch):
    """Audit finding 2: filling ``reviewer`` and ``reviewedOn`` is not enough.

    The declared status must move with them, or the entry says two things at
    once. Reporting that is the contract, not an accident of ordering.
    """
    _set_editorial(monkeypatch, _signed_entry(reviewStatus="source_recorded"))
    profile = get_collection_profile("kurunthokai")
    assert profile["review"]["signed"] is True  # the evidence is complete
    assert profile["reviewStatus"] == "reviewed"  # derivation follows the evidence
    assert profile["review"]["declaredStatus"] == "source_recorded"
    assert "review_status_stale" in profile["review"]["blockers"]
    assert _editorial_check(profile)["reason"] == "review_status_stale"
    assert profile["consistency"]["consistent"] is False


def test_the_complete_three_field_signoff_is_the_clean_one(monkeypatch):
    _set_editorial(monkeypatch, _signed_entry(reviewedNumberRange={"min": 1, "max": 401}))
    profile = get_collection_profile("kurunthokai")
    assert profile["reviewStatus"] == "reviewed"
    assert profile["review"]["blockers"] == []
    assert profile["review"]["signoffFields"] == ["reviewer", "reviewedOn", "reviewStatus"]
    assert profile["consistency"]["consistent"] is True
    assert profile["numbering"]["boundaryCheck"] == "verified"


def test_the_facts_file_names_the_same_signoff_fields_and_status_vocabulary():
    """The documented contract and the tool may not drift apart (audit finding 7)."""
    facts = json.loads(collection_mod.FACTS_FILE.read_text(encoding="utf-8"))
    policy = facts["reviewPolicy"]
    assert tuple(policy["signoffFields"]) == collection_mod._SIGNOFF_FIELDS
    assert policy["reviewedOnFormat"] == "YYYY-MM-DD"
    assert set(policy["statuses"]) == set(collection_mod._REVIEW_STATUSES)
    assert facts["schemaVersion"] == collection_mod._EDITORIAL_SCHEMA_VERSION


@pytest.mark.parametrize(
    "value",
    [
        "TBD",
        "11/12/2026",
        "2026-1-1",
        "20261212",
        "2026-02-30",
        "2026-13-01",
        "2026-12-32",
        "2026-12-11T00:00:00",
        "soon",
    ],
)
def test_an_impossible_review_date_is_not_a_signoff(monkeypatch, value):
    """Audit finding 3: a non-date must not close the review gate."""
    entry = _signed_entry(
        reviewedOn=value, reviewedNumberRange={"min": 1, "max": 401}
    )
    _set_editorial(monkeypatch, entry)
    profile = get_collection_profile("kurunthokai")
    assert profile["review"]["signed"] is False
    assert profile["review"]["reviewedOnValid"] is False
    assert profile["review"]["reviewedOn"] == value.strip()
    assert "reviewed_on_invalid" in profile["review"]["blockers"]
    assert "reviewed_on_missing" not in profile["review"]["blockers"]
    assert profile["reviewStatus"] == "source_recorded"
    assert _editorial_check(profile)["reason"] == "reviewed_on_invalid"
    assert profile["numbering"]["reviewedRange"] is None
    assert profile["numbering"]["boundaryCheck"] == "unknown"


@pytest.mark.parametrize("value", ["2026-12-11", " 2026-12-11 ", "2024-02-29"])
def test_a_real_calendar_date_is_a_signoff(monkeypatch, value):
    _set_editorial(monkeypatch, _signed_entry(reviewedOn=value))
    profile = get_collection_profile("kurunthokai")
    assert profile["review"]["signed"] is True
    assert profile["review"]["reviewedOnValid"] is True
    assert profile["reviewStatus"] == "reviewed"


def test_a_leap_day_is_only_a_date_in_a_leap_year():
    assert collection_mod._parse_review_date("2024-02-29") == "2024-02-29"
    assert collection_mod._parse_review_date("2026-02-29") is None
    assert collection_mod._parse_review_date("2025-02-29") is None


def test_an_unsupported_schema_version_is_a_discrepancy_not_a_guess(monkeypatch):
    _set_editorial(monkeypatch, _signed_entry(), schema_version=3)
    profile = get_collection_profile("kurunthokai")
    assert _editorial_check(profile)["reason"] == "unsupported_schema_version"
    assert "unsupported_schema_version" in profile["review"]["blockers"]
    assert profile["consistency"]["consistent"] is False


def test_the_canonical_total_does_not_move_when_the_corpus_does(monkeypatch):
    """Stronger than "not copied": shrink the corpus, the cited total must hold."""
    baseline = get_collection_profile("ainkurunooru")
    records = collection_mod._RECORDS_BY_WORK["ainkurunooru"]
    monkeypatch.setitem(
        collection_mod._RECORDS_BY_WORK,
        "ainkurunooru",
        [record for record in records if record.get("number") != 1],
    )
    shrunk = get_collection_profile("ainkurunooru")
    assert shrunk["corpusCount"] == baseline["corpusCount"] - 1
    assert shrunk["heldTexts"] == baseline["heldTexts"] - 1
    assert shrunk["canonicalCount"] == baseline["canonicalCount"] == 500
    assert shrunk["canonical"]["textsDelta"] == 3


# --------------------------------------------------------------------------- #
# Hand-edited metadata: malformed types and whitespace are never evidence
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "value", [7, 20261211, ["Named native reviewer"], {"name": "Named native reviewer"}]
)
def test_a_wrongly_typed_reviewer_is_flagged_not_crashed(monkeypatch, value):
    """Audit D1: a non-string reviewer must not take the tool down.

    It is present but unreadable, so it gets its own blocker rather than reading
    as "no reviewer yet" — and ``signed`` stays false either way.
    """
    _set_editorial(monkeypatch, _signed_entry(reviewer=value))
    profile = get_collection_profile("kurunthokai")
    assert profile["review"]["reviewer"] is None
    assert profile["review"]["signed"] is False
    assert "reviewer_invalid" in profile["review"]["blockers"]
    assert "reviewer_missing" not in profile["review"]["blockers"]
    assert profile["reviewStatus"] == "source_recorded"


@pytest.mark.parametrize(
    "value", [7, 20261211, ["2026-12-11"], {"date": "2026-12-11"}]
)
def test_a_wrongly_typed_review_date_is_flagged_not_crashed(monkeypatch, value):
    """Audit D1: a non-string date is a defect, not a pending signature."""
    entry = _signed_entry(reviewedOn=value, reviewedNumberRange={"min": 1, "max": 401})
    _set_editorial(monkeypatch, entry)
    profile = get_collection_profile("kurunthokai")
    assert profile["review"]["reviewedOn"] == value  # echoed so the defect is visible
    assert profile["review"]["reviewedOnValid"] is False
    assert profile["review"]["signed"] is False
    assert "reviewed_on_invalid" in profile["review"]["blockers"]
    assert "reviewed_on_missing" not in profile["review"]["blockers"]
    assert profile["numbering"]["reviewedRange"] is None


def test_a_whitespace_only_count_source_does_not_document_a_total(monkeypatch):
    """Audit D2: one space is not a "documented edition"."""
    _set_editorial(monkeypatch, _signed_entry(countSource="   "))
    profile = get_collection_profile("kurunthokai")
    assert profile["canonical"]["source"] is None
    assert "count_source_missing" in profile["review"]["blockers"]
    assert _editorial_check(profile)["reason"] == "incomplete_editorial_pair"


def test_a_whitespace_only_source_url_is_not_a_link(monkeypatch):
    """Audit D2: one space is not the link that makes a total checkable."""
    _set_editorial(monkeypatch, _signed_entry(countSourceUrl="   "))
    profile = get_collection_profile("kurunthokai")
    assert profile["canonical"]["sourceUrl"] is None
    assert "count_source_url_missing" in profile["review"]["blockers"]
    assert _editorial_check(profile)["reason"] == "count_source_url_missing"


def test_a_whitespace_only_note_does_not_explain_a_real_gap(monkeypatch):
    """Audit D2: the #197 gap gate cannot be satisfied by typing a space."""
    entry = _signed_entry(divergenceNote="   ", reviewStatus="source_recorded")
    _set_editorial(monkeypatch, entry)
    profile = get_collection_profile("kurunthokai")
    assert profile["canonical"]["recordsDelta"] == 1
    assert profile["canonical"]["note"] is None
    assert profile["canonical"]["explained"] is False
    assert "divergence_unexplained" in profile["review"]["blockers"]
    assert _editorial_check(profile)["reason"] == "divergence_unexplained"


def test_a_whitespace_only_note_does_not_explain_placeholder_records(monkeypatch):
    """The same gate applies where the record count matches and the text does not."""
    entry = _signed_entry(canonicalCount=500, divergenceNote="   ", reviewStatus="source_recorded")
    _set_editorial(monkeypatch, entry, work="ainkurunooru")
    profile = get_collection_profile("ainkurunooru")
    assert profile["canonical"]["textsDelta"] == 2
    assert profile["canonical"]["explained"] is False
    assert _editorial_check(profile)["reason"] == "divergence_unexplained"


@pytest.mark.parametrize("declared", ["unreviewed", "reviewed"], ids=["unreviewed", "reviewed"])
def test_a_signed_range_without_a_canonical_total_is_not_verified(monkeypatch, declared):
    """Audit D4: a signature over an entry with no total documents nothing.

    The signature is well formed, but a range is only verified on an entry the
    tool reports as ``reviewed`` — which requires a cited, linked total.
    """
    entry = {
        "reviewer": "Named native reviewer",
        "reviewedOn": "2026-12-11",
        "reviewStatus": declared,
        "reviewedNumberRange": {"min": 1, "max": 401},
    }
    _set_editorial(monkeypatch, entry)
    profile = get_collection_profile("kurunthokai")
    assert profile["review"]["signed"] is True
    assert profile["reviewStatus"] == "unreviewed"
    assert "canonical_count_missing" in profile["review"]["blockers"]
    assert profile["numbering"]["reviewedRange"] is None
    assert profile["numbering"]["boundaryCheck"] == "unknown"


def test_reviewed_is_documentary_evidence_not_a_consistency_verdict(monkeypatch):
    """F3: ``reviewed`` may coexist with ``consistent: false``.

    The two signals answer different questions and must stay separate: a
    complete, signed entry is ``reviewed`` even when a count gap is unexplained,
    because the gap is a corpus/data problem, not a missing signature. Pinning
    this stops a future "derive status from consistency" change from silently
    altering what ``reviewed`` means for every consumer.
    """
    entry = _signed_entry(divergenceNote=None, reviewedNumberRange={"min": 1, "max": 401})
    _set_editorial(monkeypatch, entry)
    profile = get_collection_profile("kurunthokai")

    # Documentary evidence and sign-off are complete...
    assert profile["reviewStatus"] == "reviewed"
    assert profile["review"]["signed"] is True
    assert profile["review"]["blockers"] == ["divergence_unexplained"]

    # ...while corpus agreement is a separate, failing signal.
    assert profile["canonical"]["explained"] is False
    assert profile["consistency"]["consistent"] is False
    assert _editorial_check(profile)["reason"] == "divergence_unexplained"
    assert _editorial_check(profile)["status"] == "discrepancy"


@pytest.mark.parametrize("work", TARGETS)
def test_no_committed_work_declares_an_unsupported_signoff(work):
    """The committed file and the tool must agree on all four works (#197)."""
    profile = get_collection_profile(work)
    review = profile["review"]
    assert review["declaredStatus"] == review["status"], work
    assert profile["consistency"]["consistent"] is True, profile["consistency"]["discrepancies"]
    for check in profile["consistency"]["checks"]:
        if check["source"] == "editorial":
            assert check["status"] == "match", check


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
def _corpus_poet_kind_counts_by_work() -> dict[str, dict[str, int]]:
    """Classify every normalized record per work, including empty author fields."""
    counts: dict[str, dict[str, int]] = {}
    for work, records in collection_mod._RECORDS_BY_WORK.items():
        bucket = {"named": 0, "unknown": 0, "none": 0}
        for record in records:
            bucket[collection_mod._poet_kind(record.get("poet"))] += 1
        counts[work] = bucket
    return counts


def _count_drops(
    pinned: dict[str, dict[str, int]], current: dict[str, dict[str, int]]
) -> list[tuple[str, str, int, int]]:
    """Return ``(work, kind, pinned, current)`` for every class that fell.

    A fall means a record left that class: either it was reclassified or it was
    removed. Only works present in ``pinned`` are judged, so adding a work is
    never a failure; additions to an existing work only raise a class.
    """
    drops = []
    for work, expected in pinned.items():
        actual = current.get(work)
        if actual is None:
            drops.append((work, "(missing work)", 0, 0))
            continue
        for kind, floor in expected.items():
            if actual.get(kind, 0) < floor:
                drops.append((work, kind, floor, actual.get(kind, 0)))
    return drops


def _named_author_violations(records: list) -> list[tuple[str, str, str]]:
    """Return ``(verse id, value, reason)`` for author strings wrongly named.

    Independent of the marker list by construction: clause 1 keys on a verb root
    regardless of ending, clause 2 keys on the absence of Tamil script. Either
    way a new record cannot arrive classified as a poet.
    """
    violations = []
    for record in records:
        value = record.get("poet")
        if not value or not str(value).strip():
            continue
        if collection_mod._poet_kind(value) != "named":
            continue
        text = collection_mod._normalise_poet(value)
        if any(root in text for root in ABSENCE_VERB_ROOTS):
            if text not in KNOWN_NAME_CONTAINS_ABSENCE_ROOT:
                violations.append((record.get("id"), str(value), "absence_verb_root"))
        elif not TAMIL_SCRIPT_RE.search(text):
            violations.append((record.get("id"), str(value), "no_tamil_script"))
    return violations


def test_existing_work_poet_counts_never_decrease():
    """The committed corpus must sit on or above every pinned floor."""
    drops = _count_drops(PINNED_WORK_POET_COUNTS, _corpus_poet_kind_counts_by_work())
    assert drops == [], f"poet classification regressed: {drops}"


@pytest.mark.parametrize(
    "moved_from,moved_to",
    [
        ("named", "unknown"),
        ("unknown", "named"),
        ("named", "none"),
        ("unknown", "none"),
        ("none", "named"),
        ("none", "unknown"),
    ],
)
def test_guard_detects_every_reclassification_of_an_existing_record(moved_from, moved_to):
    """All six class transitions must fail, including `none -> named`.

    `none -> named` is the case a two-clause named/unknown guard misses: neither
    floor falls when a record that had no poet gains one. The `none` floor is
    what catches it.
    """
    work = "kurunthokai"
    current = dict(_corpus_poet_kind_counts_by_work())
    moved = dict(current[work])
    moved[moved_from] -= 1
    moved[moved_to] += 1
    current[work] = moved
    assert _count_drops(PINNED_WORK_POET_COUNTS, current) != []


def test_guard_permits_new_records_in_an_existing_work():
    work = "kurunthokai"
    current = dict(_corpus_poet_kind_counts_by_work())
    for kind in ("named", "unknown", "none"):
        grown = dict(current[work])
        grown[kind] += 1
        current[work] = grown
        assert _count_drops(PINNED_WORK_POET_COUNTS, current) == []


def test_guard_permits_a_new_work():
    current = dict(_corpus_poet_kind_counts_by_work())
    current["a_future_work"] = {"named": 5, "unknown": 999, "none": 0}
    assert _count_drops(PINNED_WORK_POET_COUNTS, current) == []


def test_guard_reports_a_vanished_work():
    current = dict(_corpus_poet_kind_counts_by_work())
    current.pop("kurunthokai")
    assert ("kurunthokai", "(missing work)", 0, 0) in _count_drops(
        PINNED_WORK_POET_COUNTS, current
    )


def test_no_named_author_string_hides_an_absence_or_lost_script():
    """Guard 2 over the whole corpus: currently zero violations."""
    violations = []
    for records in collection_mod._RECORDS_BY_WORK.values():
        violations.extend(_named_author_violations(records))
    assert violations == [], f"new author strings classified as poets: {violations[:5]}"


@pytest.mark.parametrize(
    "value,reason",
    [
        ("யாரும் அறியார்", "absence_verb_root"),
        ("தெரியாது", "absence_verb_root"),
        ("அறியோம்", "absence_verb_root"),
        ("யாரும் கிடைக்கார்", "absence_verb_root"),
        ("N/A", "no_tamil_script"),
        ("na", "no_tamil_script"),
        ("-", "no_tamil_script"),
    ],
)
def test_guard_2_flags_corrupt_new_author_strings(value, reason):
    """These are exactly the #195 gaps: the guard holds the line without fixing them."""
    record = {"id": "synthetic_001", "poet": value}
    violations = _named_author_violations([record])
    if violations:
        assert violations == [("synthetic_001", value, reason)]
    else:
        # Classified as `unknown` already, so it cannot leak as a poet.
        assert collection_mod._poet_kind(value) == "unknown"


def test_guard_2_accepts_ordinary_poet_names():
    for value in ("கபிலர்", "பரணர்", "அறிவுடை நம்பியார்.", "திருவள்ளுவர்"):
        assert _named_author_violations([{"id": "x", "poet": value}]) == []


# --------------------------------------------------------------------------- #
# Identity guard — per-position classification baseline (Design C)
#
# The count floors above catch a reclassification only while no other record
# compensates for it. These tests pin the stronger guard: one character per verse
# number, compared position by position, so growth cannot hide a change.
# --------------------------------------------------------------------------- #

GUARD_WORK = "kurunthokai"


def _reject(vector, index, symbol):
    return vector[:index] + symbol + vector[index + 1:]


def _position_of(vector, symbol):
    return vector.index(symbol)


def test_baseline_matches_the_committed_corpus():
    """The committed baseline and the corpus must agree, position by position."""
    current = baseline_mod.build_vectors(collection_mod._RECORDS_BY_WORK)
    assert baseline_mod.vector_violations(baseline_mod.POET_KIND_VECTORS, current) == []
    assert current == baseline_mod.POET_KIND_VECTORS


def test_baseline_covers_every_committed_work():
    assert set(baseline_mod.POET_KIND_VECTORS) == set(collection_mod._RECORDS_BY_WORK)
    assert set(baseline_mod.POET_KIND_VECTORS) == set(poem_names.CANONICAL_WORK_IDS)
    alphabet = {char for vector in baseline_mod.POET_KIND_VECTORS.values() for char in vector}
    assert alphabet <= baseline_mod.ALLOWED_SYMBOLS


@pytest.mark.parametrize(
    "moved_from,moved_to",
    [("none", "named"), ("none", "unknown"), ("named", "unknown"), ("unknown", "none")],
)
def test_compensated_reclassification_is_caught_by_the_identity_guard(moved_from, moved_to):
    """The adversarial case: a reclassification hidden behind compensating growth.

    Step 1 records that the count floors are fooled — this is the documented
    limitation, asserted so nobody later believes the floors are sufficient.
    Step 2 proves the identity guard still sees the existing record change.
    """
    baseline = baseline_mod.POET_KIND_VECTORS[GUARD_WORK]
    index = _position_of(baseline, CLASS_SYMBOLS[moved_from])

    # 1. Count floors: move one record, then restore its class with a new record.
    counts = {work: dict(kinds) for work, kinds in _corpus_poet_kind_counts_by_work().items()}
    counts[GUARD_WORK][moved_from] -= 1
    counts[GUARD_WORK][moved_to] += 1
    counts[GUARD_WORK][moved_from] += 1  # the compensating arrival
    assert _count_drops(PINNED_WORK_POET_COUNTS, counts) == [], (
        "count floors are expected to miss this; the identity guard is what catches it"
    )

    # 2. Identity guard: the existing position changed, the arrival lands on a new one.
    tampered = _reject(baseline, index, CLASS_SYMBOLS[moved_to])
    tampered += CLASS_SYMBOLS[moved_from]
    assert baseline_mod.vector_violations(
        {GUARD_WORK: baseline}, {GUARD_WORK: tampered}
    ) == [(GUARD_WORK, index + 1, "reclassified")]


def test_identity_guard_permits_pure_growth():
    baseline = baseline_mod.POET_KIND_VECTORS[GUARD_WORK]
    for symbol in (CLASS_SYMBOLS["named"], CLASS_SYMBOLS["unknown"], CLASS_SYMBOLS["none"]):
        grown = baseline + symbol
        assert baseline_mod.vector_violations({GUARD_WORK: baseline}, {GUARD_WORK: grown}) == []


def test_identity_guard_permits_a_brand_new_work():
    current = dict(baseline_mod.POET_KIND_VECTORS)
    current["a_future_work"] = "NNNuu0.0N"
    assert baseline_mod.vector_violations(baseline_mod.POET_KIND_VECTORS, current) == []


def test_identity_guard_permits_backfilling_an_absent_number():
    """kurunthokai verse 320 is an absent position; filling it is growth, not a change."""
    baseline = baseline_mod.POET_KIND_VECTORS[GUARD_WORK]
    index = _position_of(baseline, ABSENT_SYMBOL)
    assert index + 1 == 320
    filled = _reject(baseline, index, CLASS_SYMBOLS["named"])
    assert baseline_mod.vector_violations({GUARD_WORK: baseline}, {GUARD_WORK: filled}) == []


def test_identity_guard_detects_a_deleted_record():
    baseline = baseline_mod.POET_KIND_VECTORS[GUARD_WORK]
    index = _position_of(baseline, CLASS_SYMBOLS["named"])
    emptied = _reject(baseline, index, ABSENT_SYMBOL)
    assert baseline_mod.vector_violations(
        {GUARD_WORK: baseline}, {GUARD_WORK: emptied}
    ) == [(GUARD_WORK, index + 1, "deleted")]


def test_identity_guard_detects_a_work_whose_vector_shrank():
    baseline = baseline_mod.POET_KIND_VECTORS[GUARD_WORK]
    shrunk = baseline[:-1]
    violations = baseline_mod.vector_violations({GUARD_WORK: baseline}, {GUARD_WORK: shrunk})
    assert violations == [(GUARD_WORK, len(shrunk) + 1, "work_shrank")]


def test_identity_guard_detects_a_vanished_work():
    baseline = baseline_mod.POET_KIND_VECTORS[GUARD_WORK]
    assert baseline_mod.vector_violations({GUARD_WORK: baseline}, {}) == [
        (GUARD_WORK, 0, "work_vanished")
    ]


def test_build_vectors_is_deterministic_and_order_independent():
    """Same records in any order must give the same vectors."""
    forwards = baseline_mod.build_vectors(collection_mod._RECORDS_BY_WORK)
    shuffled = {
        work: list(reversed(records)) for work, records in collection_mod._RECORDS_BY_WORK.items()
    }
    assert baseline_mod.build_vectors(shuffled) == forwards
    assert baseline_mod.build_vectors(collection_mod._RECORDS_BY_WORK) == forwards
    assert forwards == baseline_mod.POET_KIND_VECTORS


def test_build_vectors_uses_the_verse_number_not_the_id_prefix():
    """Several works store an id prefix that differs from the work id."""
    records = {"ainthinai-aimpathu": [{"id": "ainthinaiaimpathu_002", "poet": "கபிலர்"}]}
    assert baseline_mod.build_vectors(records) == {"ainthinai-aimpathu": ".N"}


@pytest.mark.parametrize("bad_id", ["no_suffix", "work_", "work_abc", "", None])
def test_build_vectors_fails_loudly_on_a_malformed_id(bad_id):
    with pytest.raises(ValueError, match="numeric suffix"):
        baseline_mod.build_vectors({"w": [{"id": bad_id, "poet": "கபிலர்"}]})


def test_build_vectors_fails_loudly_on_a_duplicate_verse_number():
    records = {"w": [{"id": "w_001", "poet": "கபிலர்"}, {"id": "x_001", "poet": "பரணர்"}]}
    with pytest.raises(ValueError, match="duplicate verse number"):
        baseline_mod.build_vectors(records)


@pytest.mark.parametrize("bad_id", ["w_0", "w_000", "w_0000"])
def test_build_vectors_rejects_a_verse_number_of_zero(bad_id):
    """A work containing only verse number 0 must be rejected, not indexed.

    ``vector[number - 1]`` would write index ``-1``: with no other record that
    raises ``IndexError``, and alongside real verses it would silently absorb the
    record onto the last position.
    """
    with pytest.raises(ValueError, match="below 1"):
        baseline_mod.build_vectors({"w": [{"id": bad_id, "poet": "கபிலர்"}]})


def test_build_vectors_rejects_zero_alongside_a_real_verse():
    records = {
        "w": [
            {"id": "w_000", "poet": "கபிலர்"},
            {"id": "w_003", "poet": "பரணர்"},
        ]
    }
    with pytest.raises(ValueError, match="below 1"):
        baseline_mod.build_vectors(records)


@pytest.mark.parametrize("bad_id", ["w_-3", "w_-001"])
def test_build_vectors_rejects_a_negative_verse_number_as_a_malformed_id(bad_id):
    """``\\d+`` cannot match a sign, so negative numbers never reach the range check."""
    with pytest.raises(ValueError, match="numeric suffix"):
        baseline_mod.build_vectors({"w": [{"id": bad_id, "poet": "கபிலர்"}]})


def test_vector_indexing_is_one_based_for_verse_one_top_verse_and_a_gap():
    """Pin the 1-based contract: index ``i`` holds verse ``i + 1``.

    Uses ``kurunthokai`` because it has both ends populated and a real gap in the
    middle, so the three boundary facts are provable from committed data. Records
    are looked up by verse number, not by formatted id, so zero-padding changes
    cannot make this pass by accident.
    """
    baseline = baseline_mod.POET_KIND_VECTORS[GUARD_WORK]
    by_number = {
        int(str(record["id"]).rsplit("_", 1)[1]): record
        for record in collection_mod._RECORDS_BY_WORK[GUARD_WORK]
    }
    highest = max(by_number)

    assert len(baseline) == highest, "one symbol per verse number, no off-by-one"
    assert 1 in by_number, "verse 1 must exist for the low boundary to be meaningful"

    # verse 1 -> index 0
    assert baseline[0] == CLASS_SYMBOLS[collection_mod._poet_kind(by_number[1].get("poet"))]
    # highest verse -> index -1
    assert baseline[-1] == CLASS_SYMBOLS[collection_mod._poet_kind(by_number[highest].get("poet"))]
    # a missing verse -> '.' at its own index, and it is the only absent position
    assert 320 not in by_number
    assert baseline[319] == ABSENT_SYMBOL
    assert [index + 1 for index, char in enumerate(baseline) if char == ABSENT_SYMBOL] == [320]

    # every other record still sits exactly at its own verse number
    mismatches = [
        number
        for number, record in by_number.items()
        if baseline[number - 1] != CLASS_SYMBOLS[collection_mod._poet_kind(record.get("poet"))]
    ]
    assert mismatches == []


def test_regenerate_reproduces_the_committed_baseline():
    """The committed literal must equal a fresh build from the corpus.

    ``regenerate()`` reads the corpus, so this test fails when the committed
    block is stale or hand-edited. Comparing ``regenerate()`` against the literal
    it just formatted would be a tautology — that is why the corpus is passed in.
    """
    namespace: dict[str, object] = {}
    exec(baseline_mod.regenerate(collection_mod._RECORDS_BY_WORK), namespace)  # noqa: S102
    assert namespace["POET_KIND_VECTORS"] == baseline_mod.POET_KIND_VECTORS


def test_regenerate_detects_a_stale_committed_baseline(monkeypatch):
    """Prove the test above can fail: stale vectors must not round-trip."""
    stale = dict(baseline_mod.POET_KIND_VECTORS)
    stale["kurunthokai"] = "." + stale["kurunthokai"][1:]
    monkeypatch.setattr(baseline_mod, "POET_KIND_VECTORS", stale)
    namespace: dict[str, object] = {}
    exec(baseline_mod.regenerate(collection_mod._RECORDS_BY_WORK), namespace)  # noqa: S102
    assert namespace["POET_KIND_VECTORS"] != stale


def test_regeneration_reproduces_the_committed_block_byte_for_byte():
    """The documented refresh must be paste-able, not merely value-equal. (#203 S3)

    ``render()`` emits the type annotation, so the regenerated block appears
    verbatim in the module. This is the claim the docstring makes about refreshing
    the baseline, and a values-only comparison cannot see a dropped annotation.
    """
    source = Path(baseline_mod.__file__).read_text(encoding="utf-8")
    assert baseline_mod.regenerate(collection_mod._RECORDS_BY_WORK) in source


def test_numbering_scheme_does_not_accept_boolean_locators():
    """``True`` is an ``int``; it must not read as a line locator. (#203 nit)"""
    records = [{"lineStart": True, "lineEnd": True}]
    assert collection_mod._numbering_facts(records, None)["scheme"] == "none"


def test_regenerate_output_is_stable_across_calls():
    corpus = collection_mod._RECORDS_BY_WORK
    assert baseline_mod.regenerate(corpus) == baseline_mod.regenerate(corpus)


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


def test_wrong_manifest_count_is_reported_as_a_discrepancy(monkeypatch, tmp_path):
    manifest = json.loads(collection_mod.MANIFEST_FILE.read_text(encoding="utf-8"))
    manifest["versesPerPoem"]["kurunthokai"] = 399
    written = tmp_path / "manifest.json"
    written.write_text(json.dumps(manifest), encoding="utf-8")
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", written)

    profile = get_collection_profile("kurunthokai")
    assert profile["corpusCount"] == 400
    assert profile["consistency"]["consistent"] is False
    discrepancy = next(
        check for check in profile["consistency"]["discrepancies"] if check["source"] == "manifest"
    )
    assert discrepancy["value"] == 399
    assert discrepancy["expected"] == 400
    assert discrepancy["status"] == "discrepancy"


# --------------------------------------------------------------------------- #
# #194 — a regenerated artefact must be visible without a restart
# --------------------------------------------------------------------------- #


def _checks(profile) -> dict:
    return {check["source"]: check for check in profile["consistency"]["checks"]}


def test_a_regenerated_manifest_is_visible_to_a_second_call(monkeypatch, tmp_path):
    """The import-time copy is exactly the bug: a later call must see the new file.

    The two payloads differ in length as well as in content, so the (mtime, size)
    cache key changes whether or not the filesystem clock is coarse.
    """
    written = tmp_path / "manifest.json"
    written.write_text(json.dumps({"versesPerPoem": {"kurunthokai": 400}}), encoding="utf-8")
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", written)

    first = get_collection_profile("kurunthokai")
    assert first["provenance"]["manifest"]["available"] is True
    assert _checks(first)["manifest"]["value"] == 400
    assert _checks(first)["manifest"]["status"] == "match"

    written.write_text(
        json.dumps(
            {
                "versesPerPoem": {"kurunthokai": 399},
                "poetCoveragePerPoem": {"kurunthokai": {"withPoet": 0}},
            }
        ),
        encoding="utf-8",
    )

    second = get_collection_profile("kurunthokai")
    assert _checks(second)["manifest"]["value"] == 399, "a regeneration was invisible"
    assert _checks(second)["manifest"]["status"] == "discrepancy"


def test_a_regenerated_graph_is_visible_to_a_second_call(monkeypatch, tmp_path):
    """A regeneration whose mtime moves must not be served from the cache.

    The rewrite is deliberately the same length (``400`` -> ``399``), which is
    the case ``artifact_cache`` documents as undetectable when the timestamp does
    not move as well - on Windows ``st_ctime`` is creation time and two writes in
    the same tick collide, which made this test fail roughly once in three runs.
    The timestamp is therefore forced here: the test asserts the cache re-checks
    the file, not that the clock is fine-grained.
    """
    written = tmp_path / "graph.json"
    written.write_text(
        json.dumps({"nodes": [{"id": "poem:kurunthokai", "weight": 400}], "edges": []}),
        encoding="utf-8",
    )
    monkeypatch.setattr(graph_mod, "GRAPH_FILE", written)

    first = get_collection_profile("kurunthokai")
    assert first["provenance"]["graph"]["available"] is True
    assert _checks(first)["graph"]["value"] == 400

    written.write_text(
        json.dumps({"nodes": [{"id": "poem:kurunthokai", "weight": 399}], "edges": []}),
        encoding="utf-8",
    )
    stamp = os.stat(written).st_mtime_ns + 1_000_000_000  # a second later
    os.utime(written, ns=(stamp, stamp))

    second = get_collection_profile("kurunthokai")
    assert _checks(second)["graph"]["value"] == 399, "a regeneration was invisible"
    assert _checks(second)["graph"]["status"] == "discrepancy"


def test_an_empty_manifest_is_not_reported_as_a_missing_one(monkeypatch, tmp_path):
    """``bool({})`` was false, so an empty file read as absent (#194)."""
    written = tmp_path / "manifest.json"
    written.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", written)

    empty = get_collection_profile("kurunthokai")["provenance"]["manifest"]
    assert (empty["exists"], empty["readable"], empty["available"]) == (True, True, False)

    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", MISSING_MANIFEST)
    missing = get_collection_profile("kurunthokai")["provenance"]["manifest"]
    assert (missing["exists"], missing["readable"], missing["available"]) == (
        False,
        False,
        False,
    )


@pytest.mark.parametrize("content", [None, "", "{", "[]", "null", "{}"])
def test_a_manifest_that_cannot_be_used_never_claims_to_be_available(
    monkeypatch, tmp_path, content
):
    if content is not None:
        written = tmp_path / "manifest.json"
        written.write_text(content, encoding="utf-8")
    else:
        written = MISSING_MANIFEST
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", written)

    profile = get_collection_profile("kurunthokai")
    provenance = profile["provenance"]["manifest"]
    assert provenance["available"] is False
    assert _checks(profile)["manifest"]["status"] == "unavailable"


@pytest.mark.parametrize("content", [None, "", "{", "[]", "null"])
def test_a_graph_that_cannot_be_used_never_claims_to_be_available(
    monkeypatch, tmp_path, content
):
    if content is not None:
        written = tmp_path / "graph.json"
        written.write_text(content, encoding="utf-8")
    else:
        written = tmp_path / "no-such-graph.json"
    monkeypatch.setattr(graph_mod, "GRAPH_FILE", written)

    profile = get_collection_profile("kurunthokai")
    provenance = profile["provenance"]["graph"]
    assert (provenance["exists"], provenance["readable"], provenance["available"]) == (
        content is not None,
        False,
        False,
    )
    assert _checks(profile)["graph"]["status"] == "unavailable"


@pytest.mark.parametrize(
    "content",
    [
        '{"nodes": "not-a-list", "edges": []}',
        '{"nodes": [], "edges": {"source": "poem:kurunthokai"}}',
        '{"nodes": ["poem:kurunthokai"], "edges": [7]}',
    ],
)
def test_a_graph_with_a_non_list_or_non_object_field_does_not_raise(
    monkeypatch, tmp_path, content
):
    """#217 edge case: a damaged graph shape raised on every profile call (#230).

    The profile is built on each request; a file that parses to something that
    is not a graph must be reported as unavailable, not raise AttributeError
    from the ``poem:<work>`` lookup.
    """
    written = tmp_path / "graph.json"
    written.write_text(content, encoding="utf-8")
    monkeypatch.setattr(graph_mod, "GRAPH_FILE", written)

    profile = get_collection_profile("kurunthokai")
    assert profile["provenance"]["graph"]["available"] is False
    assert _checks(profile)["graph"]["status"] == "unavailable"
    assert profile["corpusCount"] == 400


def test_every_generated_artefact_agrees_with_its_own_check():
    """One rule for all four: available ⟺ the cross-check could compare (#194).

    Reading the answer from the check is what makes the invariant hold for the
    cases that used to slip through — a readable manifest with no entry for this
    work, or a well-formed graph with no ``poem:<work>`` node.
    """
    profile = get_collection_profile("kurunthokai")
    checked = _checks(profile)
    pairs = {
        "manifest": "manifest",
        "datapackage": "datapackage",
        "combined": "combined_poet_attribution",
        "graph": "graph",
    }
    for source, check_source in pairs.items():
        provenance = profile["provenance"][source]
        assert {"exists", "readable", "available"} <= set(provenance), source
        assert provenance["available"] is (
            checked[check_source]["status"] != "unavailable"
        ), source


@pytest.mark.parametrize(
    "content",
    [
        None,
        "",
        "{",
        "[]",
        "null",
        "{}",
        # Readable and non-empty, but carries no entry for this work: the case
        # where a file-level `available` would contradict the check.
        '{"versesPerPoem": {"natrinai": 400}}',
        '{"versesPerPoem": {"kurunthokai": 400}}',
    ],
)
def test_manifest_provenance_cannot_contradict_its_check(
    monkeypatch, tmp_path, content
):
    if content is None:
        written = MISSING_MANIFEST
    else:
        written = tmp_path / "manifest.json"
        written.write_text(content, encoding="utf-8")
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", written)

    profile = get_collection_profile("kurunthokai")
    provenance = profile["provenance"]["manifest"]
    check = _checks(profile)["manifest"]
    assert provenance["available"] is (check["status"] != "unavailable")


@pytest.mark.parametrize(
    "content",
    [
        None,
        "",
        "{",
        "[]",
        "null",
        "{}",
        # Readable and well-formed, but no node for this work.
        '{"nodes": [{"id": "poem:natrinai", "weight": 400}], "edges": []}',
        '{"nodes": [{"id": "poem:kurunthokai", "weight": 400}], "edges": []}',
    ],
)
def test_graph_provenance_cannot_contradict_its_check(monkeypatch, tmp_path, content):
    written = tmp_path / "graph.json"
    if content is not None:
        written.write_text(content, encoding="utf-8")
    monkeypatch.setattr(graph_mod, "GRAPH_FILE", written)

    profile = get_collection_profile("kurunthokai")
    provenance = profile["provenance"]["graph"]
    check = _checks(profile)["graph"]
    assert provenance["available"] is (check["status"] != "unavailable")


# --------------------------------------------------------------------------- #
# #194 follow-up — the cache identity must survive a same-size replacement
# --------------------------------------------------------------------------- #
#
# The first shape of the cache keyed on (mtime_ns, size) only. On a filesystem
# whose timestamp does not advance between two writes, a replacement of equal
# size was invisible and the old payload kept being served. These tests pin the
# identity, not just the freshness happy path.

MANIFEST_400 = {"versesPerPoem": {"kurunthokai": 400}}
MANIFEST_399 = {"versesPerPoem": {"kurunthokai": 399}}


def _adopt_metadata(path, like) -> None:
    """Give ``path`` the same timestamps as ``like`` (cp -p / rsync -a / tar -p)."""
    os.utime(path, ns=(like.st_atime_ns, like.st_mtime_ns))


def _manifest_check(profile) -> dict:
    return _checks(profile)["manifest"]


def test_an_atomic_replacement_with_the_same_size_and_mtime_is_seen(monkeypatch, tmp_path):
    """The pipeline's manifest writer replaces the file via os.replace.

    A replacement of identical size whose timestamps were preserved (a copy, an
    image layer, a restore) must still be read. The inode is the only fact that
    distinguishes it, so the cache identity has to include one.
    """
    written = tmp_path / "manifest.json"
    written.write_text(json.dumps(MANIFEST_400), encoding="utf-8")
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", written)

    assert _manifest_check(get_collection_profile("kurunthokai"))["value"] == 400
    before = written.stat()

    replacement = tmp_path / "manifest.replacement"
    replacement.write_text(json.dumps(MANIFEST_399), encoding="utf-8")
    _adopt_metadata(replacement, before)
    os.replace(replacement, written)

    after = written.stat()
    assert after.st_size == before.st_size, "the test must not change the size"
    assert after.st_mtime_ns == before.st_mtime_ns, "the test must not change mtime"
    assert after.st_ino != before.st_ino, "os.replace should give a new inode"

    assert _manifest_check(get_collection_profile("kurunthokai"))["value"] == 399


@pytest.mark.skipif(
    sys.platform == "win32",
    reason="Windows st_ctime is the creation time, so an in-place rewrite that "
    "restores mtime is invisible to metadata there; see the module docstring.",
)
def test_a_same_size_in_place_rewrite_with_a_restored_mtime_is_seen(monkeypatch, tmp_path):
    """POSIX records a change time, so a write changes the identity even when
    the caller puts the old mtime back."""
    written = tmp_path / "manifest.json"
    written.write_text(json.dumps(MANIFEST_400), encoding="utf-8")
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", written)

    assert _manifest_check(get_collection_profile("kurunthokai"))["value"] == 400
    before = written.stat()

    written.write_text(json.dumps(MANIFEST_399), encoding="utf-8")
    _adopt_metadata(written, before)
    after = written.stat()
    assert after.st_ino == before.st_ino and after.st_size == before.st_size
    assert after.st_mtime_ns == before.st_mtime_ns

    assert _manifest_check(get_collection_profile("kurunthokai"))["value"] == 399


def test_the_cache_identity_includes_inode_and_change_time():
    """One key function for every consumer, and it must carry the facts that a
    same-size replacement can change: the inode and the change time."""
    from types import SimpleNamespace as Stat

    from avai.tools.artifact_cache import artifact_key

    base = dict(st_ino=11, st_ctime_ns=22, st_mtime_ns=33, st_size=44)
    assert artifact_key(Stat(**base)) == (11, 22, 33, 44)

    for changed in ("st_ino", "st_ctime_ns", "st_mtime_ns", "st_size"):
        other = dict(base, **{changed: base[changed] + 1})
        assert artifact_key(Stat(**other)) != artifact_key(Stat(**base)), changed


def test_the_cache_identity_degrades_where_those_facts_are_absent():
    """Not every filesystem reports an inode (FAT, some network shares) and C
    thickets without ``st_ctime_ns`` exist; the key must still work."""
    from types import SimpleNamespace as Stat

    from avai.tools.artifact_cache import artifact_key

    no_inode = Stat(st_ino=0, st_ctime_ns=0, st_mtime_ns=33, st_size=44)
    assert artifact_key(no_inode) == (0, 0, 33, 44)
    older = Stat(st_mtime_ns=33, st_size=44)  # no st_ino / st_ctime_ns at all
    assert artifact_key(older) == (0, 0, 33, 44)


def test_a_cached_read_does_not_re_read_the_file(monkeypatch, tmp_path):
    """The cache has to stay a cache: the second call must not parse again."""
    written = tmp_path / "manifest.json"
    written.write_text(json.dumps(MANIFEST_400), encoding="utf-8")
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", written)

    parsed = []
    real = collection_mod._parse_artifact

    def counting(path, expected_type):
        parsed.append(path)
        return real(path, expected_type)

    monkeypatch.setattr(collection_mod, "_parse_artifact", counting)
    for _ in range(3):
        assert _manifest_check(get_collection_profile("kurunthokai"))["value"] == 400

    assert parsed.count(written) == 1, f"manifest parsed {parsed.count(written)}x for 3 calls"


def test_deleting_and_recreating_an_artifact_invalidates_the_cache(monkeypatch, tmp_path):
    written = tmp_path / "manifest.json"
    written.write_text(json.dumps(MANIFEST_400), encoding="utf-8")
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", written)
    assert _manifest_check(get_collection_profile("kurunthokai"))["value"] == 400

    written.unlink()
    missing = get_collection_profile("kurunthokai")
    assert missing["provenance"]["manifest"]["exists"] is False
    assert _manifest_check(missing)["status"] == "unavailable"

    written.write_text(json.dumps(MANIFEST_399), encoding="utf-8")
    recreated = get_collection_profile("kurunthokai")
    assert recreated["provenance"]["manifest"]["exists"] is True
    assert _manifest_check(recreated)["value"] == 399


def test_a_change_during_the_call_cannot_split_provenance_from_the_check(
    monkeypatch, tmp_path
):
    """Provenance and the consistency check must describe one read. The file is
    rewritten the moment it has been parsed: a second read would see 999."""
    written = tmp_path / "manifest.json"
    written.write_text(json.dumps(MANIFEST_400), encoding="utf-8")
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", written)

    real = collection_mod._parse_artifact

    def rewrite_after_parse(path, expected_type):
        readable, payload = real(path, expected_type)
        if path == written:
            written.write_text(json.dumps({"versesPerPoem": {"kurunthokai": 999}}), encoding="utf-8")
        return readable, payload

    monkeypatch.setattr(collection_mod, "_parse_artifact", rewrite_after_parse)

    profile = get_collection_profile("kurunthokai")
    check = _manifest_check(profile)
    assert check["value"] == 400, "the profile mixed two reads of the manifest"
    assert profile["provenance"]["manifest"]["available"] is (
        check["status"] != "unavailable"
    ), "provenance and the check disagreed about the same file"


@pytest.mark.parametrize("content", ["{}", "{", "[]", None])
def test_missing_empty_and_malformed_manifests_keep_their_state(monkeypatch, tmp_path, content):
    """The identity change must not disturb the states that already worked."""
    if content is None:
        path = MISSING_MANIFEST
    else:
        path = tmp_path / "manifest.json"
        path.write_text(content, encoding="utf-8")
    monkeypatch.setattr(collection_mod, "MANIFEST_FILE", path)

    profile = get_collection_profile("kurunthokai")
    provenance = profile["provenance"]["manifest"]
    check = _manifest_check(profile)
    assert provenance["exists"] is (content is not None)
    assert provenance["readable"] is (content == "{}")
    assert provenance["available"] is False
    assert check["status"] == "unavailable"
    assert profile["consistency"]["consistent"] is True, "nothing disagreed, a source was unusable"

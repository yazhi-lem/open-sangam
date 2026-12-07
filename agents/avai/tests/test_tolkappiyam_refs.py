"""#155: the sutra mapping covers every curated முப்பொருள் value.

The mapping is reviewer-facing data; these checks keep it in step with
``conventions.json`` and stop anything being marked verified without review.
"""

import json

import pytest

from avai.tools.tinai import CONVENTIONS_FILE, KNOWLEDGE_DIR

REFS_FILE = KNOWLEDGE_DIR / "tolkappiyam_refs.json"


@pytest.fixture(scope="module")
def refs():
    return json.loads(REFS_FILE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def conventions():
    return json.loads(CONVENTIONS_FILE.read_text(encoding="utf-8"))


def _values(conventions):
    for tinai, block in conventions.items():
        mudhal = block["mudhalporul"]
        yield tinai, "mudhalporul", "nilam", mudhal["nilam"]
        for field in ("perumpozhudhu", "sirupozhudhu"):
            for value in mudhal[field]:
                yield tinai, "mudhalporul", field, value
        yield tinai, "uripporul", "ta", block["uripporul"]["ta"]
        for category, values in block["karupporul"].items():
            if category == "sources":
                continue
            for value in values:
                yield tinai, "karupporul", category, value


def test_every_curated_value_has_a_mapping_item(refs, conventions):
    mapped = {(i["tinai"], i["element"], i["field"], i["value"]) for i in refs["items"]}
    missing = [value for value in _values(conventions) if value not in mapped]
    assert not missing, missing


def test_no_item_points_at_a_value_that_is_gone(refs, conventions):
    current = set(_values(conventions))
    stale = [i for i in refs["items"] if (i["tinai"], i["element"], i["field"], i["value"]) not in current]
    assert not stale, stale


def test_statuses_and_sutra_keys_are_known(refs):
    for item in refs["items"]:
        assert item["status"] in refs["statuses"], item
        if item["sutra"] is not None:
            assert item["sutra"] in refs["sutras"], item


def test_unmapped_items_say_where_the_value_comes_from(refs):
    for item in refs["items"]:
        if item["status"] in {"not_in_tolkappiyam", "needs_reviewer_decision", "wording_differs"}:
            assert item["note"], item


def test_nothing_is_verified_without_a_checked_sutra_and_a_reviewer(refs):
    """Tripwire: no item is ``mapped_verified`` yet, so today this asserts
    nothing. A green run does not mean the data was reviewed; it fires once a
    reviewer starts marking items verified."""
    for item in refs["items"]:
        if item["status"] == "mapped_verified":
            sutra = refs["sutras"][item["sutra"]]
            assert sutra["text_checked"] and sutra["number_checked"], item
            assert item["native_review"] not in {"pending", "", None}, item

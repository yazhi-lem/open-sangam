"""A failed commentary scrape must not delete a stored urai (#186).

The four urai scrapers used to write ``poem_data["urai"] = None`` whenever a
page came back empty or failed its match check, so a re-scrape against a
broken source erased commentary a reader was already seeing. These tests pin
the merge rule and that each scraper goes through it.

Pure local: no network, no real corpus.
Run from backend/python/:

    pytest tests/test_urai_merge.py
"""

from pathlib import Path

import pytest

from scraper.urai_merge import MISSING, PRESERVED, UPDATED, merge_urai

SCRAPER_DIR = Path(__file__).resolve().parents[1] / "scraper"

# The scrapers that write a verse's urai. Imported lazily so a missing
# optional dependency names the file it broke.
SCRAPER_MODULES = (
    "scrape_akananuru_urai",
    "scrape_paripadal_urai",
    "scrape_pathitrupathu_urai",
    "extract_kalithokai_urai",
)


def test_a_fresh_extraction_replaces_the_stored_urai():
    record = {"urai": "பழைய உரை"}
    assert merge_urai(record, "புதிய உரை") == UPDATED
    assert record["urai"] == "புதிய உரை"


def test_an_empty_extraction_keeps_the_stored_urai():
    record = {"urai": "பழைய உரை"}
    assert merge_urai(record, None) == PRESERVED
    assert record["urai"] == "பழைய உரை"


def test_a_whitespace_extraction_also_keeps_the_stored_urai():
    record = {"urai": "பழைய உரை"}
    assert merge_urai(record, "  \n ") == PRESERVED
    assert record["urai"] == "பழைய உரை"


def test_a_verse_that_never_had_urai_still_records_none():
    record = {}
    assert merge_urai(record, None) == MISSING
    assert record["urai"] is None


@pytest.mark.parametrize("module_name", SCRAPER_MODULES)
def test_each_urai_scraper_merges_instead_of_assigning_none(module_name):
    module = __import__(f"scraper.{module_name}", fromlist=["merge_urai"])
    assert module.merge_urai is merge_urai
    source = (SCRAPER_DIR / f"{module_name}.py").read_text(encoding="utf-8")
    assert '["urai"] = None' not in source, (
        f"{module_name} assigns urai = None directly; use merge_urai (#186)"
    )

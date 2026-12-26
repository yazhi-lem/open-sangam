import json
import unicodedata

import pytest

from avai.tools import tinai as tinai_tool
from avai.tools.tinai import get_tinai_context, normalize_tinai

TINAIS = {"kurinji", "mullai", "marutam", "neytal", "palai"}
MUPPORUL_KEYS = ("mudhalporul", "karupporul", "uripporul")


def test_get_tinai_context_known():
    # Snapshot of data/knowledge/tinai_context.json. The five tiṇai counts must
    # add up to the number of records carrying a known tiṇai (2,334 of 6,167).
    context = get_tinai_context("kurinji")
    assert context["verseCount"] == 587
    assert "topPoets" in context
    assert "attested" in context
    assert context["mudhalporul"]["nilam"]
    assert context["uripporul"]["ta"]
    assert context["karupporul"]["deity"] == ["முருகன்"]


def test_get_tinai_context_unknown():
    result = get_tinai_context("not_a_tinai")
    assert "error" in result


def test_mupporul_is_sourced_from_its_own_curated_file():
    # The generated tinai_context.json is rebuilt from scratch by
    # backend/python/knowledge/build_graph.py; the curated முப்பொருள் data
    # lives beside it so a rebuild cannot drop it.
    assert tinai_tool.CONVENTIONS_FILE.exists()
    curated = json.loads(tinai_tool.CONVENTIONS_FILE.read_text(encoding="utf-8"))
    assert set(curated) == TINAIS
    for tinai in TINAIS:
        for key in MUPPORUL_KEYS:
            assert curated[tinai][key]


def test_regenerated_tinai_context_still_yields_mupporul(monkeypatch):
    """After build_graph strips mupporul from tinai_context.json, the tool must
    still attach it — generated fields from one file, curated fields from the other."""
    stripped = {
        tinai: {k: v for k, v in entry.items() if k not in MUPPORUL_KEYS}
        for tinai, entry in tinai_tool._TINAI_CONTEXT.items()
    }
    monkeypatch.setattr(tinai_tool, "_TINAI_CONTEXT", stripped)

    context = tinai_tool.get_tinai_context("kurinji")

    assert "verseCount" in context and context["verseCount"] > 0  # generated half
    assert "attested" in context
    assert context["mudhalporul"]["nilam"]  # curated half
    assert context["uripporul"]["ta"]
    assert context["karupporul"]["deity"] == ["முருகன்"]

@pytest.mark.parametrize(
    "raw,expected",
    [
        ("kurinji", "kurinji"),
        ("Kurinji", "kurinji"),
        ("  MULLAI  ", "mullai"),
        ("kurunji", "kurinji"),
        ("marutham", "marutam"),
        ("neythal", "neytal"),
        ("குறிஞ்சி", "kurinji"),
        (unicodedata.normalize("NFD", "குறிஞ்சி"), "kurinji"),
        ("முல்லை", "mullai"),
        ("மருதம்", "marutam"),
        ("நெய்தல்", "neytal"),
        ("பாலை", "palai"),
    ],
)
def test_normalize_tinai_supported_inputs(raw, expected):
    assert normalize_tinai(raw) == expected
    assert get_tinai_context(raw) == get_tinai_context(expected)


@pytest.mark.parametrize("raw", ["unknown", "Unknown", "not_a_tinai"])
def test_normalize_tinai_preserves_unsupported_values(raw):
    assert normalize_tinai(raw) == raw.strip().lower()
    result = get_tinai_context(raw)
    assert "error" in result
    assert repr(raw) in result["error"]


def test_tinai_invalid_name():
    result = get_tinai_context("nonexistent")
    assert "error" in result


def test_unknown_tinai_still_errors():
    result = get_tinai_context("unknown")
    assert "error" in result


def test_puram_category_recognized_without_mupporul():
    result = get_tinai_context("புறம்")
    assert result["category"] == "puram"
    assert result["recognized"] is True
    assert result["structuredMupporulRecorded"] is False
    assert result["structuredMupporul"] is None
    assert "mudhalporul" not in result


def test_puram_category_vetchi_recognized_without_mupporul():
    result = get_tinai_context("வெட்சி")
    assert result["category"] == "puram"
    assert result["structuredMupporulRecorded"] is False
    assert result["taxonomy"]["listedInTolkappiyamPuram7"] is True
    assert result["taxonomy"]["listedInPurapporulVenbamalai12"] is True


def test_puram_category_karanthai_recognized_as_pvv_only():
    result = get_tinai_context("karanthai")
    assert result["category"] == "puram"
    assert result["structuredMupporulRecorded"] is False
    assert "purapporul_venbamalai_12" in result["taxonomy"]
    assert "purananooru_porul_venbamalai_12" not in result["taxonomy"]
    assert result["taxonomy"]["listedInTolkappiyamPuram7"] is False
    assert result["taxonomy"]["listedInPurapporulVenbamalai12"] is True

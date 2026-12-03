import json

from avai.tools import tinai as tinai_tool
from avai.tools.tinai import get_tinai_context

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

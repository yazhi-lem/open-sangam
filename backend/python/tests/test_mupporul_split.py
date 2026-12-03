"""Contract: generated tiṇai context vs. curated முப்பொருள் data.

``build_graph.py`` rebuilds ``data/knowledge/tinai_context.json`` from scratch on
every run and writes only ``verseCount`` / ``topPoets`` / ``poemBreakdown`` /
``attested`` / ``sampleVerses``. The hand-curated முப்பொருள் (``mudhalporul`` /
``karupporul`` / ``uripporul``) therefore lives in its own file,
``data/knowledge/conventions.json``, which the miner never reads or writes.

These tests fail if the curated data is ever folded back into the generated file
(where the next rebuild would silently drop it) or if the miner starts writing
the curated file.

No network, no writes to the real corpus. Run from backend/python/:

    pytest tests/test_mupporul_split.py
"""

import hashlib
import json
import shutil
from pathlib import Path

from knowledge import build_graph

KNOWLEDGE = Path(__file__).resolve().parents[3] / "data" / "knowledge"
TINAI_CONTEXT = KNOWLEDGE / "tinai_context.json"
CONVENTIONS = KNOWLEDGE / "conventions.json"

TINAIS = ("kurinji", "mullai", "marutam", "neytal", "palai")
MUPPORUL_KEYS = ("mudhalporul", "karupporul", "uripporul")

# The thirteen Tolkappiyam karupporul categories carried by the curated data.
KARU_CATEGORIES = (
    "deity", "people", "food", "village", "water", "tree", "flower",
    "bird", "animal", "drum", "yazh", "pan", "work",
)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _sources(section: dict) -> list[dict]:
    return [s for s in (section.get("sources") or []) if s.get("url") and s.get("transcription_checked")]


def test_mupporul_lives_in_its_own_curated_file():
    assert CONVENTIONS.exists(), (
        "data/knowledge/conventions.json is missing — the curated முப்பொருள் data "
        "must not live in the generated tinai_context.json"
    )
    data = json.loads(CONVENTIONS.read_text(encoding="utf-8"))
    assert set(data) == set(TINAIS)

    for tinai in TINAIS:
        entry = data[tinai]
        for key in MUPPORUL_KEYS:
            assert key in entry, f"{tinai}: {key} missing"
            assert _sources(entry[key]), f"{tinai}.{key}: no transcribed source"

        assert entry["mudhalporul"]["nilam"].strip()
        assert entry["mudhalporul"]["perumpozhudhu"]
        assert entry["mudhalporul"]["sirupozhudhu"]
        assert entry["uripporul"]["ta"].strip()
        for category in KARU_CATEGORIES:
            assert entry["karupporul"][category], f"{tinai}.karupporul.{category} is empty"


def test_generated_tinai_context_carries_no_mupporul_keys():
    context = json.loads(TINAI_CONTEXT.read_text(encoding="utf-8"))
    assert set(context) >= set(TINAIS)
    for tinai in TINAIS:
        for key in MUPPORUL_KEYS:
            assert key not in context[tinai], (
                f"{tinai}.{key} is still in the generated tinai_context.json; "
                "it belongs in conventions.json or the next build_graph run will drop it"
            )


def test_build_graph_regeneration_never_touches_conventions_json(tmp_path, monkeypatch):
    """The miner must rewrite tinai_context.json and leave conventions.json alone."""
    poem_dir = tmp_path / "texts" / "kuruntokai"
    poem_dir.mkdir(parents=True)
    (poem_dir / "001.json").write_text(
        json.dumps(
            [
                {
                    "id": "kurunthokai_1",
                    "poem": "kuruntokai",
                    "number": 1,
                    "poet": "கபிலர்",
                    "tinai": "kurinji",
                    "sangamTamil": "மலைமகள் மயிலைப் போல்",
                }
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    out = tmp_path / "knowledge"
    out.mkdir()
    shutil.copy(CONVENTIONS, out / "conventions.json")
    before = _sha(out / "conventions.json")

    monkeypatch.setattr(build_graph, "TEXTS", tmp_path / "texts")
    monkeypatch.setattr(build_graph, "OUT", out)
    build_graph.main()

    assert (out / "tinai_context.json").exists()
    assert (out / "graph.json").exists()
    assert _sha(out / "conventions.json") == before, "build_graph overwrote the curated conventions.json"

    regenerated = json.loads((out / "tinai_context.json").read_text(encoding="utf-8"))
    for tinai, entry in regenerated.items():
        for key in MUPPORUL_KEYS:
            assert key not in entry, f"build_graph emitted {tinai}.{key}"

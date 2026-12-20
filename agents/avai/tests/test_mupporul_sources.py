"""The source model must not let the data claim a review it cannot show.

`MupporulSource.source_reviewed` is the flag #155 turns on once a Tamil reviewer
has checked a value against a Tolkappiyam edition. A bare boolean is not a
source, so the model requires the reviewer, the date and the edition whenever
the flag is true — and this file also pins the current state: nothing in the
shipped data is reviewed yet.
"""

import json
from pathlib import Path

import pytest

from avai.schemas import MudhalPorul, MupporulKaru, Urpporul
from avai.tools.tinai import get_tinai_context

TINAIS = ("kurinji", "mullai", "marutam", "neytal", "palai")
CONVENTIONS = Path(__file__).resolve().parents[3] / "data" / "knowledge" / "conventions.json"


def _sources(tinai: str):
    data = json.loads(CONVENTIONS.read_text(encoding="utf-8"))
    for section in ("mudhalporul", "karupporul", "uripporul"):
        for source in data[tinai][section].get("sources") or []:
            yield section, source


def test_a_reviewed_source_without_a_reviewer_is_rejected():
    with pytest.raises(ValueError, match="reviewed_by"):
        MudhalPorul(nilam="மலை", sources=[{"source_id": "x", "source_reviewed": True}])


def test_a_reviewed_source_without_an_edition_is_rejected():
    with pytest.raises(ValueError, match="edition or sutra"):
        MudhalPorul(
            nilam="மலை",
            sources=[
                {
                    "source_id": "x",
                    "source_reviewed": True,
                    "reviewed_by": "ஒரு மதிப்பாய்வாளர்",
                    "reviewed_on": "2026-12-08",
                }
            ],
        )


def test_a_reviewed_source_that_names_its_reviewer_is_accepted():
    source = MudhalPorul(
        nilam="மலை",
        sources=[
            {
                "source_id": "tolkappiyam_akattinaiyiyal_s5",
                "source_reviewed": True,
                "reviewed_by": "ஒரு மதிப்பாய்வாளர்",
                "reviewed_on": "2026-12-08",
                "edition": "ஒரு அச்சுப் பதிப்பு",
                "sutra": "5",
            }
        ],
    ).sources[0]

    assert source.source_reviewed is True
    assert source.sutra == "5"


def test_a_reviewed_source_in_the_shipped_data_names_its_evidence():
    """#155 flips `source_reviewed`; when it does, the shipped file must say what
    the reviewer checked it against.

    This used to be `test_nothing_in_the_shipped_data_claims_a_review`, which
    asserted every shipped source was unreviewed. That made the suite go red on
    the day a reviewer signed a value, blocking the sign-off it was written to
    guard (#214). The shipped data is validated by the schema in
    `test_the_curated_data_builds_the_contract_models` below, so a bare `true`
    still cannot ship; this names the missing field instead of banning the flip.
    """
    for tinai in TINAIS:
        for section, source in _sources(tinai):
            if not source["source_reviewed"]:
                continue
            assert source.get("reviewed_by"), f"{tinai}.{section}: {source['source_id']} has no reviewer"
            assert source.get("reviewed_on"), f"{tinai}.{section}: {source['source_id']} has no date"
            assert source.get("edition") or source.get("sutra"), (
                f"{tinai}.{section}: {source['source_id']} names no edition or sutra"
            )


def test_the_curated_data_builds_the_contract_models():
    """`review` blocks are review notes, not API fields, so the model ignores them."""
    for tinai in TINAIS:
        context = get_tinai_context(tinai)
        assert "error" not in context

        mudhal = MudhalPorul(**context["mudhalporul"])
        karu = MupporulKaru(**context["karupporul"])
        uri = Urpporul(**context["uripporul"])

        assert mudhal.nilam.strip()
        assert mudhal.sources and karu.sources and uri.sources
        for sources in (mudhal.sources, karu.sources, uri.sources):
            assert any(s.source_type == "primary_text_transcription" for s in sources), (
                f"{tinai}: a section has no Tolkappiyam citation"
            )
            for source in sources:
                assert source.quote, f"{tinai}: {source.source_id} has no quote"
                assert source.quote_scope in {"value", "sutra", "section"}

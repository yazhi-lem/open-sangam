"""#157: the structured ``adk eval`` set stays valid without a model."""

import json

from avai.evals.adk_evalset import CATEGORIES, EVALSET_FILE, check_evalset


def test_evalset_passes_offline_checks():
    report = check_evalset()
    assert report["cases"] >= 12
    assert set(report["per_category"]) == set(CATEGORIES)


def test_every_pulavar_specialist_has_a_routing_case():
    data = json.loads(EVALSET_FILE.read_text(encoding="utf-8"))
    handed_to = {
        call["name"]
        for case in data["eval_cases"]
        for turn in case["conversation"]
        for call in turn["intermediate_data"]["tool_uses"]
    }
    assert {"avvaiyar", "kapilar", "paranar", "tholkappiyar"} <= handed_to

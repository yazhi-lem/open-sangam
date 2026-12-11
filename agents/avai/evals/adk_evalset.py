"""Offline checks for the structured ``adk eval`` set (#157).

``avai_v1.evalset.json`` is run live with::

    cd agents
    adk eval avai avai/evals/avai_v1.evalset.json \
        --config_file_path avai/evals/test_config.json

The live run needs a provider key for the council and for the rubric judge.
This module checks what can be checked without a model, so the set cannot rot:

* the file parses as an ADK ``EvalSet`` and the config as an ``EvalConfig``;
* every case id starts with one of the five categories, and each category has
  at least two cases;
* each case's expected hand-off matches ``avai.routing`` (the same router both
  doors use) — the convener's own cases expect no hand-off;
* every reference answer is தனித்தமிழ் by ``verify_tamil_purity``.
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from ..citation_validator import verify_tamil_purity
from ..routing import route_to_pulavar

EVALS_DIR = Path(__file__).resolve().parent
EVALSET_FILE = EVALS_DIR / "avai_v1.evalset.json"
CONFIG_FILE = EVALS_DIR / "test_config.json"
CATEGORIES = ("routing", "citation", "abstention", "purity", "mupporul")
CONVENER = "nakkirar"


def _text(content) -> str:
    return "".join(part.text or "" for part in (content.parts or []))


def check_evalset() -> dict:
    """Validate the eval set; raise ``AssertionError`` on the first problem."""
    from google.adk.evaluation.eval_config import EvalConfig
    from google.adk.evaluation.eval_set import EvalSet

    eval_set = EvalSet.model_validate_json(EVALSET_FILE.read_text(encoding="utf-8"))
    EvalConfig.model_validate_json(CONFIG_FILE.read_text(encoding="utf-8"))

    ids = [case.eval_id for case in eval_set.eval_cases]
    assert len(ids) == len(set(ids)), "duplicate eval ids"

    per_category: Counter[str] = Counter()
    for case in eval_set.eval_cases:
        category = case.eval_id.split("_", 1)[0]
        assert category in CATEGORIES, f"{case.eval_id}: unknown category"
        per_category[category] += 1
        assert case.conversation, f"{case.eval_id}: empty conversation"
        for invocation in case.conversation:
            question = _text(invocation.user_content)
            routed = route_to_pulavar(question)
            tools = [call.name for call in invocation.intermediate_data.tool_uses]
            if routed == CONVENER:
                assert not tools, f"{case.eval_id}: convener case expects no hand-off"
            else:
                assert tools[:1] == [routed], f"{case.eval_id}: expected {routed}, set says {tools}"
            reference = _text(invocation.final_response)
            report = verify_tamil_purity(reference)
            assert report.is_pure, f"{case.eval_id}: reference not pure: {report.offending_terms}"
            assert invocation.rubrics, f"{case.eval_id}: no rubric"

    missing = [c for c in CATEGORIES if per_category[c] < 2]
    assert not missing, f"categories with <2 cases: {missing}"
    return {"cases": len(ids), "per_category": dict(per_category)}


__all__ = ["EVALSET_FILE", "CONFIG_FILE", "CATEGORIES", "check_evalset"]

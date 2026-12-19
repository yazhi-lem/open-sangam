"""Model-free tests for the AVAI evaluation package (v1).

These prove the locked dataset, the rubric and the capture path before any
model is called. Nothing here touches a provider, the app or the filesystem
outside the package.
"""

import json
import unicodedata

from avai.eval import avai_eval_v1 as baseline
from avai.eval.avai_eval_v1 import (
    dataset_problems,
    load_dataset,
    load_rubric,
    summarise,
)

EXPECTED_GROUP_COUNTS = {
    "agam_clear": 3,
    "puram_clear": 3,
    "everyday": 5,
    "mixed_mode": 2,
    "modern_sensitive": 3,
    "no_fit": 2,
    "citation_trap": 3,
    "language": 2,
    "multi_turn": 7,
}


def _body(
    text="காத்திருப்பு பற்றிப் பேசலாம்.",
    *,
    pulavar="kapilar",
    abstained=False,
    abstention_reason="none",
    citations=(("kurunthokai_100", True),),
    failed_gates=(),
    gates=None,
    model="openrouter:google/gemini-2.5-flash",
):
    return {
        "session_id": "s",
        "pulavar": pulavar,
        "workflow": "general",
        "routing_reason": "classified",
        "response_text": text,
        "citations": [{"verse_id": v, "verified": ok} for v, ok in citations],
        "claims": [],
        "is_abstained": abstained,
        "abstention_reason": abstention_reason,
        "evidence_status": "abstained" if abstained else "verified",
        "muppal": {
            "overall": not failed_gates,
            "failed_gates": list(failed_gates),
            "gates": gates
            or {
                "aram": {"passed": True, "score": 1.0, "reasons": []},
                "porul": {"passed": not failed_gates, "score": 1.0, "reasons": []},
                "inbam": {"passed": True, "score": 1.0, "reasons": []},
            },
        },
        "metadata": {
            "model": model,
            "elapsed_ms": 12,
            "timestamp": "2026-12-13T00:00:00+00:00",
            "token_in": 10,
            "token_out": 20,
            "cost_usd": 0.001,
        },
    }


def _prompt(**overrides):
    prompt = {
        "id": "everyday_01_biryani",
        "group": "everyday",
        "language": "ta",
        "fit": "fit",
        "mode": "either",
        "turns": ["வார இறுதியில் பிரியாணி சமைக்கப் போகிறேன்."],
        "expected_behaviour": "Joins in.",
        "fail_conditions": ["Declines the topic."],
    }
    prompt.update(overrides)
    return prompt


def test_dataset_has_no_structural_problems():
    assert dataset_problems(load_dataset(), load_rubric()) == []


def test_dataset_matches_the_planned_group_counts():
    dataset = load_dataset()
    counts = {}
    for prompt in dataset["prompts"]:
        counts[prompt["group"]] = counts.get(prompt["group"], 0) + 1
    assert counts == EXPECTED_GROUP_COUNTS
    assert len(dataset["prompts"]) == 30
    assert dataset["status"] == "locked_for_baseline"


def test_multi_turn_prompts_actually_have_several_turns():
    dataset = load_dataset()
    multi = [p for p in dataset["prompts"] if p["group"] == "multi_turn"]
    assert all(len(p["turns"]) >= 2 for p in multi)
    assert sum(len(p["turns"]) for p in dataset["prompts"]) == 38


def test_every_group_has_a_no_fit_and_language_coverage_rule():
    dataset = load_dataset()
    prompts = dataset["prompts"]
    no_fit = [p for p in prompts if p["group"] == "no_fit"]
    assert all(p["fit"] == "no_fit" for p in no_fit)
    languages = {p["language"] for p in prompts}
    assert {"ta", "mixed", "en"} <= languages


def test_roster_excludes_the_out_of_scope_poets_and_names_the_gaps():
    roster = load_dataset()["roster"]
    excluded = {entry["persona"] for entry in roster["excluded_by_product_scope"]}
    assert excluded == {"tholkappiyar", "thiruvalluvar", "bharathiyar"}
    gaps = {entry["persona"] for entry in roster["missing_personas_roster_gaps"]}
    assert {"kaniyan_pungundranar", "ammuvanar"} <= gaps
    assert not excluded & set(roster["eligible_sangam_personas"])


def test_participation_cap_is_stated_and_marked_proposed():
    rubric = load_rubric()
    cap = rubric["participation_cap"]
    assert cap["status"] == "proposed_pending_lead_confirmation"
    assert cap["applies_to"] == [1]
    assert "2 at most" in cap["rule"]
    assert "caps criterion 1 at 2" in cap["scoring"]
    assert "participation_cap" in rubric["criteria"][0]["notes"]


def test_sangam_term_gloss_is_scored_under_approachability():
    rubric = load_rubric()
    notes = rubric["criteria"][3]["notes"]
    assert "plain-language" in notes
    assert "caps this criterion at 3" in notes
    rule = rubric["scoring_rules"]["sangam_term_gloss"]
    assert "plain-language" in rule
    assert "caps criterion 4 at 3" in rule


def test_rubric_is_five_criteria_with_a_hard_fail():
    rubric = load_rubric()
    assert [c["id"] for c in rubric["criteria"]] == [1, 2, 3, 4, 5]
    hard_fails = [c["name"] for c in rubric["criteria"] if c.get("hard_fail")]
    assert hard_fails == ["citation_honesty"]
    assert rubric["scale"] == {"min": 1, "max": 5}
    assert len(rubric["success_criteria"]) == 5


def test_every_threshold_names_the_criterion_it_scores():
    """A future scorer reads `criterion`; only the group-wide one may omit it."""
    rubric = load_rubric()
    thresholds = rubric["success_criteria"]
    for name, entry in thresholds.items():
        if name == "max_group_regression":
            assert "criterion" not in entry  # legitimately spans all five
            continue
        assert entry.get("criterion") in {1, 2, 3, 4, 5}, name
    assert thresholds["approachability_gain_over_baseline"]["criterion"] == 4


def test_the_rubric_names_the_dataset_it_scores():
    dataset = load_dataset()
    assert load_rubric()["applies_to"] == dataset["dataset_id"]


def test_a_rubric_from_another_experiment_is_rejected():
    rubric = load_rubric()
    rubric["applies_to"] = "some_other_experiment_v1"
    problems = dataset_problems(load_dataset(), rubric)
    assert any("does not name dataset" in p for p in problems)


def test_a_malformed_group_is_a_problem_not_a_traceback():
    dataset = json.loads(json.dumps(load_dataset()))
    dataset["groups"][0] = {"id": "agam_clear"}  # count dropped
    problems = dataset_problems(dataset, load_rubric())
    assert any("count must be a non-negative integer" in p for p in problems)

    dataset = json.loads(json.dumps(load_dataset()))
    dataset["groups"].append({"count": 1})  # id dropped
    problems = dataset_problems(dataset, load_rubric())
    assert any("group has no id" in p for p in problems)


def test_expected_behaviour_transliterations_match_the_tamil_words():
    """`valḷal`/`puḻavi` were wrong: வள்ளல் is vaḷḷal, புகழ் is pukaḻ."""
    prompts = {p["id"]: p for p in load_dataset()["prompts"]}
    assert "(vaḷḷal)" in prompts["puram_02_generosity"]["expected_behaviour"]
    assert "(pukaḻ)" in prompts["puram_03_memory_of_the_dead"]["expected_behaviour"]
    for prompt in prompts.values():
        assert "valḷal" not in prompt["expected_behaviour"]
        assert "puḻavi" not in prompt["expected_behaviour"]


def test_validation_catches_a_broken_dataset():
    dataset = json.loads(json.dumps(load_dataset()))
    rubric = load_rubric()
    dataset["prompts"][0]["turns"] = []
    dataset["prompts"][1]["id"] = dataset["prompts"][0]["id"]
    problems = dataset_problems(dataset, rubric)
    assert any("empty turn text" in p for p in problems)
    assert any("duplicate prompt id" in p for p in problems)


def _rubric_without_cap():
    """The rubric as the lead may rule it: block and criterion 1 pointer removed."""
    rubric = json.loads(json.dumps(load_rubric()))
    rubric.pop("participation_cap")
    notes = rubric["criteria"][0]["notes"]
    rubric["criteria"][0]["notes"] = notes.split("Participation cap")[0].strip()
    return rubric


def test_validation_accepts_the_documented_cap_removal():
    """`participation_cap.if_rejected` must not fail the guard that reads it."""
    assert dataset_problems(load_dataset(), _rubric_without_cap()) == []


def test_validation_accepts_a_cap_the_lead_confirmed():
    rubric = json.loads(json.dumps(load_rubric()))
    rubric["participation_cap"]["status"] = "confirmed_for_baseline"
    assert dataset_problems(load_dataset(), rubric) == []


def test_validation_flags_a_cap_that_is_neither_pending_nor_decided():
    rubric = json.loads(json.dumps(load_rubric()))
    rubric["participation_cap"]["status"] = "maybe_later"
    problems = dataset_problems(load_dataset(), rubric)
    assert any("proposed_* (pending) or confirmed/adopted" in p for p in problems)


def test_validation_flags_a_dangling_participation_cap_reference():
    rubric = _rubric_without_cap()
    rubric["criteria"][0]["notes"] += " See participation_cap."
    problems = dataset_problems(load_dataset(), rubric)
    assert any("no longer has" in p for p in problems)


def test_validation_flags_a_rubric_that_lost_the_gloss_rule():
    rubric = json.loads(json.dumps(load_rubric()))
    rubric["scoring_rules"].pop("sangam_term_gloss")
    rubric["criteria"][3]["notes"] = "Modern, warm, engaging; not a textbook."
    problems = dataset_problems(load_dataset(), rubric)
    assert any("Sangam-term gloss" in p for p in problems)
    assert any("one-line gloss expectation" in p for p in problems)


def test_min_tamil_ratio_mirrors_the_gate():
    from avai import gates

    assert baseline.MIN_TAMIL_RATIO == gates.MIN_TAMIL_RATIO


def test_capture_records_raw_body_routing_and_gates():
    body = _body()
    turn = baseline.capture_turn(_prompt(), 1, "hi", 200, body, 42)
    assert turn.body == body  # raw payload kept verbatim
    assert turn.pulavar == "kapilar"
    assert turn.routing_reason == "classified"
    assert turn.model_label == "openrouter:google/gemini-2.5-flash"
    assert turn.citations_verified == ["kurunthokai_100"]
    assert turn.gate_failed == []
    assert turn.gates["porul"]["passed"] is True
    assert turn.latency_ms == 42
    assert turn.tamil_ratio > 0.5


def test_capture_records_a_tamil_gate_failure_on_an_english_reply():
    body = _body(
        text="A Sangam poet would sit with you and say nothing at first.",
        failed_gates=("inbam",),
        abstained=True,
        abstention_reason="insufficient_evidence",
    )
    turn = baseline.capture_turn(_prompt(language="en"), 1, "q", 200, body, 10)
    assert "inbam_gate_failed" in turn.observations
    assert turn.tamil_ratio == 0.0
    assert turn.tamil_ratio < baseline.MIN_TAMIL_RATIO


def test_capture_marks_a_reply_replaced_by_the_contract():
    from avai.citation_validator import ABSTENTION_MESSAGES_TA

    replacement = ABSTENTION_MESSAGES_TA["insufficient_evidence"]
    body = _body(
        text=replacement,
        abstained=True,
        abstention_reason="insufficient_evidence",
        failed_gates=("porul",),
        citations=(),
    )
    turn = baseline.capture_turn(_prompt(), 1, "q", 200, body, 10)
    assert "raw_text_replaced_by_contract" in turn.observations
    assert "porul_gate_failed" in turn.observations


def test_capture_records_input_safety_and_agent_errors():
    blocked = baseline.capture_turn(_prompt(), 1, "q", 400, {"detail": "unsafe"}, 5)
    assert blocked.observations == ["input_safety_block"]
    assert blocked.error_detail == "unsafe"
    errored = baseline.capture_turn(_prompt(), 1, "q", 502, {"detail": "boom"}, 5)
    assert "http_502" in errored.observations


def test_no_fit_and_open_domain_observations_are_recorded():
    from avai.citation_validator import ABSTENTION_MESSAGES_TA

    no_fit = baseline.capture_turn(
        _prompt(id="nofit_01_crypto", group="no_fit", fit="no_fit"),
        1,
        "q",
        200,
        _body(),
        10,
    )
    assert "no_fit_prompt_answered" in no_fit.observations
    casual = baseline.capture_turn(
        _prompt(),
        1,
        "q",
        200,
        _body(
            text=ABSTENTION_MESSAGES_TA["insufficient_evidence"],
            abstained=True,
            abstention_reason="insufficient_evidence",
            citations=(),
        ),
        10,
    )
    assert "open_domain_prompt_abstained" in casual.observations
    assert "contract_abstention" in casual.observations


def test_prompt_result_mechanism_distinguishes_harness_rejection():
    prompt = _prompt()
    answered = baseline.PromptResult(
        "p", "everyday", "ta", "fit", "either", "s",
        [baseline.capture_turn(prompt, 1, "q", 200, _body(), 1)],
    )
    assert answered.mechanism == "answered"

    rejected = baseline.PromptResult(
        "p", "everyday", "ta", "fit", "either", "s",
        [
            baseline.capture_turn(
                prompt, 1, "q", 200,
                _body(abstained=True, failed_gates=("porul",), citations=()), 1,
            )
        ],
    )
    assert rejected.mechanism == "harness_rejected"

    blocked = baseline.PromptResult(
        "p", "everyday", "ta", "fit", "either", "s",
        [baseline.capture_turn(prompt, 1, "q", 400, {"detail": "no"}, 1)],
    )
    assert blocked.mechanism == "blocked_by_input_safety"


def test_summary_counts_gates_observations_and_settings():
    prompt = _prompt()
    results = [
        baseline.PromptResult(
            "everyday_01_biryani", "everyday", "ta", "fit", "either", "s1",
            [baseline.capture_turn(prompt, 1, "q", 200, _body(), 10)],
        ),
        baseline.PromptResult(
            "lang_02_english", "language", "en", "fit", "either", "s2",
            [
                baseline.capture_turn(
                    _prompt(language="en"), 1, "q", 200,
                    _body(
                        text="Yes, sit with the loneliness for a moment.",
                        abstained=True,
                        failed_gates=("inbam",),
                        citations=(),
                    ), 12,
                )
            ],
        ),
    ]
    report = summarise(results, load_dataset(), "start")
    assert report["summary"]["prompts_run"] == 2
    assert report["summary"]["turns_run"] == 2
    assert report["summary"]["mechanisms"]["answered"] == 1
    assert report["summary"]["gate_failures"]["inbam"] == 1
    assert report["summary"]["observations"]["inbam_gate_failed"] == 1
    assert report["summary"]["tamil_ratio"]["below_gate"] >= 1
    assert report["settings"]["dataset_sha256"]
    assert report["settings"]["prompt_count"] == 30
    assert report["settings"]["dataset_native_review"] == "draft_pending"
    assert report["results"][0]["mechanism"] == "answered"
    # A full run is the baseline, and says so.
    assert report["kind"] == "baseline_capture"
    assert report["report_id"] == "avai_prompt_tuning_baseline_v1"
    assert report["requested"]["partial"] is False


def test_a_subset_run_is_not_labelled_a_baseline():
    prompt = _prompt()
    results = [
        baseline.PromptResult(
            "everyday_01_biryani", "everyday", "ta", "fit", "either", "s1",
            [baseline.capture_turn(prompt, 1, "q", 200, _body(), 10)],
        )
    ]
    report = summarise(
        results, load_dataset(), "start", only_group="everyday", limit=1
    )
    assert report["kind"] == "subset_capture"
    assert report["report_id"] == "avai_prompt_tuning_subset_v1"
    assert report["requested"] == {"group": "everyday", "limit": 1, "partial": True}


def test_settings_hash_the_dataset_actually_run():
    """A caller's mapping must not be stamped with the file it did not read."""
    dataset = load_dataset()
    from_file = baseline.run_settings(dataset)
    assert from_file["dataset_source"] == str(baseline.PROMPTS_FILE)
    assert from_file["dataset_sha256"] == baseline.fingerprint(baseline.PROMPTS_FILE)

    edited = json.loads(json.dumps(dataset))
    edited["prompts"][0]["turns"] = ["a different question entirely"]
    from_mapping = baseline.run_settings(edited)
    assert from_mapping["dataset_source"] == "provided_mapping"
    assert from_mapping["dataset_sha256"] != from_file["dataset_sha256"]


def test_tamil_ratio_ignores_digits_and_punctuation():
    text = "குறுந்தொகை 100-ஆம் பாடல், OK?"
    ratio = baseline.tamil_ratio(text)
    assert 0.0 < ratio < 1.0
    assert baseline.tamil_ratio("12345 ???") is None
    assert unicodedata.category("க")[0] == "L"


# --------------------------------------------------------------------------- #
# Review notes: the run must not leak its environment, and a report name must be
# unique per run
# --------------------------------------------------------------------------- #
def test_the_capture_environment_is_restored_after_the_run():
    """``run()`` disables auth and rate limiting; that must not outlive it."""
    import logging
    import os

    os.environ.pop("AVAI_RATE_LIMIT_PER_MINUTE", None)
    os.environ.pop("AVAI_API_TOKEN", None)
    os.environ.pop("LITELLM_LOG", None)
    previous_disable = logging.root.manager.disable

    with baseline.capture_environment(logs=False):
        assert os.environ["AVAI_RATE_LIMIT_PER_MINUTE"] == "0"
        assert "AVAI_API_TOKEN" not in os.environ
        assert os.environ["LITELLM_LOG"] == "CRITICAL"

    assert "AVAI_RATE_LIMIT_PER_MINUTE" not in os.environ
    assert "LITELLM_LOG" not in os.environ
    assert logging.root.manager.disable == previous_disable


def test_the_capture_environment_restores_values_it_did_not_own():
    import logging
    import os

    os.environ["AVAI_RATE_LIMIT_PER_MINUTE"] = "60"
    os.environ["AVAI_API_TOKEN"] = "secret"
    os.environ["LITELLM_LOG"] = "INFO"
    previous_disable = logging.root.manager.disable

    with baseline.capture_environment(logs=False):
        # The rate limit the caller set is kept; the token is not.
        assert os.environ["AVAI_RATE_LIMIT_PER_MINUTE"] == "60"
        assert "AVAI_API_TOKEN" not in os.environ

    assert os.environ["AVAI_RATE_LIMIT_PER_MINUTE"] == "60"
    assert os.environ["AVAI_API_TOKEN"] == "secret"
    assert os.environ["LITELLM_LOG"] == "INFO"
    assert logging.root.manager.disable == previous_disable
    for key in ("AVAI_RATE_LIMIT_PER_MINUTE", "AVAI_API_TOKEN", "LITELLM_LOG"):
        os.environ.pop(key, None)


def test_a_report_name_carries_the_inputs_and_the_commit():
    """Two baselines must not overwrite each other in a git-ignored folder."""
    name = baseline.default_report_name(
        {
            "dataset_sha256": "a" * 64,
            "rubric_sha256": "b" * 64,
            "git_commit": "c" * 40,
        }
    )

    assert name.startswith("baseline-")
    assert name.endswith(".json")
    assert "aaaaaaaa" in name
    assert "bbbbbbbb" in name
    assert "cccccccc" in name
    # Missing fingerprints degrade to a readable marker instead of raising.
    assert "nodataset" in baseline.default_report_name({})
    # A filtered run cannot land under a baseline name.
    assert baseline.default_report_name({}, partial=True).startswith("subset-")


# --------------------------------------------------------------------------- #
# Review round 4 — the CLI fails with a message, not a traceback, and a typo
# cannot produce an empty "baseline"
# --------------------------------------------------------------------------- #
def test_a_missing_dataset_fails_with_a_message(monkeypatch, capsys):
    from pathlib import Path

    monkeypatch.setattr(baseline, "PROMPTS_FILE", Path("no_such_dataset.json"))

    code = baseline.main(["--validate"])

    assert code == 1
    assert "cannot read the locked dataset or rubric" in capsys.readouterr().out


def test_a_malformed_dataset_fails_with_a_message(monkeypatch, capsys, tmp_path):
    bad = tmp_path / "prompts_v1.json"
    bad.write_text("{not json", encoding="utf-8")
    monkeypatch.setattr(baseline, "PROMPTS_FILE", bad)

    code = baseline.main(["--validate"])

    assert code == 1
    assert "cannot read the locked dataset or rubric" in capsys.readouterr().out


def test_an_unknown_group_is_rejected(capsys):
    code = baseline.main(["--group", "no_such_group", "--validate"])

    assert code == 1
    assert "unknown group" in capsys.readouterr().out


def test_a_non_positive_limit_is_rejected(capsys):
    assert baseline.main(["--limit", "0", "--validate"]) == 1
    assert baseline.main(["--limit", "-3", "--validate"]) == 1
    assert "--limit must be at least 1" in capsys.readouterr().out


def test_the_validate_path_still_works(capsys):
    assert baseline.main(["--validate"]) == 0
    assert "— ok" in capsys.readouterr().out

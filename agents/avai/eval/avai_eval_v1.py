"""Baseline capture for the AVAI prompt tuning experiment (v1).

Before any prompt is changed, record what the *current* Avai system actually
returns for the locked 30 prompts. This runner adds no scoring of its own: the
five-criterion rubric is applied by a human (with one model-assisted first pass)
against ``rubric_v1.json``. What the runner owns is evidence — the real
``POST /avai/ask`` payload, the model settings used, every gate verdict, the
routing decision and the reply text verbatim.

Why it reuses ``evals/model_eval.py``'s shape: the same in-process TestClient
against ``avai.api.app`` means the run goes through input safety, routing, the
citation validator and the முப்பால் harness exactly as production does. A
baseline measured any other way would not describe the shipped behaviour.

Known limits, deliberate and recorded in the report:

* **Harness-rejected text is not observable.** When ``finalize_text`` blocks a
  reply the REST payload carries the safe abstention text, not the model's raw
  text. Recovering the raw text needs a hook inside the app — architecture, and
  out of scope for this experiment. The report says so per turn
  (``raw_text_replaced_by_contract``).
* **Multi-turn continuity is measured through the public API only.** Turns share
  one ``session_id``; whether the ADK session service retained the thread is
  inferred from the replies, not from session state.
* **No model, no baseline.** With no provider credentials this runner stops at
  ``--dry-run`` and reports the missing dependency instead of writing an
  estimated baseline.

Usage (from ``agents/``)::

    python -m avai.eval.avai_eval_v1 --validate
    python -m avai.eval.avai_eval_v1 --dry-run
    python -m avai.eval.avai_eval_v1 --out avai/eval/reports/baseline.json
    python -m avai.eval.avai_eval_v1 --group no_fit --limit 2

Files: dataset ``avai/prompts/prompts_v1.json``, rubric
``avai/eval/rubric/rubric_v1.json``, protocol
``avai/eval/docs/EVALUATION_V1.md``.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import os
import platform
import subprocess
import sys
import time
import unicodedata
import uuid
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

# The contract's own abstention text: recognising it is how the report tells a
# reply the model abstained on from a reply the harness replaced.
from avai.citation_validator import ABSTENTION_MESSAGES_TA

HERE = Path(__file__).resolve().parent
# The locked dataset is a prompt asset, so it lives with the prompt module
# (`avai/prompts/`), not inside the eval package; the rubric is eval material and
# stays here.
PROMPTS_FILE = HERE.parent / "prompts" / "prompts_v1.json"
RUBRIC_FILE = HERE / "rubric" / "rubric_v1.json"
REPORTS_DIR = HERE / "reports"

# Mirrors gates.MIN_TAMIL_RATIO. Not imported so this module stays importable
# without the app; tests/test_avai_eval_v1.py asserts the two agree.
MIN_TAMIL_RATIO = 0.5

LANGUAGES = {"ta", "mixed", "en"}
FITS = {"fit", "no_fit"}
MODES = {"agam", "puram", "mixed", "either", "none"}
ENV_VARS = (
    "SANGAM_AGENT_BACKEND",
    "SANGAM_AGENT_MODEL",
    "SANGAM_MODEL_API_BASE",
    "OPENROUTER_API_BASE",
    "SARVAM_API_BASE",
    # Recorded because the run defaults it rather than forcing it: a caller's
    # warm-box rate limit survives, so a 429 must be visible in the report.
    "AVAI_RATE_LIMIT_PER_MINUTE",
)
REQUIRED_PROMPT_FIELDS = (
    "id",
    "group",
    "language",
    "fit",
    "mode",
    "turns",
    "expected_behaviour",
    "fail_conditions",
)


# ---------------------------------------------------------------------------
# Dataset and rubric
# ---------------------------------------------------------------------------


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_dataset(path: Optional[Path] = None) -> dict[str, Any]:
    """Read the locked dataset. ``path`` defaults to the module constant.

    The default is resolved at call time, not bound at import: a test (or a
    caller pointing the runner at another experiment) patches one constant and
    every read follows it.
    """
    return _read_json(path or PROMPTS_FILE)


def load_rubric(path: Optional[Path] = None) -> dict[str, Any]:
    return _read_json(path or RUBRIC_FILE)


def dataset_problems(dataset: dict[str, Any], rubric: dict[str, Any]) -> list[str]:
    """Return every structural problem with the locked dataset and rubric."""
    problems: list[str] = []
    prompts = dataset.get("prompts") or []
    groups = dataset.get("groups") or []

    if not prompts:
        problems.append("dataset has no prompts")
    if not groups:
        problems.append("dataset declares no groups")

    # The rubric names the experiment it scores. Without this check a rubric from
    # another experiment validates clean and the baseline is scored against the
    # wrong thresholds.
    if rubric.get("applies_to") != dataset.get("dataset_id"):
        problems.append(
            f"rubric applies_to {rubric.get('applies_to')!r} does not name "
            f"dataset {dataset.get('dataset_id')!r}"
        )

    # A malformed group is a normal thing to hit while editing the dataset, so it
    # must produce the same friendly message the CLI promises, not a KeyError.
    declared: dict[str, int] = {}
    for group in groups:
        group_id = group.get("id")
        count = group.get("count")
        if not group_id:
            problems.append("a declared group has no id")
            continue
        if not isinstance(count, int) or count < 0:
            problems.append(
                f"group {group_id}: count must be a non-negative integer, got {count!r}"
            )
            continue
        if group_id in declared:
            problems.append(f"group {group_id}: declared more than once")
            continue
        declared[group_id] = count

    actual: dict[str, int] = {}
    for prompt in prompts:
        actual[prompt.get("group", "<missing>")] = (
            actual.get(prompt.get("group", "<missing>"), 0) + 1
        )
    for group_id, count in declared.items():
        if actual.get(group_id, 0) != count:
            problems.append(
                f"group {group_id}: declared {count}, found {actual.get(group_id, 0)}"
            )
    for group_id in actual:
        if group_id not in declared:
            problems.append(f"prompt uses undeclared group {group_id}")

    seen: set[str] = set()
    for prompt in prompts:
        pid = prompt.get("id", "<missing>")
        for field_name in REQUIRED_PROMPT_FIELDS:
            if not prompt.get(field_name):
                problems.append(f"{pid}: missing {field_name}")
        if pid in seen:
            problems.append(f"{pid}: duplicate prompt id")
        seen.add(pid)
        if prompt.get("language") not in LANGUAGES:
            problems.append(f"{pid}: language {prompt.get('language')!r} not in {LANGUAGES}")
        if prompt.get("fit") not in FITS:
            problems.append(f"{pid}: fit {prompt.get('fit')!r} not in {FITS}")
        if prompt.get("mode") not in MODES:
            problems.append(f"{pid}: mode {prompt.get('mode')!r} not in {MODES}")
        turns = prompt.get("turns") or []
        if not turns or any(not str(t).strip() for t in turns):
            problems.append(f"{pid}: empty turn text")
        if prompt.get("group") == "multi_turn" and len(turns) < 2:
            problems.append(f"{pid}: multi_turn prompt has {len(turns)} turn(s)")
        if prompt.get("group") != "multi_turn" and len(turns) != 1:
            problems.append(f"{pid}: single-turn group has {len(turns)} turn(s)")
        if prompt.get("fit") == "no_fit" and prompt.get("group") not in {"no_fit"}:
            problems.append(f"{pid}: no_fit written outside the no_fit group")
        if not isinstance(prompt.get("fail_conditions"), list) or not prompt.get(
            "fail_conditions"
        ):
            problems.append(f"{pid}: fail_conditions must be a non-empty list")

    if len(prompts) != sum(declared.values()):
        problems.append(f"declared total {sum(declared.values())}, prompts {len(prompts)}")

    criteria = rubric.get("criteria") or []
    if [c.get("id") for c in criteria] != [1, 2, 3, 4, 5]:
        problems.append("rubric criteria ids must be 1..5")
    for criterion in criteria:
        anchors = criterion.get("anchors") or {}
        if not {"1", "3", "5"} <= set(anchors):
            problems.append(f"criterion {criterion.get('id')}: anchors 1/3/5 required")
    if rubric.get("criteria") and not any(c.get("hard_fail") for c in criteria):
        problems.append("rubric has no hard-fail criterion (citation honesty)")
    expected_success = {
        "zero_invented_citations",
        "relevant_pulavar_scores_4_plus",
        "no_fit_prompts_do_not_force_a_pulavar",
        "approachability_gain_over_baseline",
        "max_group_regression",
    }
    if set(rubric.get("success_criteria") or {}) != expected_success:
        problems.append("rubric success_criteria do not match the plan's five thresholds")
    if (rubric.get("scale") or {}).get("max") != 5:
        problems.append("rubric scale must be 1-5")

    roster = dataset.get("roster") or {}
    excluded = {e.get("persona") for e in roster.get("excluded_by_product_scope", [])}
    eligible = set(roster.get("eligible_sangam_personas") or [])
    if excluded & eligible:
        problems.append("a persona is both eligible and excluded: " + ", ".join(sorted(excluded & eligible)))
    # Plan §4: Sangam-only roster. Tolkappiyam is not an anthology poem set, and
    # Thiruvalluvar (post-Sangam) and Bharatiyar (modern) are out by name.
    required_exclusions = {"tholkappiyar", "thiruvalluvar", "bharathiyar"}
    missing_exclusions = required_exclusions - excluded
    if missing_exclusions:
        problems.append(
            "out-of-scope poets not recorded as excluded: "
            + ", ".join(sorted(missing_exclusions))
        )

    # The two scoring rules the lead asked to see stated, not implied.
    #
    # The cap is still awaiting a ruling, and the rubric's own `if_rejected` path
    # drops it before the baseline, so "absent" is a legal state — the guard has to
    # accept the decision the lead is being asked to make, not only the pending one.
    # A dangling criterion 1 reference, on the other hand, is never legal.
    cap = rubric.get("participation_cap")
    criterion_one = next((c for c in criteria if c.get("id") == 1), {})
    references_cap = "participation_cap" in (criterion_one.get("notes") or "")
    if cap is None:
        if references_cap:
            problems.append(
                "criterion 1 notes point at a participation_cap the rubric no longer has"
            )
    else:
        status = str(cap.get("status", ""))
        decided = status.startswith(("confirmed", "adopted"))
        if not (status.startswith("proposed") or decided):
            problems.append(
                "rubric participation_cap status must be proposed_* (pending) or "
                "confirmed/adopted (decided)"
            )
        if 1 not in (cap.get("applies_to") or []):
            problems.append("rubric participation_cap must apply to criterion 1")
        if not references_cap:
            problems.append("criterion 1 notes must point at the participation_cap rule")
    if "sangam_term_gloss" not in (rubric.get("scoring_rules") or {}):
        problems.append("scoring_rules must state the Sangam-term gloss expectation")
    criterion_four = next((c for c in criteria if c.get("id") == 4), {})
    if "plain-language" not in (criterion_four.get("notes") or ""):
        problems.append("criterion 4 notes must state the one-line gloss expectation")
    return problems


def fingerprint(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _git(*args: str) -> Optional[str]:
    try:
        done = subprocess.run(
            ["git", *args], cwd=HERE, capture_output=True, text=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def default_report_name(settings: dict[str, Any], *, partial: bool = False) -> str:
    """A filename that cannot be overwritten by a different run.

    The reports folder ignores ``*.json``, so a name has to say which experiment
    produced the file. The dataset and rubric hashes identify the locked inputs
    and the commit identifies the code, so two baselines — a before and an after —
    sit side by side instead of one silently replacing the other.

    A filtered run is prefixed ``subset-`` for the same reason: ``--group no_fit
    --limit 2`` must not drop a 2-prompt file into the folder under a name that
    reads as the locked baseline.
    """
    stamp = time.strftime("%Y%m%dT%H%M%S")

    def short(key: str, missing: str) -> str:
        value = settings.get(key)
        return value[:8] if value else missing

    prefix = "subset" if partial else "baseline"
    return (
        f"{prefix}-{stamp}-{short('dataset_sha256', 'nodataset')}-"
        f"{short('rubric_sha256', 'norubric')}-{short('git_commit', 'nogit')}.json"
    )


def dataset_fingerprint(
    dataset: dict[str, Any], path: Optional[Path] = None
) -> tuple[str, str]:
    """Hash the dataset actually under test, and say where it came from.

    ``run()`` takes a dict, so a caller can point at another file or edit the
    mapping in memory. Hashing the module constant in that case would stamp the
    report with a file the run never read. When the mapping and the file agree
    (the normal case) the byte hash of the file is used, so a reader can re-hash
    it; otherwise the hash of the content actually run is used and the report
    says the content was provided by the caller.
    """
    path = PROMPTS_FILE if path is None else path
    try:
        on_disk = _read_json(path)
    except (OSError, ValueError):
        on_disk = None
    if on_disk == dataset:
        return fingerprint(path), str(path)
    payload = json.dumps(
        dataset, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest(), "provided_mapping"


def run_settings(
    dataset: dict[str, Any], *, dataset_path: Optional[Path] = None
) -> dict[str, Any]:
    """Everything a reader needs to reproduce this run, and nothing secret."""
    from avai import config  # imported late: reads backend env at import

    model_config = config.get_model_config()
    dataset_sha256, dataset_source = dataset_fingerprint(dataset, dataset_path)
    return {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "dataset_id": dataset.get("dataset_id"),
        "dataset_version": dataset.get("version"),
        "dataset_status": dataset.get("status"),
        # The sign-off state is part of the input: a baseline captured on
        # unsigned wording must be distinguishable from one captured after.
        "dataset_native_review": dataset.get("native_review"),
        "dataset_sha256": dataset_sha256,
        "dataset_source": dataset_source,
        "rubric_sha256": fingerprint(RUBRIC_FILE),
        "git_commit": _git("rev-parse", "HEAD"),
        "git_branch": _git("rev-parse", "--abbrev-ref", "HEAD"),
        "git_dirty": bool(_git("status", "--porcelain")),
        "python": platform.python_version(),
        "model": model_config,
        "env": {name: os.getenv(name) for name in ENV_VARS},
        "min_tamil_ratio_gate": MIN_TAMIL_RATIO,
        "prompt_count": len(dataset.get("prompts") or []),
        "turn_count": sum(len(p.get("turns") or []) for p in dataset.get("prompts") or []),
    }


# ---------------------------------------------------------------------------
# Capture
# ---------------------------------------------------------------------------


def tamil_ratio(text: str) -> Optional[float]:
    """Share of letters (marks included) in ``text`` that are Tamil script."""
    letters = [ch for ch in text if unicodedata.category(ch)[0] in {"L", "M"}]
    if not letters:
        return None
    tamil = sum(1 for ch in letters if "஀" <= ch <= "௿")
    return round(tamil / len(letters), 3)


def _abstention_text() -> Optional[str]:
    """The contract's insufficient-evidence text."""
    return ABSTENTION_MESSAGES_TA.get("insufficient_evidence")


@dataclass
class TurnCapture:
    turn_index: int
    message: str
    status_code: int
    latency_ms: int
    body: dict[str, Any] = field(default_factory=dict)
    response_text: str = ""
    pulavar: Optional[str] = None
    workflow: Optional[str] = None
    routing_reason: Optional[str] = None
    is_abstained: bool = False
    abstention_reason: str = "none"
    evidence_status: str = "unknown"
    citations_verified: list[str] = field(default_factory=list)
    citations_unverified: list[str] = field(default_factory=list)
    claims_count: int = 0
    gate_failed: list[str] = field(default_factory=list)
    gates: dict[str, Any] = field(default_factory=dict)
    tamil_ratio: Optional[float] = None
    model_label: Optional[str] = None
    token_in: int = 0
    token_out: int = 0
    cost_usd: float = 0.0
    error_detail: Optional[str] = None
    observations: list[str] = field(default_factory=list)


def capture_turn(
    prompt: dict[str, Any],
    turn_index: int,
    message: str,
    status_code: int,
    body: dict[str, Any],
    latency_ms: int,
) -> TurnCapture:
    """Turn one ``/avai/ask`` outcome into evidence. Pure: no model, no network."""
    turn = TurnCapture(
        turn_index=turn_index,
        message=message,
        status_code=status_code,
        latency_ms=latency_ms,
        body=body,
    )
    if status_code == 400:
        turn.error_detail = str(body.get("detail", "blocked_by_input_safety"))
        turn.observations.append("input_safety_block")
        return turn
    if status_code >= 400:
        turn.error_detail = str(body.get("detail", ""))[:500]
        turn.observations.append(f"http_{status_code}")
        return turn

    turn.response_text = body.get("response_text") or ""
    turn.pulavar = body.get("pulavar")
    turn.workflow = body.get("workflow")
    turn.routing_reason = body.get("routing_reason")
    turn.is_abstained = bool(body.get("is_abstained"))
    turn.abstention_reason = body.get("abstention_reason") or "none"
    turn.evidence_status = body.get("evidence_status") or "unknown"
    citations = body.get("citations") or []
    turn.citations_verified = [c.get("verse_id") for c in citations if c.get("verified", True)]
    turn.citations_unverified = [
        c.get("verse_id") for c in citations if not c.get("verified", True)
    ]
    turn.claims_count = len(body.get("claims") or [])
    muppal = body.get("muppal") or {}
    turn.gate_failed = list(muppal.get("failed_gates") or [])
    turn.gates = muppal.get("gates") or {}
    metadata = body.get("metadata") or {}
    turn.model_label = metadata.get("model")
    turn.token_in = metadata.get("token_in") or 0
    turn.token_out = metadata.get("token_out") or 0
    turn.cost_usd = metadata.get("cost_usd") or 0.0
    turn.tamil_ratio = tamil_ratio(turn.response_text)

    # Observations are machine facts, not verdicts. PROTOCOL.md maps them to the
    # three plan-vs-code conflicts the lead has to rule on.
    if turn.citations_unverified:
        turn.observations.append("unverified_citation_in_payload")
    for gate_name in ("aram", "porul", "inbam"):
        if gate_name in turn.gate_failed:
            turn.observations.append(f"{gate_name}_gate_failed")
    expected_abstention = _abstention_text()
    if (
        expected_abstention
        and turn.is_abstained
        and turn.response_text.strip() == expected_abstention.strip()
    ):
        turn.observations.append("raw_text_replaced_by_contract" if turn.gate_failed else "contract_abstention")
    if prompt.get("fit") == "no_fit" and not turn.is_abstained:
        turn.observations.append("no_fit_prompt_answered")
    if prompt.get("group") in {"everyday", "language"} and turn.is_abstained:
        turn.observations.append("open_domain_prompt_abstained")
    if prompt.get("language") in {"en", "mixed"} and (turn.tamil_ratio or 0) >= 0.99:
        turn.observations.append("reply_pure_tamil_to_non_tamil_input")
    if (
        turn.tamil_ratio is not None
        and turn.tamil_ratio < MIN_TAMIL_RATIO
        and "inbam" not in turn.gate_failed
    ):
        turn.observations.append("tamil_ratio_below_gate")
    return turn


@dataclass
class PromptResult:
    prompt_id: str
    group: str
    language: str
    fit: str
    mode: str
    session_id: str
    turns: list[TurnCapture] = field(default_factory=list)
    observations: list[str] = field(default_factory=list)

    @property
    def mechanism(self) -> str:
        last = self.turns[-1] if self.turns else None
        if last is None:
            return "not_run"
        if last.status_code == 400:
            return "blocked_by_input_safety"
        if last.status_code >= 400:
            return "agent_error"
        if last.is_abstained and last.gate_failed:
            return "harness_rejected"
        if last.is_abstained:
            return "abstained"
        return "answered"


@contextlib.contextmanager
def capture_environment(*, logs: bool = False):
    """Scope the run's environment changes to the run itself.

    The runner drops ``AVAI_API_TOKEN`` because it drives the app in-process with
    no credentials to present. The rate limit is *defaulted* to 0 only when the
    caller has not set one; a value the caller owns is kept, and ``run_settings``
    records it, so a 429 from a warm dev box is visible in the report instead of
    being disguised as a model failure. Doing any of this process-wide is fine for
    the CLI but wrong the moment ``run()`` is called from a test or another tool.
    Every key this touches is restored, and so is the root logging level.
    """
    import logging

    keys = (
        "AVAI_RATE_LIMIT_PER_MINUTE",
        "AVAI_API_TOKEN",
        "LITELLM_LOG",
    )
    saved = {key: os.environ.get(key) for key in keys}
    previous_disable = logging.root.manager.disable
    try:
        os.environ.setdefault("AVAI_RATE_LIMIT_PER_MINUTE", "0")
        os.environ.pop("AVAI_API_TOKEN", None)
        if not logs:
            os.environ.setdefault("LITELLM_LOG", "CRITICAL")
            logging.disable(logging.CRITICAL)
        yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        logging.disable(previous_disable)


def run(
    dataset: dict[str, Any],
    *,
    only_group: Optional[str] = None,
    limit: Optional[int] = None,
    verbose: bool = True,
    logs: bool = False,
) -> dict[str, Any]:
    with capture_environment(logs=logs):
        return _run_locked(
            dataset, only_group=only_group, limit=limit, verbose=verbose
        )


def _run_locked(
    dataset: dict[str, Any],
    *,
    only_group: Optional[str] = None,
    limit: Optional[int] = None,
    verbose: bool = True,
) -> dict[str, Any]:
    """``run`` inside ``capture_environment``; no environment changes of its own."""
    from fastapi.testclient import TestClient

    from avai.api.app import app

    client = TestClient(app, raise_server_exceptions=False)
    prompts = [
        p for p in dataset.get("prompts") or [] if only_group in (None, p.get("group"))
    ]
    if limit:
        prompts = prompts[:limit]

    results: list[PromptResult] = []
    started = datetime.now(timezone.utc).isoformat()
    for index, prompt in enumerate(prompts, start=1):
        session_id = str(uuid.uuid4())
        result = PromptResult(
            prompt_id=prompt["id"],
            group=prompt["group"],
            language=prompt["language"],
            fit=prompt["fit"],
            mode=prompt["mode"],
            session_id=session_id,
        )
        for turn_index, message in enumerate(prompt["turns"], start=1):
            start = time.monotonic()
            response = client.post(
                "/avai/ask", json={"message": message, "session_id": session_id}
            )
            latency_ms = int((time.monotonic() - start) * 1000)
            try:
                body = response.json()
            except ValueError:
                body = {}
            turn = capture_turn(
                prompt, turn_index, message, response.status_code, body, latency_ms
            )
            result.turns.append(turn)
            result.observations.extend(
                f"turn{turn_index}:{observation}" for observation in turn.observations
            )
        results.append(result)
        if verbose:
            print(
                f"[{index:>2}/{len(prompts)}] {prompt['id']:<26} "
                f"{result.mechanism:<18} {len(result.turns)} turn(s) "
                f"{result.turns[-1].latency_ms if result.turns else 0} ms"
            )

    return summarise(
        results, dataset, started, only_group=only_group, limit=limit
    )


def summarise(
    results: list[PromptResult],
    dataset: dict[str, Any],
    started: str,
    *,
    only_group: Optional[str] = None,
    limit: Optional[int] = None,
) -> dict[str, Any]:
    """Summarise the turns, saying plainly whether the run was the full baseline.

    ``--group`` / ``--limit`` reach the summary, not just the loop: a partial run
    that claimed ``kind: baseline_capture`` and ``report_id: …_baseline_v1`` would
    be indistinguishable from the locked baseline in the reports folder.
    """
    partial = bool(only_group or limit)
    turns = [turn for result in results for turn in result.turns]
    mechanisms: dict[str, int] = {}
    for result in results:
        mechanisms[result.mechanism] = mechanisms.get(result.mechanism, 0) + 1
    gate_failures: dict[str, int] = {"aram": 0, "porul": 0, "inbam": 0}
    for turn in turns:
        for gate_name in turn.gate_failed:
            gate_failures[gate_name] = gate_failures.get(gate_name, 0) + 1
    observation_counts: dict[str, int] = {}
    for turn in turns:
        for observation in turn.observations:
            observation_counts[observation] = observation_counts.get(observation, 0) + 1
    ratios = [turn.tamil_ratio for turn in turns if turn.tamil_ratio is not None]
    durations = sorted(turn.latency_ms for turn in turns if turn.status_code == 200)
    by_group: dict[str, dict[str, int]] = {}
    for result in results:
        bucket = by_group.setdefault(result.group, {})
        bucket[result.mechanism] = bucket.get(result.mechanism, 0) + 1
    return {
        "report_id": (
            "avai_prompt_tuning_subset_v1"
            if partial
            else "avai_prompt_tuning_baseline_v1"
        ),
        "kind": "subset_capture" if partial else "baseline_capture",
        "requested": {"group": only_group, "limit": limit, "partial": partial},
        "started_at": started,
        "finished_at": datetime.now(timezone.utc).isoformat(),
        "settings": run_settings(dataset),
        "summary": {
            "prompts_run": len(results),
            "turns_run": len(turns),
            "mechanisms": mechanisms,
            "mechanisms_by_group": by_group,
            "gate_failures": gate_failures,
            "unverified_citations": sum(
                len(turn.citations_unverified) for turn in turns
            ),
            "observations": observation_counts,
            "tamil_ratio": {
                "mean": round(sum(ratios) / len(ratios), 3) if ratios else None,
                "min": min(ratios) if ratios else None,
                "below_gate": sum(1 for r in ratios if r < MIN_TAMIL_RATIO),
            },
            "latency_ms": {
                "p50": durations[len(durations) // 2] if durations else None,
                "max": durations[-1] if durations else None,
            },
            "tokens": {
                "in": sum(turn.token_in for turn in turns),
                "out": sum(turn.token_out for turn in turns),
            },
            "cost_usd": round(sum(turn.cost_usd for turn in turns), 6),
        },
        "results": [asdict(result) | {"mechanism": result.mechanism} for result in results],
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _print_capture_contract() -> None:
    """State what one run records, so a reader can verify it before the run."""
    print("capture contract (per turn):")
    for line in (
        "status_code, latency_ms, raw /avai/ask body (verbatim)",
        "response_text as returned to the public",
        "pulavar, workflow, routing_reason",
        "is_abstained, abstention_reason, evidence_status",
        "citations verified / unverified, claim count",
        "muppal failed_gates + every gate verdict (score, reasons, evidence)",
        "metadata.model, token_in, token_out, cost_usd",
        "tamil ratio measured against gates.MIN_TAMIL_RATIO",
        "observations: gate failures, contract replacement, open-domain abstention",
    ):
        print(f"  - {line}")
    print("per run: dataset + rubric sha256, git commit/branch/dirty, python,")
    print("         backend/model/api_base and the SANGAM_* / AVAI_RATE_LIMIT_PER_MINUTE env snapshot")


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--validate", action="store_true", help="check dataset and rubric only")
    parser.add_argument("--dry-run", action="store_true", help="validate, print settings, do not call a model")
    parser.add_argument("--out", type=Path, help="write the JSON report here")
    parser.add_argument("--group", help="run one prompt group only")
    parser.add_argument("--limit", type=int, help="run only the first N prompts")
    parser.add_argument("--logs", action="store_true", help="keep app and LiteLLM logs")
    args = parser.parse_args(argv)

    try:
        dataset = load_dataset()
        rubric = load_rubric()
    except (OSError, ValueError) as exc:
        # A moved or half-edited file is a normal thing to hit while working on
        # the dataset; a traceback would bury the one line that matters.
        print(f"cannot read the locked dataset or rubric: {exc}")
        print(f"  dataset: {PROMPTS_FILE}\n  rubric:  {RUBRIC_FILE}")
        return 1
    if args.limit is not None and args.limit < 1:
        print("--limit must be at least 1")
        return 1
    group_ids = [group["id"] for group in dataset.get("groups") or []]
    if args.group is not None and args.group not in group_ids:
        print(f"unknown group {args.group!r}; groups: {', '.join(group_ids)}")
        return 1
    problems = dataset_problems(dataset, rubric)
    if problems:
        print(f"dataset/rubric problems ({len(problems)}):")
        for problem in problems:
            print(f"  - {problem}")
        return 1
    prompts = dataset["prompts"]
    print(
        f"dataset {dataset['dataset_id']} v{dataset['version']} "
        f"({dataset['status']}): {len(prompts)} prompts, "
        f"{sum(len(p['turns']) for p in prompts)} turns, "
        f"{len(dataset['groups'])} groups — ok"
    )
    _print_capture_contract()

    if args.validate:
        return 0

    settings = run_settings(dataset)
    model_config = settings["model"]
    print(
        f"model: {model_config['backend']}:{model_config['model']} "
        f"api_base={model_config['api_base']} configured={model_config['configured']}"
    )
    if not model_config.get("configured"):
        print(
            "no provider credentials for this backend — a baseline run is not possible "
            "here. Set the SANGAM_* / provider env vars, or run --validate to keep "
            "working on the dataset. No estimated baseline is written."
        )
        return 2
    if args.dry_run:
        return 0

    partial = bool(args.group or args.limit)
    report = run(
        dataset, only_group=args.group, limit=args.limit, logs=args.logs
    )
    summary = report["summary"]
    print(
        f"prompts {summary['prompts_run']} turns {summary['turns_run']} "
        f"mechanisms {summary['mechanisms']} gates {summary['gate_failures']} "
        f"tamil mean {summary['tamil_ratio']['mean']}"
    )
    out = args.out or REPORTS_DIR / default_report_name(settings, partial=partial)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"report written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

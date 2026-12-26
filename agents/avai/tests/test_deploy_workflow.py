"""Guards for the Avai deploy workflow's env assembly (#216, #241, #242).

The records URL used to travel in the ``^|^`` ``--set-env-vars`` list, where a
``|`` in a Postgres password split it and the deploy still reported success
(#241). It now comes from Secret Manager via ``--set-secrets``, and the smoke
step fails the deploy when a revision that declared durable records reports
otherwise. Both were shell and YAML only, so a later edit could undo either
without a single test turning red — that is what this file prevents.

No network and no gcloud: the deploy step's own shell is extracted from the
workflow and run against a stub ``gcloud`` that records its arguments.
"""

from __future__ import annotations

import json
import os
import pytest
import re
import subprocess
import textwrap
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "deploy-avai.yml"

_IMAGE_PLACEHOLDER = "registry.example/avai/avai-api:test"


def _workflow() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def _step_script(step_name: str) -> str:
    """The ``run:`` body of one named step, dedented."""
    lines = _workflow().splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == f"- name: {step_name}")
    cursor = start
    while not lines[cursor].strip().startswith("run: |"):
        cursor += 1
    indent = len(lines[cursor]) - len(lines[cursor].lstrip())
    body: list[str] = []
    for line in lines[cursor + 1 :]:
        if line.strip() and len(line) - len(line.lstrip()) <= indent:
            break
        body.append(line)
    # The workflow interpolates `${{ steps.image.outputs.ref }}`; a shell run
    # here substitutes a plain placeholder so `set -u` sees a real value.
    return re.sub(r"\$\{\{[^}]+\}\}", _IMAGE_PLACEHOLDER, textwrap.dedent("\n".join(body)))


def _run_deploy(
    tmp_path: Path, *, records_secret: str, legacy_records_url: str = ""
) -> tuple[list[str], str, str]:
    """Run the deploy step's shell with a stub gcloud; return calls, env, summary."""
    binary = tmp_path / "bin"
    binary.mkdir()
    calls_file = tmp_path / "gcloud-calls.txt"
    gcloud = binary / "gcloud"
    gcloud.write_text(
        "#!/bin/sh\n"
        'printf "%s\\n" "$*" >> "$GCLOUD_CALLS"\n'
        'case "$*" in\n'
        '  *"services describe"*) echo "https://avai.example" ;;\n'
        "esac\n",
        encoding="utf-8",
    )
    gcloud.chmod(0o755)
    github_env = tmp_path / "github.env"
    summary = tmp_path / "summary.md"
    output = tmp_path / "github.output"
    for path in (github_env, summary, output):
        path.write_text("", encoding="utf-8")
    env = {
        "PATH": f"{binary}:{os.environ.get('PATH', '/usr/bin:/bin')}",
        "HOME": str(tmp_path),
        "GCLOUD_CALLS": str(calls_file),
        "GITHUB_ENV": str(github_env),
        "GITHUB_STEP_SUMMARY": str(summary),
        "GITHUB_OUTPUT": str(output),
        "GITHUB_SHA": "abc1234",
        "SERVICE": "avai-api",
        "REGION": "asia-south1",
        "PROJECT_ID": "yazhi-test",
        "ALLOWED_ORIGINS": "https://sangam.yazhi.dev,https://yazhi.dev",
        "RATE_LIMIT": "12",
        "BACKEND": "openrouter",
        "MODEL_OVERRIDE": "",
        "RECORDS_SECRET": records_secret,
        "LEGACY_RECORDS_URL": legacy_records_url,
    }
    subprocess.run(
        ["bash", "-e", "-c", _step_script("Deploy to Cloud Run")],
        env=env,
        check=True,
        capture_output=True,
        text=True,
        cwd=tmp_path,
    )
    calls = calls_file.read_text(encoding="utf-8").splitlines()
    return calls, github_env.read_text(encoding="utf-8"), summary.read_text(encoding="utf-8")


def _flag_value(call: str, flag: str) -> str:
    match = re.search(rf"{re.escape(flag)}\s+(\"[^\"]*\"|\S+)", call)
    assert match, f"{flag} not in gcloud call: {call}"
    return match.group(1).strip('"')


def test_a_pipe_in_the_records_password_cannot_split_the_env_list(tmp_path):
    # The exact value #241 lost: a Postgres URL whose password carries `|`.
    password_with_pipe = "s3cr|et"
    calls, _env, summary = _run_deploy(tmp_path, records_secret="avai-records-database-url")
    deploy = next(call for call in calls if "run deploy" in call)

    # The URL is named only in --set-secrets, never in the ^|^ env list.
    env_vars = _flag_value(deploy, "--set-env-vars")
    assert "AVAI_RECORDS_DATABASE_URL" not in env_vars
    assert password_with_pipe not in env_vars
    secrets = _flag_value(deploy, "--set-secrets")
    assert "AVAI_RECORDS_DATABASE_URL=avai-records-database-url:latest" in secrets
    # The provider key still rides the same flag.
    assert "OPENROUTER_API_KEY=openrouter-api-key:latest" in secrets
    assert "RECORDS_STATE=durable" in _env
    assert "durable" in summary


def test_an_unset_records_secret_is_announced_not_silent(tmp_path):
    calls, env, summary = _run_deploy(tmp_path, records_secret="")
    deploy = next(call for call in calls if "run deploy" in call)
    assert "AVAI_RECORDS_DATABASE_URL" not in _flag_value(deploy, "--set-secrets")
    assert _flag_value(deploy, "--set-secrets") == "OPENROUTER_API_KEY=openrouter-api-key:latest"
    assert "RECORDS_STATE=ephemeral" in env
    assert "ephemeral" in summary


def test_a_legacy_repo_secret_without_the_new_variable_fails_the_deploy(tmp_path):
    # The pre-Secret-Manager repo secret is still set and the new variable is
    # not: deploying would announce "ephemeral", pass the smoke check, and lose
    # the records that secret used to make durable.
    with pytest.raises(subprocess.CalledProcessError) as excinfo:
        _run_deploy(
            tmp_path,
            records_secret="",
            legacy_records_url="postgresql://u:p@host/db",
        )
    assert "AVAI_RECORDS_SECRET" in excinfo.value.stdout
    assert not (tmp_path / "gcloud-calls.txt").exists(), "the deploy must not reach gcloud"


def test_a_legacy_repo_secret_beside_the_new_variable_is_fine(tmp_path):
    calls, env, _summary = _run_deploy(
        tmp_path,
        records_secret="avai-records-database-url",
        legacy_records_url="postgresql://u:p@host/db",
    )
    deploy = next(call for call in calls if "run deploy" in call)
    assert "AVAI_RECORDS_DATABASE_URL=avai-records-database-url:latest" in _flag_value(
        deploy, "--set-secrets"
    )
    assert "RECORDS_STATE=durable" in env


def _smoke_predicate_source() -> str:
    match = re.search(
        r"""python3 - "\$RUNNER_TEMP/capabilities\.json" <<'PY'\n(.*?)\n\s*PY""",
        _workflow(),
        re.DOTALL,
    )
    assert match, "the smoke step's capability predicate heredoc is gone"
    return textwrap.dedent(match.group(1))


def _capabilities(*, durable: bool, durable_via: str | None, reachable: bool = True) -> dict:
    return {
        "research_records": {
            "enabled": True,
            "durable": durable,
            "durable_via": durable_via,
            "reachable": reachable,
            "driver": "postgresql" if durable_via else "sqlite",
        }
    }


def _run_smoke_predicate(tmp_path: Path, body: dict, declared: str) -> subprocess.CompletedProcess:
    source = tmp_path / "predicate.py"
    source.write_text(_smoke_predicate_source(), encoding="utf-8")
    data = tmp_path / "capabilities.json"
    data.write_text(json.dumps(body), encoding="utf-8")
    return subprocess.run(
        ["python3", str(source), str(data)],
        env={**os.environ, "RECORDS_STATE": declared},
        capture_output=True,
        text=True,
    )


def test_a_deploy_that_declared_durable_fails_when_the_revision_is_not(tmp_path):
    result = _run_smoke_predicate(
        tmp_path,
        _capabilities(durable=True, durable_via="AVAI_DATABASE_URL"),
        declared="durable",
    )
    assert result.returncode != 0, "durable via the wrong variable must fail the deploy"
    assert "AVAI_RECORDS_DATABASE_URL" in result.stderr


def test_an_unreachable_records_database_fails_the_deploy(tmp_path):
    result = _run_smoke_predicate(
        tmp_path,
        _capabilities(durable=True, durable_via="AVAI_RECORDS_DATABASE_URL", reachable=False),
        declared="durable",
    )
    assert result.returncode != 0


def test_a_deploy_that_declared_ephemeral_fails_when_the_revision_is_durable(tmp_path):
    result = _run_smoke_predicate(
        tmp_path,
        _capabilities(durable=True, durable_via="AVAI_RECORDS_DATABASE_URL"),
        declared="ephemeral",
    )
    assert result.returncode != 0


def test_the_declared_state_that_matches_the_revision_passes(tmp_path):
    durable = _run_smoke_predicate(
        tmp_path,
        _capabilities(durable=True, durable_via="AVAI_RECORDS_DATABASE_URL"),
        declared="durable",
    )
    assert durable.returncode == 0, durable.stderr
    ephemeral = _run_smoke_predicate(
        tmp_path,
        _capabilities(durable=False, durable_via=None),
        declared="ephemeral",
    )
    assert ephemeral.returncode == 0, ephemeral.stderr


def _run_credential_check(tmp_path, event: str) -> tuple[subprocess.CompletedProcess, str]:
    output, summary = tmp_path / "output", tmp_path / "summary.md"
    result = subprocess.run(
        ["bash", "-e", "-c", _step_script("Check deploy credentials")],
        env={
            "PATH": os.environ["PATH"],
            "GITHUB_OUTPUT": str(output),
            "GITHUB_STEP_SUMMARY": str(summary),
            "GITHUB_EVENT_NAME": event,
            "GCP_SA_KEY": "",
            "GCP_PROJECT_ID": "",
        },
        capture_output=True,
        text=True,
    )
    assert "ready=false" in output.read_text(encoding="utf-8")
    return result, summary.read_text(encoding="utf-8")


def test_a_push_without_credentials_warns_that_nothing_was_deployed(tmp_path):
    result, summary = _run_credential_check(tmp_path, "push")
    assert result.returncode == 0
    assert "::warning" in result.stdout
    assert "Nothing was deployed" in summary


def test_a_deploy_started_by_hand_without_credentials_fails(tmp_path):
    result, _summary = _run_credential_check(tmp_path, "workflow_dispatch")
    assert result.returncode != 0


_VM = WORKFLOW.parents[2] / "deploy" / "avai-vm"


def _release(tmp_path, env_file: str | None, *args: str) -> subprocess.CompletedProcess:
    """Run the VM release script; every case here stops before it needs Docker."""
    if env_file is not None:
        (tmp_path / ".env.production").write_text(env_file, encoding="utf-8")
    return subprocess.run(
        ["bash", str(_VM / "release.sh"), *args],
        env={"PATH": os.environ["PATH"], "APP_DIR": str(tmp_path)},
        capture_output=True,
        text=True,
    )


def test_the_vm_release_refuses_a_password_that_would_break_the_database_url(tmp_path):
    template = (_VM / "env.example").read_text(encoding="utf-8")
    assert "AVAI_DB_PASSWORD" in _release(tmp_path, template).stderr  # still blank
    unsafe = template.replace("AVAI_DB_PASSWORD=", "AVAI_DB_PASSWORD=abcdefgh@ijklmnop/q")
    assert "AVAI_DB_PASSWORD" in _release(tmp_path, unsafe).stderr


def test_a_vm_rollback_without_history_is_refused(tmp_path):
    result = _release(tmp_path, "AVAI_DB_PASSWORD=" + "a" * 24 + "\n", "--rollback")
    assert result.returncode == 1
    assert "no release history" in result.stderr


def test_the_vm_template_launches_with_personal_talk_off():
    template = (_VM / "env.example").read_text(encoding="utf-8")
    assert re.search(r"^AVAI_STRICT_MODE=1$", template, re.M)


def test_the_vm_template_does_not_default_to_a_foreign_model_host():
    template = (_VM / "env.example").read_text(encoding="utf-8")
    assert re.search(r"^SANGAM_AGENT_BACKEND=sarvam$", template, re.M)
    assert "OPENROUTER" not in template and "GEMINI" not in template


def test_the_vm_stack_publishes_nothing_but_the_front_door():
    yaml = pytest.importorskip("yaml")
    stack = yaml.safe_load((_VM / "compose.yml").read_text(encoding="utf-8"))
    services = stack["services"]
    assert {name for name, unit in services.items() if "ports" in unit} == {"caddy"}
    assert stack["networks"]["data"]["internal"] is True
    assert services["postgres"]["networks"] == ["data"]
    assert services["api"]["cap_drop"] == ["ALL"]

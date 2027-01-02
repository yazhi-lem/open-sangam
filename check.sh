#!/usr/bin/env bash
#
# check.sh — run open-sangam's GitHub Actions checks on this machine.
#
# Default gates mirror .github/workflows/ci.yml, in the same order and with the
# same working directories and commands, so a green run here means the same
# three jobs should pass in CI:
#
#   frontend  -> job `lint-and-build`     (Node 24: npm ci, lint, test, build)
#   corpus    -> job `corpus-and-python`  (Python 3.11: schema validation, backend pytest)
#   avai      -> job `avai-tests`         (Python 3.12: avai pytest, fast_eval, compileall)
#
# One opt-in gate stays off by default because it spends real model tokens and
# needs a provider key — it mirrors .github/workflows/avai-live-smoke.yml:
#
#   live      -> job `live-smoke` (--live): avai.evals.qa_smoke against a real backend
#
# Local-only differences: each Python gate gets its own venv under .ci/ (CI
# starts clean too); logs land in .ci/logs/ and only the failing tail is shown.
#
# Usage:
#   ./check.sh                        # frontend + corpus + avai
#   ./check.sh --only frontend,avai   # subset; the rest is a partial verdict
#   ./check.sh --skip corpus          # same, said the other way round
#   ./check.sh --live                 # add the key-gated live smoke
#   ./check.sh --skip-install         # reuse node_modules/ and .ci venvs
#   ./check.sh --list-gates           # print id|mode lines
#   ./check.sh --help
#
# Exit code: 0 = every selected gate passed; 1 = one or more checks failed.
# Regression tests: scripts/tests/test_check.sh

set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOGS="$REPO_ROOT/.ci/logs"

RUN_FRONTEND=1
RUN_CORPUS=1
RUN_AVAI=1
RUN_LIVE=0
SKIP_INSTALL=0

PASS=0
FAILED=0
PARTIAL=()
ONLY_SET=""
ONLY_FLAG=""

# --- reporting helpers ------------------------------------------------------

step() { printf '\n%s\n' "$*"; }
pass() {
	printf '  pass  %s\n' "$*"
	PASS=$((PASS + 1))
}
fail() {
	printf '  FAIL  %s\n' "$*" >&2
	FAILED=$((FAILED + 1))
}
note() { printf '  note  %s\n' "$*"; }
skip() { printf '  skip  %s\n' "$*"; }

# reset_log <gate> — a gate starts with an empty log, so a failing check can
# only print this run's output and never the tail of a previous run.
reset_log() { : >"$LOGS/$1.log"; }

# skipped_because <reason> <label...> — checks that cannot run after an earlier
# failure in the same gate are reported as skipped, not silently dropped.
skipped_because() {
	local reason="$1"
	local label
	shift
	for label in "$@"; do skip "$label — $reason"; done
}

# check_node_version <expected-major> — warn (never fail) when this machine's
# Node major differs from the one ci.yml pins, same style as the Python note.
check_node_version() {
	local expected="$1"
	local actual major
	actual="$(node -v 2>/dev/null)"
	[ -n "$actual" ] || return 0
	major="${actual#v}"
	major="${major%%.*}"
	if [ "$major" != "$expected" ]; then
		note "CI uses Node $expected, this machine has $actual"
	fi
}

# check <log-file> <label> <working-dir> <command...>
# One gate check, run the way a CI step would: working directory first, output
# to the gate log, and the tail printed only when it fails. Every check runs —
# a failure does not abort the gate — so one run reports all breakage.
check() {
	local log="$1" label="$2" cwd="$3"
	shift 3

	if ( cd "$REPO_ROOT/$cwd" && "$@" ) >>"$log" 2>&1; then
		pass "$label"
		return 0
	fi

	fail "$label"
	tail -n 25 "$log" | sed 's/^/        /' >&2
	echo "        log: ${log#"$REPO_ROOT"/}" >&2
	return 1
}

# ensure_python <venv-name> — sets PYTHON to .ci/venv-<name>, creating it if
# needed, so each Python gate installs into a clean environment like CI does.
ensure_python() {
	local name="$1"
	local venv="$REPO_ROOT/.ci/venv-$name"

	PYTHON=""
	if [ -x "$venv/bin/python" ]; then
		PYTHON="$venv/bin/python"
	elif [ -x "$venv/Scripts/python.exe" ]; then
		PYTHON="$venv/Scripts/python.exe"
	elif [ "$SKIP_INSTALL" -eq 1 ]; then
		note "--skip-install, but .ci/venv-$name does not exist"
		return 1
	else
		python -m venv "$venv" || return 1
		if [ -x "$venv/bin/python" ]; then
			PYTHON="$venv/bin/python"
		elif [ -x "$venv/Scripts/python.exe" ]; then
			PYTHON="$venv/Scripts/python.exe"
		else
			return 1
		fi
	fi

	# CI pins a minor version; a local mismatch explains failures that will not
	# reproduce there, so name it instead of letting it look like a regression.
	local expected="$2"
	local actual
	actual="$("$PYTHON" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2>/dev/null)"
	if [ -n "$actual" ] && [ "$actual" != "$expected" ]; then
		note "CI uses Python $expected, .ci/venv-$name is $actual"
	fi

	return 0
}

usage() {
	# Print the leading comment block, stopping at the first line that is not a
	# comment: editing the header can neither truncate the help nor leak code.
	awk 'NR > 1 { if ($0 !~ /^#/) exit; sub(/^# ?/, ""); print }' "$0"
}

# --- argument parsing -------------------------------------------------------

require_gate() {
	case "$1" in
	frontend | corpus | avai) return 0 ;;
	*)
		printf 'unknown gate: %s (expected frontend, corpus or avai)\n' "$1" >&2
		exit 2
		;;
	esac
}

# disable_gate <name> <reason-flag> — record the gate as skipped on request, so
# the final verdict says it was not a full run.
disable_gate() {
	case "$1" in
	frontend) RUN_FRONTEND=0 ;;
	corpus) RUN_CORPUS=0 ;;
	avai) RUN_AVAI=0 ;;
	esac
	PARTIAL+=("$1 ($2)")
}

while [ $# -gt 0 ]; do
	case "$1" in
	-h | --help)
		usage
		exit 0
		;;
	--list-gates)
		printf '%s\n' 'frontend|full' 'corpus|full' 'avai|full' 'live|full'
		exit 0
		;;
	--only)
		[ $# -ge 2 ] || { printf '%s needs a gate name\n' "$1" >&2; exit 2; }
		ONLY_FLAG="$2"
		IFS=',' read -r -a gates <<<"$2"
		for gate in "${gates[@]}"; do
			require_gate "$gate"
			ONLY_SET="$ONLY_SET $gate"
		done
		shift 2
		;;
	--skip)
		[ $# -ge 2 ] || { printf '%s needs a gate name\n' "$1" >&2; exit 2; }
		IFS=',' read -r -a gates <<<"$2"
		for gate in "${gates[@]}"; do
			require_gate "$gate"
			disable_gate "$gate" "--skip $gate"
		done
		shift 2
		;;
	--live) RUN_LIVE=1; shift ;;
	--skip-install) SKIP_INSTALL=1; shift ;;
	*)
		printf 'unknown option: %s (see --help)\n' "$1" >&2
		exit 2
		;;
	esac
done

# --only is resolved once, after parsing, so naming two gates cannot disable each
# other: `--only frontend,corpus` used to turn both off.
if [ -n "$ONLY_SET" ]; then
	for gate in frontend corpus avai; do
		case " $ONLY_SET " in
		*" $gate "*) ;;
		*) disable_gate "$gate" "--only $ONLY_FLAG" ;;
		esac
	done
fi

# Reusing installed dependencies is a skip on request, so the verdict must not
# claim a full run: npm ci and the two Python installs are part of what CI proves.
if [ "$SKIP_INSTALL" -eq 1 ]; then
	PARTIAL+=("installs (--skip-install)")
fi

mkdir -p "$LOGS" || exit 1

# --- gates ------------------------------------------------------------------

echo "open-sangam local CI — $REPO_ROOT"
echo "mirrors .github/workflows/ci.yml; logs: ${LOGS#"$REPO_ROOT"/}"
[ "$SKIP_INSTALL" -eq 1 ] && echo "mode: --skip-install (dependency installs reused)"

# --------------------------------------------------------------------------
if [ "$RUN_FRONTEND" -eq 1 ]; then
	step "Frontend (frontend) — CI job lint-and-build"
	reset_log frontend
	if ! command -v node >/dev/null 2>&1; then
		fail "node is on PATH"
		note "install Node 24 for CI parity"
		skipped_because "node missing" "npm ci" "npm run lint" "npm test" "npm run build"
	else
		note "node $(node -v)"
		check_node_version 24
		blocked=""
		if [ "$SKIP_INSTALL" -eq 0 ]; then
			check "$LOGS/frontend.log" "npm ci" frontend npm ci || blocked="npm ci failed"
		else
			note "npm ci skipped (--skip-install)"
		fi
		if [ -n "$blocked" ]; then
			skipped_because "$blocked" "npm run lint" "npm test" "npm run build"
		else
			check "$LOGS/frontend.log" "npm run lint" frontend npm run lint
			check "$LOGS/frontend.log" "npm test" frontend npm test
			check "$LOGS/frontend.log" "npm run build" frontend npm run build
		fi
	fi
else
	step "Frontend (frontend) — skipped on request"
fi

# --------------------------------------------------------------------------
if [ "$RUN_CORPUS" -eq 1 ]; then
	step "Corpus and backend (corpus) — CI job corpus-and-python"
	reset_log corpus
	if ! command -v python >/dev/null 2>&1; then
		fail "python is on PATH"
		skipped_because "python missing" "python -m normalizer.validate_corpus" "python -m pytest tests -q"
	elif ! ensure_python backend 3.11; then
		fail "a usable Python for .ci/venv-backend"
		skipped_because "no usable Python" "python -m normalizer.validate_corpus" "python -m pytest tests -q"
	else
		blocked=""
		if [ "$SKIP_INSTALL" -eq 0 ]; then
			check "$LOGS/corpus.log" "pip install -r backend/python/requirements.txt" . \
				"$PYTHON" -m pip install --disable-pip-version-check \
				-r backend/python/requirements.txt || blocked="pip install failed"
		else
			note "pip install skipped (--skip-install)"
		fi
		if [ -n "$blocked" ]; then
			skipped_because "$blocked" \
				"python -m normalizer.validate_corpus" "python -m pytest tests -q"
		else
			check "$LOGS/corpus.log" "python -m normalizer.validate_corpus" backend/python \
				"$PYTHON" -m normalizer.validate_corpus
			check "$LOGS/corpus.log" "python -m pytest tests -q" backend/python \
				"$PYTHON" -m pytest tests -q
		fi
	fi
else
	step "Corpus and backend (corpus) — skipped on request"
fi

# --------------------------------------------------------------------------
if [ "$RUN_AVAI" -eq 1 ]; then
	step "Avai (avai) — CI job avai-tests"
	reset_log avai
	if ! command -v python >/dev/null 2>&1; then
		fail "python is on PATH"
		skipped_because "python missing" "python -m pytest avai/tests -q" \
			"python -m avai.evals.fast_eval" "python -m compileall -q agents/avai"
	elif ! ensure_python avai 3.12; then
		fail "a usable Python for .ci/venv-avai"
		skipped_because "no usable Python" "python -m pytest avai/tests -q" \
			"python -m avai.evals.fast_eval" "python -m compileall -q agents/avai"
	else
		blocked=""
		if [ "$SKIP_INSTALL" -eq 0 ]; then
			check "$LOGS/avai.log" "pip install -r agents/avai/requirements.txt" . \
				"$PYTHON" -m pip install --disable-pip-version-check \
				-r agents/avai/requirements.txt || blocked="pip install failed"
		else
			note "pip install skipped (--skip-install)"
		fi
		if [ -n "$blocked" ]; then
			skipped_because "$blocked" "python -m pytest avai/tests -q" \
				"python -m avai.evals.fast_eval" "python -m compileall -q agents/avai"
		else
			check "$LOGS/avai.log" "python -m pytest avai/tests -q" agents \
				"$PYTHON" -m pytest avai/tests -q
			check "$LOGS/avai.log" "python -m avai.evals.fast_eval" agents \
				"$PYTHON" -m avai.evals.fast_eval
			check "$LOGS/avai.log" "python -m compileall -q agents/avai" . \
				"$PYTHON" -m compileall -q agents/avai
		fi
	fi
else
	step "Avai (avai) — skipped on request"
fi

# --------------------------------------------------------------------------
if [ "$RUN_LIVE" -eq 1 ]; then
	step "Live smoke (live) — workflow avai-live-smoke.yml"
	reset_log live
	note "the workflow pins its default model (google/gemini-2.5-flash) and offers\
 openrouter or gemini only; this run uses SANGAM_AGENT_MODEL and avai config\
 defaults, so a green local live smoke does not prove that model works"
	if [ -z "${SANGAM_AGENT_BACKEND:-}" ]; then
		skip "SANGAM_AGENT_BACKEND is not set (choose openrouter, gemini or sarvam)"
		PARTIAL+=("live (no SANGAM_AGENT_BACKEND)")
	elif ! ensure_python avai 3.12; then
		fail "a usable Python for .ci/venv-avai"
	elif ! ( cd "$REPO_ROOT/agents" && "$PYTHON" -c 'import avai.evals.qa_smoke' ) \
		>>"$LOGS/live.log" 2>&1; then
		note "avai dependencies missing in .ci/venv-avai; run the avai gate first"
		skip "live smoke"
		PARTIAL+=("live (avai dependencies missing)")
	else
		# The workflow skips, not fails, when the provider key is absent; keep
		# that behaviour rather than turning a missing secret into a red run.
		key_var=""
		case "${SANGAM_AGENT_BACKEND}" in
		openrouter) key_var="OPENROUTER_API_KEY" ;;
		gemini) key_var="GEMINI_API_KEY" ;;
		sarvam) key_var="SARVAM_API_KEY" ;;
		esac
		if [ -n "$key_var" ] && [ -z "${!key_var:-}" ]; then
			note "$key_var is not set"
			skip "live smoke"
			PARTIAL+=("live ($key_var is not set)")
		else
			check "$LOGS/live.log" "python -m avai.evals.qa_smoke" agents \
				"$PYTHON" -m avai.evals.qa_smoke
		fi
	fi
else
	step "Live smoke (live) — skipped, pass --live to include"
fi

# --------------------------------------------------------------------------
echo
echo "Logs: $LOGS"
if [ "$FAILED" -eq 0 ] && [ ${#PARTIAL[@]} -gt 0 ]; then
	echo "CI (local): the gates that ran passed, but this is NOT a full verdict."
	printf '  skipped on request: %s\n' "${PARTIAL[@]}"
elif [ "$FAILED" -eq 0 ]; then
	echo "CI (local): all gates passed."
else
	echo "CI (local): failures above." >&2
fi
if [ "$FAILED" -eq 0 ]; then exit 0; else exit 1; fi

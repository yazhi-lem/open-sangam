#!/usr/bin/env bash
#
# test_ci_local.sh — regression tests for scripts/ci_local.sh.
#
# Run from anywhere:  scripts/tests/test_ci_local.sh
#
# The first test is the stale-log regression: before the fix, `check()` appended
# to .ci/logs/<gate>.log and never truncated it, so a failing check whose own
# output was empty printed the *previous* run's tail instead. The gate now
# truncates its log on entry, and this test proves it by pre-filling the log with
# 30 OLD-RUN-ERROR lines and failing a check that writes nothing.

set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
CI_LOCAL="$REPO_ROOT/scripts/ci_local.sh"
TMP="$(mktemp -d)"
FAILURES=0
RESTORE_LOG=""

# Invoked through the EXIT trap below, not called by name.
# shellcheck disable=SC2329
cleanup() {
	if [ -n "$RESTORE_LOG" ] && [ -f "$RESTORE_LOG" ]; then
		cp "$RESTORE_LOG" "$REPO_ROOT/.ci/logs/frontend.log"
	elif [ -n "$RESTORE_LOG" ]; then
		rm -f "$REPO_ROOT/.ci/logs/frontend.log"
	fi
	rm -rf "$TMP"
}
trap cleanup EXIT

ok() { printf '  pass  %s\n' "$*"; }
bad() {
	printf '  FAIL  %s\n' "$*" >&2
	FAILURES=$((FAILURES + 1))
}

# A PATH shim that answers the version probe and fails silently, so the only
# thing that can appear under a failing check is a stale log tail.
SHIM="$TMP/bin"
mkdir -p "$SHIM"
printf '#!/bin/sh\necho v24.0.0\n' >"$SHIM/node"
printf '#!/bin/sh\nexit 1\n' >"$SHIM/npm"
chmod +x "$SHIM/node" "$SHIM/npm"

test_stale_log_tail_is_not_reprinted() {
	echo "stale log tail (item 2)"
	local log="$REPO_ROOT/.ci/logs/frontend.log"
	local out="$TMP/out.txt"

	mkdir -p "$REPO_ROOT/.ci/logs"
	if [ -f "$log" ]; then
		cp "$log" "$TMP/frontend.log.saved"
		RESTORE_LOG="$TMP/frontend.log.saved"
	else
		RESTORE_LOG="empty"
	fi

	: >"$log"
	local i
	for i in $(seq 30); do printf 'OLD-RUN-ERROR line %s\n' "$i" >>"$log"; done

	PATH="$SHIM:$PATH" bash "$CI_LOCAL" --only frontend --skip-install >"$out" 2>&1
	local status=$?

	# Three checks run after the install step and all three fail silently, so the
	# exit code is the failure count, not a boolean.
	if [ "$status" -eq 3 ]; then
		ok "exit code is the failure count (3 failed checks)"
	else
		bad "exit code is the failure count (want 3, got $status)"
	fi

	if grep -q 'FAIL  npm run lint' "$out"; then
		ok "the failing check is reported"
	else
		bad "the failing check is reported"
	fi

	if grep -q 'OLD-RUN-ERROR' "$out"; then
		bad "no OLD-RUN-ERROR line reaches the terminal"
		grep -n 'OLD-RUN-ERROR' "$out" | head -3 | sed 's/^/        /' >&2
	else
		ok "no OLD-RUN-ERROR line reaches the terminal"
	fi

	if grep -q 'OLD-RUN-ERROR' "$log"; then
		bad "the gate log was truncated before the failing check ran"
	else
		ok "the gate log was truncated before the failing check ran"
	fi

	if grep -q 'FAIL  npm run build' "$out"; then
		ok "checks still run after a failure inside the gate"
	else
		bad "checks still run after a failure inside the gate"
	fi
}

test_stale_log_tail_is_not_reprinted

echo
if [ "$FAILURES" -eq 0 ]; then
	echo "test_ci_local.sh: all tests passed."
	exit 0
fi
echo "test_ci_local.sh: $FAILURES assertion(s) failed." >&2
exit 1

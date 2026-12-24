#!/usr/bin/env bash
# Checks how release.sh picks a rollback target from releases.log, without
# Docker: `--rollback-target` prints the pick and exits.
#   bash deploy/e2e/release_test.sh
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
dir="$(mktemp -d)"
trap 'rm -rf -- "$dir"' EXIT
fail=0
pick() { APP_DIR="$dir" bash "$here/release.sh" --rollback-target; }
expect() {
  local want="$1" got
  got="$(pick)"
  if [ "$got" = "$want" ]; then echo "ok   $2"; else echo "FAIL $2: wanted '$want', got '$got'"; fail=1; fi
}

: > "$dir/releases.log"
expect "" "no history: nothing to roll back to"

printf 't A release\nt B release\nt C release\n' > "$dir/releases.log"
expect "B" "after A B C, roll back to B"

printf 't B rollback\n' >> "$dir/releases.log"
expect "A" "a second rollback goes further back, not forward to C"

printf 't A rollback\n' >> "$dir/releases.log"
expect "" "back at the first release: nothing earlier"

printf 't D release\n' >> "$dir/releases.log"
expect "A" "a new release after rollbacks rolls back to what was running"

printf 't A\nt B\n' > "$dir/releases.log"
expect "A" "two-field lines from before the new format count as releases"

exit "$fail"

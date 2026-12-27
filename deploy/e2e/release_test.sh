#!/usr/bin/env bash
# Checks release.sh without Docker: how it picks a rollback target from
# releases.log (`--rollback-target`), and, with a fake `docker` on PATH, what
# it pulls, what it restarts when a build is unhealthy, and what it records.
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

# --- With a fake docker: no registry, no daemon. ---
bin="$dir/bin"; mkdir -p "$bin" "$dir/sites"
cat > "$bin/docker" <<'SH'
#!/usr/bin/env bash
# Logs each call; `image inspect` succeeds for images in $FAKE_LOCAL, and
# `compose up` fails while OPEN_SANGAM_WEB_IMAGE is in $FAKE_UNHEALTHY.
echo "docker $* [${OPEN_SANGAM_WEB_IMAGE:-}]" >> "$FAKE_CALLS"
[ "$1" = ps ] && { [ -n "${FAKE_TLS:-}" ] && echo tls1; exit 0; }
case "$1 $2" in
  "image inspect") case " $FAKE_LOCAL " in *" $3 "*) exit 0 ;; *) exit 1 ;; esac ;;
esac
if [ "$1" = compose ]; then
  for a in "$@"; do
    if [ "$a" = up ]; then case " $FAKE_UNHEALTHY " in *" $OPEN_SANGAM_WEB_IMAGE "*) exit 1 ;; esac; fi
  done
fi
exit 0
SH
printf '#!/bin/sh\nexit 7\n' > "$bin/curl"   # the front door never answers
printf '#!/bin/sh\nexit 0\n' > "$bin/sleep"
chmod +x "$bin/sleep"
chmod +x "$bin/docker" "$bin/curl"
printf 'SANGAM_AGENT_BACKEND=sarvam\n' > "$dir/.env.production"
run() {  # run release.sh with the fake docker; prints its exit code
  : > "$dir/calls"
  set +e
  PATH="$bin:$PATH" FAKE_TLS="${FAKE_TLS:-}" APP_DIR="$dir" YAZHI_FRONT_SITES="$dir/sites" FAKE_CALLS="$dir/calls" \
    bash "$here/release.sh" "$@" </dev/null >"$dir/out" 2>&1
  echo $?
  set -e
}
check() {  # check <description> <command...>
  local what="$1"; shift
  if "$@"; then echo "ok   $what"; else echo "FAIL $what"; sed 's/^/     /' "$dir/out" "$dir/calls"; fail=1; fi
}
A=reg/open-sangam-web:sha-aaaaaaa B=reg/open-sangam-web:sha-bbbbbbb

printf 't %s release\nt %s release\n' "$A" "$B" > "$dir/releases.log"
code="$(FAKE_LOCAL="$A $B ${A/-web:/-api:} ${B/-web:/-api:}" FAKE_UNHEALTHY="" run --rollback)"
check "a rollback to an image already here does not pull (the gate gives it no login)" \
  test "$code" = 0 -a -z "$(grep -- ' pull' "$dir/calls")"
check "the rollback is recorded" grep -q "$A rollback" "$dir/releases.log"

printf 't %s release\nt %s release\n' "$A" "$B" > "$dir/releases.log"
code="$(FAKE_LOCAL="$A $B ${A/-web:/-api:} ${B/-web:/-api:}" FAKE_UNHEALTHY="$A" run --rollback)"
check "an unhealthy rollback target starts the release that was serving again" \
  test "$code" != 0 -a -n "$(grep -- " up .*\[$B\]" "$dir/calls")"
check "an unhealthy rollback records nothing" test "$(wc -l < "$dir/releases.log")" -eq 2

C=reg/open-sangam-web:sha-ccccccc
printf 't %s release\n' "$B" > "$dir/releases.log"
code="$(FAKE_LOCAL="$B ${B/-web:/-api:}" FAKE_UNHEALTHY="" run "$C")"
check "a new image is pulled" test "$code" = 0 -a -n "$(grep -- ' pull' "$dir/calls")"
printf 't %s release\n' "$B" > "$dir/releases.log"
code="$(FAKE_LOCAL="$B ${B/-web:/-api:}" FAKE_UNHEALTHY="" FAKE_TLS=1 run "$C")"
check "a healthy release is recorded even when the front-door check then fails" \
  test "$code" != 0 -a -n "$(grep "$C release" "$dir/releases.log")"

printf 'SANGAM_AGENT_BACKEND=\n' > "$dir/.env.production"
code="$(FAKE_LOCAL="" FAKE_UNHEALTHY="" run "$C")"
check "an empty model backend is refused (the app would fall back to a host outside India)" \
  test "$code" != 0 -a -n "$(grep SANGAM_AGENT_BACKEND "$dir/out")" -a ! -s "$dir/calls"
printf 'SANGAM_AGENT_BACKEND=openrouter\n' > "$dir/.env.production"
code="$(FAKE_LOCAL="" FAKE_UNHEALTHY="" run "$C")"
check "a backend this server does not run is refused" \
  test "$code" != 0 -a -n "$(grep 'openrouter is not one' "$dir/out")" -a ! -s "$dir/calls"
printf 'SANGAM_AGENT_BACKEND=sarvam\n' > "$dir/.env.production"

# The template the operator copies.
tpl="$here/env.example"
check "the template pins the sarvam backend" grep -qx 'SANGAM_AGENT_BACKEND=sarvam' "$tpl"
check "the template names no model host outside India" sh -c "! grep -qiE 'openrouter|gemini|openai\.com|anthropic' '$tpl'"
check "the template fails readiness without a model key" grep -qx 'AVAI_STRICT_READINESS=1' "$tpl"
check "the Caddy site keeps the API's counters private" grep -q 'handle /avai/metrics' "$here/open-sangam.caddy"

exit "$fail"

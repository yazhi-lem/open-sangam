#!/usr/bin/env bash
# Runs ON the VM, from a clean checkout of open-sangam: build this commit,
# start it, and check it answers before calling it released.
#
#   sudo deploy/avai-vm/release.sh                 behind yazhi-api's shared Caddy
#   sudo deploy/avai-vm/release.sh --standalone    with its own Caddy on 80/443
#   sudo deploy/avai-vm/release.sh --rollback      the previous image, same front door
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/avai}"
SITES_DIR="${YAZHI_FRONT_SITES:-/opt/yazhi-front/sites}"
export YAZHI_FRONT_NETWORK="${YAZHI_FRONT_NETWORK:-yazhi-front}"
export AVAI_ENV_FILE="$APP_DIR/.env.production"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$HERE/../.." && pwd)"
LOG="$APP_DIR/releases.log"

log() { printf '[avai] %s\n' "$*"; }
die() { printf '[avai] error: %s\n' "$*" >&2; exit 1; }

standalone=0 rollback=0
for arg in "$@"; do
  case "$arg" in
    --standalone) standalone=1 ;;
    --rollback) rollback=1 ;;
    *) die "unknown option $arg" ;;
  esac
done

[ -f "$AVAI_ENV_FILE" ] || die "$AVAI_ENV_FILE is missing (copy deploy/avai-vm/env.example and fill it)"
grep -Eq '^AVAI_DB_PASSWORD=[A-Za-z0-9]{16,}$' "$AVAI_ENV_FILE" \
  || die "AVAI_DB_PASSWORD must be 16 or more letters and digits (openssl rand -hex 24)"

if [ "$rollback" = 1 ]; then
  [ -s "$LOG" ] || die "no release history at $LOG"
  current="$(tail -n 1 "$LOG" | awk '{print $2}')"
  sha="$(awk -v cur="$current" '$2 != cur {prev=$2} END {print prev}' "$LOG")"
  [ -n "$sha" ] || die "no earlier release than $current"
  log "rolling back from $current to $sha"
else
  [ -z "$(git -C "$ROOT" status --porcelain)" ] || die "the checkout has local changes; release a commit"
  sha="$(git -C "$ROOT" rev-parse --short=12 HEAD)"
fi
export AVAI_VERSION="$sha" AVAI_IMAGE="open-sangam/api:sha-$sha"
if ! docker image inspect "$AVAI_IMAGE" >/dev/null 2>&1; then
  [ "$rollback" = 0 ] || die "$AVAI_IMAGE is no longer on this VM; check out $sha and release it"
  log "building $AVAI_IMAGE"
  docker build -f "$ROOT/agents/avai/Dockerfile" -t "$AVAI_IMAGE" "$ROOT"
fi

COMPOSE=(docker compose --env-file "$AVAI_ENV_FILE" -f "$HERE/compose.yml")
if [ "$standalone" = 1 ]; then
  docker network inspect "$YAZHI_FRONT_NETWORK" >/dev/null 2>&1 || docker network create "$YAZHI_FRONT_NETWORK" >/dev/null
  COMPOSE+=(--profile standalone)
else
  docker network inspect "$YAZHI_FRONT_NETWORK" >/dev/null 2>&1 \
    || die "network $YAZHI_FRONT_NETWORK not found: release yazhi-api with --with tls --with front, or use --standalone"
fi

# The container being up is not the claim. Strict readiness needs the corpus,
# the graph and a model key; records must be in the Postgres above, and answer.
check() {
  "${COMPOSE[@]}" exec -T api python - <<'PY'
import json, sys, urllib.error, urllib.request
def get(path):
    try:
        return json.load(urllib.request.urlopen("http://127.0.0.1:8080" + path, timeout=20))
    except urllib.error.HTTPError as exc:
        sys.exit(f"[avai] {path} answered {exc.code}: {exc.read().decode()}")
ready = get("/avai/health/ready")
caps = get("/avai/capabilities")
records = caps["research_records"]
poets = {p["id"] for p in caps["poets"]}
if ready["status"] != "ready":
    sys.exit(f"[avai] not ready: {ready}")
# `.get`: a store that is not configured at all reports `durable` and no
# `reachable` key, and a KeyError here would read as a script bug, not a
# misconfigured release.
if not (records.get("durable") and records.get("reachable")):
    sys.exit(f"[avai] research records are not in a working Postgres: {records}")
if poets != {"nakkirar", "avvaiyar", "kapilar", "tholkappiyar", "paranar"}:
    sys.exit(f"[avai] expected the five pulavars, got {sorted(poets)}")
print("[avai] ready: five pulavars, records in Postgres")
PY
}

if ! { "${COMPOSE[@]}" up -d --wait --wait-timeout 180 && check; }; then
  good="$(tail -n 1 "$LOG" 2>/dev/null | awk '{print $2}')"
  if [ -n "$good" ] && [ "$good" != "$sha" ] && docker image inspect "open-sangam/api:sha-$good" >/dev/null 2>&1; then
    log "$sha failed its checks; putting $good back"
    AVAI_VERSION="$good" AVAI_IMAGE="open-sangam/api:sha-$good" "${COMPOSE[@]}" up -d --wait --wait-timeout 180
  fi
  die "$sha was not released"
fi

if [ "$standalone" = 0 ] && [ -d "$SITES_DIR" ]; then
  install -m 644 "$HERE/avai.caddy" "$SITES_DIR/avai.caddy"
  tls="$(docker ps -q --filter label=com.docker.compose.project=yazhi-production \
    --filter label=com.docker.compose.service=tls | head -n 1)"
  if [ -n "$tls" ]; then
    docker exec "$tls" caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
  else
    log "the shared Caddy is not running"
  fi
elif [ "$standalone" = 0 ]; then
  log "$SITES_DIR not found, so the shared Caddy has no route here"
fi

# The API is good, so it goes in the history that --rollback reads, even if the
# front door below is not.
printf '%s %s\n' "$(date -u +%FT%TZ)" "$sha" >> "$LOG"

# The way a visitor reaches it, certificate included. Sent to this machine, so
# it tests the front door and not DNS. A first certificate can take a minute.
command -v curl >/dev/null 2>&1 \
  || die "curl is not installed on this VM, and the public check needs it"
host="$(awk '/^[a-z0-9.-]+ \{$/ {print $1; exit}' "$HERE/avai.caddy")"
[ -n "$host" ] || die "no site address to check in $HERE/avai.caddy"
for _ in $(seq "${AVAI_PUBLIC_TRIES:-18}"); do
  if curl -fsS -o /dev/null --max-time 5 --noproxy '*' --resolve "$host:443:127.0.0.1" "https://$host/avai/health/live" 2>/dev/null; then
    log "released $sha: https://$host answers"
    exit 0
  fi
  sleep 5
done
die "$sha is running, but https://$host does not answer through Caddy: check that DNS points here, ports 80 and 443 are open, and the Caddy logs"

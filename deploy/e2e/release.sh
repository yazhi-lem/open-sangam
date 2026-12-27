#!/usr/bin/env bash
# Runs ON Yazhi Two (the E2E server): release one immutable Open Sangam build
# (the -web image and its -api twin).
#
#   yazhi-deploy-gate: release open-sangam sha-abc1234   # how CI reaches it
#   sudo deploy/e2e/release.sh <registry>/yazhi-lem/open-sangam-web:sha-abc1234 < pull-token
#   sudo deploy/e2e/release.sh --rollback
#   deploy/e2e/release.sh --rollback-target              # print what --rollback would pick
#
# CI never ships this file: yazhi-api's deploy gate takes it out of the -web
# image being released (/deploy) and runs it as root from /opt/open-sangam/deploy.
# A pull token given on stdin by hand goes into a throwaway Docker config for
# this run only. Needs: Docker + Compose, the yazhi-front network and sites
# folder (yazhi-api's release with --with front), and $APP_DIR/.env.production.
#
# releases.log lines are `<time> <image> release|rollback`. A rollback pops one
# release off that history, so a second rollback goes further back.
set -euo pipefail

APP_DIR="${APP_DIR:-/opt/open-sangam}"
SITES_DIR="${YAZHI_FRONT_SITES:-/opt/yazhi-front/sites}"
NETWORK="${YAZHI_FRONT_NETWORK:-yazhi-front}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG="$APP_DIR/releases.log"
COMPOSE=(docker compose -p open-sangam -f "$HERE/compose.yml")

log() { printf '[open-sangam] %s\n' "$*"; }
die() { printf '[open-sangam] error: %s\n' "$*" >&2; exit 1; }

# The release history as a stack: a release pushes its image, a rollback pops
# the top (the image it left). Prints "<current> <previous>" from the top.
# Lines with only two fields are releases from before this format.
history_top() {
  [ -s "$LOG" ] || return 0
  awk '
    NF >= 2 && ($3 == "" || $3 == "release") { stack[++n] = $2; next }
    NF >= 3 && $3 == "rollback" { if (n > 0) n--; next }
    END { if (n >= 1) printf "%s %s\n", stack[n], (n >= 2 ? stack[n-1] : "") }
  ' "$LOG"
}

image="${1:-}"
kind=release
[ -n "$image" ] || die "usage: release.sh <image> | --rollback | --rollback-target"
if [ "$image" = "--rollback-target" ]; then
  read -r _ previous <<<"$(history_top)"
  printf '%s\n' "${previous:-}"
  exit 0
fi
if [ "$image" = "--rollback" ]; then
  read -r current previous <<<"$(history_top)"
  [ -n "${current:-}" ] || die "no release history at $LOG"
  [ -n "${previous:-}" ] || die "no earlier release than $current"
  image="$previous"
  kind=rollback
  log "rolling back from $current to $image"
fi
case "${image##*/}" in
  *open-sangam-web:sha-*) ;;  # the api twin is found by tag
  *) die "refusing anything but an open-sangam-web sha- tag: $image" ;;
esac

[ -f "$APP_DIR/.env.production" ] || die "$APP_DIR/.env.production is missing (copy deploy/e2e/env.example and fill it)"
# An empty or missing backend makes the app fall back to a model host outside
# India (agents/avai/config.py), so refuse it here.
backend="$(sed -n 's/^SANGAM_AGENT_BACKEND=//p' "$APP_DIR/.env.production" | tail -n 1 | tr -d '"'"'"'[:space:]')"
case "$backend" in
  sarvam|vllm|ollama|openai_compatible) ;;
  "") die "SANGAM_AGENT_BACKEND is empty in $APP_DIR/.env.production: set it (sarvam, vllm or ollama)" ;;
  *) die "SANGAM_AGENT_BACKEND=$backend is not one this server runs (sarvam, vllm, ollama or openai_compatible)" ;;
esac
docker network inspect "$NETWORK" >/dev/null 2>&1 \
  || die "network $NETWORK not found: release yazhi-api with --with tls --with front first"
[ -d "$SITES_DIR" ] || die "$SITES_DIR not found: release yazhi-api with --with front first"

if [ ! -t 0 ]; then
  token="$(cat)"
  if [ -n "$token" ]; then
    # A pull-only token for the forge registry, kept in a Docker config that
    # lives only for this run, so it is never left in /root/.docker.
    install -d -m 700 /run/open-sangam-release
    rm -rf /run/open-sangam-release/docker
    install -d -m 700 /run/open-sangam-release/docker
    export DOCKER_CONFIG=/run/open-sangam-release/docker
    trap 'rm -rf /run/open-sangam-release/docker' EXIT
    printf '%s' "$token" | docker login "${image%%/*}" -u "${REGISTRY_USER:?REGISTRY_USER is not set}" --password-stdin >/dev/null
    unset token
  fi
fi

use_image() { export OPEN_SANGAM_WEB_IMAGE="$1" OPEN_SANGAM_API_IMAGE="${1/open-sangam-web:/open-sangam-api:}"; }
use_image "$image"
export YAZHI_FRONT_NETWORK="$NETWORK" APP_DIR
"${COMPOSE[@]}" config --quiet || die "compose config does not render"
# A sha- tag never changes, so images already on this machine (always the
# case for a rollback) are used as they are. That keeps `rollback`, which the
# gate runs with no registry login, from failing at a pull it does not need.
if docker image inspect "$OPEN_SANGAM_WEB_IMAGE" >/dev/null 2>&1 \
  && docker image inspect "$OPEN_SANGAM_API_IMAGE" >/dev/null 2>&1; then
  log "using $image and its api twin, already on this machine"
else
  "${COMPOSE[@]}" pull --quiet
fi
read -r running _ <<<"$(history_top)"
if ! "${COMPOSE[@]}" up -d --wait --wait-timeout 120; then
  if [ -n "${running:-}" ] && [ "$running" != "$image" ]; then
    log "$image did not become healthy; starting $running again"
    use_image "$running"
    "${COMPOSE[@]}" up -d --wait --wait-timeout 120 || die "$running did not come back either: the site is down"
    die "$kind of $image failed its health check; $running is serving again"
  fi
  die "$image did not become healthy"
fi
log "web and api are healthy on $image"

# Record it now that this build is what runs, so releases.log always matches
# the running containers, even if the front-door check below fails and someone
# rolls back from there.
printf '%s %s %s\n' "$(date -u +%FT%TZ)" "$image" "$kind" >> "$LOG"

# Hand Caddy the site only once the container answers, then reload it in place.
install -m 644 "$HERE/open-sangam.caddy" "$SITES_DIR/open-sangam.caddy"
tls="$(docker ps -q --filter label=com.docker.compose.project=yazhi-production \
  --filter label=com.docker.compose.service=tls | head -n 1)"
if [ -n "$tls" ]; then
  docker exec "$tls" caddy reload --config /etc/caddy/Caddyfile --adapter caddyfile
  log "front door reloaded"
else
  log "warning: no yazhi-production tls unit running; the site is up but not routed yet"
fi

# Through the front door, the way a visitor reaches it.
if [ -n "$tls" ]; then
  ok=0
  for _ in 1 2 3 4 5 6; do
    if curl -fsS -o /dev/null --max-time 5 --resolve "sangam.yazhi.dev:443:127.0.0.1" https://sangam.yazhi.dev/ \
      && curl -fsS -o /dev/null --max-time 5 --resolve "sangam.yazhi.dev:443:127.0.0.1" https://sangam.yazhi.dev/avai/health/live; then ok=1; break; fi
    sleep 5
  done
  [ "$ok" = 1 ] || die "https://sangam.yazhi.dev/ or /avai/health/live did not answer through Caddy after release. $image is running and recorded; if the front door itself is fine, roll back with: sudo yazhi-deploy-gate \"rollback open-sangam\""
  log "https://sangam.yazhi.dev/ and /avai/health/live answer through Caddy"
fi

if [ "$kind" = rollback ]; then log "rolled back to $image"; else log "released $image"; fi

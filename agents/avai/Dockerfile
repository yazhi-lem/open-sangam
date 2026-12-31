# Avai Ask API — container for Cloud Run, docker compose, or any container host.
#
# Build from the REPOSITORY ROOT so the corpus and knowledge graph are in the
# build context:
#   docker build -f agents/avai/Dockerfile -t avai-api .
#   docker run -p 8080:8080 -e OPENROUTER_API_KEY=... avai-api
#
# The e2e VM stack is `docker compose up` from the repo root (services `api`
# and `dev`); see docs/avai/docker-e2e-vm.md. The production VM stack (API +
# its own Postgres + Caddy, releases and rollback) is deploy/avai-vm/compose.yml,
# started by deploy/avai-vm/release.sh: docs/avai/avai-launch-runbook.md §4B.
#
# The tools resolve data relative to the package (parents[3] of avai/tools/*),
# so the image mirrors the repo layout: /app/agents/avai + /app/data.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8080

WORKDIR /app

COPY agents/avai/requirements-runtime.txt /tmp/requirements-runtime.txt
RUN pip install -r /tmp/requirements-runtime.txt

COPY data/texts /app/data/texts
COPY data/knowledge /app/data/knowledge
# pipeline/manifest.json backs two of the six consistency checks in
# tools/collection.py. Without it they report "unavailable" in the image, so the
# tools see a manifest the repository has and the deployment silently does not.
COPY data/pipeline/manifest.json /app/data/pipeline/manifest.json
# scope.py reads catalog.json and poet-aliases.json optionally; without them
# the image silently drops catalog-only works and poet aliases from scope checks.
COPY data/library/catalog.json /app/data/library/catalog.json
COPY data/library/poet-aliases.json /app/data/library/poet-aliases.json
COPY agents/avai /app/agents/avai

# Runtime artifacts (agent_artifacts.jsonl, interaction_graph.json,
# avai_records.sqlite3) are written here. On Cloud Run this is ephemeral per
# instance; in docker compose a named volume keeps them across restarts.
RUN mkdir -p /app/data/generated \
    && useradd --create-home --uid 10001 avai \
    && chown -R avai:avai /app/data/generated

USER avai
WORKDIR /app/agents

EXPOSE 8080

# Liveness only: no corpus walk, no model key required, so a healthy container
# is not restarted just because the model provider is slow or unset. Readiness
# (/avai/health/ready) remains the endpoint for traffic gating.
HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=5 \
    CMD ["python", "-c", "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:%s/avai/health/live' % os.environ.get('PORT', '8080'), timeout=3)"]

CMD ["sh", "-c", "exec uvicorn avai.api.app:app --host 0.0.0.0 --port ${PORT}"]

# Dev console / web app container for the e2e VM.
#
# Build from the REPOSITORY ROOT: the Vite config imports from ../data and the
# predev scripts (build-articles, build-prereads) read ../content, so both must
# be in the build context and at /app/data and /app/content inside the image.
# Three small test-only files are also copied so `npm test` runs in the image.
#
#   docker build -f frontend/Dockerfile -t open-sangam-dev .
#
# In docker compose the `dev` service runs this target behind the `api`
# service; the Vite proxy target is set with AVAI_API_PROXY_TARGET.
FROM node:24-bookworm-slim AS dev

ENV NODE_ENV=development

WORKDIR /app

# Install dependencies first so a source-only change reuses the npm layer.
COPY --chown=node:node frontend/package.json frontend/package-lock.json /app/frontend/
RUN chown -R node:node /app
USER node
RUN cd /app/frontend && npm ci

COPY --chown=node:node frontend /app/frontend
COPY --chown=node:node data /app/data
COPY --chown=node:node content /app/content
# Test-only inputs for src/data/avaiTamilReview.test.js; the dev server never
# reads these. Keep aligned with the exceptions in .dockerignore.
COPY --chown=node:node docs/avai/TAMIL_REVIEW.md /app/docs/avai/TAMIL_REVIEW.md
COPY --chown=node:node .github/workflows/deploy-cloudflare-pages.yml /app/.github/workflows/deploy-cloudflare-pages.yml
COPY --chown=node:node mobile/scripts/avaiReviewGate.mjs /app/mobile/scripts/avaiReviewGate.mjs

WORKDIR /app/frontend

EXPOSE 5173

# Hits the Vite proxy path so the check passes only when the dev console and
# its route to the `api` service both answer.
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=5 \
    CMD ["node", "-e", "fetch('http://127.0.0.1:5173/avai/health/live').then(r => { if (!r.ok) process.exit(1) }).catch(() => process.exit(1))"]

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]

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
# --- Production site for the E2E VM (deploy/e2e) ---------------------------
#
#   docker build -f frontend/Dockerfile --target web -t open-sangam-web .
#
# The same `vite build` the Cloudflare Pages workflow runs, served by Caddy as
# static files. VITE_* values are public by design (they ship in the bundle);
# pass them as build args. VITE_ENABLE_AVAI defaults to 'false'; image.yml
# passes the same value as deploy-cloudflare-pages.yml, and a test holds them
# together.
FROM node:24-bookworm-slim AS build
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json /app/frontend/
RUN cd /app/frontend && npm ci --no-audit --no-fund
COPY frontend /app/frontend
COPY data /app/data
COPY content /app/content
ARG VITE_FIREBASE_API_KEY= \
    VITE_FIREBASE_AUTH_DOMAIN= \
    VITE_FIREBASE_PROJECT_ID= \
    VITE_FIREBASE_STORAGE_BUCKET= \
    VITE_FIREBASE_MESSAGING_SENDER_ID= \
    VITE_FIREBASE_APP_ID= \
    VITE_FUNCTIONS_URL= \
    VITE_AVAI_API_URL= \
    VITE_ENABLE_AVAI=false
ENV VITE_FIREBASE_API_KEY=$VITE_FIREBASE_API_KEY \
    VITE_FIREBASE_AUTH_DOMAIN=$VITE_FIREBASE_AUTH_DOMAIN \
    VITE_FIREBASE_PROJECT_ID=$VITE_FIREBASE_PROJECT_ID \
    VITE_FIREBASE_STORAGE_BUCKET=$VITE_FIREBASE_STORAGE_BUCKET \
    VITE_FIREBASE_MESSAGING_SENDER_ID=$VITE_FIREBASE_MESSAGING_SENDER_ID \
    VITE_FIREBASE_APP_ID=$VITE_FIREBASE_APP_ID \
    VITE_FUNCTIONS_URL=$VITE_FUNCTIONS_URL \
    VITE_AVAI_API_URL=$VITE_AVAI_API_URL \
    VITE_ENABLE_AVAI=$VITE_ENABLE_AVAI
RUN cd /app/frontend && npm run build
# One source for response headers: public/_headers becomes Caddy header lines.
RUN awk -f /app/frontend/scripts/headers-to-caddy.awk /app/frontend/public/_headers > /app/headers.caddy \
 && test -s /app/headers.caddy

FROM caddy:2.8-alpine AS web
ENV XDG_CONFIG_HOME=/tmp/caddy XDG_DATA_HOME=/tmp/caddy
COPY frontend/deploy.Caddyfile /etc/caddy/Caddyfile
COPY --from=build /app/headers.caddy /etc/caddy/headers.caddy
COPY --from=build /app/frontend/dist /srv
# The deploy folder travels inside the -web image, root-owned. yazhi-api's
# deploy gate copies it out and runs its release.sh, so what deploys this build
# is the reviewed code it came from, never a file CI sends to the server.
COPY --chown=root:root --chmod=755 deploy/e2e /deploy
USER 65534:65534
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080/"]
CMD ["caddy", "run", "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile"]

# --- Dev console (docker-compose.yml `dev`) --------------------------------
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
COPY --chown=node:node .github/workflows/image.yml /app/.github/workflows/image.yml
COPY --chown=node:node mobile/scripts/avaiReviewGate.mjs /app/mobile/scripts/avaiReviewGate.mjs

WORKDIR /app/frontend

EXPOSE 5173

# Hits the Vite proxy path so the check passes only when the dev console and
# its route to the `api` service both answer.
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=5 \
    CMD ["node", "-e", "fetch('http://127.0.0.1:5173/avai/health/live').then(r => { if (!r.ok) process.exit(1) }).catch(() => process.exit(1))"]

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0", "--port", "5173"]

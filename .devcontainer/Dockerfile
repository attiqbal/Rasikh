# Dev container for Codespaces / VS Code: Python 3.12, uv and Node 22 (same versions as CI).
# Postgres and Redis run as sibling services (see docker-compose.yml).
FROM docker.io/library/node:22-bookworm-slim AS node

FROM mcr.microsoft.com/devcontainers/python:1-3.12-bookworm

# Node 22 + npm/npx, taken from the official image.
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
    && node --version && npm --version

# uv (Python package manager used by backend/) and the psql client. The base image's Yarn apt
# source is dropped because its signing key has expired before and broke apt-get update.
RUN pip install --no-cache-dir "uv>=0.9" \
    && rm -f /etc/apt/sources.list.d/yarn.list \
    && apt-get update \
    && apt-get install -y --no-install-recommends postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# The workspace is a bind mount on a different filesystem from uv's cache.
ENV UV_LINK_MODE=copy

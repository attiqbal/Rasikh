# Examutor dev container (GitHub Codespaces and VS Code "Reopen in Container").
#
# Everything slow or fragile is done here, once, at image build time, so it is cached by Docker and
# by Codespaces prebuilds, and never runs as a setup step that can half-fail:
#   - Python 3.12 + uv, Node 22 (same versions as CI), psql client
#   - every backend Python package, in /opt/venv (outside the workspace, so VS Code finds the
#     interpreter the moment the editor opens; no "select a Python interpreter" prompt)
#   - Chromium and its system libraries for the browser checks (npm run e2e)
# The build context is the repo root, but .dockerignore lets in only the two lock files it needs.
FROM docker.io/library/node:22-bookworm-slim AS node

FROM mcr.microsoft.com/devcontainers/python:1-3.12-bookworm

# Node 22 + npm/npx, taken from the official image.
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -sf ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
    && ln -sf ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx \
    && node --version && npm --version

# uv (needed: every Python step uses it).
RUN pip install --no-cache-dir "uv==0.11.32" && uv --version

# psql client, for a database shell in the terminal. Nothing in setup needs it, so a broken apt
# mirror only prints a warning instead of failing the whole image (a failed image build is what
# sends a codespace into "recovery mode"). The base image's Yarn apt source is dropped because its
# signing key has expired before and broke apt-get update.
RUN rm -f /etc/apt/sources.list.d/yarn.list \
    && { (apt-get update && apt-get install -y --no-install-recommends postgresql-client) \
         || echo "WARNING: psql was not installed; the SQLTools panel still works."; } \
    && rm -rf /var/lib/apt/lists/*

# Chromium + system libraries for the browser checks (npm run e2e), at the exact Playwright version
# web/package-lock.json pins. Not needed to run the app, so a download problem only warns;
# .devcontainer/install.sh tries again later.
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
COPY web/package-lock.json /tmp/web/package-lock.json
RUN version=$(node -p "require('/tmp/web/package-lock.json').packages['node_modules/playwright'].version") \
    && { npx -y "playwright@${version}" install --with-deps chromium \
         || echo "WARNING: Chromium was not installed; install.sh will retry."; } \
    && mkdir -p /opt/playwright && chown -R vscode:vscode /opt/playwright \
    && rm -rf /tmp/web /var/lib/apt/lists/* /root/.npm

# Backend packages (runtime + dev tools) from backend/uv.lock. `uv run` and `uv sync` in backend/
# use this environment because of UV_PROJECT_ENVIRONMENT.
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy
COPY backend/pyproject.toml backend/uv.lock /tmp/backend/
RUN cd /tmp/backend \
    && UV_COMPILE_BYTECODE=1 uv sync --frozen --python /usr/local/bin/python3.12 --no-cache \
    && rm -rf /tmp/backend \
    && chown -R vscode:vscode /opt/venv \
    && /opt/venv/bin/python -c "import fastapi, sqlalchemy, alembic, pytest, mypy; print('backend packages OK')"
ENV PATH=/opt/venv/bin:$PATH

# Examutor API image for the private server (see docs/operations/DEPLOYMENT.md).
# Build context is the repo root; api.Dockerfile.dockerignore decides what gets in.
FROM python:3.15-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

RUN pip install --no-cache-dir "uv==0.11.32"

# Runtime packages only (no dev tools), from the lock file. Cached until uv.lock changes.
WORKDIR /srv/examutor/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project --no-cache --python /usr/local/bin/python3.12

# The code reads content/exams.json (the exam registry) and every exam's folder (SAT, GRE, GMAT,
# CFA: blueprint, lessons, plans, traps, items, decks, video catalogue) relative to the repo
# root, so keep the same layout: /srv/examutor/{backend,content}. The whole folder is copied so a
# new exam needs no change here (tests/test_deploy_content.py checks this).
COPY backend/ ./
COPY content/ /srv/examutor/content/

RUN useradd --system --home /srv/examutor examutor
USER examutor
ENV PATH=/opt/venv/bin:$PATH

EXPOSE 8000
HEALTHCHECK --interval=15s --timeout=5s --start-period=60s --retries=5 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health', timeout=4)"

# Migrations run on every start (single server, single API container), then the API.
# --proxy-headers: the real visitor IP comes from Caddy (used for rate limits). The API port is
# never published outside the private Docker network, so trusting the forwarded header is safe.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 2 --proxy-headers --forwarded-allow-ips='*' --no-server-header --no-access-log"]

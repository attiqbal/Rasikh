#!/usr/bin/env bash
# Runs once when the codespace / dev container is created. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."

echo "==> Backend dependencies (uv sync)"
(cd backend && uv sync)

echo "==> Web dependencies (npm ci)"
(cd web && npm ci)

echo "==> Chromium for the browser checks (Playwright)"
(cd web && npx playwright install --with-deps chromium) || {
  echo "!! Could not install the browser's system libraries; installing Chromium only."
  (cd web && npx playwright install chromium) \
    || echo "!! Chromium was not installed; browser checks (npm run e2e) need it. Retry later with: cd web && npx playwright install --with-deps chromium"
}

cd backend

echo "==> Waiting for Postgres"
uv run python - <<'PY'
import time

from sqlalchemy import text

from app.db import make_engine

for _ in range(60):
    try:
        with make_engine().connect() as conn:
            conn.execute(text("select 1"))
        break
    except Exception:
        time.sleep(1)
else:
    raise SystemExit("Postgres did not come up on localhost:5432")
PY

echo "==> Database migrations"
uv run alembic upgrade head

seeded=$(uv run python - <<'PY'
from sqlalchemy import text

from app.db import make_engine

with make_engine().connect() as conn:
    print(conn.scalar(text("select count(*) from identity_users where email = 'e2e@example.com'")))
PY
)
if [ "$seeded" = "0" ]; then
  echo "==> Seeding a test account and sample questions"
  uv run python -m scripts.seed_e2e
else
  echo "==> Test account already seeded"
fi

echo
echo "Ready. Start everything with:  scripts/dev.sh"
echo "Sign in as e2e@example.com / 'correct horse battery staple 42' (local test data only)."

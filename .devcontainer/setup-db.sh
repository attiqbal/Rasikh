#!/usr/bin/env bash
# Dev container step 2 (postCreateCommand). Prepares the private dev database:
#   1. wait for Postgres   2. migrations   3. test account + its sample questions
#   4. the full question bank from content/sat/items (every item, same as the importer docs)
# Safe to re-run: every step is idempotent.
set -euo pipefail
cd "$(dirname "$0")/../backend"

step() { printf '\n==> %s\n' "$1"; }

step "Waiting for Postgres on localhost:5432"
uv run python - <<'PY'
import time

import psycopg

for _ in range(90):
    try:
        psycopg.connect("postgresql://examutor:examutor@localhost:5432/examutor").close()
        break
    except psycopg.OperationalError:
        time.sleep(1)
else:
    raise SystemExit("!! Postgres did not start. Run: F1 > Codespaces: Rebuild Container")
PY

step "Database migrations"
uv run alembic upgrade head

step "Test account (e2e@example.com) and its sample questions"
seeded=$(uv run python -c "
import psycopg
with psycopg.connect('postgresql://examutor:examutor@localhost:5432/examutor') as c:
    print(c.execute(\"select count(*) from identity_users where email = 'e2e@example.com'\").fetchone()[0])
")
if [ "$seeded" = "0" ]; then
  uv run python -m scripts.seed_e2e
else
  echo "Already there."
fi

step "Full question bank (content/sat/items)"
uv run python -m app.modules.question_bank.importer

echo
echo "Database ready."

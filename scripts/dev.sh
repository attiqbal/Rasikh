#!/usr/bin/env bash
# Start the API (port 8000) and the web app (port 3000) together. Ctrl+C stops both.
# Works in a codespace and locally (run `docker compose up -d` first when local).
#
# The flags below turn on draft questions, the AI tutor (offline stub) and study plans for this
# private dev database only. Override any of them by exporting it before running this script.
set -euo pipefail
cd "$(dirname "$0")/.."

if [ -n "${CODESPACE_NAME:-}" ]; then
  web_url="https://${CODESPACE_NAME}-3000.${GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN:-app.github.dev}"
else
  web_url="http://localhost:3000"
fi

export EXAMUTOR_PUBLIC_BASE_URL="${EXAMUTOR_PUBLIC_BASE_URL:-$web_url}"
# The API rejects state-changing requests from other origins, so allow the codespace's web URL.
export EXAMUTOR_ALLOWED_ORIGINS="${EXAMUTOR_ALLOWED_ORIGINS:-[\"$web_url\",\"http://localhost:3000\"]}"
export EXAMUTOR_SERVE_UNREVIEWED_ITEMS="${EXAMUTOR_SERVE_UNREVIEWED_ITEMS:-true}"
export EXAMUTOR_AI_TUTOR_ACCESS="${EXAMUTOR_AI_TUTOR_ACCESS:-all}"
export EXAMUTOR_STUDY_PLAN_ACCESS="${EXAMUTOR_STUDY_PLAN_ACCESS:-all}"

trap 'kill 0' EXIT INT TERM

(cd backend && uv run alembic upgrade head && exec uv run uvicorn app.main:app --reload --port 8000) &
(cd web && exec npm run dev) &

echo "API  -> http://localhost:8000/api/v1/health"
echo "Web  -> $web_url"
wait -n

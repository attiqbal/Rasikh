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

# If setup did not finish (for example a network hiccup while the codespace was created), finish it.
if [ ! -x backend/.venv/bin/python ] || [ ! -x web/node_modules/.bin/next ]; then
  echo "Setup has not finished; running it now."
  bash .devcontainer/setup.sh
fi

# Codespaces starts this on every attach; a second window must not start a second copy.
if curl -fs -o /dev/null http://localhost:3000/ 2>/dev/null; then
  echo "Examutor is already running: $web_url"
  exit 0
fi

trap 'kill 0' EXIT INT TERM

(cd backend && uv run alembic upgrade head && exec uv run uvicorn app.main:app --reload --port 8000) &
(cd web && exec npm run dev) &

echo "Examutor web app -> $web_url  (Ports tab: \"Examutor web app\", port 3000)"
wait -n

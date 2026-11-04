#!/usr/bin/env bash
# One command to run Examutor (API on 8000, web app on 3000), in a codespace or locally.
#
#   scripts/dev.sh           start both in the background if they are not running, wait until
#                            they answer, run scripts/doctor.sh, print the web address, then show
#                            the live logs (Ctrl+C stops the log view; the app keeps running)
#   scripts/dev.sh stop      stop both
#   scripts/dev.sh restart   stop, then start
#   scripts/dev.sh logs      show the live logs
#   scripts/dev.sh mail      show the last emails (sign-up, consent and reset links)
#
# Locally, run `docker compose up -d` first for Postgres and Redis.
#
# The flags below turn on draft questions, the AI tutor (offline stub) and study plans for this
# private dev database only. Override any of them by exporting it before running this script.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"

run_dir="${EXAMUTOR_DEV_RUN_DIR:-/tmp/examutor-dev}"
mkdir -p "$run_dir"
api_log="$run_dir/api.log"
web_log="$run_dir/web.log"
mail_file="$run_dir/mail.log"

web_url="$(bash scripts/web-url.sh)"

export EXAMUTOR_PUBLIC_BASE_URL="${EXAMUTOR_PUBLIC_BASE_URL:-$web_url}"
# The API rejects state-changing requests from other origins, so allow the codespace's web URL.
export EXAMUTOR_ALLOWED_ORIGINS="${EXAMUTOR_ALLOWED_ORIGINS:-[\"$web_url\",\"http://localhost:3000\"]}"
# ...and any codespace's web address, in case the codespace name was not known to this shell.
# The API honours this pattern only in development.
export EXAMUTOR_ALLOWED_ORIGIN_PATTERN="${EXAMUTOR_ALLOWED_ORIGIN_PATTERN:-https://[a-z0-9-]+-3000\\.app\\.github\\.dev}"
export EXAMUTOR_SERVE_UNREVIEWED_ITEMS="${EXAMUTOR_SERVE_UNREVIEWED_ITEMS:-true}"
export EXAMUTOR_AI_TUTOR_ACCESS="${EXAMUTOR_AI_TUTOR_ACCESS:-all}"
export EXAMUTOR_STUDY_PLAN_ACCESS="${EXAMUTOR_STUDY_PLAN_ACCESS:-all}"
# No email provider is connected yet, so emails (with their sign-up and consent links) are
# written to a local outbox file instead of being sent. See them with `scripts/dev.sh mail`.
export EXAMUTOR_EMAIL_PROVIDER="${EXAMUTOR_EMAIL_PROVIDER:-outbox}"
export EXAMUTOR_DEV_OUTBOX_FILE="${EXAMUTOR_DEV_OUTBOX_FILE:-$mail_file}"
export NEXT_TELEMETRY_DISABLED=1

answers() { curl -fsS -o /dev/null --max-time "${2:-5}" "$1" 2>/dev/null; }

# Stop whatever listens on a port (only our own processes; works without lsof or fuser).
stop_port() {
  local port=$1 hex inode pid
  hex=$(printf ':%04X ' "$port")
  for inode in $(awk -v p="$hex" '$2 ~ p && $4 == "0A" {print $10}' /proc/net/tcp /proc/net/tcp6 2>/dev/null); do
    for pid in $(ls /proc 2>/dev/null | grep -E '^[0-9]+$'); do
      if ls -l "/proc/$pid/fd" 2>/dev/null | grep -q "socket:\[$inode\]"; then
        kill "$pid" 2>/dev/null || true
      fi
    done
  done
}

stop() {
  for name in web api; do
    if [ -f "$run_dir/$name.pid" ]; then
      # Each part runs in its own process group (setsid), so this stops reloaders and children.
      kill -- -"$(cat "$run_dir/$name.pid")" 2>/dev/null || true
      rm -f "$run_dir/$name.pid"
    fi
  done
  stop_port 3000
  stop_port 8000
  echo "Stopped."
}

wait_for() {  # wait_for <name> <url> <seconds> <log>
  local name=$1 url=$2 limit=$3 log=$4 started=$SECONDS
  printf 'Waiting for the %s' "$name"
  until answers "$url" 60; do
    if [ $((SECONDS - started)) -ge "$limit" ]; then
      printf '\n!! The %s did not answer at %s after %ss. Last lines of %s:\n' "$name" "$url" "$limit" "$log"
      tail -n 30 "$log" || true
      return 1
    fi
    printf '.'
    sleep 2
  done
  printf ' up (%ss)\n' $((SECONDS - started))
}

start() {
  # If setup did not finish (for example a network hiccup while the codespace was created), finish it.
  if [ ! -x web/node_modules/.bin/next ]; then
    echo "Packages are not installed yet; installing them now."
    bash .devcontainer/install.sh
  fi

  if answers http://localhost:8000/api/v1/health && answers http://localhost:3000/; then
    echo "Examutor is already running."
  else
    stop >/dev/null
    : > "$api_log"; : > "$web_log"
    echo "Starting the API (log: $api_log)"
    setsid bash -c 'cd backend && uv run alembic upgrade head && exec uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000' \
      >>"$api_log" 2>&1 < /dev/null &
    echo $! > "$run_dir/api.pid"
    echo "Starting the web app (log: $web_log)"
    setsid bash -c 'cd web && exec npx next dev --hostname 0.0.0.0 --port 3000' \
      >>"$web_log" 2>&1 < /dev/null &
    echo $! > "$run_dir/web.pid"

    wait_for API http://localhost:8000/api/v1/health 120 "$api_log"
    wait_for "web app" http://localhost:3000/ 300 "$web_log"
    # Compile the main pages now, so the first visit in the browser is quick.
    printf 'Preparing pages'
    for page in /sign-in /app /app/practice /app/learn; do
      answers "http://localhost:3000$page" 120 || true
      printf '.'
    done
    echo
  fi

  echo
  bash scripts/doctor.sh || true
  cat <<EOM

  Examutor web app:  $web_url
  Sign in:           e2e@example.com / correct horse battery staple 42   (local test data only)
  In a codespace:    Ports tab > "Examutor web app" (3000) > globe icon, if no tab opened.
  Stop / restart:    scripts/dev.sh stop   |   scripts/dev.sh restart
  Health check:      scripts/doctor.sh
  Emails and links:  scripts/dev.sh mail   (nothing is really sent; links also show below)

Live logs follow (Ctrl+C closes this view; the app keeps running).
EOM
  logs
}

logs() { touch "$mail_file"; exec tail -n 20 -F "$api_log" "$web_log" "$mail_file"; }
mail() {
  if [ -s "$mail_file" ]; then tail -n 60 "$mail_file"
  else echo "No emails yet. Sign up in the app, then run this again."; fi
}

case "${1:-start}" in
  start) start ;;
  stop) stop ;;
  restart) stop; start ;;
  logs) logs ;;
  mail) mail ;;
  *) echo "Usage: scripts/dev.sh [start|stop|restart|logs|mail]"; exit 2 ;;
esac

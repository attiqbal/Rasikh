#!/usr/bin/env bash
# Rasikh: is the service answering, and is it throwing errors? Runs every 5 minutes from cron
# (deploy/install-jobs.sh). Safe to run by hand at any time.
#   sudo deploy/watch.sh
# What it does:
# - Asks the API's readiness check (database and rate-limit store: /api/v1/health/ready) and the
#   web app's front page, each from inside its own container.
# - Counts unhandled errors in the API's log over the last 5 minutes.
# - Mails EXAMUTOR_ALERT_EMAIL when the service stops answering and again when it is back (not
#   on every run), and at most once an hour while errors keep coming.
# - Pings EXAMUTOR_WATCH_PING_URL on every healthy run. Point a dead-man's-switch monitor at it
#   (healthchecks.io style): only something outside the server can tell you the whole server is
#   down. Empty = no ping.
# It reads and sends nothing about a person: only "ok" or "down" and a count.
# Log: /var/log/examutor-watch.log
source "$(dirname "$0")/lib.sh"
need_root; need_env
STATE_DIR=/var/lib/examutor-watch
mkdir -p "$STATE_DIR"
PING_URL="$(env_value EXAMUTOR_WATCH_PING_URL)"

api=down; web=down
if dc exec -T api python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health/ready', timeout=8)" >/dev/null 2>&1; then
  api=ok
fi
if dc exec -T web node -e "fetch('http://127.0.0.1:3000/').then(r=>process.exit(r.status<500?0:1)).catch(()=>process.exit(1))" >/dev/null 2>&1; then
  web=ok
fi
errors="$( { dc logs --since 5m --no-log-prefix api 2>/dev/null || true; } | grep -c 'Traceback (most recent call last)' || true)"
errors="${errors:-0}"

status="api=$api web=$web"
before="$(cat "$STATE_DIR/status" 2>/dev/null || echo "api=ok web=ok")"
printf '%s' "$status" > "$STATE_DIR/status"
printf '%s %s errors=%s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$status" "$errors"

if [ "$status" != "api=ok web=ok" ]; then
  if [ "$status" != "$before" ]; then
    alert "Rasikh is NOT answering on $(hostname) ($status). See: docker compose -f deploy/compose.yml ps"
  fi
  ping_url "$PING_URL" /fail
else
  if [ "$before" != "api=ok web=ok" ]; then
    alert "Rasikh is answering again on $(hostname)"
  fi
  ping_url "$PING_URL"
fi

if [ "$errors" -gt 0 ]; then
  last="$(cat "$STATE_DIR/errors-mailed" 2>/dev/null || echo 0)"
  now="$(date +%s)"
  if [ $((now - last)) -ge 3600 ]; then
    printf '%s' "$now" > "$STATE_DIR/errors-mailed"
    alert "Rasikh logged $errors unhandled error(s) in 5 minutes on $(hostname). Read them: docker compose -f deploy/compose.yml logs --since 15m api"
  fi
fi

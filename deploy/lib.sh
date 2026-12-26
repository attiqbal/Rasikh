# Shared helpers for the deploy scripts. Sourced, not run.
set -euo pipefail
DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$DEPLOY_DIR/.." && pwd)"
cd "$DEPLOY_DIR"

say() { printf '\n==> %s\n' "$*"; }
die() { printf '!! %s\n' "$*" >&2; exit 1; }
# Container logs go to the server journal, which keeps 90 days (install-jobs.sh). On a host
# without a running journal they stay in Docker's own files, capped in size instead.
if [ -z "${EXAMUTOR_LOG_DRIVER:-}" ]; then
  if command -v systemctl >/dev/null && systemctl is-active --quiet systemd-journald 2>/dev/null; then
    export EXAMUTOR_LOG_DRIVER=journald
  else
    export EXAMUTOR_LOG_DRIVER=local
  fi
fi
dc() { docker compose --project-directory "$DEPLOY_DIR" -f "$DEPLOY_DIR/compose.yml" "$@"; }

need_root() { [ "$(id -u)" -eq 0 ] || die "Run this with sudo."; }
need_env() { [ -f "$DEPLOY_DIR/.env" ] || die "deploy/.env is missing. Run: sudo deploy/setup-env.sh"; }
env_value() { { grep -E "^$1=" "$DEPLOY_DIR/.env" || true; } | tail -n1 | cut -d= -f2-; }

# Refuse to run a non-development server with the private-test switches on, unless the operator says
# so on purpose (a locked, invite-only test server): EXAMUTOR_ALLOW_TEST_SWITCHES=1 sudo -E ...
check_test_switches() {
  local env_name bad="" k
  env_name="$(env_value EXAMUTOR_ENV)"
  [ "${env_name:-development}" = "development" ] && return 0
  [ "$(env_value EXAMUTOR_SERVE_UNREVIEWED_ITEMS)" = "true" ] && bad="$bad EXAMUTOR_SERVE_UNREVIEWED_ITEMS=true"
  for k in EXAMUTOR_AI_TUTOR_ACCESS EXAMUTOR_STUDY_PLAN_ACCESS EXAMUTOR_DESMOS_ACCESS; do
    [ "$(env_value "$k")" = "all" ] && bad="$bad $k=all"
  done
  if [ -n "$bad" ] && [ "${EXAMUTOR_ALLOW_TEST_SWITCHES:-}" != "1" ]; then
    die "Private-test switches are on in deploy/.env:$bad. They make paid features free. Fix them (docs/operations/GO_LIVE.md, Part 4) or, on a locked test server only, run with EXAMUTOR_ALLOW_TEST_SWITCHES=1."
  fi
  return 0
}

# Say loudly when no real email provider is set: sign-up and password reset then deliver nothing.
warn_email_provider() {
  local env_name p
  env_name="$(env_value EXAMUTOR_ENV)"
  [ "${env_name:-development}" = "development" ] && return 0
  p="$(env_value EXAMUTOR_EMAIL_PROVIDER)"
  if [ -z "$p" ] || [ "$p" = "console" ]; then
    printf '!! WARNING: EXAMUTOR_EMAIL_PROVIDER is "%s": no email is delivered. Set it to resend and add EXAMUTOR_RESEND_API_KEY.\n' "${p:-console}" >&2
  fi
  return 0
}

# Say loudly when a school could not use the server as it is set up: staff cannot add an
# authenticator app without the key, and no file can be uploaded without a bucket.
warn_school_settings() {
  local env_name
  env_name="$(env_value EXAMUTOR_ENV)"
  [ "${env_name:-development}" = "development" ] && return 0
  if [ -z "$(env_value EXAMUTOR_MFA_ENCRYPTION_KEY)" ]; then
    printf '!! WARNING: EXAMUTOR_MFA_ENCRYPTION_KEY is empty: staff cannot add an authenticator app. See deploy/env.example.\n' >&2
  fi
  if [ "$(env_value EXAMUTOR_FILES_BACKEND)" != "s3" ]; then
    printf '!! WARNING: EXAMUTOR_FILES_BACKEND is not "s3": every file upload fails. See deploy/env.example.\n' >&2
  fi
  return 0
}

# Ping a dead-man's-switch URL ($1 = URL, $2 = "" or "/fail"). Never fails the calling script.
ping_url() { if [ -n "${1:-}" ]; then curl -fsS -m 10 --retry 3 -o /dev/null "$1${2:-}" || true; fi; }
# Tell the owner something failed: stderr line (cron log) and an email if configured.
alert() {
  printf '!! ALERT %s\n' "$1" >&2
  local to; to="$(env_value EXAMUTOR_ALERT_EMAIL 2>/dev/null || true)"
  if [ -n "$to" ] && command -v mail >/dev/null; then
    printf '%s\n' "$1" | mail -s "Examutor: $1" "$to" || true
  fi
}

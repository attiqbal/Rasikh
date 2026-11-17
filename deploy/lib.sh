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
env_value() { grep -E "^$1=" "$DEPLOY_DIR/.env" | tail -n1 | cut -d= -f2-; }

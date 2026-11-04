# Shared helpers for the deploy scripts. Sourced, not run.
set -euo pipefail
DEPLOY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$DEPLOY_DIR/.." && pwd)"
cd "$DEPLOY_DIR"

say() { printf '\n==> %s\n' "$*"; }
die() { printf '!! %s\n' "$*" >&2; exit 1; }
dc() { docker compose --project-directory "$DEPLOY_DIR" -f "$DEPLOY_DIR/compose.yml" "$@"; }

need_root() { [ "$(id -u)" -eq 0 ] || die "Run this with sudo."; }
need_env() { [ -f "$DEPLOY_DIR/.env" ] || die "deploy/.env is missing. Run: sudo deploy/setup-env.sh"; }
env_value() { grep -E "^$1=" "$DEPLOY_DIR/.env" | tail -n1 | cut -d= -f2-; }

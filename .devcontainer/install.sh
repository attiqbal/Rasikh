#!/usr/bin/env bash
# Dev container step 1 (updateContentCommand; also runs inside Codespaces prebuilds).
# Installs the packages that live in the workspace. Backend packages and Chromium are already in
# the image; `uv sync` only re-checks them against backend/uv.lock. Safe to re-run.
set -euo pipefail
cd "$(dirname "$0")/.."

step() { printf '\n==> %s\n' "$1"; }

step "Backend packages (already in the image; checking against uv.lock)"
(cd backend && uv sync --frozen)

step "Web packages (npm ci)"
(cd web && npm ci --no-audit --no-fund)

# Only inside the dev container (the image sets PLAYWRIGHT_BROWSERS_PATH); locally this is your call.
browsers="${PLAYWRIGHT_BROWSERS_PATH:-}"
if [ -n "$browsers" ] && ! ls "$browsers" 2>/dev/null | grep -q '^chromium'; then
  step "Chromium for the browser checks (was not in the image; trying again)"
  (cd web && npx playwright install --with-deps chromium) \
    || echo "!! Chromium is still missing. The app works; only 'npm run e2e' needs it. Retry: cd web && npx playwright install --with-deps chromium"
fi

echo
echo "Packages installed."

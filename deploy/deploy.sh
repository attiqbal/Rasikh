#!/usr/bin/env bash
# Build and (re)start Examutor from the code in this checkout. Run as root:
#   sudo deploy/deploy.sh            pull the latest main, build, restart, load standards and questions
#   sudo deploy/deploy.sh --no-pull  deploy what is checked out now
# Database migrations run automatically when the API starts. A backup is taken first.
source "$(dirname "$0")/lib.sh"
need_root; need_env; check_test_switches; warn_email_provider; warn_school_settings

if [ "${1:-}" != "--no-pull" ]; then
  say "Fetching the latest code"
  # Pull as the checkout's owner (normally the ubuntu login), whose SSH key GitHub knows.
  owner="$(stat -c %U "$REPO_DIR")"
  sudo -u "$owner" -H git -C "$REPO_DIR" pull --ff-only
fi
echo "Deploying $(git -C "$REPO_DIR" log -1 --format='%h %s')"

if dc ps --status running postgres 2>/dev/null | grep -q postgres; then
  say "Backup before deploying"
  EXAMUTOR_SKIP_OFFSITE=1 bash "$DEPLOY_DIR/backup.sh"
fi

say "Building (a few minutes on a 1-core server)"
dc build --pull

say "Starting"
dc up -d --remove-orphans --wait --wait-timeout 300 || {
  dc ps; dc logs --tail 60 api web caddy; die "Something did not start; logs above."; }

say "Importing the question bank (idempotent)"
dc exec -T api python -m app.modules.question_bank.importer

say "Loading the Qatar curriculum standards (idempotent)"
dc exec -T api python -m app.modules.standards.importer --all

say "Scheduled jobs: family messages, backup, privacy retention, monthly restore test, 90-day logs"
bash "$DEPLOY_DIR/install-jobs.sh"

docker image prune -f >/dev/null
say "Live at https://$(env_value EXAMUTOR_DOMAIN)"
dc ps

#!/usr/bin/env bash
# The nightly privacy job: deletes what the data retention policy says must go (closed accounts
# after 14 days, unconfirmed sign-ups after 7, tutor conversations after 90, old audit events),
# warns and closes accounts nobody uses, and hands accounts over at 18. Safe to run at any time
# and as often as you like. It prints counts and ids only.
#   sudo deploy/retention.sh             run it now
#   sudo deploy/retention.sh --dry-run   show what a run would do, change nothing
# Runs from cron at 03:45 (deploy/install-jobs.sh). Log: /var/log/examutor-retention.log
source "$(dirname "$0")/lib.sh"
need_root; need_env
printf '%s ' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
dc exec -T api python -m app.privacy.job "$@"

#!/usr/bin/env bash
# Rasikh B5: delivers notifications held by quiet hours or digests, and sends the weekly family
# messages teachers approved once the school's send day comes. Nothing unapproved is ever sent.
# Safe to run at any time and as often as you like. It prints counts only.
#   sudo deploy/family-messages.sh
# Runs from cron every 15 minutes (deploy/install-jobs.sh). Log: /var/log/examutor-family-messages.log
source "$(dirname "$0")/lib.sh"
need_root; need_env
printf '%s ' "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
dc exec -T api python -m app.modules.comms.job "$@"

#!/usr/bin/env bash
# Dump the database to /var/backups/examutor (root-only) and keep the last 35 days, as the data
# retention policy says. Runs nightly from cron (install-jobs.sh) and before every deploy.
#   sudo deploy/backup.sh
# Copy these files off the server now and then (see the runbook): a backup on the same disk does
# not survive losing the server.
#
# Beside the dumps it keeps deletions.jsonl: the ids (no names or emails) of students and
# accounts erased in the last 40 days. deploy/restore.sh replays it, so data that was deleted
# after a backup was taken does not come back when that backup is restored.
source "$(dirname "$0")/lib.sh"
need_root
KEEP_DAYS=35
dest=/var/backups/examutor
mkdir -p "$dest"; chmod 700 "$dest"
file="$dest/examutor-$(date -u +%Y%m%d-%H%M%S).dump"
umask 077
dc exec -T postgres pg_dump -U examutor -d examutor --format=custom > "$file.part"
mv "$file.part" "$file"
find "$dest" -name 'examutor-*.dump' -mtime +"$KEEP_DAYS" -delete
echo "Backup: $file ($(du -h "$file" | cut -f1))"

# The list of erased ids. A failure here must not fail the backup (the API may be down during a
# deploy); the next nightly run catches up, because the job reports the last 40 days each time.
ledger="$dest/deletions.jsonl"
touch "$ledger"
if dc exec -T api python -m app.privacy.job --deletions > "$ledger.new" 2>/dev/null; then
  cat "$ledger" "$ledger.new" | sort -u > "$ledger.merged"
  # Drop entries older than 60 days: every backup that could still hold that data is gone.
  cutoff="$(date -u -d '60 days ago' +%Y-%m-%d)"
  awk -v c="$cutoff" 'match($0, /"at": "[0-9-]+/) { if (substr($0, RSTART + 7, 10) >= c) print }' \
    "$ledger.merged" > "$ledger"
  rm -f "$ledger.new" "$ledger.merged"
else
  rm -f "$ledger.new"
  echo "Note: the list of erased ids was not refreshed (API not running); it is next time."
fi

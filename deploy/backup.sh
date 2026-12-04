#!/usr/bin/env bash
# Dump the database to /var/backups/examutor (root-only) and keep the last 35 days, as the data
# retention policy says. Runs nightly from cron (install-jobs.sh) and before every deploy.
#   sudo deploy/backup.sh
# When RESTIC_REPOSITORY is set in deploy/.env it also sends an encrypted copy off the server
# (restic), pings the dead-man's-switch URL (EXAMUTOR_BACKUP_PING_URL) on success, and alerts on
# failure. Setup: docs/operations/BACKUP_RESTORE.md. A backup on the same disk alone does not
# survive losing the server.
#
# Beside the dumps it keeps deletions.jsonl: the ids (no names or emails) of students and
# accounts erased in the last 40 days. deploy/restore.sh replays it, so data that was deleted
# after a backup was taken does not come back when that backup is restored.
#
# EXAMUTOR_SKIP_OFFSITE=1 skips the off-site copy and the pings (used by deploy.sh and restore.sh,
# which take a quick safety backup and must not be held up by the network).
source "$(dirname "$0")/lib.sh"
need_root
KEEP_DAYS=35
dest=/var/backups/examutor
mkdir -p "$dest"; chmod 700 "$dest"
file="$dest/examutor-$(date -u +%Y%m%d-%H%M%S).dump"
umask 077

ping_url_env() { [ -f "$DEPLOY_DIR/.env" ] && ping_url "$(env_value EXAMUTOR_BACKUP_PING_URL)" "${1:-}"; return 0; }
on_error() {
  alert "backup FAILED on $(hostname)"
  [ "${EXAMUTOR_SKIP_OFFSITE:-}" = "1" ] || ping_url_env /fail
}
trap on_error ERR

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

[ "${EXAMUTOR_SKIP_OFFSITE:-}" = "1" ] && exit 0

# Encrypted off-site copy. Repository, password and storage keys come from deploy/.env only.
if [ -n "$(env_value RESTIC_REPOSITORY)" ]; then
  command -v restic >/dev/null || { echo "restic is not installed (apt install restic)" >&2; false; }
  (
    export RESTIC_REPOSITORY RESTIC_PASSWORD AWS_ACCESS_KEY_ID AWS_SECRET_ACCESS_KEY
    RESTIC_REPOSITORY="$(env_value RESTIC_REPOSITORY)"
    RESTIC_PASSWORD="$(env_value RESTIC_PASSWORD)"
    AWS_ACCESS_KEY_ID="$(env_value AWS_ACCESS_KEY_ID)"
    AWS_SECRET_ACCESS_KEY="$(env_value AWS_SECRET_ACCESS_KEY)"
    restic cat config >/dev/null 2>&1 || restic init
    restic backup --tag examutor "$file" "$ledger"
    restic forget --tag examutor --keep-daily 35 --keep-monthly 6 --prune
  )
  echo "Off-site copy done."
else
  echo "Note: no off-site copy (RESTIC_REPOSITORY is not set in deploy/.env)."
fi
# Dead-man's switch: the monitor emails the owner when this ping stops arriving.
ping_url_env

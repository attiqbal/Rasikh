#!/usr/bin/env bash
# Install the server's scheduled jobs and its log limit. Safe to run again: it rewrites the same
# files. deploy/deploy.sh runs it on every deploy, so a server always has the current set.
#   sudo deploy/install-jobs.sh
#   03:15 nightly   backup (kept 35 days) and the list of erased ids
#   03:45 nightly   privacy retention job
#   every 15 minutes   family messages: held notifications and approved weekly messages
#   04:30 on the 1st of each month   restore test of the newest backup
#   every 5 minutes   watch: is the service answering, is it logging errors (deploy/watch.sh)
# Logs: the server journal keeps 90 days, as the data retention policy says for security and
# access logs. The app's containers write to the journal (deploy/compose.yml).
source "$(dirname "$0")/lib.sh"
need_root
cat > /etc/cron.d/examutor-backup <<CRON
# Examutor: nightly Postgres backup, keeps 35 days in /var/backups/examutor
15 3 * * * root $DEPLOY_DIR/backup.sh >> /var/log/examutor-backup.log 2>&1
CRON
cat > /etc/cron.d/examutor-retention <<CRON
# Examutor: nightly privacy retention job (docs/operations/PRIVACY_OPERATIONS.md)
45 3 * * * root $DEPLOY_DIR/retention.sh >> /var/log/examutor-retention.log 2>&1
CRON
cat > /etc/cron.d/examutor-restore-test <<CRON
# Examutor: monthly proof that the newest backup restores (scratch database, live data untouched)
30 4 1 * * root $DEPLOY_DIR/restore-test.sh >> /var/log/examutor-restore-test.log 2>&1
CRON
cat > /etc/cron.d/examutor-family-messages <<CRON
# Rasikh: held notifications and teacher-approved weekly family messages, on the school's send day
*/15 * * * * root flock -n /run/examutor-family-messages.lock $DEPLOY_DIR/family-messages.sh >> /var/log/examutor-family-messages.log 2>&1
CRON
cat > /etc/cron.d/examutor-watch <<CRON
# Rasikh: is the service answering and is it logging errors? Mails the owner when that changes.
*/5 * * * * root flock -n /run/examutor-watch.lock $DEPLOY_DIR/watch.sh >> /var/log/examutor-watch.log 2>&1
CRON
chmod 644 /etc/cron.d/examutor-family-messages /etc/cron.d/examutor-backup /etc/cron.d/examutor-retention /etc/cron.d/examutor-restore-test /etc/cron.d/examutor-watch
mkdir -p /var/backups/examutor && chmod 700 /var/backups/examutor

# Our own job logs: weekly files, 13 kept (about 90 days).
cat > /etc/logrotate.d/examutor <<ROTATE
/var/log/examutor-backup.log /var/log/examutor-retention.log /var/log/examutor-restore-test.log /var/log/examutor-family-messages.log /var/log/examutor-watch.log {
  weekly
  rotate 13
  missingok
  notifempty
  compress
}
ROTATE

# The journal (where the containers log): nothing older than 90 days, and at most 2 GB.
if [ -d /etc/systemd ] && command -v journalctl >/dev/null; then
  mkdir -p /etc/systemd/journald.conf.d
  cat > /etc/systemd/journald.conf.d/examutor.conf <<CONF
[Journal]
MaxRetentionSec=90day
SystemMaxUse=2G
CONF
  systemctl restart systemd-journald 2>/dev/null || true
  journalctl --vacuum-time=90d >/dev/null 2>&1 || true
fi
# Remember the log driver beside the other settings, so a plain "docker compose" command run by
# hand in this folder uses the same one as these scripts (lib.sh chose it).
if [ -f "$DEPLOY_DIR/.env" ] && ! grep -q '^EXAMUTOR_LOG_DRIVER=' "$DEPLOY_DIR/.env"; then
  printf '\n# Where container logs go (set by deploy/install-jobs.sh)\nEXAMUTOR_LOG_DRIVER=%s\n' \
    "$EXAMUTOR_LOG_DRIVER" >> "$DEPLOY_DIR/.env"
fi
echo "Jobs installed: watch every 5 minutes, family messages every 15 minutes, backup 03:15, retention 03:45, restore test monthly; logs kept 90 days."

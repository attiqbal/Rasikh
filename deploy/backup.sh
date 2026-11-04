#!/usr/bin/env bash
# Dump the database to /var/backups/examutor (root-only) and keep the last 14 days.
# Runs nightly from cron (server-setup.sh) and before every deploy.
#   sudo deploy/backup.sh
# Copy these files off the server now and then (see the runbook): a backup on the same disk does
# not survive losing the server.
source "$(dirname "$0")/lib.sh"
need_root
dest=/var/backups/examutor
mkdir -p "$dest"; chmod 700 "$dest"
file="$dest/examutor-$(date -u +%Y%m%d-%H%M%S).dump"
umask 077
dc exec -T postgres pg_dump -U examutor -d examutor --format=custom > "$file.part"
mv "$file.part" "$file"
find "$dest" -name 'examutor-*.dump' -mtime +14 -delete
echo "Backup: $file ($(du -h "$file" | cut -f1))"

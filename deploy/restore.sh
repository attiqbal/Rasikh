#!/usr/bin/env bash
# Replace the database with a backup. Everything since that backup is lost.
#   sudo deploy/restore.sh /var/backups/examutor/examutor-YYYYMMDD-HHMMSS.dump
source "$(dirname "$0")/lib.sh"
need_root; need_env
file="${1:?backup file}"; [ -f "$file" ] || die "No such file: $file"
read -rp "This REPLACES the live database with $file. Type RESTORE to continue: " ok
[ "$ok" = "RESTORE" ] || die "Cancelled."

say "Safety backup of the current database first"
bash "$DEPLOY_DIR/backup.sh"
dc stop api web
say "Restoring"
dc exec -T postgres dropdb -U examutor --if-exists examutor_restore_old >/dev/null
dc exec -T postgres psql -U examutor -d postgres -v ON_ERROR_STOP=1 \
  -c "ALTER DATABASE examutor RENAME TO examutor_restore_old" -c "CREATE DATABASE examutor OWNER examutor"
dc exec -T postgres pg_restore -U examutor -d examutor --no-owner < "$file"
dc up -d --wait api web
echo "Restored. The previous database is kept as examutor_restore_old; drop it when happy:"
echo "  sudo docker compose -f deploy/compose.yml exec postgres dropdb -U examutor examutor_restore_old"

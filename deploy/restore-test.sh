#!/usr/bin/env bash
# Prove that the newest backup can be restored, without touching the live database: restore it
# into a scratch database, check it holds the tables and rows we expect, then drop the scratch.
#   sudo deploy/restore-test.sh
# Runs from cron on the 1st of each month (deploy/install-jobs.sh). Log:
# /var/log/examutor-restore-test.log. A line starting "RESTORE TEST PASSED" is a pass.
source "$(dirname "$0")/lib.sh"
need_root; need_env
scratch=examutor_restore_test
rt_die() { alert "$1"; ping_url "$(env_value EXAMUTOR_RESTORE_PING_URL)" /fail; die "$1"; }
file="$(ls -1t /var/backups/examutor/examutor-*.dump 2>/dev/null | head -n1 || true)"
[ -n "$file" ] || rt_die "RESTORE TEST FAILED: no backup file in /var/backups/examutor"
psql_in() { dc exec -T postgres psql -U examutor -d "$1" -v ON_ERROR_STOP=1 -At -c "$2"; }
cleanup() { dc exec -T postgres dropdb -U examutor --if-exists "$scratch" >/dev/null 2>&1 || true; }
trap cleanup EXIT
cleanup
dc exec -T postgres createdb -U examutor -O examutor "$scratch"
dc exec -T postgres pg_restore -U examutor -d "$scratch" --no-owner < "$file" \
  || rt_die "RESTORE TEST FAILED: pg_restore could not read $file"
version="$(psql_in "$scratch" 'select version_num from alembic_version')"
tables="$(psql_in "$scratch" "select count(*) from information_schema.tables where table_schema = 'public'")"
users="$(psql_in "$scratch" 'select count(*) from identity_users')"
questions="$(psql_in "$scratch" 'select count(*) from question_bank_question_versions')"
live_users="$(psql_in examutor 'select count(*) from identity_users')"
[ -n "$version" ] && [ "$tables" -ge 30 ] && [ "$questions" -ge 1 ] \
  || rt_die "RESTORE TEST FAILED: $file restored but looks empty (schema $version, $tables tables, $questions questions)"
echo "RESTORE TEST PASSED $(date -u +%Y-%m-%dT%H:%M:%SZ): $(basename "$file"), schema $version, $tables tables, $users accounts (live now: $live_users), $questions question versions"
ping_url "$(env_value EXAMUTOR_RESTORE_PING_URL)"

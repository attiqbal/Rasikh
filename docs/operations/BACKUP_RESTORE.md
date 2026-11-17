# Backup and restore

## Private server (now)

- **What:** a full Postgres dump (`pg_dump --format=custom`) of the `examutor` database. Accounts,
  answers, progress, the question bank: everything lives there. Redis holds only rate-limit
  counters and is not backed up.
- **When:** nightly at 03:15 server time (`/etc/cron.d/examutor-backup`, made by
  `deploy/install-jobs.sh`, which every deploy runs), and before every `deploy/deploy.sh` and
  `deploy/restore.sh`.
- **Where:** `/var/backups/examutor/examutor-<UTC time>.dump`, root-only, last 35 days kept (the
  data retention policy says 35). Log: `/var/log/examutor-backup.log`.
- **Erased ids:** `/var/backups/examutor/deletions.jsonl` lists the ids (no names or emails) of
  students and accounts erased in the last 60 days. A restore replays it, so data deleted after
  a backup was taken does not come back.
- **Restore test:** on the 1st of each month `deploy/restore-test.sh` restores the newest backup
  into a scratch database, checks the schema version and row counts, and drops it. The live
  database is not touched. Result: `/var/log/examutor-restore-test.log` (a line starting
  `RESTORE TEST PASSED`). Run it by hand at any time: `sudo deploy/restore-test.sh`.

A backup on the same disk does not survive losing the server. Until off-site backups are automated,
copy the newest file off now and then, e.g. from your Mac:

```bash
ssh ubuntu@<ip> 'sudo sh -c "ls -t /var/backups/examutor/*.dump | head -1 | xargs cat"' > examutor-latest.dump
```

Also keep a private copy of `deploy/.env` (in a password manager), since the database password is
in it. People's site passwords can be re-issued with `people.sh password`.

### Restore

```bash
cd /opt/examutor
sudo deploy/restore.sh /var/backups/examutor/examutor-YYYYMMDD-HHMMSS.dump    # asks you to type RESTORE
```

It takes a safety backup first, stops the API and web app, renames the live database to
`examutor_restore_old`, restores into a fresh `examutor`, and starts everything again. When the
restored site looks right, drop the old copy (the command is printed at the end). After the
restore it deletes again whatever was erased since that backup (from `deletions.jsonl`) and runs
the retention job, as the retention policy promises.

Tested 2026-11-04 on a local copy of the stack: backup, restore, sign-in after restore.

## Before public launch (not done yet)

Daily encrypted off-site backups with point-in-time recovery. Until then, copy the newest dump
off the server by hand as shown above. The restore drill is now the monthly automatic test
(`deploy/restore-test.sh`); run it once by hand after the first deploy that includes it.

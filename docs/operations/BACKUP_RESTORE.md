# Backup and restore

## Private server (now)

- **What:** a full Postgres dump (`pg_dump --format=custom`) of the `examutor` database. Accounts,
  answers, progress, the question bank: everything lives there. Redis holds only rate-limit
  counters and is not backed up.
- **When:** nightly at 03:15 server time (`/etc/cron.d/examutor-backup`, made by
  `deploy/server-setup.sh`), and before every `deploy/deploy.sh` and `deploy/restore.sh`.
- **Where:** `/var/backups/examutor/examutor-<UTC time>.dump`, root-only, last 14 days kept.
  Log: `/var/log/examutor-backup.log`.

A backup on the same disk does not survive losing the server. Until off-site backups are automated,
copy the newest file off now and then, e.g. from your Mac:

```bash
ssh ubuntu@<ip> 'sudo sh -c "ls -t /var/backups/examutor/*.dump | head -1 | xargs cat"' > examutor-latest.dump
```

Also keep a private copy of `deploy/.env` (in a password manager), since the database password is
in it. People's site passwords can be re-issued with `people.sh password`.

### Restore

```bash
sudo -i; cd /opt/examutor
deploy/restore.sh /var/backups/examutor/examutor-YYYYMMDD-HHMMSS.dump    # asks you to type RESTORE
```

It takes a safety backup first, stops the API and web app, renames the live database to
`examutor_restore_old`, restores into a fresh `examutor`, and starts everything again. When the
restored site looks right, drop the old copy (the command is printed at the end).

Tested 2026-11-04 on a local copy of the stack: backup, restore, sign-in after restore.

## Before public launch (not done yet)

Daily encrypted off-site backups with point-in-time recovery, and a completed restore drill on the
production setup, before Gate E.

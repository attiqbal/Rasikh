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

### Off-site copy (encrypted) and alerts

A backup on the same disk does not survive losing the server. `deploy/backup.sh` also sends each
nightly dump (and `deletions.jsonl`) to an encrypted [restic](https://restic.net) repository when
`RESTIC_REPOSITORY` is set in `deploy/.env`. restic encrypts on the server, so the storage provider
sees only ciphertext. Setup, once, on the server:

1. `sudo apt install restic`.
2. Create a bucket at any S3-compatible provider (Backblaze B2, Cloudflare R2, etc.) with a key that
   can write only to that bucket.
3. In `deploy/.env` set `RESTIC_REPOSITORY` (for example `s3:https://<endpoint>/<bucket>/examutor`),
   `RESTIC_PASSWORD` (long, random), `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`. Keep the
   restic password in a password manager as well: without it the off-site copy cannot be read.
4. Run `sudo deploy/backup.sh` once and check `Off-site copy done.`; `restic snapshots` lists it.
   The repository keeps 35 daily and 6 monthly snapshots.

Alerts: create two checks at a dead-man's-switch service (healthchecks.io or similar), one expecting
a ping every day (backup) and one every month (restore test). Put their ping URLs in
`EXAMUTOR_BACKUP_PING_URL` and `EXAMUTOR_RESTORE_PING_URL`. Each job pings on success and at
`<url>/fail` on failure, so a failed or missing run emails the owner. Set `EXAMUTOR_ALERT_EMAIL`
too if the server has a working `mail` command. The pre-deploy and pre-restore safety backups skip
the off-site copy (`EXAMUTOR_SKIP_OFFSITE=1`).

To restore from off-site: `restic restore latest --target /tmp/restore --tag examutor`, then
`deploy/restore.sh /tmp/restore/var/backups/examutor/examutor-<time>.dump`.

Also keep a private copy of `deploy/.env` (in a password manager), since the database password is
in it. 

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

Point-in-time recovery (WAL archiving). Daily encrypted off-site copies already exist (above). The restore drill is now the monthly automatic test
(`deploy/restore-test.sh`); run it once by hand after the first deploy that includes it.

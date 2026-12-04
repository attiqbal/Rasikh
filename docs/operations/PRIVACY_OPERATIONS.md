# Privacy operations

How the promises in `docs/legal/privacy-policy.md` and `docs/legal/data-retention-policy.md` are
kept on the server, and what the owner does when someone writes in. Built 2026-11-17.

## What runs by itself

`deploy/install-jobs.sh` (run by every deploy) installs three cron jobs and a 90-day log limit.

| When | Script | What it does | Log |
| --- | --- | --- | --- |
| 03:15 nightly | `deploy/backup.sh` | Database backup, 35 days kept; refreshes the list of erased ids | `/var/log/examutor-backup.log` |
| 03:45 nightly | `deploy/retention.sh` | The retention job below | `/var/log/examutor-retention.log` |
| 04:30 on the 1st | `deploy/restore-test.sh` | Restores the newest backup into a scratch database and checks it | `/var/log/examutor-restore-test.log` |

The retention job is `python -m app.privacy.job` (`backend/app/privacy/job.py`). Each step is
safe to repeat, a failing step does not stop the others, and the output holds counts and ids
only.

| Policy line | What the job does | Code |
| --- | --- | --- |
| Tutor conversations: 90 days | De-identifies tutor records past 90 days (deletes safety messages), deletes anonymous ones after 24 months | `ai_gateway/tutor.py` `purge_expired` |
| Unverified sign-ups: 7 days | Erases accounts whose email was never confirmed | `identity/retention.py` `purge_unverified` |
| Guardian never confirmed: 7 days | Deletes students with no consent and no open consent link | `purge_unconfirmed_students` |
| Inactive accounts: 24 months, warning at 23 | Emails a warning at about 23 months without a sign-in by anyone in the family; closes the account at 24 months, at least 28 days after the warning. Signing in cancels it | `inactive` |
| Closed accounts: within 30 days | Erases a closed account 14 days after it was closed, then emails "your data has been deleted" | `purge_closed` |
| 18th birthday | Emails guardian and student about 30 days before the month the student turns 18; after that month the student takes over the account, unless they ticked "keep my parent linked" | `turning_18` |
| Security logs: 90 days | Expired sign-in sessions and one-time links are removed after 30 days; the server journal (web, API and access logs, with IP addresses) keeps 90 days | `housekeeping`, `install-jobs.sh` |
| Admin audit events: 24 months | Deletes older events. The database refuses to delete or edit a younger one | `admin_audit/service.py` `purge_old`, migration 0027 |
| Consent records: account life plus 6 years | Deleted 6 years after the account was erased | `housekeeping` |
| Backups: 35 days | `backup.sh` deletes older dumps | |
| Deleted data is not restored | `restore.sh` deletes again everything on the list of erased ids, then runs the job | `job.py` `redelete` |

"Erasing" an account deletes its students with all their answers, results, plans, packages and
tutor conversations, its sign-ins and its links. The account row stays as an empty shell (email
replaced by `deleted-<id>@deleted.invalid`, no password), because consent records and payment
records point at it and the law requires those to be kept. The same email can sign up again.

To see what a run would do without changing anything: `sudo deploy/retention.sh --dry-run`.

**The switch.** The job deletes only when `EXAMUTOR_RETENTION_ENABLED=true` is in `deploy/.env`.
Without it the nightly run is report-only: it writes the counts to the log, changes nothing and
sends no email. The switch is set at public launch with the owner's go-ahead
(`docs/operations/GO_LIVE.md`, Part 4), after the report-only counts have been read. Closing an
account, deleting a student and the data download work in the app either way.

## What people can do themselves

Account menu, **Privacy and data** (`/app/privacy`):

- Download everything held about a student, or about the whole account, as one JSON file. The
  copy is built from the database schema (`backend/app/privacy/export.py`), so a new table is
  included without anyone adding it. Marks and answer keys of a mock or quiz still in progress
  are left out until it is finished.
- Switch the AI tutor and the research use of answers on or off.
- Delete a student (at once, after typing the name).
- Close the account (password asked again). Everyone is signed out at once; the data is erased
  14 days later.
- A student with their own sign-in can tick "keep my parent linked after I turn 18", and from 18
  can end the parent's access.

## When someone writes to privacy@ or support@

Answer within 30 days. Only act for the address the account is registered to.

| Request | What to do |
| --- | --- |
| "Send me my data" | Point them to Privacy and data. If they cannot sign in, reset their password first (`sudo deploy/account.sh reset-password <email>`). |
| "Delete my account" | Point them to Privacy and data, Close my account. |
| "I closed my account by mistake" | Within 14 days: `sudo deploy/account.sh reopen <email>`. After that the data is gone. |
| "Correct something" | Nicknames, targets and test dates are edited in the app. For anything else, change it for them and note it in the reply. |
| "Stop using my child's answers for research" | Privacy and data, untick the research box (it is off unless they turned it on). |
| A child under 13 has an account | Close it for them: ask the parent to use Close my account, or reset the password and close it yourself. |

## Only the owner can do these

- **ICO data protection fee:** Maiz AI Ltd must register and pay it before taking personal data
  from the public. Add the registration number to section 17 of the privacy policy afterwards
  (`docs/legal/REVIEW-NOTES.md`).
- **Read privacy@examutor.com and support@examutor.com** at least weekly.
- **Email provider:** warning, closure and deletion emails are only delivered when
  `EXAMUTOR_EMAIL_PROVIDER` is `resend` or `postmark`. With `console` nothing is sent, and people
  who sign up cannot confirm their email (their sign-up is then erased after 7 days).
- **Processor terms:** accept the data processing terms of Oracle Cloud, Stripe, the email
  provider and Anthropic in their dashboards (`docs/legal/subprocessors.md`).
- **Off-site copy of backups:** see `BACKUP_RESTORE.md`.
- **A breach:** follow `INCIDENT_RESPONSE.md`. The 72-hour clock starts when you learn of it.

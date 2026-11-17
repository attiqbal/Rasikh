# Incident response

For the owner (Maiz AI Ltd). Written 2026-11-17; review it once a year and after every incident.
Keep a dated note of every incident, even a small one: what happened, what data, what you did.

## Levels

| Level | Example | First response |
| --- | --- | --- |
| 1: personal data at risk | Someone saw or took data that is not theirs; a backup or `deploy/.env` leaked; an admin account was taken over | Start now, whatever the hour |
| 2: the service is wrong | A wrong answer key, a wrong score, a payment granted or refused wrongly | The same day |
| 3: the service is down | The site does not load, sign-in fails, payments are closed | The same day |

## Level 1: personal data (a breach)

The law gives 72 hours from the moment you become aware to tell the regulator, where the breach
is likely to put people at risk.

1. **Stop it.** If an account is misused: `sudo deploy/account.sh reset-password <email>` (signs it
   out everywhere). If a secret leaked: replace it (database password, Stripe keys, email key, AI
   key, Google secret) in `deploy/.env` and restart. If the server itself is not trusted, stop
   Caddy: `sudo docker compose --project-directory deploy -f deploy/compose.yml stop caddy`.
2. **Keep the evidence.** Save the logs before they roll: `sudo journalctl --since "-7 days" >
   incident.log`, and take a backup (`sudo deploy/backup.sh`).
3. **Work out what and who.** Which tables, which accounts, from when to when. The audit log
   (`admin_audit_events`) records admin actions, payments, consent changes and deletions.
4. **Decide whether it must be reported.** If people could be harmed (their answers, emails or
   children's data seen by others), report it to the ICO within 72 hours using the ICO's breach
   report form, even if you do not yet know everything. Say what happened, what data, how many
   people, and what you are doing. If in doubt, report.
5. **Tell the people affected** without delay when the risk to them is high: what happened, what
   data, what you have done, what they should do (for example change a password), and how to
   reach you. Email each guardian or adult learner; never put several people's addresses in one
   email.
6. **Tell processors** if their service was the route (Stripe, the email provider, Oracle Cloud,
   Anthropic).
7. **Fix the cause, then write it up:** timeline, cause, what changed. Keep it with the incident
   notes for at least 6 years.

## Level 2: a wrong answer key or score

Published questions cannot be edited, by design. Publish a corrected version of the question,
re-score the affected attempts under a new scoring version (old reports are not rewritten; a
new report is added), and tell the affected students what changed and why. A wrong payment
grant is taken back or given in Admin, Students.

## Level 3: the site is down

`docs/operations/DEPLOYMENT.md` has the checks. If a deploy caused it, the old database is safe
(a backup is taken before every deploy): restore steps are in `BACKUP_RESTORE.md`.

## Contacts

Owner: the person named in the company records of Maiz AI Ltd. Privacy mailbox:
privacy@examutor.com. Support mailbox: support@examutor.com. Regulator: the Information
Commissioner's Office (ICO), United Kingdom.

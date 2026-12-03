# Claims the site makes that need backing (for the lawyer review)

Checked against the code and server on 2026-11-13. "OK" means the code or server does it today.
Not legal advice; this is the list of facts a reviewer should be able to rely on.

## Not published yet (do first)
| Item | Status |
| --- | --- |
| Terms of Service and Privacy Policy pages | Built on 2026-11-15 (`/legal/terms`, `/legal/privacy` and six more), linked from sign-up, the child invite and the footer; live once deployed. Version 1.0 since 2026-11-17 (lawyer approved); reviewer notes moved to `REVIEW-NOTES.md`. |
| Guardian consent text | Shown in the consent flow; confirm it matches `guardian-consent.md`. |

## Data and retention
Checked again on 2026-11-17, after the retention work. How each line is kept, and by which script,
is in `docs/operations/PRIVACY_OPERATIONS.md`. The lines kept by the nightly job hold once
`EXAMUTOR_RETENTION_ENABLED=true` is set on the server (a launch setting; until then the job
only reports).

| Claim | Status |
| --- | --- |
| Data processed in London, UK | OK: server is Oracle Cloud `uk-london-1`. |
| Backups kept 35 days (retention policy) | OK: `deploy/backup.sh` keeps 35 days. |
| Deleted data is not restored | OK: `deploy/restore.sh` deletes again everything erased since the backup (`deletions.jsonl`), then runs the retention job. Tested. |
| Closed accounts deleted within 30 days | OK: closed in the app (Privacy and data) or after 24 months unused; erased 14 days later by the nightly job, with a confirmation email. Tested. |
| Inactive accounts closed after 24 months, warning at 23 | OK: nightly job. Tested. Emails need a real email provider. |
| Unverified sign-ups deleted after 7 days | OK: nightly job, also students whose guardian never confirmed. Tested. |
| Tutor conversations deleted after 90 days | OK: nightly job deletes expired rows. Deleting a student erases their tutor data at once. Tested. |
| Security logs 90 days, audit events 24 months | OK: the server journal (all container and access logs) keeps 90 days; audit events are deleted after 24 months and cannot be deleted sooner or edited. Tested for the audit events; the journal limit is set by `deploy/install-jobs.sh` on the server. |
| Consent records kept 6 years | OK: kept while the account exists and for 6 years after it is erased, then deleted. |
| Guardians can see, export and delete data at any time | OK: Privacy and data page; full copy as JSON; delete a student; close the account. Tested. |
| At 18 the student takes over; guardian control ends unless the student keeps the link | OK: nightly job; both are emailed about 30 days before. Tested. A student with no sign-in of their own stays with the guardian until they have one. |
| Privacy requests answered within 30 days | A process, not code: someone must read privacy@examutor.com (forwards to the owner's inbox). Steps in `PRIVACY_OPERATIONS.md`. |
| Support messages kept 24 months | A process: support mail lives in the owner's mailbox; delete older threads there. |

## Privacy and security statements
| Claim | Status |
| --- | --- |
| Only essential cookies, no ad or cross-site tracking | OK: no analytics or ad scripts found in the web app. Recheck if you add any. |
| Passwords hashed with Argon2id | OK (argon2 library in use). |
| No personal data or answers in logs | OK: checked every log line in the API on 2026-11-17. They carry order ids, event ids and counts only. The stand-in mailer no longer logs addresses on a server. Access logs hold IP addresses and paths (90 days). |
| Admin audit logs | OK: audit events recorded (including payments and deletions, by id). |
| Nightly backups with tested restore | OK: nightly backup; a monthly automatic restore test into a scratch database (`deploy/restore-test.sh`). The first run on the server is part of the go-live checks. |
| Documented incident process | OK: `docs/operations/INCIDENT_RESPONSE.md`. |
| Encryption in transit and at rest | In transit: HTTPS with HSTS (Caddy). At rest: Oracle Cloud block volumes are encrypted by the provider; backups sit on the same encrypted disk. Off-site copies should be encrypted too. |
| Tutor sends no name, email or identifiers to the AI provider | OK: the prompt holds question material and the student's masked message only (`tests/test_tutor.py::test_personal_details_never_reach_the_provider_or_the_log`). AI provider is Anthropic and is switched on in production config; tutor use still needs guardian opt-in. |
| Error monitoring "scrubbed of personal data" | Replaced: none is used. |
| Desmos calculator only when a key is set | OK: no key set, built-in calculator in use. |

## Money
| Claim | Status |
| --- | --- |
| Payments by Stripe, card numbers never reach us | OK: hosted Stripe Checkout. |
| Stripe is seller of record and handles tax/VAT | True while Managed Payments is on; **lawyer should confirm the terms wording** against Stripe's Managed Payments terms. |
| Packages are one-time, no auto-renewal | OK (Checkout mode=payment). The old text said subscriptions renew; removed. |
| Refunds: refunded if no more than 20% of the package is used (Terms 1.1, 9.3) | Atif's decision 2026-12-03. Matches the packages FAQ. **UK consumer law:** the 14-day cancellation right for digital content ends once supply starts only if the buyer expressly asked for it to start and acknowledged losing the right. Since 2026-12-03 the checkout has a required tick box for exactly that, and the order keeps the wording's version (`start_now_terms`, `start-now-refund-v1`). Lawyer to glance at the 9.2/9.3 wording and the "20% used" definition. |
| Package access is removed on full refund or dispute | OK (webhook revokes the grant). Partial refunds keep access. |
| Liability capped at the greater of 12 months' payments and USD 100 | Needs lawyer confirmation. |

## Children
| Claim | Status |
| --- | --- |
| Students must be 13 or older; 13-17 need guardian consent | OK: enforced at sign-up; purchase also requires guardian consent. |
| Under-13s never hold accounts | OK in code (age check). |
| ICO registration | **Owner action:** Maiz AI Ltd must register with the ICO and pay the data protection fee before taking personal data from the public; then add the number to privacy policy section 17. |

## Third parties and exam names
| Claim | Status |
| --- | --- |
| Exam non-affiliation line (SAT, GRE, GMAT, CFA) | Shown in emails and footers; lawyer to check trademark wording. |
| Scores are estimates, not official | Shown in reports and emails. |
| Sub-processors: Oracle Cloud, Resend, Cloudflare, Stripe, Anthropic | Listed in `subprocessors.md`; transfer safeguards (UK/EU to US) for Resend, Stripe and Anthropic need lawyer sign-off. |

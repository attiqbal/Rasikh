# Claims the site makes that need backing (for the lawyer review)

Checked against the code and server on 2026-11-13. "OK" means the code or server does it today.
Not legal advice; this is the list of facts a reviewer should be able to rely on.

## Not published yet (do first)
| Item | Status |
| --- | --- |
| Terms of Service and Privacy Policy pages | Built on 2026-11-15 (`/legal/terms`, `/legal/privacy` and six more), linked from sign-up, the child invite and the footer; live once deployed. Version 1.0 since 2026-11-17 (lawyer approved); reviewer notes moved to `REVIEW-NOTES.md`. |
| Guardian consent text | Shown in the consent flow; confirm it matches `guardian-consent.md`. |

## Data and retention
| Claim | Status |
| --- | --- |
| Data processed in London, UK | OK: server is Oracle Cloud `uk-london-1`. |
| Backups kept [35] days (retention policy) | **Differs:** `deploy/backup.sh` keeps 14 days. Change the policy to 14 days or the script to 35. |
| Closed accounts deleted within [30] days | **No automatic job.** A guardian can delete a student in the app (`DELETE /students/{id}`); closing a whole account and purging after 30 days is manual. |
| Inactive accounts closed after [24] months, warning at 23 | **Not built.** |
| Unverified sign-ups deleted after [7] days | **Not verified;** check there is a clean-up. |
| Tutor conversations deleted after [90] days | Retention date is stored (`expires_at`, 90 days); confirm a job actually deletes expired rows. Deleting a student erases their tutor data. |
| Security logs [90] days, audit events [24] months | **Not verified.** |
| Consent records kept 6 years | Stored; no purge needed yet. |
| Privacy requests answered within [30] days | A process, not code: someone must read privacy@examutor.com (forwards to the owner's inbox). |

## Privacy and security statements
| Claim | Status |
| --- | --- |
| Only essential cookies, no ad or cross-site tracking | OK: no analytics or ad scripts found in the web app. Recheck if you add any. |
| Passwords hashed with Argon2id | OK (argon2 library in use). |
| No personal data or answers in logs | Not audited; ask for a log sample check. |
| Admin audit logs | OK: audit events recorded (including payments). |
| Nightly backups with tested restore | Backups run nightly and before deploys; **a restore test is not documented.** |
| Tutor sends no name, email or identifiers to the AI provider | Design intent; confirm in `ai_gateway`. AI provider is Anthropic and is switched on in production config; tutor use still needs guardian opt-in. |
| Error monitoring "scrubbed of personal data" | Replaced: none is used. |
| Desmos calculator only when a key is set | OK: no key set, built-in calculator in use. |

## Money
| Claim | Status |
| --- | --- |
| Payments by Stripe, card numbers never reach us | OK: hosted Stripe Checkout. |
| Stripe is seller of record and handles tax/VAT | True while Managed Payments is on; **lawyer should confirm the terms wording** against Stripe's Managed Payments terms. |
| Packages are one-time, no auto-renewal | OK (Checkout mode=payment). The old text said subscriptions renew; removed. |
| Refunds: "write to support@, we look at every request" | Matches the packages FAQ. **UK consumer law:** a 14-day cancellation right applies unless the buyer expressly consents to immediate digital delivery and acknowledges losing it. There is no such consent step at checkout today. Ask the lawyer whether Stripe's flow covers it. |
| Package access is removed on full refund or dispute | OK (webhook revokes the grant). Partial refunds keep access. |
| Liability capped at the greater of 12 months' payments and USD 100 | Needs lawyer confirmation. |

## Children
| Claim | Status |
| --- | --- |
| Students must be 13 or older; 13-17 need guardian consent | OK: enforced at sign-up; purchase also requires guardian consent. |
| Under-13s never hold accounts | OK in code (age check). |
| ICO registration | **Not done by us;** Maiz AI Ltd must pay the ICO data protection fee. |

## Third parties and exam names
| Claim | Status |
| --- | --- |
| Exam non-affiliation line (SAT, GRE, GMAT, CFA) | Shown in emails and footers; lawyer to check trademark wording. |
| Scores are estimates, not official | Shown in reports and emails. |
| Sub-processors: Oracle Cloud, Resend, Cloudflare, Stripe, Anthropic | Listed in `subprocessors.md`; transfer safeguards (UK/EU to US) for Resend, Stripe and Anthropic need lawyer sign-off. |

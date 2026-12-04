# Email templates

Built 2026-11-12. All customer and student email uses one branded layout in `backend/app/core/mail/`. Nothing is sent for real: the provider is still undecided and `EXAMUTOR_EMAIL_PROVIDER` stays `console`, which logs only recipient and subject.

## How it works
- `layout.py` renders a `Spec` (heading, paragraphs, steps, facts, one button, callout) into inline-CSS HTML and a plain-text twin, so the two cannot drift. Poster palette (black, cream, lime, orange), phone width, dark mode, hidden preheader, bulletproof button, escaped input, no tracking pixels.
- `catalog.py` holds one builder per email and the `CATALOG` table (status `live` = the app sends it today, `ready` = template waits for its feature).
- Images are PNGs in `web/public/email/` (served at `/email/...`; email clients block SVG). Redraw with `python3 scripts/email/make_assets.py`. The images must be reachable at `EXAMUTOR_PUBLIC_BASE_URL` before real sending.
- Footer: category reason, exam-specific non-affiliation line (from `content/exams.json`), the "estimates, never official scores, we never ask for your official score" line on mock-report emails, support and privacy addresses, and legal name, address, Terms and Privacy links when configured (`EXAMUTOR_LEGAL_ENTITY` (default Maiz AI Ltd), `EXAMUTOR_COMPANY_NUMBER` (default 17579512), `_LEGAL_ADDRESS`, `_TERMS_URL`, `_PRIVACY_URL`, `_SUPPORT_EMAIL`, `_PRIVACY_EMAIL`).
- Study emails use the provider's `broadcast` stream; everything else is transactional.

## The emails
| Kind | Status | Sent when |
| --- | --- | --- |
| verify_email | live | After sign-up |
| reset_password | live | Forgot password |
| account_exists | live | Sign-up with an email already in use |
| guardian_consent | live | Parent adds a student under 18 |
| child_invite | live | After consent, to the child's own email |
| exam_feedback | live | About 14 days after the exam date (off until enabled) |
| turning_18 | live | About 30 days before the month a student turns 18, to the guardian and the student |
| inactivity_warning | live | An account unused for about 23 months, a month before it closes |
| account_closed | live | The account is closed, by its owner or after 24 months unused |
| deletion_complete | live | A closed account's data has been deleted (14 days after closing) |
| password_changed | live | After a password reset or change (2026-12-04) |
| email_change, email_changed | live | A new sign-in email is asked for (to the new address), then confirmed (notice to the old one) |
| guardian_consent_received, child_joined | live | Parent confirms consent (receipt); child finishes sign-in (to the parent) |
| guardian_consent_reminder | live | About 5 days after a student was added and consent is still waiting; the nightly job sends it once |
| account_handover | live | The month after a student turns 18, to the student and the guardian |
| welcome | ready | After the email is confirmed |
| access_granted, purchase_receipt, refund_issued, plan_ending_soon | ready | Vouchers, Stripe payments, pass expiry |
| study_reminder, mock_report_ready | ready | Study plan and mock exams |
| data_export_ready, deletion_requested, support_reply | ready | Privacy requests and support |

"Ready" templates are tested and previewed but not called yet; each feature wires its own call through `IdentityService._deliver`.

## Preview
`PYTHONPATH=. uv run python scripts/preview_emails.py /tmp/previews` then `node ../scripts/email/shoot.mjs /tmp/previews`.

## Open points
- Terms and Privacy pages do not exist on the web app yet, so the footer links stay off until `EXAMUTOR_TERMS_URL` / `_PRIVACY_URL` are set.
- Legal entity is Maiz AI Ltd (company 17579512, England and Wales), now the default. The registered office (20 Wenlock Road, London, N1 7GU) is the default `EXAMUTOR_LEGAL_ADDRESS`; many countries require a postal address in marketing email.
- Terms 9.2 still says subscriptions renew; PRICING.md says one-time passes. Receipts follow PRICING.md.
- Unsubscribe: study emails link to the account for preferences. Before sending them in bulk, add one-click List-Unsubscribe once the provider is chosen.
- Welcome email and others need their triggers; payment emails come from Stripe payments (see docs/operations/PAYMENTS.md).

# Accounts, sessions and consent (identity module)

Implements the guardian-owned model in `BUILD_PLAN.md` and the promises in `docs/legal/`.

## Two ways to sign up (2026-11-04)
- **Learner** (`account_type: "learner"`, 18+): gives a nickname at sign-up and gets their own study profile (`login_user_id` and `guardian_user_id` both point at them). Consent for that profile is recorded in the app (`detail: {"self": true}`) when the email is confirmed; nothing is saved before. After sign-in they land on their own Today page.
- **Parent** (`account_type: "parent"`, the default): starts empty, adds children (13+), confirms each one by the consent email as below, and lands on the family dashboard (`/app`): each child's week, skills, plan and settings.
- Either account can do both: a parent can add their own study profile (`POST /students` with `for_self: true`, adults only, one per account) and a learner can add a child. `account_type` only picks the home screen.
- Under-18s cannot sign up themselves; the sign-up page offers to send a parent the parent sign-up link. Minimum age 13 and the guardian consent rules are unchanged.
- Each student has enrolments (`identity_enrolments`, one row per exam from `content/exams.json`). See `ADDING_AN_EXAM.md`.

## Google sign-in, age checks and children's own sign-in (2026-11-06)
Continue with Google, school-email and Google-birthday age checks, and parents inviting each child to their own login by email: see `docs/product/AGE_AND_FAMILY_ACCESS.md`. Tests in `backend/tests/test_family_access.py`.

## Flow
1. **Register** (`POST /api/v1/auth/register`): an adult guardian gives email and password, confirms they are 18+ and accept the Terms and Privacy Policy (recorded as consent records with the document version). A verification link is emailed. An email that already has an account gets the same 202 response plus an "you already have an account" email, so nobody can probe which addresses exist.
2. **Verify email** (`POST /auth/verify-email`): single-use link, 2 days. Sign-in is refused until verified.
3. **Sign in** (`POST /auth/login`): sets an opaque `examutor_session` cookie (HttpOnly, SameSite=Lax, Secure outside development) and returns a CSRF token. Only SHA-256 hashes of the session and CSRF tokens are stored, so a database leak cannot be replayed. Sessions last 30 days, 7 days idle, and can be revoked (logout, password reset). One exception: a pupil who signs in with pictures or a card on a shared classroom device gets a session that ends after one school day (`shared_device_session_hours`, 10), because young pupils do not sign out and the next child picks up the same device. And staff (teachers, leaders, the welfare team, school admins, and anyone who sees across schools) are signed out after one working day: the setting `identity.staff_session_hours` (12 by default, 1 to 168) is read at every staff sign-in, by password, school account, passkey or from the school's LMS; staff of several schools get the shortest. A laptop left open or lost then does not stay inside pupils' records for weeks. Parents and exam-prep learners keep the 30 days.
4. **Create a student** (`POST /students`, needs `Idempotency-Key`): nickname, age band (13-15, 16-17, 18+), optional month they turn 18, optional timing profile. The guardian then gets a **consent email**; until `guardian_consent` is confirmed the student has no saved data and optional consents cannot be switched on.
5. **Confirm consent** (`POST /students/consent/confirm`): the emailed one-time link (7 days) records `guardian_consent` with method `email_link`.
6. **Optional switches** (`PUT /students/{id}/consents/{ai_tutor|research|marketing}`): default off, each change appended to the consent history, AI tutor requires guardian consent first.
7. **Export / delete** (`GET /students/{id}/export`, `DELETE /students/{id}`): export contains the profile and consent history (no guardian email); delete removes the profile and all exam data and keeps the append-only consent history as proof.
8. **Password reset**: request always answers 202; the link works once for an hour; a weak new password does not use up the link; success revokes every session.

## Security controls (tests in `backend/tests/test_accounts.py`)
- Argon2id (46 MiB, t=1, p=1); 15+ character passwords, Unicode and spaces allowed, common-password blocklist, no composition rules, no rotation. A breached-password lookup is a follow-up (it needs an outside service decision).
- Same error for wrong password and unknown user; a missing user still costs one hash.
- CSRF token required on every signed-in state-changing call; `Origin` must be in `EXAMUTOR_ALLOWED_ORIGINS`.
- Rate limits (memory backend now, Redis backend ready): register 10/h per IP, login 30/15 min per IP and 10/15 min per email, reset 10/h per IP and 5/h per email, consent emails 20/day per guardian. Keys are hashes, never raw emails or IPs.
- Ownership (invariant 7): learner resources are fetched through `IdentityService.owned_profile`; someone else's student looks exactly like a missing one (404).
- Idempotency (invariant 6): `POST /students` replays the stored response for the same key and request, and returns 409 if the key is reused for a different request.
- Logs and email: the console sender logs recipient and subject only; audit events carry no tokens or message bodies (invariant 8).
- Email goes through `EmailSender` (`console`, `postmark`, fake for tests), chosen by `EXAMUTOR_EMAIL_PROVIDER`; the Postmark token is read from the environment only.

## Not in this PR
- A teen-initiated sign-up that asks a guardian to confirm by email (children get their own login by parent invite instead, see above).
- Account closure for the guardian, 18th-birthday handover, MFA, breached-password check, Redis limiter wiring in deployment.
- Web screens for any of this (next PRs).

## Schema changes in this PR (migration 0002)
Consent records get a strictly increasing `seq` (timestamps tie inside one transaction), and consent history and audit events lose their foreign keys so a deleted profile or user can never be blocked by, or alter, an immutable record.

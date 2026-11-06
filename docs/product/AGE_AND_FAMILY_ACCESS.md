# Age checks and family access (design, 2026-11-06)

Atif's ask (2026-11-06): use Google and email-provider information to check age when an account is created, and let parents give each child access by entering the child's email address and details.

Status: built on branch `claude/project-thread-md5jff`, not in a PR and not deployed (standing rule: no PRs until Atif says so).

## What Google and email providers actually tell us

Honest limits first, because they shape the design:

| Signal | What it is | How strong |
| --- | --- | --- |
| Google ID token (`openid email`) | Stable account id, email, "email verified", `hd` for Workspace (school or company) accounts | Proves the person controls the mailbox. **No age at all.** |
| Google account birthday (People API, `user.birthday.read`) | The birthday typed on the Google account | Self-declared, not checked against a document. Google classes the scope as *sensitive*: the app needs Google's verification (privacy policy, demo video, a few weeks) before the public can grant it. The person can also refuse the scope. Off by default (`EXAMUTOR_GOOGLE_ASK_BIRTHDAY`). |
| Under-13 Google accounts | Google requires them to be Family Link supervised accounts | A parent may or may not allow "Sign in with Google" for them; we cannot see that an account is supervised. With the birthday scope we can see the age. |
| Google Play Age Signals / Apple Declared Age Range | Age range from the phone's store account | Android or iOS apps only. Not available to a website, so not usable until there is a store app. |
| School email domain (`*.k12.*.us`, `*.sch.uk`, `hd` of a school) | The address belongs to a school | Good sign of a pupil. Teachers also have them, so a known adult birthday wins. University domains (`.edu`, `.ac.uk`) are not treated as minors. |
| Microsoft, Apple, Yahoo sign-in | Email and name | No age either. Not built; can be added the same way as Google if wanted. |

None of these is identity verification. Real age verification (ID document or face-age estimate through a vendor) is a separate, paid decision and is not built.

## Rules now in code

1. **Minimum age 13 and guardian consent for 13 to 17 are unchanged.** Under-18s still cannot create their own account.
2. **Adult self sign-up (email or Google)** still needs the "I am 18 or older" box and Terms. On top of that:
   - a school email address (or Google `hd` of a school) is refused with "Ask a parent to add you" (error code `ask_a_parent`);
   - with the birthday scope on, a Google birthday under 18 gets the same answer, and under 13 is refused outright;
   - the result is saved on the consent record as `{"age_check": {"source": ..., "band": ...}}`. The birth date itself is never stored.
3. **Continue with Google** works for sign-in, parent sign-up and learner sign-up. Authorisation code flow with PKCE, a single-use ten-minute state, nonce, and issuer/audience/expiry checks. A Google login whose email matches an *unverified* password account takes it over and wipes that password (stops someone pre-registering a victim's email).
4. **Parents add a child with the child's email and details.** The add-child form takes nickname, the child's own email (optional), date of birth (optional, otherwise the age range) and practice timing. A date of birth is turned into the age band and the month they turn 18, then dropped.
5. **The child's invite goes out only after the parent confirms consent** (the existing consent email). The child gets "Your Examutor sign-in is ready" with a 7-day link to `/join`, where they choose a password or Continue with Google *with that same email*. If the email already has an Examutor account they prove its password instead.
6. **The child's login opens the profile the parent created.** It is a `student` account: it can study, but consents, the AI-tutor switch, export, delete, and the sign-in itself stay with the parent (the child gets 404 on those). The parent sees the child's sign-in status on the family dashboard and can resend, change the email, cancel the invite or end the child's sign-in (their sessions end, progress stays).
7. Inviting later works too: Settings for a child, then "Add their email".

## Endpoints

- `GET /api/v1/auth/google` (is it switched on), `POST /auth/google/start`, `POST /auth/google/finish` (called by the web page `/auth/google`).
- `POST /students` takes `email` and `birth_date`.
- `PUT /students/{id}/sign-in` (invite or resend), `DELETE /students/{id}/sign-in` (cancel or end).
- `POST /invites/peek`, `POST /invites/accept`.
- Migration `0015`: `identity_external_logins`, `identity_login_states`, `identity_student_profiles.invite_email`, token purpose `child_invite`.

## Decisions for Atif

1. **Google birthday scope**: DECIDED 2026-11-06: launch without it (`EXAMUTOR_GOOGLE_ASK_BIRTHDAY=false`), apply for Google's verification later.
2. **School emails**: DECIDED 2026-11-06: blocked for adult self sign-up (as built). Note: Gmail, Outlook and Yahoo give ordinary accounts to teens (13+ in most countries, higher in a few), so a personal address says nothing about age; only school domains can be blocked.
3. **Under-16s with their own login**: built as allowed for 13 to 17 once the parent consents and invites them. The older plan said 16+ only; say if 13 to 15 should stay on the parent's login.
4. **Google Cloud setup**: Atif creates the OAuth client (Web application, redirect `https://examutor.com/auth/google`) and puts the id and secret in `deploy/.env` only.
5. **Legal drafts**: privacy policy and guardian-consent drafts need a line on Google sign-in, the child's email and the invite, for the lawyer review before launch.

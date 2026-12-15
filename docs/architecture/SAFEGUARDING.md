# Safeguarding concern queue (Rasikh 2031, stream B6)

Module `app/modules/safeguarding`, migration r0019, settings in `policy/catalogue_b6.py`,
screens under `web/app/app/school/safeguarding/`.

## What it does
- **Raise.** Any member of staff records a worry about one or more pupils of their school: what
  they saw or heard, a category (B0 `FlagReason` values plus `behaviour`) and urgency
  (routine, urgent, immediate danger). Afterwards they see only "received" and open/closed.
- **Flags.** `contracts.safeguarding.raise_flag` is bound here. B5 messages, B9 AI features and
  WS13 writing hand a worry to a person; the same source item is one concern. A flag never labels
  or changes anything about the pupil (NDS-10); a person closes it, and may say it was not a
  concern.
- **Pattern alerts (signature feature).** When concerns about one pupil from at least two people
  or sources reach `safeguarding.pattern_min_signals` (3) within
  `safeguarding.pattern_window_days` (30), one urgent alert links them for the welfare lead. It
  counts and links; it says so in its text and never scores the pupil.
- **Queue and case.** The welfare team (`welfare_team` role) sees immediate danger first, then
  overdue, then by due time; triages, assigns, notes, escalates (welfare lead, school leader or an
  outside agency, recorded not sent), closes with an outcome and reopens. Earlier concerns about
  the same pupils are shown together.
- **Need to know.** Leaders see counts unless `safeguarding.leaders_see_cases` is on. Other staff
  see one case only through a time-limited grant (`safeguarding.access_grant_days`).
- **Logs.** The chronology, escalations, access log and plan events are never updated (trigger);
  every case view is logged. Case views do not go to B0's family-facing access log, so a parent
  cannot learn from it that a case exists.
- **Individual educational plans (LIC-7).** Draft, ready, submitted to the ministry and approved
  or returned (voucher pupils), or approved by the school (others), ended. Placeholder format
  `rasikh-iep-placeholder-v1` until MoEHE's form is obtained. Class teachers see goals and
  accommodations of an agreed plan.

## Privacy
All tables are NCSA C3. Cases are kept until `retain_until` (`safeguarding.retention_years`,
default 7, after closing) and purged by `purge_expired`; on a pupil erase they are kept and the
pupil link is cleared (name at the time stays). Export reports the count, not the notes, for the
welfare lead to review by hand. Both need Qatar legal review.

## Not here
Logged staff-pupil and staff-parent messaging is B5 (it calls `raise_flag`). MFA for welfare
staff is B4. Nothing in this module reaches an AI or a national figure (import-linter).

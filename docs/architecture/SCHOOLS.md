# Schools, classes and policy storage (Rasikh WS3)

Module `backend/app/modules/schools` (migration `r0002`). Other modules use `service.py` only.

## Places
- **Authorities** (`schools_authorities`): a nation (level 1; in Qatar, the ministry) and regions
  or groups of schools under it (level 2).
- **Schools** (`schools_organisations`): private schools only. Region, curriculum type, school
  type and voucher status are reference data set by Rasikh staff at onboarding, because national
  figures are grouped by them; every change is audited. The school is the data controller for its
  pupils' data (`controller_name`).
- **Classes** with a grade (0 = KG to 12) and a school year (`2026-2027`). Age is handled as a
  grade; no birth date is stored.

## People and roles
Memberships (`schools_memberships`) implement `tenancy.MembershipDirectory`.

| Role | Granted by | At | Sees |
|---|---|---|---|
| authority_admin | Rasikh staff only | nation or region | settings, calendars, counts per school; never a named pupil |
| school_admin | Rasikh staff (first one), then school admins | school | the whole school; runs staff, classes, sign-ins, parent links |
| school_leader | school admin | school | every class; sets school settings |
| teacher | school admin | school, and each class they teach | only their own classes |
| welfare_team | school admin | school | (Phase 2 support plans) |
| parent | the school, by linking to a pupil | school | only their linked children |
| pupil | created in a class | class | only their own work |

Rasikh staff create schools and first admins, but cannot open a school's classes or pupils.
A school, class or pupil the caller may not see answers 404, so ids cannot be probed.

## Pupils
- Sign in with a school-issued username and secret, no email. Only a hash of the secret is kept.
- Teachers (and school leaders) reset a pupil's secret; every reset is audited and signs the
  pupil out everywhere.
- **Generated pupils only** until Atif's under-13 decision (`service.REAL_PUPILS_ENABLED`,
  deliberately not a school setting). Joining with a class code is built and tested but refused
  until then.
- Joining: a class code (hashed, expires after `schools.join_code_days`, revocable), then either a
  roster match (the teacher listed the name in advance) or the teacher's approval. The joining
  device keeps a ticket and collects its sign-in once; the secret is made at collection, so it
  is never stored.

## Policy settings storage
`store.DbSettingStore` implements `policy.store.SettingStore`:
- one row per (key, level, place) with value, lock, and narrowed range or choices;
- every write is checked with `policy.resolve.check_change` against the levels above, and written
  with an entry in `schools_setting_audit` (append-only: a trigger refuses edits and deletes);
- a repeated identical write changes nothing and adds no audit entry;
- `effective(chain)` gives the effective-settings record (with fingerprint and the "locally
  configured" stamp) that reports store.

Who may set what: authority admins their nation or region (a nation admin also its regions);
school admins and leaders their school; teachers their own classes. Teachers may read the school's
settings. `language.pupils_can_switch` is enforced on `PUT /api/v1/me/locale`.

## Calendars (semesters and terms)
`calendar.py`: a nation, region or school sets its school year as two semesters, three terms or
a custom list (1 to 6 periods), each with English and Arabic names. The lowest level that sets a
calendar wins, unless a higher level locked its own, which every school below then follows.
`Schools.term_on(school, day)` gives the current period for WS4 windows and WS5 snapshots.

## Not yet
- School-level data retention: waits for legal advice on the default and the limit.
- Linking pupils to practice and assignments: WS4.
- Admin screens for nations and regions: WS10.

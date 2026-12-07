# ADR 0003: Rasikh, the Qatar edition, as a standalone product

Status: accepted 2026-12-07 (owner decisions by Atif on 6 and 7 Dec 2026).

## Context
Rasikh (راسخ) is a learning product for private-school pupils and teachers in Qatar, starting with
Arabic. It began as a full-history copy of Examutor's code. On 7 Dec 2026 Atif decided Rasikh is a
standalone product: it takes what it needs from Examutor once and owns it from then on.

## Decision

### 1. Purpose: effective learning is the north star
Rasikh exists to make learning and teaching more effective. Inspection evidence, national figures
and policy settings are by-products, and each earns its place only if it helps pupils learn.
Seven principles:
1. **Learning first.** A feature ships only if it helps a pupil learn or a teacher teach. A feature
   that only produces a report waits.
2. **More time learning, less time testing.** Most of a pupil's time is practice with feedback.
   Diagnostics and check-ins stay short and capped.
3. **Measure to help, not to judge.** Every number leads to an action for someone. A number that
   leads to no action is not shown.
4. **Teachers lead.** Rasikh suggests; the teacher decides.
5. **Every child grows.** Success is progress for each pupil, including the weakest and
   additional-language learners. No labels on children and no rankings of them.
6. **Judged by learning gains** on the standards, checked against a comparison group, not by
   logins, reports or school ratings.
7. **Flexible on how, fixed on why.** Authorities and schools can adapt every setting, but no
   setting can turn Rasikh into a ranking or surveillance tool.

Every PR description answers three questions (see `.github/pull_request_template.md`):
**Who learns better because of this? How will we know? What does it cost pupils and teachers in time?**

Wellbeing is part of learning (European practice: Finland, the Netherlands, Poland, Estonia):
tiered support with a school welfare team, low pressure (no leaderboards, capped practice
sessions, no late-evening notifications), and an optional wellbeing check-in whose answers never
leave the school.

### 2. Standalone, no upstream
There is no upstream remote and no periodic merge from Examutor. Code copied from Examutor is
Rasikh's to change. Renaming inherited `EXAMUTOR_*` settings, package names and copy is done in
its own PR after the first parallel workstreams land, so it does not collide with them.

### 3. Two tiers of numbers (evidence rule)
Practice signals (mastery, focus, groups) are study aids only and are never reported evidence.
Reported evidence (leader views, teacher packs, exports) comes only from supervised assessment
windows and shows N, uncertainty and integrity data, with gains next to a comparison or a
mean-reversion adjustment.

### 4. National figures
National figures come only from locked, supervised check-ins, never from practice data, and only
aggregates leave a school. Authority roles see aggregates only. Wellbeing answers never leave the
school and never feed ratings or national figures.

### 5. Policy settings: adaptable by design
Every policy choice is a registered setting with a safe default, never an `if` on a school name
(`app/modules/policy`).
- **Levels:** platform default (code), nation, region or group, school, class. The lowest level
  that sets a value wins, unless a higher level has locked it or narrowed its range.
- **Classes:** *display and privacy* (free within the levels and range allowed); *measurement*
  (bands, cut-offs, method version, periods, comparison rules: values only from approved
  measurement profiles, effective from the next period, and any change below national level
  stamps exports "Locally configured: not comparable with other schools or earlier periods");
  and *never* (below).
- **Never settings:** the repo invariants (deterministic scoring, server clock, ownership checks,
  no personal data in logs or prompts), legal privacy duties, the placeholder guard, practice data
  as evidence, export of wellbeing data, and leaderboards or public ranking of pupils. The
  registry refuses keys that look like these.
- Every change is audited (who, when, old and new value). Reports store the effective settings and
  their fingerprint, so a past report can always be explained.
- Before adding a setting, ask whether it is needed.

### 6. Memberships and tenancy
One role per account is replaced, for Rasikh, by memberships: person, organisation, role, scope
(`app/modules/tenancy`). Roles: authority admin, school admin, school leader, teacher, welfare
team, parent, pupil. Every school-owned row carries an `organisation_id`, and reads go through
`tenancy.query.scoped()`, where an empty set of organisations matches nothing.

### 7. Placeholder guard
Partner data (frameworks, cut-offs, weights, mappings) is marked official, placeholder or
unofficial mapping. Only official data feeds reported evidence (`standards.provenance`).

### 8. Migrations
Rasikh migrations are `r0001` upward on the `rasikh` branch label, chained from `r0000` (which
follows `0030`). Numbers are reserved in `docs/architecture/RASIKH_MIGRATIONS.md`. CI fails on
more than one head.

### 9. Translation
Arabic first, right to left. Interface strings live in `web/messages/<locale>.json`; new and
converted files may not contain raw interface text or physical left/right classes
(`npm run lint:i18n`).

## Consequences
Workstreams code against these interfaces: WS3 implements `MembershipDirectory` and `SettingStore`
in the schools module; each workstream registers its own settings. Choices that change who sees
what about a child need Atif's approval, and under-13 access is decided for the platform by Atif
and legal advice before it can become a setting.

# Reports and the support loop (WS5)

Module `backend/app/modules/reports`, migration `r0004`. Read `LEARNING_LOOP.md` first: reports
are built on the loop's results and keep its evidence rule.

## Snapshots, not live queries

Periods are the school's terms or semesters from its effective calendar (WS3, set at nation,
region or school). Every report reads a **period-end snapshot**. A school leader or admin takes it once the period
has ended (a scheduled job can do the same). A snapshot is immutable and versioned: taking it
again, for example after an exclusion, adds version 2 and keeps version 1, so any past report
can be explained. Each snapshot stores:

- the period, the school's reference data (region, curriculum, type, voucher) for grouping;
- the effective settings, their fingerprint and any "locally configured" stamp;
- the band profiles used and the method version (`snapshot-v1`);
- integrity data: unsupervised sittings, exclusions by reason, unfinished and flagged sittings,
  retakes, pupils who left the class, rapid guesses, placeholder rows left out, median time per
  item;
- aggregate cells (school, grade, grade and track, class; each standard and all standards) in
  two scopes: `reported` (all check results the school may report) and `national` (results from
  locked national check-ins only, the input for WS10);
- each pupil's frozen result per standard. This table never leaves the school.

## Which results count (snapshot-v1)

Only diagnostic and check-in windows of the period count; re-checks are the support loop's own
outcome. A sitting is left out, and counted, if it is unsupervised (practice), excluded by the
school, unfinished, flagged for implausible answer changes, a retake (the **first** finished
sitting counts), or by a pupil no longer on the roster. A per-standard row is used only if WS4
marked it reportable **and** its standard's framework is official. Aggregates average pupils'
shares (so one pupil with many answers does not outweigh others) with a 95% range, and a Wilson
range for the share below the minimum.

A **placeholder preview** may be taken at any time, for demos. It includes rows whose only fault
is placeholder data, shows "Placeholder preview: not evidence" on every view, never counts as an
earlier period, is never exported, never reaches parents and never shows results by teacher.

## Progress (gain-v1)

Pupils are matched on the standards they were measured on in both periods. Reports show the mean
gain with a range, and, for pupils who started below the minimum, the gain **adjusted for
regression to the mean** (low scorers bounce back by luck alone). Reliability is estimated from
the data until items are calibrated. Never shown as raw before-and-after. There is no comparison
group yet; the report says so.

## Who sees what

| View | Who | Notes |
|---|---|---|
| Class report | the class's assigned teacher; leaders, admins | per standard figures, below-minimum list by name (alphabetical), catch-up and re-check progress. Opening it records that the teacher has seen it. |
| Evidence pack (print page and CSV) | same | print page has class figures only, no names; CSV has the teacher's own pupils. Reported snapshots only. Labelled by class: licence areas wait for an official source. |
| Leader summary | leaders, admins | school, grade and track figures, coverage of the grade's standards, progress, integrity, support-plan counts |
| Licence and fee readiness | leaders, admins (setting, on) | compulsory subjects over successive periods, mapped to criterion 3.2; Islamic education and Qatar history shown as not yet in Rasikh. Never a predicted rating. |
| Results by teacher | school leaders (setting, **off** by default) | above a minimum number of pupils, with ranges and integrity, in name order, never ranked; shown only after the teacher has opened their own pack, or a week after the snapshot |
| Self-review pack | leaders, admins; notes by leaders | the MoEHE rating areas and criteria (`content/reports/rating-domains.json`, unofficial mapping), Rasikh's evidence against each, and the school's own judgement and actions. Rasikh never writes a judgement. |
| Support plans | teachers (level 1), welfare team and leaders (all levels) | Finland's tiers: 1 help in class, 2 individual plan agreed with parents, 3 specialist referral. History is append-only. |
| Welfare-team view | welfare team, school leaders | pupils on individual plans, reviews due, no practice for N days (setting), falling practice. A support signal, never evidence. |
| Parent report | the pupil's parents; staff | bands against standards in the school's languages; never a rank, percentile or comparison |
| Anything above | authority roles | **none**. Authorities get aggregates from WS10 only. |

## Settings (WS5)

`reports.leaders_see_teacher_results` (off), `reports.teacher_results_min_pupils` (10, 5-40),
`reports.licence_readiness_view` (on), `reports.parent_report` (each period),
`reports.parent_report_languages` (Arabic and English), `reports.welfare_no_practice_days` (14).

## Not built yet

- API endpoints and web screens: a follow-up PR (the WS3 adapter, `SchoolsReportsDirectory`, is
  in place; screens use WS1's `t()`).
- The wellbeing check-in: the setting exists (off, needs authority permission); building it
  changes what Rasikh collects about children, so it waits for Atif's go-ahead.
- Teacher licence areas: no official source yet.
- AI-drafted feedback (P4): a later follow-up, as planned.

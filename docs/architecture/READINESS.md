# Readiness (WS6): Grade 12 certificate readiness and STEM track awareness

Module `backend/app/modules/readiness`, migration r0012, content `content/readiness/pathways.json`.
Scoping of a paid Grade 12 track: `docs/product/G12_CERTIFICATE_SCOPING.md` (WS8).

**Readiness is guidance from supervised checks, never a prediction of a pupil's certificate
score.** No table, field or response holds a percentage, predicted score, probability or rank,
and "certificate_prediction" is a never-setting (`policy.registry.NEVER`).

## readiness-v1 (`method.py`)

Scope: the standards of the pupil's grades from `readiness.from_grade` (11 by default) up to their
current grade, in their recorded track, plus the standards common to every track. With no track
recorded, only the common ones (the view says so).

For each standard, the latest supervised check result (WS4 `check_results_for`, school or
national check tiers only; a practice result raises) gives:

| Status | Rule |
|---|---|
| secure | enough answers, not below the minimum, band better than the profile's focus band |
| working_towards | below the minimum, or in a focus band |
| too_few_answers | checked with fewer answers than attainment-v1 needs |
| not_checked | no supervised check covered it |

Guidance per subject (describes the standards, not the pupil): `not_enough_evidence` when fewer
than `readiness.min_checked_percent` (30) of the standards have a clear result;
`secure_so_far`; `mostly_secure` (at most 1 in 4 clear results being worked on);
`needs_support`. Next steps: standards being worked on (weakest band first), then unchecked
ones ("plan a check"), as many as `loop.focus_standards_per_pupil`. Rasikh does not write these
into the pupil's focus: the teacher decides.

Every result is stored in `readiness_reviews` with method version, band profile keys, settings
fingerprint and an evidence key; a repeat view with the same evidence stores nothing new.

## Views (`service.py`)

- `pupil_view` / `parent_view`: guidance per subject, the pupil's chosen pathways (at most five)
  with their subjects' guidance, entry bars and bridges, and the catalogue. Parents do not see
  readiness (Atif, 8 Dec 2026): `readiness.parents_see` is off and only the education authority
  can change it; even then, only their own child.
- `class_view` (staff of the class or school): each pupil by id, never ranked; the standards most
  pupils are still working towards; pupils with no track recorded; the staff catalogue.
- `stem_view` (from `readiness.stem_awareness_from_grade`, 9): STEM pathways, which tracks
  usually open them, bridge routes (Tajseer from the humanities track), and how many maths,
  science and computing standards of the current grade the pupil has secured. The pathway list
  is the same for every pupil; nothing is recommended or ruled out.
- `record_stream` (staff, Grade 10+): append-only history of the track the pupil and family chose.
- `GET /api/v1/readiness/pathways`: public, confirmed catalogue rows only.

## Catalogue rules (`pathways.py`)

Entry bars carry source, link and date; `verified: false` rows (QU maths placement, the English
waiver copied from the Examutor plan) go to staff only, labelled "not confirmed". Which subjects
matter for a pathway is `unofficial_mapping`. Arabic wording is Rasikh's translation and needs
review.

## Settings

`readiness.enabled` (on), `readiness.from_grade` (11), `readiness.min_checked_percent` (30),
`readiness.parents_see` (off, authority only), `readiness.show_entry_bars` (on),
`readiness.stem_awareness_from_grade` (9). All display settings at authority or school level, except `parents_see` (authority only).

## Consolidation notes

- r0012 chains on r0008 here; r0009-r0011 belong to the AI feedback, thinking skills and reading
  fluency threads. Re-chain `down_revision` on the latest Rasikh revision when merging.
- Uses in-memory directory fakes in tests; wire WS3's schools adapter (memberships, classes,
  rosters, parent links) as WS9 does. No authenticated API or screens yet (WS1 `t()` strings).

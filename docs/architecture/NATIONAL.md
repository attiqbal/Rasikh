# National and regional view (WS10)

Module `backend/app/modules/national`, migration `r0007`. Read `REPORTS.md` first: the national
view is built on WS5's period-end snapshots. Design: "Rasikh as a policy implementation tool"
(approved by Atif, 6 Dec 2026).

## What leaves a school

Only WS5 snapshot cells with `tier_scope = 'national'` (results of locked, supervised national
check-ins, WS4's `national_check` tier), at school and grade level, from each school's latest
**reported** snapshot. Never per-pupil rows, class or teacher cells, support plans, welfare or
wellbeing data. `inputs.py` is the only reader; an import-linter contract keeps the module away
from the learning loop, and `tests/test_national_rules.py` fails if the package names pupil-level
or wellbeing data.

A school is left out, and counted by reason, when it has no reported snapshot, did not sit the
national check-in, changed measurement settings locally, or used a different band profile from
the nation.

## national-v1: pooling

Schools are clusters. A figure's mean share is the pupil-weighted mean of the schools' means, and
its 95% range comes from how much schools differ (the ratio estimator for cluster samples), so a
figure from a few large schools is not treated as if every pupil were independent. The same is
done for the share of pupils **reaching the expected band** (not below the minimum). One school's
own figure keeps the range from its snapshot.

Breakdowns: nation, region, curriculum type, voucher status, school type (all private today), and
each school (for its region's supervisors). Each is cut by grade (or all grades), Arabic track
(native, additional, or both) and standard (or all standards pooled; schools are pooled only).

Integrity travels with every figure: participation against the roster, unsupervised, unfinished,
flagged and excluded sittings, retakes, pupils who left and rapid guesses. Participation below
`national.min_participation_pct` marks the figure "low participation: treat with care".

## Hiding small groups

1. **Primary**: fewer pupils than `national.min_pupils` (10), or above school level fewer schools
   than `national.min_schools` (3).
2. **Secondary**: where sibling figures add up to a published parent (regions or curricula within
   the nation, tracks within all tracks, grades within all grades, schools within their region),
   one hidden sibling could be worked out by subtraction, so the smallest published sibling is
   hidden too, repeated until nothing changes.

A hidden figure stores only its key and the reason; the database refuses numbers on it.

## gaps-v1: ranking gaps, never schools

| Gap | Rule | Pointers |
|---|---|---|
| Weak standard | nationally, under `national.weak_standard_reaching_pct` (40%) reach the expected band | weak in all curricula or some; in all regions or some; mainly additional-language pupils or native speakers too |
| Curriculum gap | a curriculum at least `national.gap_points` (15) below the nation on a standard, ranges not overlapping | weak in this curriculum only |
| Region or voucher gap | the same, on pooled figures | |
| Track gap | additional-language pupils 15+ points below native speakers in a grade | widening since last period |
| Flat or falling region | no clear rise over the last two changes (one, if only two periods exist) | |

Gaps are ordered by pupils affected (size times pupils covered). Each lists the levers the
ministry already controls (`content/national/levers.json`, Arabic needs review); people choose.

Trends compare raw shares. Until check-in forms are linked by calibrated anchor items, every
trend says `equating: none`, because a change can come from a harder or easier form.

## Who sees what

| View | Who |
|---|---|
| National dashboard (all breakdowns, standards, trend, gaps, levers) | the nation's authority admins |
| Same page cut to the nation's figures and their own region; region page with schools by name, never ranked (setting `national.region_school_list`, on) | a region's authority admins |
| Benchmark: national, same-curriculum and own-region figures | school leaders and admins |
| Synthetic demo (everything) | anyone who can reach the API, synthetic releases only |

Nobody sees a pupil, a class or a teacher. Publication stays the ministry's choice: no public
league table exists anywhere in Rasikh.

## Synthetic demo

`uv run python -m app.modules.national.seed [--seed 1]` generates 48 fictional schools ("Demo
school NN") across Qatar's eight municipalities (names used as labels only) and seven curricula,
over three periods, and stores three synthetic releases. Figures are generated; standard codes
and titles are the real 2018 MoEHE Arabic standards. A seed always gives the same data. The
generator plants one weak standard per grade, one standard weak in one curriculum, a widening
track gap, flat and falling regions, two low-participation schools and small schools and regions
that are hidden, so every rule has something to show.

A release is `real` or `synthetic`, never both: the database requires a generator on synthetic
releases and a person on real ones, and real releases never read generated data. Every view of a
synthetic release carries the banner "Synthetic demo: fictional schools and generated results".

## API

| Route | Who |
|---|---|
| `GET /api/v1/national/demo/releases`, `/demo/releases/{id}?grade=`, `/demo/releases/{id}/regions/{region}` | anyone; synthetic only |
| `GET /api/v1/national/levers` | anyone |
| `GET /api/v1/national/releases`, `/releases/{id}`, `/releases/{id}/regions/{region}` | authority admins |
| `POST /api/v1/national/releases` (idempotent on `client_key`) | the nation's authority admins |
| `GET /api/v1/national/benchmark/{organisation}` | school leaders and admins |

## Settings (WS10, nation level)

`national.min_pupils` (10, 5-50), `national.min_schools` (3, 2-10),
`national.min_participation_pct` (80), `national.weak_standard_reaching_pct` (40),
`national.gap_points` (15), `national.region_school_list` (on). Values are stored on each
release, so a past release can be explained.

## Not built yet

- WS3 directory and setting-store adapters for the API (memberships, schools in a nation,
  authority and school names). Until then the authority routes answer 404 and only the demo
  opens; the service is tested with a fake directory, as WS4 and WS5 are.
- Policy trials (phase 3 of the design): only with a real partner.
- AI-drafted summaries for officials: later, edited and released by an analyst.
- A CSV or API export into NSIS.
- Legal basis and hosting in Qatar for real national aggregation: before any real data flows.

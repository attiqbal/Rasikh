# Early reading fluency checks (P5)

Module `app/modules/reading_fluency`, migration r0011, probe bank `content/reading_fluency/`.

## Why

Pupils who cannot decode by the end of grade 3 fall further behind in every subject. In Finland,
reading fluency explains up to half of the immigrant attainment gap (PISA 2022), and most of
Qatar's private-school pupils are non-Qatari. A one-minute oral reading check is cheap, quick and
tells a teacher exactly which sounds and words to practise next.

## How it complements Miqyas Al Dhad

Miqyas Al Dhad (Alef Education with MetaMetrics, launched 17 Nov 2026) is a unified Arabic reading
scale for grades 1-12: the Dhad Reading Proficiency Test, an AI Text Analyser that rates text
complexity, a book-matching hub and teacher training. Its public material does not describe
oral reading fluency, letter-sound or decoding checks, or KG.

Rasikh therefore does not build a proficiency scale or text-complexity measure. It covers the
skills that come before proficiency, in KG to grade 3:

| Kind | What the pupil reads | Grades | Benchmarked (placeholder) |
|---|---|---|---|
| letter_sounds | 50 letters with a short vowel | KG-3 | KG, 1 |
| words | 50 familiar vowelled words | 1-3 | 1-3 |
| nonwords | 50 made-up vowelled words (decoding, not memory) | 1-3 | 1-3 |
| passage | a short vowelled story, then up to 5 questions on the part read | 1-3 | 1-3 |

Each probe has an `external_level` field: a school licensed for Miqyas Al Dhad (or another
scale) can record a passage's level there. Rasikh never computes, copies or reports such levels.

## How a reading works

1. The teacher picks a pupil and a kind and presses start. The server clock starts (invariant 5).
   Forms A and B alternate per pupil.
2. The pupil reads from a card or the screen. The pupil sees no timer, score or comparison.
3. The teacher taps misread items, marks the last item reached, and presses finished if the
   pupil read everything before the minute ended. A teacher can stop a reading at any time
   (kept, not scored).
4. Deterministic scoring `fluency-v1`: correct per minute, accuracy, discontinue after 10
   wrong in a row from the start, comprehension only on the part read.
5. The benchmark profile turns it into words: on track, developing, needs support. Below 90%
   accuracy it is "needs support: accuracy first" whatever the speed.
6. The teacher sees the items missed and a next step in English and Arabic.

The class overview lists pupils in roster order (never by score) and marks who is due a listen
(every 6 weeks by default, every 3 for pupils needing support).

## Evidence

Outside a reading week every reading is practice. An authority or school can open a reading
week; supervised readings in it are school checks, or national checks if an authority locked it
(`learning_loop.evidence`). A reading is reportable only when it is a check AND the probe and
benchmark profile are official. Today both are placeholders, so nothing is reportable.

## Safety (under-13s, Atif 7 Dec: as safe as possible)

- No reading starts unless WS3 says the school may hold the pupil's data (today: generated pupils only; once WS3's consent records land: real pupils enabled,
  parental consent recorded and not withdrawn): port `PupilConsent`.
- At most 4 readings per pupil per 7 days by default (`fluency.max_readings_per_pupil_per_week`).
- Audio is never needed and is off by default. Recording needs all three:
  `fluency.audio_recording_permitted` (authority), `fluency.audio_recording_enabled`
  (school or class) and the linked parent's consent (append-only table, withdrawable).
  Recordings are references to the school's storage, kept 30 days by default (90 at most),
  deleted at once on withdrawal and by the nightly purge, and visible only to the class's staff.
- This module cannot import `ai_gateway` (import-linter). Any future speech feedback must be a
  separate change that goes through the AI feedback gates in PR 23 (authority permission,
  parent AI consent, transfer permission).
- `erase_pupil` removes readings, recordings and consents.

## Settings

| Key | Default | Levels |
|---|---|---|
| fluency.benchmark_profile | placeholder-fluency-v1 | nation, region (measurement, next period) |
| fluency.max_readings_per_pupil_per_week | 4 (1-8) | nation to class |
| fluency.relisten_after_weeks | 6 (2-12) | nation to class |
| fluency.audio_recording_permitted | off | nation, region |
| fluency.audio_recording_enabled | off, needs the permission | school, class |
| fluency.audio_retention_days | 30 (1-90) | nation to school |

## Open

- Official Arabic fluency benchmarks for Qatar (none exist; published Gulf studies show rates
  below English norms with wide spread, so English norms are not borrowed). Placeholder only.
- Probe bank: Rasikh-written placeholders, Arabic needs review by an early-reading specialist;
  one passage pair serves grades 1-3. A partner should supply graded, equated forms.
- `evidence_for` into WS5 reports once a partner supplies official probes and benchmarks (until
  then nothing is reportable).

## Screens and API (23 Dec 2026)

`app/modules/reading_fluency/api.py` (`/api/v1/fluency`). Teachers: class page, "Reading checks"
(KG to grade 3). Leaders and authorities: reading weeks on the Checks tab of the question bank.
Parents: the recording choice appears on the child's page only when the school records readings.
Recordings go to the school file store as `p5.reading`; the nightly privacy job deletes them.

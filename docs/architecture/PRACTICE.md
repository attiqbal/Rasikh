# Practice engine (assessment + question_bank)

Short untimed sets with instant feedback. The mock exam engine is a separate PR.

## API
- `POST /api/v1/students/{id}/practice-sets` (needs `Idempotency-Key`): choose `section`, `domain` or `skill_id` and a `count` (1-20). Needs guardian consent for that student. Returns the questions **without** key, accepted answers, explanation or rationales.
- `GET /api/v1/practice-sets/{id}`: the set; answered items also show the student's answer, correctness and feedback.
- `PUT /api/v1/practice-sets/{id}/items/{position}`: `{answer, time_ms}`. The server marks it (`scoring/marking.py`) and returns correctness plus the key, explanation and the reason each wrong option is wrong. The first answer is final; repeating the same answer returns the same result; a different one gets 409.
- `POST /api/v1/practice-sets/{id}/finish`: totals and a per-skill breakdown.

## Rules
- **Marking is deterministic and server-side (inv. 1).** Multiple choice compares letters. Typed answers follow the entry rules in `test-day-simulation.md` 2.5 (digits, one `.` or `/`, leading `-`, 5 characters or 6 with a minus) and are compared by exact value with every form listed in the item's `accepted_answers`, so `.75`, `0.75` and `3/4` match. A rounded decimal for a repeating value only matches if the item lists it. Version string `spr-v1` is stored on each answer.
- **Which questions are served:** the newest version of each question whose status is `approved` or `published`. Nothing is approved yet, so by default nothing is served. For a private test only, `EXAMUTOR_SERVE_UNREVIEWED_ITEMS=true` also serves `draft` items whose difficulty band was reviewed, each flagged `unreviewed: true` in the API so the UI can say so. Author-only drafts are never served. This switch must stay off for any public launch.
- **Variety:** unseen questions come first; two near-clones (same passage and stem apart from numbers) never appear in one set.
- **Ownership and consent (inv. 7):** a set is reachable only by the owners of its student; others get 404.

## Tests
`backend/tests/test_marking.py` (marking rules and a self-check that every typed item in the bank accepts its own key) and `backend/tests/test_practice.py` (hidden keys, consent gate, idempotency, final answers, ownership, review gate).

## Next
AI tutor gateway with a stub provider (consent and add-on checks, no tutor during a mock), then the mock exam engine.

## Streaks, daily goal and Daily 10 (2026-10-31)
- `GET /students/{id}/progress?tz=` returns the streak (`streak-v1`: consecutive local days with at least one answered practice question, alive until the day ends), today's answers against the goal (10), and the last 7 days. A day is the student's local day; the browser sends its IANA time zone.
- `POST /students/{id}/daily-set?tz=` returns today's "Daily 10" for that local day (a mixed 10-question set, marked `selection.daily`); asking again returns the same set.
- Motivation only: nothing here feeds scoring, and none of it appears inside a mock exam. Not built: streak freezes, a changeable goal, reminders.

## Skill map (2026-10-31)
- `GET /students/{id}/skills` lists every skill in `content/sat/blueprint/skills.json` with a level from `mastery-v1` (last 10 counted answers: not started; building; solid at 5+ answers and 70%+; mastered at 10 answers and 85%+), the number answered, and `focus`, the skill to practise next (weakest with at least 3 answers, else the first untouched one).
- Counted answers are practice answers and answers in scored, non-restarted mocks (pretest slots excluded). The levels are a study aid and never feed scoring.
- Web: `/app/s/{id}/skills` shows a ring per skill; tapping one starts a 10-question set in that skill.

## Learning signals (2026-10-31, PERSONALIZED_LEARNING phase 1)
- `PUT /practice-sets/{id}/items/{n}` takes an optional `confidence` (`sure`, `think` or `guess`), stored with the answer and returned with it. The app shows an optional "How sure are you?" tap once a choice is made; a confident miss gets a short "worth a second look" note.
- Each practice item records `hint_level_used` (the highest hint level asked for before answering, stored or AI; asking again changes nothing) and `tutor_used` (any AI tutor turn on that question). Both are returned in the set view.
- Study aids only: correctness is decided exactly as before, and none of these feed scoring, routing or `mastery-v1`. The approved `mastery-v2` (half evidence after a level 3 hint) will read `hint_level_used` in a later PR.

## Set builder (2026-12-03)

The Quick set card on the Practice tab is a builder: section, skill, level and number of questions. `POST /students/{id}/practice-sets` takes `level` (`easy`, `medium`, `hard`); the server maps it to difficulty bands (`practice.LEVELS`: 1 to 3, 4 to 5, 6 to 7, rule `practice-level-v1`, the same split the mock engine uses) and stores `level`, `level_version` and `in_level` on the set. Questions at the level come first; when the level runs short the set is topped up from the others and the practice page says so, so a set is never empty and never claims a level it does not have. The app words levels as "Easier" and "Harder": bands are estimates until real answers calibrate them.


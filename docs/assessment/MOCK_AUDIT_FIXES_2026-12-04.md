# Mock, scoring and report audit: what was fixed (4 Dec 2026)

Source: `AUDIT_S4_MOCKS_2026-12-03.md`. Branch work only; nothing deployed. Scoring and grading
rules are unchanged (counts, the 60% Module 2 cut and the routing policy versions are as they were).

## Fixed
| Audit item | What changed |
| --- | --- |
| S4-01 forms follow the blueprint | `domain_shares` per section in `content/{sat,gre}/blueprint/test_structure.json`; `pick_for_form` gives each domain its share of every module (largest remainder, spread across bands). `forms.mix_problems` checks any stored form; lopsided ones are retired and never handed out. |
| S4-06 repeated questions | `ExamService._pick_form` excludes every question the student met in an earlier mock (opened modules; served questions only for GMAT) or in practice. A stored form is reused only if it is balanced and shares nothing with the history. If the bank is too small, it falls back to reuse and the report says how many repeats it holds (`repeated_questions`). |
| S4-02 calculator | Server decides per (exam, section): `mock_rules.py`, sent as `module.calculator`. GRE Quant now has it; GMAT Quantitative does not; CFA gets none (only approved financial models are allowed). The web constant is gone. |
| S4-03 Ask examiner promise | Copy now says messages are read after the test and the clock cannot be changed during it. Email addresses, phone numbers and markup are removed server-side (S4-28) and the student is told. |
| S4-04 SAT wording in other exams | One per-exam block (`rules` on the exam state): names of parts, minutes, calculator, break, tools, finish note, FAQ. Break screen names the next section. Report uses Module/Part/Session. |
| S4-05 text completion in the report | Review cards show every blank's words with the student's pick and the key; same for choices, multi-select, two-part and Yes/No. |
| S4-07 estimate wording | "Examutor does not give a score estimate yet; exact counts only" (report and `mock_report_ready` mail). A real estimate is not wired (needs Atif's approval). |
| S4-08 trend arrows | Arrows only between complete mocks run the same way (same route, or GMAT bands within 0.5). The route or band reached is shown. |
| S4-09 walked-away mocks | A section with no answered question marks the attempt incomplete: shown with a note, left out of the trend arrows, the mistakes list and the skill map. The finish step warns about unanswered questions and lists them. |
| S4-12 tiny samples | A skill is ranked only with at least 3 questions; others read "too few questions to tell". Ranked by marks lost. |
| S4-11 plan links | `mock_review` opens the latest report; optional test date on starting a plan, shown as "N days to your exam". |
| S4-13 practice mode | The "relaxed" button is hidden for courses where practice mode changes nothing (GRE). |
| S4-15, 23, 24 hub copy | Early finish and unscored questions stated; "2 h 14 min of testing plus a 10-minute break"; GRE break difference stated. |
| S4-16, 17, 18, 19, 21 | Footer hidden in the review view, "1 / 27" button, unanswered numbers listed in warning colour, break screen carries the simulation label and an examiner hint, GMAT duplicate question count and break button reworded. |
| S4-20 restart | One restart per mock (server), styled dialog instead of the browser's `confirm()`. |
| S4-25 GMAT band | Report shows "reached band N of 7" per section. |
| S4-26 `gre-route-v0` | Documented in code. It is a stored version label, so it is not renamed. |
| S4-27 blank answers | Stated on the report: a blank counts as wrong, and the skill map learns from answered questions. |

## Left, and why
- **Real score estimate (S4-07):** wiring `score-estimate-anchor-v1` is a scoring decision and needs an approved item-parameter set. Atif's call.
- **Staff tool for Ask examiner (S4-03):** an Admin list of messages and an audited "add N minutes" action touches the clock and the Admin page. Not built; the app no longer promises it.
- **Three unsent emails (S4-10):** `mock_report_ready` wording is fixed, but nothing sends it, `study_reminder` or `plan_ending_soon`. Sending needs the opt-in rules and an email provider decision.
- **Plans from mock results, schedule compression by test date (S4-11), Sprint day 1 of 156 minutes:** product work, not a fix.
- **CFA gaps (S4-14):** optional break between sessions, pass or fail label, Level III. CFA is hidden for now.
- **Real GRE breaks (S4-24):** stated on the hub; not added to the engine.

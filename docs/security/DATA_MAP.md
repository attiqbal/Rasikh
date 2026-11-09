# Data map (draft)

Collected: email, password hash, target score, test date, timezone, availability, responses, tutor interactions. Assume minors. Retention periods and subprocessors to be filled in Phase 1 with legal advice.

## Learner data by table (updated 2026-10-31 audit)

All rows below hang off `student_profile_id` and are deleted with the student (database cascade), except where noted.

| Table | Module | What it holds | Personal? |
| --- | --- | --- | --- |
| `identity_student_profiles` | identity | nickname, age band, timing profile, month they turn 18, the child's own email while a parent's sign-in invite is open (`invite_email`) | yes |
| `identity_external_logins` | identity | Google account id (`sub`) linked to a user; no Google profile data | yes; deleted with the user |
| `identity_login_states` | identity | ten-minute "Continue with Google" round trip (state hash, nonce, PKCE verifier, sign-up choices) | no direct identifiers; short-lived |
| `identity_consent_records` | identity | consent history | yes; kept after deletion as proof (append-only) |
| `assessment_practice_sets`, `assessment_practice_items` | assessment | practice answers, timing | yes |
| `assessment_exam_attempts`, `assessment_module_attempts`, `assessment_responses`, `assessment_response_events` | assessment | mock answers, timing, route | yes |
| `learn_card_state` | learn | flashcard schedule (`leitner-v1`) | yes (derived) |
| `learn_lesson_progress` | learn | furthest lesson block, completion | yes (derived) |
| `learn_trap_rounds` | learn | Spot the trap answers and trap guesses (`spot-trap-v1`) | yes (derived) |
| skill map, trap profile | learn | computed on request from the rows above (`mastery-v1`, `trap-profile-v1`), not stored | inference about the student |
| `ai_gateway_interactions` | ai_gateway | tutor turns, masked student message, reply | yes; no foreign key, so deleting a student erases these rows explicitly; 90-day expiry job still to build |

Gap: the student export (`GET /students/{id}/export`) returns only the profile and consents so far; it must also include the rows above (audit 2026-10-31, to-do P1).

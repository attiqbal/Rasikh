# Open standards, learner passport, agent API and exam prep (Rasikh 2031, B10)

Modules: `app/modules/interop`, `app/modules/exam_prep`. Migration `r0023`. Settings in
`app/modules/policy/catalogue_b10.py`.

## Why

- **Who learns better:** pupils keep verified evidence of what they secured (learner passport) and
  can prepare for the qualifying exams Qatar's universities ask for inside their school account;
  teachers reuse questions from other systems (QTI) and open Rasikh from the school's existing LMS
  (LTI) without a second password.
- **How we will know:** badges awarded per standard (from teacher-checked evidence only), QTI items
  accepted and tagged, LTI launches by outcome, exam-prep enrolments, agent calls by status. All are
  counted from the tables below; none is a pupil score.
- **Cost in time:** schools switch each part on; nothing is on by default except QTI import. A
  teacher awards a badge in one action, from work they already checked.

## What each part does

| Part | Standard | Method version | Setting (default) |
|---|---|---|---|
| Standards export | CASE 1.0 (`/ims/case/v1p0/...`, public) | `case-export-v1` | none (public data) |
| Question exchange | QTI 3.0 items and content packages | `qti-v1` | `interop.qti_import_enabled` (on) |
| Launch from an LMS | LTI 1.3 core, resource-link launch | `lti-tool-v1` | `interop.lti_enabled` (off) |
| Learner passport | Open Badges 3.0, VC-JWT signed with Ed25519 | `ob3-v1` | `interop.badges_enabled` (off) |
| Agent API | bearer tokens, scoped, every call logged | `agent-api-v1` | `interop.agent_api_permitted` (authority, off) then `interop.agent_api_enabled` (off), `interop.agent_token_days` (90) |
| Exam prep | Examutor's exam engine (D3) | `exam-prep-v1` | `exam_prep.enabled` (off), `exam_prep.from_grade` (10) |

## Rules kept

- **CASE:** identifiers are UUIDv5 from a fixed namespace, so the same framework always exports the
  same package. Only official, verified frameworks are "Adopted"; placeholders and unofficial
  mappings are "Draft" and say so in `notes`. Arabic is the statement where it exists.
- **QTI:** imports go to a staging area per school. Parsing uses `defusedxml` (no entities, no DTDs)
  and limits on files and sizes. Unknown standards are dropped with an error. An item is accepted
  only once tagged to at least one loaded Qatar standard (MOE-1), through `contracts.standards_tags`.
  Imported items never become engine questions automatically. Engine items with their answer keys
  are exported only to Rasikh staff.
- **LTI:** OIDC third-party login, state and nonce single use and short lived, signature checked
  against the platform's JWKS (RS256), `aud`/`azp`, issuer, deployment id, message type and version
  1.3.0 all checked. Only people already linked to the platform account and still members of the
  school are signed in; otherwise the person signs in to Rasikh and the link is made then. The
  launch log stores a keyed hash of the platform's user id, never the id. The hand-off code travels
  in the URL fragment and is single use.
- **Badges (LIC-10):** one achievement per standard per school, defined by leaders. Names and
  criteria that call a badge a qualification, certificate, diploma, degree or NQF level (Arabic or
  English) are refused, and every badge says it is not a qualification. Practice never earns a badge
  (`contracts.evidence.is_reported_evidence`). The credential carries a salted hash of the pupil,
  never their name or username; its status endpoint says only valid or revoked. Signing keys come
  from the environment (`interop_lti_private_key`, `interop_badge_private_key`); outside
  development a missing key stops the module rather than signing with a throwaway key.
- **Agent API:** scopes are `standards:read`, `classes:read` (names, grades, pupil counts) and
  `items:read` (accepted school items, no answer keys). Any scope that would reach pupils' or
  parents' personal data is refused. The authority must permit agents before a school can switch
  them on. Tokens are hashed at rest, expire, can be revoked, and every call is logged with its
  outcome, including refusals.
- **Exam prep (MOE-8, NDS-2):** a teacher of the pupil or a school leader enrols a pupil from the set
  grade in an exam live on the engine (SAT today; IELTS and QU placement listed as planned). The
  pupil gets an engine study profile with the school's consent recorded (consent method `school`,
  naming the staff member). Pupil and teacher views carry guidance and enrolments only: no scores,
  no predicted grades, no ranking. Leaving or erasure closes the profile and records consent as
  withdrawn.

## Privacy (B0 contracts)

| Table | Class | Retention |
|---|---|---|
| interop_lti_platforms | C3 | while the platform is registered |
| interop_lti_login_states | C3 | 20 minutes, purged nightly |
| interop_lti_user_links | C3 | until unlinked or the person leaves (registered, keyed by user) |
| interop_lti_launches | C2 | launch audit |
| interop_qti_import_runs | C1 | import audit |
| interop_qti_items | C2 | school's item bank |
| interop_case_exports | C1 | download audit |
| interop_badge_achievements | C1 | school's badge definitions |
| interop_badge_awards | C3 | the pupil's record (registered, keyed by pupil) |
| interop_agent_clients | C3 | until revoked |
| interop_agent_calls | C1 | call audit |
| exam_prep_enrolments | C3 | registered with an erase function that also removes the engine profile |

Staff views of a pupil's passport or credential, and the class exam-prep view, call
`contracts.privacy.log_access` (`b10.learner_passport`, `b10.badge_credential`,
`b10.exam_prep_class`).

## Not built here

- No exchange with ministry systems, so NIA certification scope (DATA-7) is not triggered; agree it
  before any such exchange is added.
- LTI Advantage services (names and roles, assignment and grade services, deep linking) are not
  built: Rasikh never posts marks back to another system from a practice signal.
- The exam engine's own mock report still shows its practice scaled score inside the engine pages;
  Rasikh's exam-prep views show guidance only.

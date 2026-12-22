# AI layer (Rasikh 2031, stream B9)

Migration `r0022`. Modules: `ai_gateway` additions, `copilot`, `early_warning`.

The AI layer exists to save teacher time and to help pupils think, never to think for them.
Every pupil-facing AI feature is off until the authority permits it, the school switches it on,
and the class's teacher says yes (decision D4). Teachers can switch it off again at any time;
every switch is kept (append-only `copilot_class_controls`).

## Who decides whether AI is on (`contracts.ai_access`)

`copilot.access.SqlAiAccess` implements B0's `ai_allowed(db, class_id, pupil_id, feature)`.
Other streams (B3 handwriting reading, B11 generative AI in AI-subject lessons, B7 speech drafts
of oral checks, `oral_transcribe`) call the contract, never this module. The first refusal wins:

| Step | Setting or rule | Refusal |
|---|---|---|
| 1 | `ai.pupil_ai_permitted` (authority, off) / `ai.copilot_permitted` (authority, off) / `feedback.ai_permitted` | `not_permitted` |
| 2 | `pupils.ai_help_enabled` / `ai.copilot_enabled` / `feedback.ai_drafts_enabled` (school) | `school_off` |
| 3 | the teacher's latest control for the class and feature; none means restricted | `class_restricted` |
| 4 | pupil on the class roster | `not_in_class` |
| 5 | class grade at or above `ai.pupil_min_grade` (authority, 8); `ai_subject_genai` never below Grade 8 | `under_min_grade` |
| 6 | parent's yes where `ai.pupil_needs_parent_consent` (authority, on) | `no_parent_consent` |

Pupil data leaves Qatar only where `feedback.ai_transfer_permitted` is set or the model is
hosted in Qatar (`AI_MODEL_IN_QATAR`). Otherwise pupils get the teacher's own hints or a
generic hint, never a refusal that blocks the task.

## Features

- **Task tutor (Socratic, hints first).** Inside a task the teacher set (B3 `task_for_pupil`), a
  pupil asks for one hint at a time, levels 1 to 3, never skipping. The teacher sets per task:
  off or hints, their own fallback hints, and withheld words (model answers) that no hint may
  contain. Supervised or closed tasks never get hints. Every turn is logged for the teacher.
- **Ask this lesson.** Answers come only from the released lesson (B2 `lesson_text`). Each answer
  must cite sections, and every quoted line must appear in the cited section; otherwise the
  pupil is told the lesson does not cover it and pointed to the closest section.
- **Teacher copilot.** Drafts lesson plans (Rosenshine parts), differentiated tasks
  (support/core/stretch) and weekly parent messages. Nothing reaches a pupil or parent until the
  teacher uses the draft; we record how much they edited (edit share). Multi-step jobs
  (lesson and task, week pack, parent week) are proposed, and run only after the teacher signs off.
- **Early warning (no AI).** Deterministic rules `ew-v2`: missed work and falling check-in bands,
  with practice gaps as supporting reason only. Each flag says why. Off by default
  (`early_warning.enabled`); one run per class per week; the human step is the follow-up
  (talked with pupil, contacted family, adjusted teaching, referred to welfare, no action).
  Referral raises a B6 safeguarding flag. Signals (since 21 Dec 2026): B3 work due and not
  handed in over 14 days (`AssignmentsService.work_record`), the last three check-in sittings'
  bands (lower median of each sitting's standards, low-n standards left out; band 1 is the most
  secure, hence `ew-v2`) and practice days over 28 days, bound in `app.main`.
- **Class pulse (no AI).** During a lesson, the teacher sees the most common wrong answers and
  which pupils gave them, and a reteach suggestion when at least 3 answered and 40% were wrong.
  Answers come from the learning loop's practice and checks (`live_answers`); check answers are
  only marked when the check closes, so the pulse is mostly practice.
- **Screens.** Class tabs "Copilot" (drafts, sign-off jobs, what pupils asked the AI) and "Who
  needs help" (class pulse refreshing every 20 seconds while visible, then early-warning flags in
  roster order with the follow-up form). Class staff only.

## Safety

- Gateway checks (`ai_gateway/quality.py`) on every AI text: language and Arabic quality (script
  share, Latin words in Arabic, mixed digits, Latin punctuation, broken text, prompt markup), no
  marks, no comparing pupils, no contact requests.
- Distress words in a pupil's note or question are never sent to a model; the pupil gets a
  safety message with 999 and the teacher's safeguarding lead gets a B6 flag.
- Prompts never carry names, ids, school, class or marks; pupil notes are masked.
- Logs keep pupil turns for `ai.pupil_log_days` (authority, 180) and are registered with
  `privacy.register_personal_data` and classified C3; staff views call `log_access`.
- Daily caps per pupil and per teacher are settings.
- `import-linter`: the AI layer cannot import scoring, assessment or billing; attainment cannot
  import the AI layer; early warning and class pulse cannot import the AI gateway.

## MCIT AI principles as release tests

`tests/test_mcit_ai_principles.py` and `tests/test_early_warning.py` fail the build if: a feature
has no named owner, purpose or human control; a prompt version is unregistered; a notice is
missing in Arabic or English; personal data is not in `never_sent`; early-warning inputs carry
anything about who the pupil is; the same signals give a different result for another pupil
(bias check). Compute is reported per school and class by `GET /api/v1/ai/classes/{id}/usage`
(calls and tokens per feature). The public register is `GET /api/v1/ai/features`; see
`docs/ai/AI_FEATURES.md`.

## Ports and what changes at later merges

B9 codes against ports with fakes until their owners merge:
`LessonSource` (B2), `TaskSource` (B3), `SignalSource` and `AnswerFeed` (B3 assignments,
check-ins). Since 21 Dec 2026 the API reads real lessons (`study_space.ports.B2Lessons`) and real
set tasks (`copilot.ports.B3Tasks`). The AI layer may not import B3 (it reaches the learning loop
and scoring), so `app.main` binds the task source with `copilot.ports.bind_tasks`; unbound (tests,
AI layer alone) it is `NoTasks`. `NoSignals` is still bound for early warning. At B2's merge the
copilot lesson plan maps onto B2's `LessonsService.create(..., draft=..., drafted_by="ai")`.

Screens (21 Dec 2026, `web/components/ai-pupil.tsx`): pupils see "Hints for this task" on an open
set task once the teacher turns the tutor on, and "Ask about this lesson" under a released lesson
when `GET /api/v1/ai/me/classes/{id}/features` says ask-this-lesson is allowed for them (it never
says why not; staff see the reasons). Teachers turn the tutor on per task, write their own hints
and list answers that must never be given away, from the class's assignments tab.

Not in this stream yet: reading handwriting in the tutor and class pulse (needs B3's
`HandwritingReader` and a vision model; the `handwriting_read` control is already in place),
and copilot and early-warning screens.

# Teacher-approved AI feedback (WS13, Phase 3)

Code: `backend/app/modules/feedback` (tables, rules, views) and
`backend/app/modules/ai_gateway/feedback_drafts.py` (the brief, the call and the checks).
Tables: migration `r0009`. Settings: `feedback.*`.

Singapore's Student Learning Space drafts short-answer feedback for the teacher to approve. Korea
made AI textbooks compulsory in 2025 and reversed it within months after teachers pushed back.
Rasikh takes Singapore's shape and Korea's warning: **AI drafts, the teacher releases, and AI is
always optional.**

## The loop

1. A teacher sets a writing task for a class: title, instructions, 1 to 6 success criteria, the
   language (`ar` or `en`) and, optionally, the WS2 standard it practises.
2. A pupil sends a draft. Until the teacher starts on it, the pupil can replace the text.
3. The teacher reads the work. They can write feedback themselves at any time, or press "Draft
   with AI" on that one piece of work (when allowed, see below).
4. The teacher edits the draft, or ignores it, and releases feedback. Only released words reach
   the pupil or a parent, labelled "your teacher used an AI draft" when it started from one.
5. The pupil sends a new draft in response (up to 3 drafts per task).

## Rules kept by code (each has a test)

| Rule | Where |
|---|---|
| AI is off unless the authority sets `feedback.ai_permitted` and the school or class sets `feedback.ai_drafts_enabled` (which `requires` the permission). Both default off. | `settings.py`, `service.request_ai_draft` |
| A parent must say yes for that pupil before any of their writing is sent (`feedback.ai_needs_parent_consent`, authority level, default on). A parent can withdraw at any time; the latest decision counts. | `service.set_ai_consent`, `request_ai_draft` |
| Writing goes to a model outside Qatar only once the authority records it holds the PDPPL transfer permission (`feedback.ai_transfer_permitted`, default off). A model hosted in Qatar (`model_in_qatar`, deployment config) needs no such record. | `service._transfer_ok` |
| A teacher asks for each draft, one piece of work at a time. Nothing is drafted in bulk or in the background. | `service.request_ai_draft` |
| Pupils and parents see only released feedback, never a draft. | `service.pupil_view`, `parent_view` |
| No marks. No column holds a score, band or grade, a draft that gives one is refused, and attainment modules may not import `feedback` (import-linter, both directions). | `models.py`, `feedback_drafts.check_draft`, `pyproject.toml` |
| Strengths must quote the pupil's own words, or are dropped (as ADR 0002 asks of AI marks). | `feedback_drafts.check_draft` |
| The draft must be in the task's language. | `feedback_drafts.check_draft` |
| Writing that may disclose harm (English and Arabic word lists) is never sent to an AI and goes to the top of the teacher's list. | `feedback_drafts.mentions_harm`, `service.submit`, `class_queue` |
| Staff of another class or school get "not found"; pupils and parents only reach their own work. | `service._staff_submission` |
| Daily cap per class (`feedback.ai_drafts_per_class_per_day`, default 40, Doha day). | `service._used_today` |
| Releases are idempotent by client key; releasing again keeps the old text. | `service.release` |
| Erasing a pupil deletes their writing, feedback and AI log rows. | `service.erase_pupil` |

## Children's data

Pupils' writing is personal data about children, a special category under PDPPL (Law 13 of 2016).

- **Minimum sent.** The brief has six fields only: language, grade, subject, task instructions,
  success criteria, and the pupil's writing with emails, links and phone or ID numbers masked and
  cut to 6,000 characters. No names, usernames, ids, school, class, other pupils' work, marks or
  bands. The `FeedbackBrief` type has no field for them. `ai_payload_preview` shows a teacher or
  data protection lead exactly what would be sent.
- **No training.** Drafts go only through the Anthropic API (or the offline stub). Anthropic does
  not train models on API inputs or outputs by default under its commercial terms
  ([privacy centre](https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training),
  checked 7 Dec 2026); Rasikh must not
  opt in to any programme that changes this. Rasikh never trains or fine-tunes on pupils' work.
- **Logged.** Every request, refusals included, is a row in `feedback_ai_requests`: who asked,
  which submission, prompt version, model, outcome and reason, which kinds of data were sent, how
  many characters, how many items were masked, and tokens. The log never holds the text itself.
- **Prompt injection.** The pupil's words are escaped and wrapped in `<pupil_work>`; the system
  prompt tells the model to ignore instructions inside it, and the output checks apply whatever
  the model says.

## How we will know (Phase 3 learning gate)

"Teachers approve most AI drafts with light edits; no rise in screen time per lesson."
`class_summary` gives, per class and without naming pupils: AI requests by outcome, releases,
released unchanged, light edits (under 20% changed), heavy edits, teacher-only feedback, the
median share changed and the median hours from submission to feedback. If most drafts are heavily
edited, the prompt (versioned `feedback-draft-v3`) is not helping and should change or be
switched off.

## Open before a pilot with real pupils

- **Legal.** Chambers 2026: special-category data (children included) needs prior permission
  before it is processed outside Qatar. Built safe by default (Atif allowed under-13s on
  7 Dec 2026, "as safe as possible"): drafts are blocked until the authority records the
  transfer permission or a Qatar-hosted model is configured, and each pupil needs a parent's yes.
  Counsel should still confirm the permission route and the consent wording parents see.
- **Safeguarding words.** The Arabic list in `feedback_drafts._CRISIS_AR` was written by Rasikh,
  not a safeguarding lead; it needs review by an Arabic-speaking safeguarding professional.
- **Screens.** Teacher queue, draft editor, pupil and parent views and the summary are service
  methods only; the pages come with the school pages (WS3/WS5) and use `t()` strings.
- **Retention.** How long schools keep writing follows WS3's open retention setting.

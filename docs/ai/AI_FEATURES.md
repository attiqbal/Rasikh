# Rasikh AI feature register

Public list of every AI feature, its named owner, what it sends to a model and what it never
sends. The source of truth is `backend/app/modules/copilot/features.py`, served at
`GET /api/v1/ai/features`; tests fail if a feature lacks an owner, purpose, human control,
registered prompt version or a notice in both languages.

| Feature | Owner | Who uses it | Human control | Prompt |
|---|---|---|---|---|
| Task tutor (`task_tutor`) | Head of Learning Product | pupils at or above the minimum grade, where the teacher allows | teacher switches it on per class and task, writes fallback hints, reads every hint log | `task-hint-v1` |
| Ask this lesson (`ask_lesson`) | Head of Learning Product | pupils, where the teacher allows; staff preview | teacher allows per class, reads questions and answers | `lesson-cite-v1` |
| Teacher copilot (`copilot`) | Head of Teacher Product | teachers | nothing reaches a pupil or parent until the teacher edits and uses it | `copilot-v1` |
| Feedback drafts (`feedback_drafts`, WS13) | Head of Teacher Product | teachers | teacher asks per piece of work and releases the words | `feedback-draft-v1` |
| Study space (`study_space`) | Head of Learning Product | pupils at or above the minimum grade, in notebooks their teacher shared, where the teacher allows; class staff (study tools need the copilot's permission) | teacher builds and shares the notebook, picks guide or explain mode, allows AI for the class, edits and shares each study tool, reads pupils' questions | `study-v1` |

Never sent to a model by any feature: names, ids, school, class, marks, other pupils' work.
Early warning and class pulse use no AI. Pupil messages in the study space pass the fixed safety
screen (`ai_gateway/safety_screen.py`, `screen-v1`) before any model sees them.

Owners are roles; the school's record of processing names the person holding each role.

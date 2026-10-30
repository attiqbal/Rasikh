# Target architecture

Modular monolith: Next.js web, FastAPI API, PostgreSQL, Redis + worker. Each table is owned by one module; others use its service interface. Boundaries enforced by import-linter (`backend/pyproject.toml`).

| Module | Owns |
| --- | --- |
| identity | users, sessions, roles, consents |
| curriculum | skills, domains, prerequisites, spec_version |
| question_bank | questions, versions, reviews, provenance |
| assessment | forms, sessions, responses, timing |
| scoring | score reports, scoring methods (pure functions) |
| adaptive | practice recommendations, routing policies |
| learner_intelligence | skill evidence, mastery estimates, error tags |
| study_planner | plans, tasks |
| ai_gateway | tutor interactions, prompt versions, usage |
| billing | customers, subscriptions, entitlements, webhook events |
| admin_audit | audit events |

Full rationale, exam-engine design and edge cases: see the build plan (link in PRD.md).

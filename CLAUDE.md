# Rasikh (راسخ): rules for Claude

Read `docs/architecture/ADR/0003-rasikh.md`, `docs/product/MVP_SCOPE.md` and `docs/architecture/TARGET_ARCHITECTURE.md` before changing structure.

## Purpose (read first)
Rasikh exists to make learning and teaching more effective. Inspection evidence, national figures and policy settings are by-products, and each earns its place only if it helps pupils learn. The seven principles are in ADR 0003. Every PR description answers: Who learns better because of this? How will we know? What does it cost pupils and teachers in time?

## Rasikh rules
- Standalone product: no upstream remote; code inherited from Examutor is ours to change.
- Every policy choice is a registered setting (`app/modules/policy`) with a safe default; never an `if` on a school name. Leaderboards, pupil rankings and the invariants below are never settings.
- Practice signals are never reported evidence; national figures come only from locked, supervised check-ins, and only aggregates leave a school. Wellbeing answers never leave the school.
- School-owned rows carry `organisation_id`; read them through `tenancy.query.scoped()`.
- Migrations: `r` series on the `rasikh` branch, numbers reserved in `docs/architecture/RASIKH_MIGRATIONS.md`, one head only.
- Web: interface strings in `web/messages/*.json` via `t()`; logical `start`/`end` classes, never `left`/`right` (`npm run lint:i18n`).
- Placeholder partner data is labelled and never feeds reported evidence (`standards.provenance`).

## Invariants (never break; each needs a test)
1. Answer keys, timers, routing, scores and entitlements are decided server-side by deterministic code. An LLM never decides them. One scoped exception (ADR 0002): a written-answer mark is a labelled practice mark, where an AI judges rubric points and must quote the learner's words, and code adds the points; it never gates anything.
2. `app/modules/ai_gateway` must not import scoring, assessment or billing (enforced by import-linter).
3. Every scoring, routing, mastery and prompt method is versioned and stored on its results.
4. Published questions are immutable; edits create a new version.
5. Server time is the only exam clock.
6. State-changing endpoints are idempotent.
7. Authorise by resource ownership on every request.
8. No secrets or unnecessary personal data in logs, prompts or the repo.
9. No official-SAT-score claims; no copied College Board content.

## Do not without explicit human approval
Deploy to production, change DNS, rotate credentials, migrate production data, change billing.

## Commands
Backend (from `backend/`): `uv run ruff check . && uv run mypy && uv run lint-imports && uv run pytest`
Web (from `web/`): `npm run typecheck && npm run lint:i18n && npm test && npm run build`

## Style
Small reviewable PRs. Each module owns its tables; other modules go through its service interface.

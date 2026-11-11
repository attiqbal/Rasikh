# Examutor SAT: rules for Claude

Read `docs/product/MVP_SCOPE.md` and `docs/architecture/TARGET_ARCHITECTURE.md` before changing structure.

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
Web (from `web/`): `npm run typecheck && npm test && npm run build`

## Style
Small reviewable PRs. Each module owns its tables; other modules go through its service interface.

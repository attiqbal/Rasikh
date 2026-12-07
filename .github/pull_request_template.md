## What changes

## The three questions (ADR 0003)
- **Who learns better because of this?**
- **How will we know?**
- **What does it cost pupils and teachers in time?**

## Checks
- [ ] Backend: `uv run ruff check . && uv run mypy && uv run lint-imports && uv run pytest`
- [ ] Web: `npm run typecheck && npm run lint:i18n && npm test && npm run build`
- [ ] New policy choices are registered settings with safe defaults, not hard-coded
- [ ] Migrations use the reserved `r` number (docs/architecture/RASIKH_MIGRATIONS.md)

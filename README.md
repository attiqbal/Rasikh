# Rasikh (راسخ)

A learning product for private-school pupils and teachers in Qatar, Arabic first: check, plan,
practise, feedback, re-check, with school and national views built from what that loop produces.
Its purpose and rules are in [ADR 0003](docs/architecture/ADR/0003-rasikh.md).

Rasikh started from Examutor's code (AI-assisted exam preparation; not affiliated with or endorsed
by the College Board) and is now a standalone product. Exam preparation is still here, one link away
from the school site. The old name stays only in the legal documents, `EXAMUTOR_*` settings, storage
keys, server paths and the examutor.com addresses.

## Layout
- `backend/` FastAPI modular monolith (`app/modules/*`, one owner per table)
- `web/` Next.js (TypeScript)
- `docs/` product, architecture, assessment, AI, security, operations

## Run in GitHub Codespaces
Create a codespace from the **Code** button and wait; setup runs and the app opens on port 3000 by itself.
`scripts/doctor.sh` checks the whole setup and names any failing step.
Details, timings and prebuilds: [docs/CODESPACES.md](docs/CODESPACES.md).

## Run locally
```
docker compose up -d
bash .devcontainer/install.sh && bash .devcontainer/setup-db.sh
scripts/dev.sh
```

## Checks (same as CI)
```
cd backend && uv run ruff check . && uv run mypy && uv run lint-imports && uv run pytest
cd web && npm run typecheck && npm run lint:i18n && npm test && npm run build
```

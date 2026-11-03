# Examutor SAT

AI-assisted Digital SAT preparation. Not affiliated with or endorsed by the College Board.

## Layout
- `backend/` FastAPI modular monolith (`app/modules/*`, one owner per table)
- `web/` Next.js (TypeScript)
- `docs/` product, architecture, assessment, AI, security, operations

## Run in GitHub Codespaces
Create a codespace from the **Code** button and wait; setup runs and the app opens on port 3000 by itself.
Details: [docs/CODESPACES.md](docs/CODESPACES.md).

## Run locally
```
docker compose up -d
cd backend && uv sync && uv run uvicorn app.main:app --reload
cd web && npm install && npm run dev
```

## Checks (same as CI)
```
cd backend && uv run ruff check . && uv run mypy && uv run lint-imports && uv run pytest
cd web && npm run typecheck && npm run build
```

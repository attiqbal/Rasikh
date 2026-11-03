# Run Examutor in GitHub Codespaces

Everything (Python 3.12 + uv, Node 22, PostgreSQL 16, Redis 7, Chromium for the browser checks)
is set up by `.devcontainer/`. No secrets are needed: the database uses the same throwaway
`examutor/examutor` login as CI and `docker-compose.yml`.

## Launch

1. On GitHub, open the repo, then **Code > Codespaces > Create codespace on main**
   (or on any branch). The default 2-core machine is enough.
2. Wait for the first build (about 5 minutes). It runs `.devcontainer/setup.sh`, which installs
   the backend and web dependencies, installs Chromium, migrates the database and seeds a test
   account with 80 sample questions. It is safe to re-run: `bash .devcontainer/setup.sh`.
3. In the terminal run:

   ```
   scripts/dev.sh
   ```

   This starts the API on port 8000 and the web app on port 3000. The **Web app** port opens in
   your browser; if it does not, open the **Ports** tab and click the globe icon next to 3000.
   Ctrl+C stops both.
4. Sign in with `e2e@example.com` / `correct horse battery staple 42` (local test data only).

Ports stay private to your GitHub account unless you change their visibility in the Ports tab.

## What `scripts/dev.sh` turns on

For this private dev database only, it serves draft questions, turns on the AI tutor (offline
stub provider, no API key) and opens study plans. It also tells the API to accept requests from
the codespace's forwarded address. Override any of these by exporting the variable first, for
example `EXAMUTOR_AI_TUTOR_ACCESS=off scripts/dev.sh`. Never copy these settings to a real
environment.

## Checks (same as CI)

```
cd backend && uv run ruff check . && uv run mypy && uv run lint-imports && uv run pytest
cd web && npm run typecheck && npm run build
```

Browser checks: with `scripts/dev.sh` running, open a second terminal and run
`cd web && npm run e2e`. They reuse the running app and the test account setup seeded.

## Useful bits

- Database shell: `psql postgresql://examutor:examutor@localhost:5432/examutor`, or the
  **SQLTools** panel (connection "Examutor (dev)" is preconfigured).
- Start over with a clean database:
  `psql postgresql://examutor:examutor@localhost:5432/examutor -c "drop schema public cascade; create schema public"`,
  then `bash .devcontainer/setup.sh`.
- Secrets (later, for example a real email or AI provider key): add them as
  [Codespaces secrets](https://github.com/settings/codespaces) with the `EXAMUTOR_` prefix.
  Never put them in a file in the repo; `.env.example` lists the names only.
- Faster start: a repo admin can turn on a Codespaces prebuild for `main` under
  **Settings > Codespaces**, so new codespaces skip the install step.
- Local VS Code works too: **Dev Containers: Reopen in Container** uses the same setup.

# Run Examutor in GitHub Codespaces

Everything (Python 3.12 + uv, Node 22, PostgreSQL 16, Redis 7, Chromium for the browser checks)
is set up by `.devcontainer/`. No secrets are needed: the database uses the same throwaway
`examutor/examutor` login as CI and `docker-compose.yml`.

## Launch

1. On GitHub, open the repo, then **Code > Codespaces > Create codespace on main**. The default
   2-core machine is enough.
2. Wait. The first build takes about 5 to 8 minutes, and the screen shows the creation log until
   setup has finished (that is expected; the editor opens when everything is installed). Setup
   (`.devcontainer/setup.sh`) installs the backend and web dependencies and Chromium, migrates
   the database and seeds a test account with 80 sample questions.
3. The app starts by itself in a terminal named **app** (`scripts/dev.sh`), and the web app opens
   in a new browser tab. If the tab does not open (pop-up blocked), open the **Ports** tab and
   click the globe icon on **Examutor web app** (port 3000).
4. Sign in with `e2e@example.com` / `correct horse battery staple 42` (local test data only).

Only port 3000 is shown. The API (8000), Postgres (5432) and Redis (6379) run inside the
codespace and are not forwarded: the web app reaches the API through its own address. Forwarded
ports stay private to your GitHub account unless you change that in the Ports tab.

To restart the app: press Ctrl+C in the **app** terminal, then run `scripts/dev.sh`.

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

Browser checks: with the app running, open a second terminal and run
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

## Troubleshooting

- **No `.devcontainer` folder, empty Ports tab:** the codespace was created from an older copy of
  the repo. Delete it at [github.com/codespaces](https://github.com/codespaces) and create a new
  one, or run `git pull` and then **F1 > Codespaces: Rebuild Container**.
- **"Running in recovery mode":** the container failed to build. Press F1, run
  **Codespaces: View Creation Log**, and look at the last lines. Then **F1 > Codespaces: Full
  Rebuild Container**. If it fails again, send the log to the team.
- **Setup stopped half way** (for example a network hiccup during `npm ci`): run
  `bash .devcontainer/setup.sh` in a terminal, then `scripts/dev.sh`.
- **VS Code asks to select a Python interpreter:** choose `backend/.venv/bin/python`. It exists
  once setup has finished.
- **Page shows "Something went wrong" or sign-in fails:** check the **app** terminal for an error;
  if the app is not running there, start it with `scripts/dev.sh`.


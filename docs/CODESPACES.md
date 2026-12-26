# Run Examutor in GitHub Codespaces

No secrets and no manual steps: create the codespace, wait, and the web app opens by itself.
The database uses the same throwaway `examutor/examutor` login as CI and `docker-compose.yml`.

## Launch

1. On GitHub, open the repo, then **Code > Codespaces > Create codespace on main**. The default
   2-core machine is enough (4-core is faster, see below).
2. Wait. The editor opens once the packages are installed. A terminal then shows the database
   being prepared and the app starting, and ends with a health check that prints
   **OK: Examutor is running at https://...-3000.app.github.dev**.
3. The web app opens in a new browser tab. If it does not (pop-up blocked), open the **Ports**
   tab and click the globe icon on **Examutor web app** (port 3000).
4. Sign in with `e2e@example.com` / `correct horse battery staple 42` (local test data only).

Only port 3000 is forwarded. The API (8000), Postgres (5432) and Redis (6379) stay inside the
codespace; the web app reaches the API through its own address (`/api/v1`). Forwarded ports are
private to your GitHub account unless you change that in the Ports tab.

## How long it takes

Measured from a cold start on 2 CPUs / 8 GB (the default machine), with no caches:

| Step | Time | Where |
| --- | --- | --- |
| Download the base image | about 40 s | Codespaces |
| Build the image: Node, uv, every backend package, psql, Chromium | about 2 to 4 min | `.devcontainer/Dockerfile` |
| Web packages (`npm ci`) | about 20 s | `.devcontainer/install.sh` |
| Migrations, test account, full question bank (2,861 questions) | about 16 s | `.devcontainer/setup-db.sh` |
| Start API and web app, compile the main pages, health check | about 26 s | `scripts/dev.sh` |

So a first codespace takes about 4 to 6 minutes. With a **prebuild** (below) the first three
rows are done ahead of time and a new codespace is ready in about a minute.

### Turn on prebuilds (one time, repo admin)

1. Repo **Settings > Codespaces > Set up prebuild**.
2. Branch: `main`. Configuration: `.devcontainer/devcontainer.json`.
3. Prebuild triggers: **On configuration change** (rebuilds only when the dev container or the
   lock files change, which keeps Actions minutes low).
4. Region: the one closest to you. Save.

The first prebuild takes about 5 minutes (watch it under **Actions**). Every codespace created
after that starts from it.

### Machine size

2-core / 8 GB runs everything, including the browser checks. A 4-core machine compiles pages and
runs the backend tests (about 4 minutes on 2 cores) roughly twice as fast, and uses your
Codespaces hours twice as fast. Pick it under **Code > Codespaces > ... > New with options**.

## Everyday commands

| Command | What it does |
| --- | --- |
| `scripts/dev.sh` | Start the API and web app if they are not running, wait until they answer, run the health check, show live logs. Ctrl+C closes the log view; the app keeps running. |
| `scripts/dev.sh restart` | Stop and start again. |
| `scripts/dev.sh stop` | Stop both. |
| `scripts/doctor.sh` | Health check. Prints **OK**, or the exact step that failed and what to do. |

Logs: `/tmp/examutor-dev/api.log` and `/tmp/examutor-dev/web.log`.

## What `scripts/dev.sh` turns on

For this private dev database only, it serves draft questions, turns on the tutor (the built-in
tutor, no AI and no API key; set `EXAMUTOR_AI_PROVIDER=anthropic` and `EXAMUTOR_AI_API_KEY` to try
the AI) and opens study plans. It also tells the API to accept requests from
the codespace's forwarded address (the address pattern is honoured only in development). Override
any of these by exporting the variable first, for example
`EXAMUTOR_AI_TUTOR_ACCESS=off scripts/dev.sh restart`. Never copy these settings to a real
environment.

## Checks (same as CI)

```
cd backend && uv run ruff check . && uv run mypy && uv run lint-imports && uv run pytest
cd web && npm run typecheck && npm run build
```

Browser checks: with the app running, open a second terminal and run `cd web && npm run e2e`.
They reuse the running app and the test account. Chromium is already in the image.

The school journeys (`web/e2e/school.spec.ts`: a teacher, a leader, a parent and pupils) need
the demo school. Make it once with
`cd backend && uv run python -m app.modules.standards.importer --all && uv run python -m scripts.seed_demo_school`;
without it those tests skip. It is invented data, and the script refuses any database that is
not a development one.

## How the setup is built

| File | Runs | Does |
| --- | --- | --- |
| `.devcontainer/Dockerfile` | image build (cached; prebuilds) | Python 3.12, uv, Node 22, psql, Chromium, and every backend package in `/opt/venv`, so VS Code finds the Python interpreter as soon as it opens. |
| `.devcontainer/install.sh` | `updateContentCommand` (prebuilds) | `npm ci`; re-checks the backend packages against `uv.lock`. |
| `.devcontainer/setup-db.sh` | `postCreateCommand` | Waits for Postgres, migrates, seeds the test account, imports every question in `content/sat/items`. |
| `scripts/dev.sh` | `postAttachCommand` | Starts the app and runs `scripts/doctor.sh`. |

Every step can be re-run by hand and is safe to repeat. Optional downloads (Chromium, psql) only
warn if they fail, so a network hiccup cannot leave the codespace in recovery mode.

## Useful bits

- Database shell: `psql postgresql://examutor:examutor@localhost:5432/examutor`, or the
  **SQLTools** panel (connection "Examutor (dev)" is preconfigured).
- Start over with a clean database:
  `psql postgresql://examutor:examutor@localhost:5432/examutor -c "drop schema public cascade; create schema public"`,
  then `bash .devcontainer/setup-db.sh` and `scripts/dev.sh restart`.
- Secrets (later, for example a real email or AI provider key): add them as
  [Codespaces secrets](https://github.com/settings/codespaces) with the `EXAMUTOR_` prefix.
  Never put them in a file in the repo; `.env.example` lists the names only.
- Local VS Code works too: **Dev Containers: Reopen in Container** uses the same setup.

## Troubleshooting

Run `scripts/doctor.sh` first; it names the failing step and the fix.

- **"Running in recovery mode" / the editor asks for a Python interpreter and nothing starts:**
  the image did not build. Press F1, run **Codespaces: View Creation Log**, and send the last 30
  lines to the team. Then **F1 > Codespaces: Full Rebuild Container**.
- **No `.devcontainer` folder or an old setup:** the codespace was created from an older copy of
  the repo. Delete it at [github.com/codespaces](https://github.com/codespaces) and create a new
  one on `main`.
- **HTTP 502 although `scripts/doctor.sh` says OK:** the port forwarding is stuck. In the
  **Ports** tab right-click port 3000 > **Stop Forwarding Port**, then **Forward a Port** > `3000`
  and click the globe icon. Also delete any older codespace at
  [github.com/codespaces](https://github.com/codespaces) so you do not open its address by mistake.
- **The browser tab shows an error or keeps loading:** wait for the terminal to print
  **OK: Examutor is running** and refresh. If it never does, run `scripts/dev.sh restart`.
- **Setup stopped half way** (for example a network hiccup): run
  `bash .devcontainer/install.sh && bash .devcontainer/setup-db.sh && scripts/dev.sh restart`.

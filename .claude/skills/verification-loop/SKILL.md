---
name: verification-loop
description: Run Examutor's verification gates (backend ruff, mypy, import-linter, pytest; web typecheck, tests, build), a secrets and invariants check, and a diff review, then produce a PASS/FAIL report. Use after finishing a feature or refactor, before opening a PR, or when quality gates must pass.
license: MIT
metadata:
  origin: ECC
---

> Adapted from [ECC](https://github.com/affaan-m/ECC/tree/b38be6a7f6350964d59328b52f0624e1d1d552d1/skills/verification-loop) (MIT, Copyright (c) 2026 Affaan Mustafa). The phases are ECC's; the commands are Examutor's own from `CLAUDE.md`.

# Verification Loop

## When to Use

- After completing a feature or significant change
- Before creating a PR
- After a refactor
- When CI is red and you need to reproduce it locally

Run only the side (backend, web or both) that the change touches, but always run that side's full gate. If a phase fails, stop, fix, and rerun from that phase.

## Phase 1: Backend gate (from `backend/`)

```bash
set -o pipefail
uv run ruff check . 2>&1 | sed -n '1,40p'
uv run mypy 2>&1 | sed -n '1,40p'
uv run lint-imports 2>&1 | sed -n '1,40p'   # enforces ai_gateway import boundaries (invariant 2)
uv run pytest -q 2>&1 | tail -30
```

## Phase 2: Web gate (from `web/`)

```bash
set -o pipefail
npm run typecheck 2>&1 | sed -n '1,40p'
npm test 2>&1 | tail -30
npm run build 2>&1 | tail -30
```

Playwright checks (`npm run e2e`) need the seeded API and a built web app; run them when the change touches a user flow, and say so in the report if they were not run.

## Phase 3: Secrets and personal data

```bash
git diff origin/main...HEAD | grep -nE '(sk-[A-Za-z0-9]{10,}|api[_-]?key\s*[:=]|password\s*[:=]|BEGIN [A-Z ]*PRIVATE KEY)' | head -20
```

Any hit in added lines is a FAIL until it is shown to be a placeholder. Real keys belong only in `deploy/.env` on the server (invariant 8). Also check that new log lines and AI prompts carry no names, emails or other personal data.

## Phase 4: Invariants check

For each changed area, confirm the CLAUDE.md invariant still holds and has a test:

- Answer keys, timers, routing, scores and entitlements are decided by deterministic server code, never an LLM (1)
- Scoring, routing, mastery and prompt methods carry a version stored on their results (3)
- Published questions are not edited in place (4); server time is the exam clock (5)
- State-changing endpoints are idempotent (6) and check resource ownership (7)
- No official-SAT-score claims or copied College Board content (9)

## Phase 5: Diff review

```bash
git status --short
git diff --stat origin/main...HEAD
```

Read every changed file for unintended changes, missing error handling, and edge cases. Keep the PR small and reviewable.

## Target Acceptance

When the outcome needs the deployed server, report it separately from local checks. Passing local checks, review or merge does not prove the server works. Do not deploy, change DNS, rotate credentials, migrate production data or change billing without Atif's explicit approval; mark the target check NOT PERFORMED and name who needs to run it.

## Output Format

```
VERIFICATION REPORT
==================

Backend:   [PASS/FAIL/NOT RUN] ruff, mypy, lint-imports, pytest (X passed)
Web:       [PASS/FAIL/NOT RUN] typecheck, test, build
E2E:       [PASS/FAIL/NOT RUN]
Secrets:   [PASS/FAIL] (X findings)
Invariants:[PASS/FAIL] (which ones were touched, which tests cover them)
Diff:      [X files changed]

Overall:   [READY/NOT READY] for PR
Target:    [VERIFIED/FAILED/NOT PERFORMED/NOT APPLICABLE]

Issues to Fix:
1. ...
```

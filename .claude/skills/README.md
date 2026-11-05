# Project skills

These are Claude Code skills for working on Examutor. Claude loads a skill when a task matches its description. All 23 come from the open-source [ECC](https://github.com/affaan-m/ECC) collection.

## Source and licence

- Source: https://github.com/affaan-m/ECC, commit `b38be6a7f6350964d59328b52f0624e1d1d552d1` (2026-10-29).
- Licence: MIT, Copyright (c) 2026 Affaan Mustafa. The full notice is in [LICENSE-ECC](LICENSE-ECC). `react-performance` also carries Vercel's MIT attribution, and `postgres-patterns` credits Supabase (MIT).
- Every adopted `SKILL.md` starts with a note naming its upstream path.

## How they were adopted

- Every file was read in full before adoption. Only `SKILL.md` text was taken: no hooks, install scripts, agents, commands, MCP configs or settings, and nothing from ECC was run.
- Sections for other stacks (Prisma, Drizzle, Django, Go, Supabase RLS, Solana, Web3) and links to ECC skills we did not take were removed.
- Each skill has short "Examutor notes" at the top that tie it to this repo: sync SQLAlchemy, Alembic, `uv`, the `web/` scripts, phone-first Playwright, and the CLAUDE.md invariants. The repo's `CLAUDE.md` wins wherever a skill disagrees.
- Advice that conflicted with project rules was removed or changed, for example quarantining flaky tests, an LLM "fixing" parsed answer keys, `create_all` at startup, and a hardcoded model price table.
- `security-review` was renamed `app-security-review` so it does not hide Claude Code's built-in `/security-review`.
- `verification-loop` was rewritten around the commands in `CLAUDE.md`.

## Taken (23)

| Area | Skill | Why |
|---|---|---|
| Backend | `fastapi-patterns`, `python-patterns`, `python-testing` | FastAPI + Python 3.12 backend with pytest |
| Backend | `postgres-patterns`, `database-migrations` | Postgres + Alembic schema work |
| Backend | `api-design`, `error-handling` | Consistent endpoints and error shapes |
| Web | `react-patterns`, `react-performance`, `typescript-patterns` | Next.js 15 / React 19 / TypeScript web app |
| Web | `frontend-a11y`, `accessibility` | WCAG 2.2 AA; teen learners on phones |
| Web | `e2e-testing`, `browser-qa`, `click-path-audit` | Playwright checks and "button does nothing" bugs in mock and practice flows |
| Web | `seo` | Public course and pricing pages |
| Quality | `verification-loop`, `app-security-review`, `production-audit` | Pre-PR gates, security checklist (minors' data), launch readiness |
| Quality | `architecture-decision-records` | ADRs in `docs/architecture/ADR/` |
| AI | `cost-aware-llm-pipeline`, `prompt-caching-strategy` | Tutor cost control inside `ai_gateway` |
| Content | `regex-vs-llm-structured-text` | Parsing question-bank imports, with LLM limited to flagging |

## Skipped, and why

| Skill(s) | Reason |
|---|---|
| `tdd-workflow` | Runs ECC's own Node scripts from `~/.claude`; `python-testing` and `verification-loop` cover TDD here |
| `security-scan` | Needs the `ecc-agentshield` npm package installed and run |
| `deployment-patterns`, `docker-patterns`, `kubernetes-patterns`, `canary-watch` | Aimed at Kubernetes, Vercel or Railway, or write to `~/.claude` and suggest hooks; Examutor is one VPS with its own runbook in `docs/operations/DEPLOYMENT.md` |
| `ai-regression-testing` | Built around Vitest and Supabase sandbox mode, which Examutor does not use |
| `agent-security-hardening` | For agent frameworks with tool and file access; the tutor has none |
| `manim-video` | The video series already has its own approved engine and template |
| `redis-patterns`, `backend-patterns`, `frontend-patterns`, `coding-standards` | Redis is only used for rate limits; the others overlap the skills taken or target Node/Express |
| `react-testing`, `nextjs-turbopack` | React Testing Library/Vitest are not used; Turbopack guidance targets Next 16 |
| Hook-based and harness skills (`continuous-learning*`, `gateguard`, `delivery-gate`, `safety-guard`, `hookify-rules`, `configure-ecc`, `config-gc`, `ck`, `agentic-os`, `autonomous-*`, `orch-*`, `council*`, `dmux-workflows`, and similar) | Install hooks, change Claude settings, or run ECC tooling |
| Everything else (other languages and frameworks, healthcare, finance, logistics, crypto, social media, homelab, scientific databases, and so on) | Not relevant to Examutor |

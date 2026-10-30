# ADR 0001: Fresh build as a modular monolith

Status: accepted 2026-10-30 (owner decision).
Context: handover proposed auditing MockTestRoom (IELTS-Simulator); owner chose to start fresh.
Decision: new repo, Next.js + FastAPI + Postgres + Redis, no microservices.
Consequences: IELTS-Simulator is untouched and not reused; mature libraries are used for auth, payments and ORM rather than custom builds.

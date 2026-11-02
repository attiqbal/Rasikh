"""Helpers for writing lesson JSON files in content/sat/lessons.

The lesson files are the source of truth; these modules only make the drafts easier to write
and re-generate. Run from the repo root: python3 scripts/lessons/build.py
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "content" / "sat" / "lessons"
DECL = ("Original text written for Examutor. Not copied or closely paraphrased from any College "
        "Board material or any other publisher's text.")


def T(title: str, body: str) -> dict:
    return {"type": "text", "title": title, "body": body}


def W(title: str, problem: str, steps: list[str], answer: str) -> dict:
    return {"type": "worked_example", "title": title, "problem": problem, "steps": steps,
            "answer": answer}


def K(title: str, items: list[str]) -> dict:
    return {"type": "key_points", "title": title, "items": items}


def C(title: str = "Try one yourself",
      prompt: str = "Here is a real practice question on this skill. Take your time.") -> dict:
    return {"type": "checkpoint", "title": title, "prompt": prompt}


C2 = {"type": "checkpoint", "title": "One more", "prompt": "Another practice question on the same skill."}


def lesson(skill_id: str, title: str, summary: str, minutes: int, blocks: list[dict]) -> dict:
    return {
        "lesson_id": f"LESSON-{skill_id}",
        "version": 1,
        "status": "draft",
        "skill_id": skill_id,
        "title": title,
        "summary": summary,
        "minutes": minutes,
        "provenance": "original_ai_assisted",
        "author": "Claude (AI-assisted draft)",
        "copyright_declaration": DECL,
        "blocks": blocks,
    }


def write(lessons: list[dict]) -> list[Path]:
    paths = []
    for les in lessons:
        p = OUT / f"{les['skill_id']}.json"
        if p.exists() and json.loads(p.read_text()).get("provenance") != les["provenance"]:
            raise SystemExit(f"{p} exists and was not written by this script")
        p.write_text(json.dumps(les, indent=2, ensure_ascii=False) + "\n")
        paths.append(p)
    return paths

"""Build content/sat/exercises/video-exercises.json: the practice set that goes with each video.

A study plan schedules a video and then its exercise set. The set is a rule, not a fixed list of
questions: the server draws items for the skill (and the trap focus, for trap videos) with the
normal practice engine, so approved-only gating, marking and mastery all stay as they are.
Run from the repo root: python3 scripts/bank/make_video_exercises.py
(first build from the video table), or with --refresh to recompute pool_size from the current bank.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TABLE = Path("/mnt/project-files/video/series/VIDEO_PROMPTS_ALL.md")
OUT = ROOT / "content/sat/exercises/video-exercises.json"

# kind -> (what the set is for, number of questions, difficulty band)
KINDS = {
    "concept": ("Check you understood the idea", 5, [1, 3]),
    "worked": ("Practise the method from the worked examples", 8, [2, 4]),
    "traps": ("Practise spotting the traps", 6, [2, 5]),
}


def pool(approved_only: bool = False) -> dict[str, list[dict]]:
    by_skill: dict[str, list[dict]] = defaultdict(list)
    for path in sorted((ROOT / "content/sat/items").glob("*.json")):
        for it in json.loads(path.read_text())["items"]:
            if it["status"] == "approved" or (not approved_only and it["status"] != "retired"):
                by_skill[it["skill_id"]].append(it)
    return by_skill


def refresh() -> None:
    """Recompute pool_size (and the dependent flags) of every set in the committed file from the current bank.

    pool_size is the number of approved items a student can be served in the set's difficulty band. Run this after the
    bank or its approvals change: backend/tests/test_video_exercises.py fails while the file is stale (audit S6-12).
    """
    data = json.loads(OUT.read_text())
    items = pool(approved_only=True)
    for entry in data["exercises"]:
        ex = entry.get("exercise")
        if not ex:
            continue
        pool_items = items[entry["skill_id"]]
        band = [i for i in pool_items if ex["difficulty_min"] <= i["difficulty_initial"] <= ex["difficulty_max"]]
        ex["pool_size"] = len(band)
        if entry["kind"] == "traps":
            codes = Counter(c for i in pool_items for c in (i.get("distractor_traps") or {}).values())
            ex["trap_codes_in_pool"] = sorted(codes)
        ex.pop("needs_more_items", None)
        if len(band) < ex["questions"] * 2:
            ex["needs_more_items"] = True  # fewer than 2 sets of fresh questions
    OUT.write_text(json.dumps(data, indent=1) + "\n")
    print(f"refreshed {sum(1 for e in data['exercises'] if e.get('exercise'))} sets")  # noqa: T201


def main() -> None:
    rows = re.findall(r"^\| (\d+) \| ([A-Za-z0-9_-]+) \|", TABLE.read_text(), re.M)
    assert len(rows) == 102, len(rows)
    items = pool()
    out = []
    for num, label in rows:
        m = re.match(r"(?P<skill>[A-Z]+-[A-Z]+-\d\d)_(?P<kind>concept|worked|traps)-(?P<n>\d\d)", label)
        if not m:
            out.append({"video": label, "order": int(num), "exercise": None,
                        "note": "Orientation video: no question set."})
            continue
        skill, kind = m["skill"], m["kind"]
        purpose, count, (lo, hi) = KINDS[kind]
        pool_items = items[skill]
        band = [i for i in pool_items if lo <= i["difficulty_initial"] <= hi]
        entry = {
            "video": label, "order": int(num), "skill_id": skill, "kind": kind,
            "exercise": {
                "id": f"EXSET-{label}", "purpose": purpose, "questions": count,
                "difficulty_min": lo, "difficulty_max": hi,
                "mode": "untimed_with_hints" if kind != "traps" else "untimed_trap_focus",
                "pool_size": len(band),
            },
        }
        if kind == "traps":
            codes = Counter(c for i in pool_items for c in (i.get("distractor_traps") or {}).values())
            entry["exercise"]["trap_codes_in_pool"] = sorted(codes)
        if len(band) < count * 2:
            entry["exercise"]["needs_more_items"] = True  # fewer than 2 sets of fresh questions
        out.append(entry)
    OUT.write_text(json.dumps({
        "version": 1,
        "rule": ("Draw `questions` approved items for skill_id within the difficulty band, not seen "
                 "in the last 14 days; for a traps set prefer items whose distractors carry trap codes "
                 "the student has fallen for. Marking and mastery use the normal practice engine."),
        "exercises": out}, indent=1) + "\n")
    print(f"wrote {len(out)} entries")  # noqa: T201


if __name__ == "__main__":
    import sys

    refresh() if "--refresh" in sys.argv else main()

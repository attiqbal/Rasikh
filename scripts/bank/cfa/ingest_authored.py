"""Validate Claude-authored Level I items and write content/cfa-l1/items/authored-001.json.

Run from backend/:  uv run python ../scripts/bank/cfa/ingest_authored.py AUTHOR_OUT_DIR
Ids are assigned here (CFA1-<topic>-A<sha1(stem)[:8]>); status is `draft` until the blind solves agree.
Items that break a rule are listed and left out, never silently fixed.
"""

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import approvals  # noqa: E402

BATCH = sys.argv[2] if len(sys.argv) > 2 else "001"
OUT = ROOT / "content" / "cfa-l1" / "items" / f"authored-{BATCH}.json"
SKILLS = {s["skill_id"]: s for s in json.loads(
    (ROOT / "content/cfa-l1/blueprint/skills.json").read_text())["skills"]}
BANNED = re.compile(r"\b(all of the above|none of the above|cannot be determined|which of the following is not|except)\b", re.I)
PROVIDERS = re.compile(r"\b(schweser|kaplan|wiley|analystprep|bionic turtle|mark meldrum)\b", re.I)


def problems(it: dict, topic: str) -> list[str]:
    out = []
    sk = SKILLS.get(it.get("skill_id", ""))
    if sk is None or sk["section"] != topic:
        out.append("skill_id not in topic")
    opts = it.get("options", [])
    if len(opts) != 3 or [o[:2] for o in opts] != ["A)", "B)", "C)"]:
        out.append("options must be A) B) C)")
    elif len({o[3:].strip().lower() for o in opts}) != 3:
        out.append("duplicate options")
    key = it.get("correct_answer")
    if key not in ("A", "B", "C"):
        out.append("bad key")
    else:
        wrong = {"A", "B", "C"} - {key}
        if set(it.get("distractors", {})) != wrong or not all(len(str(v)) > 5 for v in it["distractors"].values()):
            out.append("distractors must name each wrong letter")
    if not (20 <= len(it.get("stem", "")) <= 900):
        out.append("stem length")
    if not it.get("explanation") or len(it["explanation"]) < 30:
        out.append("explanation missing")
    if it.get("difficulty_initial") not in (2, 3, 4, 5):
        out.append("difficulty")
    text = json.dumps(it)
    if BANNED.search(it.get("stem", "") + " ".join(opts)) or PROVIDERS.search(text):
        out.append("banned phrase")
    return out


def dropped() -> set[str]:
    """Items removed after the blind solves (a solver disagreed or flagged the item as ambiguous)."""
    rv = ROOT / "content" / "cfa-l1" / "review" / f"SOLVES_authored-{BATCH}.json"
    return set(json.loads(rv.read_text()).get("dropped_after_review", [])) if rv.exists() else set()


def main(src: Path) -> None:
    items, rejected, seen = [], [], set()
    for path in sorted(src.glob("*.json")):
        topic = path.stem
        for n, it in enumerate(json.loads(path.read_text())["items"], start=1):
            errs = problems(it, topic)
            stem_key = re.sub(r"\W+", " ", it.get("stem", "").lower())
            if stem_key in seen:
                errs.append("duplicate stem")
            if errs:
                rejected.append((topic, n, errs))
                continue
            seen.add(stem_key)
            sk = SKILLS[it["skill_id"]]
            qid = f"CFA1-{topic}-A{hashlib.sha1(it['stem'].encode()).hexdigest()[:8]}"
            if qid in dropped():
                continue
            items.append({
                "question_id": qid, "version": 1, "status": "draft", "section": topic,
                "domain": sk["domain"], "skill_id": it["skill_id"],
                "difficulty_initial": it["difficulty_initial"], "answer_type": "multiple_choice",
                "stem": it["stem"], "options": it["options"], "correct_answer": it["correct_answer"],
                "explanation": it["explanation"], "distractors": it["distractors"],
                "generator": "claude-authored-v1",
                "provenance": "Written by a Claude model from a brief; own scenarios; checked by code and blind solves",
                "copyright_declaration": "Original to Examutor. No CFA Institute or prep-provider text.",
                "author": "claude-authored"})
    approvals.stamp(items, "cfa-l1")
    OUT.write_text(json.dumps({"exam": "cfa-l1", "batch": f"authored-{BATCH}", "items": items},
                              indent=1, ensure_ascii=False) + "\n")
    print("kept", len(items), "rejected", len(rejected))
    for r in rejected:
        print("  rejected", r)
    print("keys", dict(Counter(i["correct_answer"] for i in items)),
          "per topic", dict(Counter(i["section"] for i in items)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))

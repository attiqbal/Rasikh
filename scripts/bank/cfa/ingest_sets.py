"""Validate Claude-authored item sets (Level II or III) and write content/<exam>/items/sets-001.json.

Run from backend/:  uv run python ../scripts/bank/cfa/ingest_sets.py AUTHOR_OUT_DIR
Files are named <exam>-<TOPIC>.json (for example cfa-l3-AA.json). Ids come from a hash of the vignette.
Sets that break a rule are listed and left out, never silently fixed. Status stays `draft`.
"""

import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import approvals  # noqa: E402

BATCH = sys.argv[2] if len(sys.argv) > 2 else "001"
BANNED = re.compile(r"\b(all of the above|none of the above|cannot be determined|which of the following is not|except)\b", re.I)
PROVIDERS = re.compile(r"\b(schweser|kaplan|wiley|analystprep|bionic turtle|mark meldrum)\b", re.I)


def question_problems(q: dict, skills: dict, topic: str) -> list[str]:
    out = []
    sk = skills.get(q.get("skill_id", ""))
    if sk is None or sk["section"] != topic:
        out.append("skill_id not in topic")
    opts = q.get("options", [])
    if len(opts) != 3 or [o[:2] for o in opts] != ["A)", "B)", "C)"]:
        out.append("options must be A) B) C)")
    elif len({o[3:].strip().lower() for o in opts}) != 3:
        out.append("duplicate options")
    key = q.get("correct_answer")
    if key not in ("A", "B", "C"):
        out.append("bad key")
    elif set(q.get("distractors", {})) != {"A", "B", "C"} - {key}:
        out.append("distractors must name each wrong letter")
    if not (15 <= len(q.get("stem", "")) <= 600):
        out.append("stem length")
    if len(q.get("explanation", "")) < 30:
        out.append("explanation missing")
    if q.get("difficulty_initial") not in (2, 3, 4, 5):
        out.append("difficulty")
    if BANNED.search(q.get("stem", "") + " ".join(opts)) or PROVIDERS.search(json.dumps(q)):
        out.append("banned phrase")
    return out


def dropped(exam: str) -> set[str]:
    """Sets removed after the blind solves (a solver disagreed or flagged a defect)."""
    rv = ROOT / "content" / exam / "review" / f"SOLVES_sets-{BATCH}.json"
    return set(json.loads(rv.read_text()).get("dropped_sets", [])) if rv.exists() else set()


def main(src: Path) -> None:
    by_exam: dict[str, list[dict]] = defaultdict(list)
    rejected = []
    seen: set[str] = set()
    for path in sorted(src.glob("*.json")):
        exam, topic = path.stem.rsplit("-", 1)
        prefix = {"cfa-l2": "CFA2", "cfa-l3": "CFA3"}[exam]
        skills = {s["skill_id"]: s for s in json.loads(
            (ROOT / "content" / exam / "blueprint/skills.json").read_text())["skills"]}
        for n, st in enumerate(json.loads(path.read_text())["sets"], start=1):
            qs, stim = st.get("questions", []), st.get("stimulus", "")
            errs = [] if len(qs) == 4 else ["needs exactly 4 questions"]
            if not (200 <= len(stim) <= 2200):
                errs.append("vignette length")
            for i, q in enumerate(qs, start=1):
                errs += [f"Q{i}: {e}" for e in question_problems(q, skills, topic)]
            key = re.sub(r"\W+", " ", stim.lower())
            if key in seen:
                errs.append("duplicate vignette")
            if errs:
                rejected.append((path.stem, n, errs))
                continue
            seen.add(key)
            set_id = f"{prefix}-{topic}-S{hashlib.sha1(stim.encode()).hexdigest()[:8]}"
            if set_id in dropped(exam):
                continue
            for pos, q in enumerate(qs, start=1):
                sk = skills[q["skill_id"]]
                by_exam[exam].append({
                    "question_id": f"{set_id}-Q{pos}", "version": 1, "status": "draft",
                    "section": topic, "domain": sk["domain"], "skill_id": q["skill_id"],
                    "difficulty_initial": q["difficulty_initial"], "answer_type": "multiple_choice",
                    "set_id": set_id, "set_position": pos, "set_size": 4, "stimulus": stim,
                    "stem": q["stem"], "options": q["options"], "correct_answer": q["correct_answer"],
                    "explanation": q["explanation"], "distractors": q["distractors"],
                    "generator": "claude-authored-sets-v1",
                    "provenance": "Written by a Claude model from a brief; own scenarios; checked by code and blind solves",
                    "copyright_declaration": "Original to Examutor. No CFA Institute or prep-provider text.",
                    "author": "claude-authored"})
    for exam, items in by_exam.items():
        approvals.stamp(items, exam)
        out = ROOT / "content" / exam / "items" / f"sets-{BATCH}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"exam": exam, "batch": f"sets-{BATCH}", "items": items},
                                  indent=1, ensure_ascii=False) + "\n")
        print(exam, "kept", len(items) // 4, "sets")
    for r in rejected:
        print("REJECTED", r)


if __name__ == "__main__":
    main(Path(sys.argv[1]))

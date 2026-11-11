"""Import ChatGPT review results and list the questions a person must look at.

Usage: python scripts/review/chatgpt_import.py PACKET_DIR [OUT_JSON] [REPORT_MD] [--reviewer NAME]

Reads PACKET_DIR/manifest.json and PACKET_DIR/results/batch-NNN-{solve,check}.csv
(the csv may still be wrapped in a ``` code block). Writes one advisory review record per
question to OUT_JSON (default content/sat/reviews/chatgpt-reviews.json) and a triage list
to REPORT_MD. --reviewer names the model that reviewed (default chatgpt), so
reviews by other models are kept apart. Nothing here changes an item's status: model
reviews are advisory (invariant 1).
"""

import csv
import io
import json
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chatgpt_export import CHECK_COLUMNS, SOLVE_COLUMNS, load_items

ROOT = Path(__file__).resolve().parents[2]


def read_csv(path: Path, columns: str) -> dict[str, dict[str, str]]:
    text = path.read_text().strip()
    if "```" in text:
        text = text.split("```")[1].removeprefix("csv").strip()
    rows = list(csv.DictReader(io.StringIO(text)))
    want = columns.split(",")
    if not rows or list(rows[0].keys())[: len(want)] != want:
        raise SystemExit(f"{path}: header must be {columns}")
    return {r["question_id"].strip(): {k: (v or "").strip() for k, v in r.items()} for r in rows}


def as_number(s: str) -> Fraction | None:
    s = s.replace(" ", "").replace("−", "-")
    try:
        return Fraction(s)
    except (ValueError, ZeroDivisionError):
        return None


def _letters(answer: str) -> str:
    """'C F', 'C,F', 'c|f' -> 'C F' (order kept)."""
    parts = [p for p in answer.upper().replace(",", " ").replace("|", " ").split() if p]
    if len(parts) == 1 and parts[0].isalpha():
        parts = list(parts[0])  # "YNY" or "CF"
    return " ".join(parts)


def matches_key(item: dict, answer: str) -> bool:
    kind = item["answer_type"]
    if kind in ("multiple_choice", "quantitative_comparison", "data_sufficiency"):
        return answer.strip().upper()[:1] == item["correct_answer"].strip().upper()[:1]
    if kind == "multi_select":
        return sorted(_letters(answer).split()) == sorted(_letters(item["correct_answer"]).split())
    if kind in ("text_completion", "graphics_interpretation", "two_part_analysis",
                "table_analysis"):
        return _letters(answer) == _letters(item["correct_answer"])
    accepted = [item["correct_answer"], *item.get("accepted_answers", [])]
    got = as_number(answer)
    return any(
        (got is not None and as_number(a) == got) or a.strip() == answer.strip() for a in accepted
    )


def triage(item: dict, solve: dict | None, check: dict | None) -> list[str]:
    reasons = []
    if solve is None:
        reasons.append("no blind answer returned")
    else:
        if not matches_key(item, solve.get("answer", "")):
            reasons.append(f"blind answer {solve.get('answer')!r} differs from key")
        note = solve.get("note", "").upper()
        if "AMBIGUOUS" in note or "NO ANSWER" in note:
            reasons.append(f"solver note: {solve.get('note')}")
    if check is None:
        reasons.append("no check returned")
    else:
        for col in ("key_correct", "single_answer", "distractors_ok", "no_cueing", "clear",
                    "fair", "skill_match"):
            if check.get(col, "").upper().startswith("N"):
                reasons.append(f"{col} = N")
        if check.get("verdict", "").lower() not in ("accept", ""):
            reasons.append(f"verdict {check.get('verdict')}: {check.get('issue', '')}")
        try:
            band = int(check.get("difficulty_band", ""))
            if abs(band - item["difficulty_initial"]) > 1:
                reasons.append(f"difficulty {band} vs author {item['difficulty_initial']}")
        except ValueError:
            pass
    return reasons


def main(argv: list[str]) -> None:
    reviewer = "chatgpt"
    if "--reviewer" in argv:
        i = argv.index("--reviewer")
        reviewer = argv[i + 1]
        argv = argv[:i] + argv[i + 2 :]
    packet = Path(argv[0])
    manifest = json.loads((packet / "manifest.json").read_text())
    exam = manifest.get("exam", "sat")
    default_out = ROOT / f"content/{exam}/reviews/chatgpt-reviews.json"
    out_json = Path(argv[1]) if len(argv) > 1 else default_out
    report = Path(argv[2]) if len(argv) > 2 else packet / "TRIAGE.md"
    items = {it["question_id"]: it for it in load_items(exam=exam)}
    records, flagged, missing = [], [], []
    for batch, entries in manifest["batches"].items():
        solve_path = packet / "results" / f"{batch}-solve.csv"
        check_path = packet / "results" / f"{batch}-check.csv"
        if not solve_path.exists() and not check_path.exists():
            missing.append(batch)
            continue
        solves = read_csv(solve_path, SOLVE_COLUMNS) if solve_path.exists() else {}
        checks = read_csv(check_path, CHECK_COLUMNS) if check_path.exists() else {}
        for e in entries:
            item = items.get(e["question_id"])
            if item is None or item["version"] != e["version"]:
                raise SystemExit(f"{e['question_id']} changed since export; re-export first")
            solve, check = solves.get(e["question_id"]), checks.get(e["question_id"])
            reasons = triage(item, solve, check)
            records.append({
                "question_id": e["question_id"],
                "question_version": e["version"],
                "role": "ai_review",
                "reviewer": reviewer,
                "advisory": True,
                "packet_version": manifest["packet_version"],
                "checklist_version": manifest["checklist_version"],
                "blind_answer": solve,
                "check": check,
                "needs_human": reasons,
            })
            if reasons:
                flagged.append((e["question_id"], reasons))
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(records, indent=1) + "\n")
    lines = [
        f"# {reviewer} review triage",
        "",
        (f"Reviewed: {len(records)}. Need a person: {len(flagged)}. "
        f"Clean: {len(records) - len(flagged)}. Batches not done yet: {len(missing)}."),
        "",
    ]
    lines += [f"- **{qid}**: " + "; ".join(r) for qid, r in flagged]
    report.write_text("\n".join(lines) + "\n")
    print(lines[2])


if __name__ == "__main__":
    main(sys.argv[1:])

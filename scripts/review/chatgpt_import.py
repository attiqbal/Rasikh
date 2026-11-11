"""Import ChatGPT review results and list the questions a person must look at.

Usage: python scripts/review/chatgpt_import.py PACKET_DIR [OUT_JSON] [REPORT_MD]
       [--reviewer NAME] [--from PATH ...]

Replies are found by their first line, `EXAMUTOR <exam> batch-NNN solve|check`, in any file
under PACKET_DIR/results/ (any name or extension) and in any file or folder given with
--from (for example uploads or a pasted chat message saved as text). One file may hold many
replies in any order; a "continue" reply after a cut-off answer is joined to the reply before
it. Files named batch-NNN-{solve,check}.csv with no marker line still work. Replies for
another exam are ignored.

Writes one advisory review record per question to OUT_JSON (default
content/<exam>/reviews/chatgpt-reviews.json) and a triage list to REPORT_MD. --reviewer names
the model that reviewed (default chatgpt). Nothing here changes an item's status: model
reviews are advisory (invariant 1).
"""

import csv
import io
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chatgpt_export import CHECK_COLUMNS, SOLVE_COLUMNS, load_items

ROOT = Path(__file__).resolve().parents[2]


MARKER = re.compile(r"EXAMUTOR\s+(sat|gre|gmat)\s+(batch-\d{3})\s+(solve|check)", re.I)


def _rows_text(segment: str) -> str:
    """The csv text in one reply: every ``` block joined, or the bare lines if none."""
    blocks = re.findall(r"```[a-zA-Z]*\n(.*?)```", segment, re.S)
    if not blocks and "```" in segment:  # reply cut off inside an open block
        blocks = [segment.split("```", 1)[1].split("\n", 1)[-1]]
    if not blocks:
        blocks = [segment]
    return "\n".join(b.strip() for b in blocks)


def parse_rows(text: str, columns: str, where: str) -> dict[str, dict[str, str]]:
    want = columns.split(",")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    head = [i for i, ln in enumerate(lines) if ln.replace(" ", "").lower() == columns.lower()]
    if not head:
        raise SystemExit(f"{where}: no header line {columns}")
    body = [ln for i, ln in enumerate(lines) if i not in head and i > head[0]]
    rows = csv.reader(io.StringIO("\n".join(body)))
    out = {}
    for r in rows:
        if not r or not r[0].strip():
            continue
        r = r + [""] * (len(want) - len(r))
        if len(r) > len(want):  # stray commas: keep them in the last column
            r = r[: len(want) - 1] + [",".join(r[len(want) - 1 :])]
        row = {k: v.strip() for k, v in zip(want, r, strict=True)}
        out[row["question_id"]] = row
    return out


def read_csv(path: Path, columns: str) -> dict[str, dict[str, str]]:
    return parse_rows(_rows_text(path.read_text()), columns, str(path))


def collect(packet: Path, exam: str, extra: list[Path]) -> dict[tuple[str, str], str]:
    """(batch, step) -> csv text from every reply found."""
    files: list[Path] = []
    for src in [packet / "results", *extra]:
        if src.is_dir():
            files += sorted(p for p in src.rglob("*") if p.is_file())
        elif src.is_file():
            files.append(src)
    found: dict[tuple[str, str], list[str]] = {}
    for f in files:
        try:
            text = f.read_text()
        except (UnicodeDecodeError, OSError):
            continue
        marks = list(MARKER.finditer(text))
        if not marks:
            m = re.fullmatch(r"(batch-\d{3})-(solve|check)\.(csv|txt|md)", f.name)
            if m:
                found.setdefault((m.group(1), m.group(2)), []).append(_rows_text(text))
            continue
        for i, m in enumerate(marks):
            if m.group(1).lower() != exam:
                continue
            end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
            key = (m.group(2).lower(), m.group(3).lower())
            found.setdefault(key, []).append(_rows_text(text[m.end() : end]))
    return {k: "\n".join(v) for k, v in found.items()}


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
    extra: list[Path] = []
    while "--from" in argv:
        i = argv.index("--from")
        extra.append(Path(argv[i + 1]))
        argv = argv[:i] + argv[i + 2 :]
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
    replies = collect(packet, exam, extra)
    records, flagged, missing = [], [], []
    for batch, entries in manifest["batches"].items():
        solve_text, check_text = replies.get((batch, "solve")), replies.get((batch, "check"))
        if solve_text is None and check_text is None:
            missing.append(batch)
            continue
        solves = parse_rows(solve_text, SOLVE_COLUMNS, f"{batch} solve") if solve_text else {}
        checks = parse_rows(check_text, CHECK_COLUMNS, f"{batch} check") if check_text else {}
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

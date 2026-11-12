"""Key-free blind-solve sheets and a keys file for a list of item ids (any exam).

Usage (repo root): python3 scripts/review/ai_sheets.py OUTDIR IDS.txt [--size N]
IDS.txt holds one question_id per line. Writes OUTDIR/sheets/sheet-NN.md (no answer keys), OUTDIR/manifest.json and
OUTDIR/keys.json (kept out of the solvers' reach). Solvers answer one JSON line per question (see SOLVER_BRIEF.md of
the earlier rounds); ai_compare.py then compares them with the keys.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TYPE_HELP = {
    "multiple_choice": "Pick one letter.",
    "student_produced_response": "Type the numeric answer (fraction or decimal).",
    "numeric_entry": "Type the numeric answer.",
    "quantitative_comparison": "A: Quantity A greater; B: Quantity B greater; C: equal; D: cannot be determined.",
    "data_sufficiency": "Standard GMAT data sufficiency letters A-E as listed.",
    "multi_select": "Select ALL correct letters (sentence equivalence: exactly the number asked). Answer like C,F.",
    "text_completion": "One letter per blank, in order, joined by | (e.g. A|C).",
    "graphics_interpretation": "One letter per drop-down blank, in order, joined by |.",
    "two_part_analysis": "One letter per column, in column order, joined by |.",
    "table_analysis": "Y or N for each statement, in order, joined by | (e.g. Y|N|Y).",
}


def render(it: dict, exam: str) -> str:
    out = [f"### {it['question_id']}  [{exam.upper()} {it['skill_id']}, {it['answer_type']}]",
           f"Answer format: {TYPE_HELP.get(it['answer_type'], '')}"]
    if it.get("stimulus"):
        out.append("Passage/stimulus:\n" + it["stimulus"])
    if it.get("figure"):
        out.append("Figure (described): " + (it["figure"].get("alt_text") or "(no description)"))
    if it.get("table"):
        out.append("Table:\n" + "\n".join(" | ".join(r) for r in it["table"]))
    out.append("Question:\n" + it["stem"])
    if it.get("columns"):
        out.append("Columns: " + ", ".join(it["columns"]))
    if it.get("statements"):
        out.append("Statements:\n" + "\n".join(f"{i + 1}. {s}" for i, s in enumerate(it["statements"])))
    for b in it.get("blanks") or []:
        out.append(f"Blank ({b['label']}): " + "; ".join(f"{chr(65 + i)}) {o}" for i, o in enumerate(b["options"])))
    if it.get("select_count"):
        out.append(f"Select: {it['select_count']}")
    if it.get("options"):
        out.append("Options:\n" + "\n".join(it["options"]))
    return "\n".join(out)


def load_all() -> dict[str, dict]:
    bank: dict[str, dict] = {}
    for f in sorted(ROOT.glob("content/*/items/*.json")):
        exam = f.parts[-3]
        raw = json.loads(f.read_text())
        for it in raw["items"] if isinstance(raw, dict) else raw:
            if "question_id" in it:
                it["_exam"], it["_file"] = exam, f.name
                bank[it["question_id"]] = it
    return bank


def main(argv: list[str]) -> int:
    out = Path(argv[1])
    ids = [x.strip() for x in Path(argv[2]).read_text().split() if x.strip()]
    size = int(argv[argv.index("--size") + 1]) if "--size" in argv else 70
    bank = load_all()
    (out / "sheets").mkdir(parents=True, exist_ok=True)
    manifest: dict[str, list[str]] = {}
    for n, i in enumerate(range(0, len(ids), size), 1):
        chunk = ids[i:i + size]
        name = f"sheet-{n:02d}"
        (out / "sheets" / f"{name}.md").write_text("\n\n".join(render(bank[q], bank[q]["_exam"]) for q in chunk) + "\n")
        manifest[name] = chunk
    keys = {q: {"exam": bank[q]["_exam"], "type": bank[q]["answer_type"], "key": bank[q]["correct_answer"],
                "accepted": bank[q].get("accepted_answers"), "file": bank[q]["_file"],
                "diff": bank[q].get("difficulty_initial"), "skill": bank[q]["skill_id"], "version": bank[q].get("version")}
            for q in ids}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    (out / "keys.json").write_text(json.dumps(keys))
    print(len(ids), "items,", len(manifest), "sheets")  # noqa: T201
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

"""Export the draft bank as ChatGPT review packets (blind solve, then check).

Usage: python scripts/review/chatgpt_export.py OUT_DIR [--exam sat|gre|gmat] [--batch-size 50]
       [--only 'rw-open-*.json'] [--ids FILE] [--status draft]

--ids keeps only the question ids listed in FILE (one per line); --status keeps one status.
Every answer type is laid out (blanks, statements, tables, figure descriptions), so GRE and
GMAT packets work the same way as SAT ones.

For each batch two Markdown files are written:
  batch-NNN-1-solve.md  questions with no keys or explanations (blind solve)
  batch-NNN-2-check.md  the same questions with keys, explanations and the checklist
plus HOW_TO.md with the steps and manifest.json (batch -> question ids, bank hash).
ChatGPT's answers are advisory: they never approve an item or decide a key (CLAUDE.md invariant 1).
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKET_VERSION = "chatgpt-packet-v4"
EXAM_NAMES = {"sat": "Digital SAT", "gre": "GRE General Test", "gmat": "GMAT Focus Edition"}
CHECKLIST_VERSION = "review-checklist-v1"

SOLVE_COLUMNS = "question_id,answer,confidence,note"
CHECK_COLUMNS = (
    "question_id,key_correct,single_answer,distractors_ok,no_cueing,clear,fair,"
    "skill_match,difficulty_band,verdict,issue,suggested_fix"
)

SOLVE_PROMPT = f"""# Examutor blind solve: {{batch}}

You are an expert {{exam}} tutor checking original practice questions.
Solve every question below on your own. No answer key is given on purpose.

Rules:
- Work each question carefully, as a strong student would. For math, check your arithmetic.
- Follow the "Answer format" line under each question (for multiple choice, the letter only).
- Typed answers: the number only, in simplest form (fraction or decimal).
- confidence: 3 = certain, 2 = fairly sure, 1 = unsure.
- note: up to 20 words. Write "AMBIGUOUS" if more than one choice could be defended,
  "NO ANSWER" if no choice is correct, otherwise anything a reviewer should know.

Reply with this first line exactly, then ONE csv code block and nothing else,
one row per question, in this order, with this header exactly:

EXAMUTOR {{exam_code}} {{batch}} solve

```
{SOLVE_COLUMNS}
```
"""

CHECK_PROMPT = f"""# Examutor question check: {{batch}}

Now compare your blind answers with the keys below and review each question.
Be strict: these questions will be shown to students preparing for the {{exam}}.
A reviewer who accepts everything is no use. Real SAT wrong answers are tempting; ours
often are not. In a typical draft batch, at least 1 question in 5 needs a fix.
- If your blind answer differed from the key, say so in `issue` and judge which is right.
- distractors_ok = N if any wrong option can be ruled out without reading the text
  (absurd, off-topic, extreme) or does not match the form of the other options.
- no_cueing = N if the key is noticeably longer, more specific or more hedged than the others.
- If the reading text is too short or simple for the difficulty band, verdict = fix.

For each question fill these columns (Y or N unless stated):
- key_correct: the key is right.
- single_answer: exactly one choice is defensible; no wrong option can be argued correct.
- distractors_ok: every wrong option reflects a believable mistake (n/a for typed answers: Y).
- no_cueing: the key is not given away by length, wording or grammar alone.
- clear: wording is clear, concise and grade-appropriate.
- fair: no stereotypes, distressing or divisive topics, or outside knowledge needed.
- skill_match: the question tests the skill named in its header.
- difficulty_band: 1 (easiest) to 7 (hardest) for students taking this exam. For the
  SAT, the score band of a student who would typically get it right: 1 <370, 2 370-410,
  3 420-480, 4 490-540, 5 550-600, 6 610-670, 7 680+. For GRE and GMAT, 4 is a typical
  test taker and 7 only the top few percent get it right.
- verdict: accept, fix or reject.
- issue: the problem in up to 25 words (empty if accept).
- suggested_fix: the exact rewrite, if verdict is fix (empty otherwise).
Never use commas inside a field; use semicolons instead.

Reply with this first line exactly, then ONE csv code block and nothing else,
one row per question, with this header exactly:

EXAMUTOR {{exam_code}} {{batch}} check

```
{CHECK_COLUMNS}
```
"""

HOW_TO = """# Checking {exam_name} questions with ChatGPT

{n_batches} batches of up to {size} questions ({n_items} in total). Each batch is two files:
`batch-NNN-1-solve.md` (questions only) and `batch-NNN-2-check.md` (the same questions with keys).

For each batch, open a NEW ChatGPT chat and:
1. Upload `batch-NNN-1-solve.md` and send: Follow the instructions in the file.
2. When it answers, upload `batch-NNN-2-check.md` in the same chat and send the same words.
3. Copy both replies (the copy button under each reply) and paste them, one after the other,
   into ONE text file, for example `results/replies.txt`. Keep adding later batches to the
   same file; order and extra text do not matter.

Each reply starts with a line such as `EXAMUTOR {exam_code} batch-001 solve`, so Claude can tell
which batch and step it is. To hand results back, do any one of these:
- leave the file in this folder's `results/` (any file name), or
- upload the file in the Examutor project chat, or
- paste the replies straight into the project chat.
Then say "ChatGPT results are in". Claude imports them with `scripts/review/chatgpt_import.py`
and sends back the short list of questions a person must look at.

Tips: if ChatGPT stops halfway, send "continue" and copy that reply too. Use a new chat per
batch so batches do not influence each other. Do the solve step before the check step:
ChatGPT tends to agree with any key it is shown.

What ChatGPT's review means: it is a strong second check, not an approval. Nothing is
approved automatically; questions it flags come to you (or your reviewer) to decide.

Packet version: {packet}. Checklist version: {checklist}. Bank hash: {bank_hash}.
"""


def load_items(pattern: str = "*.json", exam: str = "sat") -> list[dict]:
    items: list[dict] = []
    for path in sorted((ROOT / "content" / exam / "items").glob(pattern)):
        data = json.loads(path.read_text())
        items.extend(data["items"] if isinstance(data, dict) else data)
    return items


def bank_hash(items: list[dict]) -> str:
    blob = json.dumps(items, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()[:16]


FORMATS = {
    "multiple_choice": "one letter",
    "student_produced_response": "a number (fraction or decimal)",
    "numeric_entry": "a number (fraction or decimal)",
    "quantitative_comparison": (
        "one letter (A: Quantity A greater, B: Quantity B greater, C: equal, "
        "D: cannot be determined)"),
    "data_sufficiency": "one letter, A to E as listed",
    "multi_select": "every correct letter, separated by spaces (for example C F)",
    "text_completion": "one letter per blank in order, separated by spaces (for example B A)",
    "graphics_interpretation": "one letter per blank in order, separated by spaces",
    "two_part_analysis": "one letter per column in order, separated by spaces",
    "table_analysis": "Y or N for each statement in order, separated by spaces (for example Y N Y)",
}


def header(it: dict, n: int) -> str:
    kind = it["answer_type"].replace("_", " ")
    return f"## {n}. {it['question_id']} ({it['skill_id']}, {kind})"


def body(it: dict) -> list[str]:
    out = [f"Answer format: {FORMATS.get(it['answer_type'], 'see the question')}"]
    if it.get("stimulus"):
        out += ["", "> " + it["stimulus"].replace("\n", "\n> ")]
    if it.get("figure"):
        alt = it["figure"].get("alt_text") or "(no description)"
        out += ["", "Figure (described in words): " + alt]
    if it.get("table"):
        rows = it["table"]
        out += ["", "| " + " | ".join(rows[0]) + " |", "|" + " --- |" * len(rows[0])]
        out += ["| " + " | ".join(r) + " |" for r in rows[1:]]
    out += ["", it["stem"]]
    if it.get("columns"):
        out += ["", "Columns: " + ", ".join(it["columns"])]
    if it.get("statements"):
        out += [""] + [f"{i}. {st}" for i, st in enumerate(it["statements"], 1)]
    for b in it.get("blanks") or []:
        out += ["", f"Blank ({b['label']}): " + "; ".join(
            f"{chr(65 + i)}) {o}" for i, o in enumerate(b["options"]))]
    if it.get("select_count"):
        out += ["", f"Select: {it['select_count']}"]
    if it.get("options"):
        out += [""] + [f"- {o}" for o in it["options"]]
    return out


def shown_key(it: dict) -> str:
    """The key in the same form the solver was asked to answer in."""
    key = it["correct_answer"]
    if it["answer_type"] in ("multi_select",):
        return " ".join(key.split(","))
    if "|" in key:
        return " ".join(key.split("|"))
    return key


def solve_md(batch: str, items: list[dict], exam: str = "sat") -> str:
    lines = [SOLVE_PROMPT.format(batch=batch, exam=EXAM_NAMES[exam], exam_code=exam)]
    for n, it in enumerate(items, 1):
        lines += [header(it, n)] + body(it) + [""]
    return "\n".join(lines)


def check_md(batch: str, items: list[dict], exam: str = "sat") -> str:
    lines = [CHECK_PROMPT.format(batch=batch, exam=EXAM_NAMES[exam], exam_code=exam)]
    for n, it in enumerate(items, 1):
        lines += [header(it, n)] + body(it)
        key = shown_key(it)
        if it.get("accepted_answers"):
            key += " (also accepted: " + "; ".join(it["accepted_answers"]) + ")"
        lines += ["", f"**Key:** {key}", f"**Explanation:** {it['explanation']}"]
        for letter, why in (it.get("distractor_rationales") or {}).items():
            lines.append(f"- Why {letter} is wrong: {why}")
        lines += [f"**Author's difficulty band:** {it['difficulty_initial']}", ""]
    return "\n".join(lines)


def main(argv: list[str]) -> None:
    out = Path(argv[0])

    def opt(name: str, default: str | None = None) -> str | None:
        return argv[argv.index(name) + 1] if name in argv else default

    size = int(opt("--batch-size", "50") or 50)
    exam = opt("--exam", "sat") or "sat"
    items = load_items(opt("--only", "*.json") or "*.json", exam)
    if opt("--status"):
        items = [it for it in items if it.get("status") == opt("--status")]
    if opt("--ids"):
        lines = Path(opt("--ids") or "").read_text().splitlines()
        wanted = {ln.strip() for ln in lines if ln.strip()}
        items = [it for it in items if it["question_id"] in wanted]
    out.mkdir(parents=True, exist_ok=True)
    (out / "results").mkdir(exist_ok=True)
    batches = [items[i : i + size] for i in range(0, len(items), size)]
    manifest = {
        "exam": exam,
        "packet_version": PACKET_VERSION,
        "checklist_version": CHECKLIST_VERSION,
        "bank_hash": bank_hash(items),
        "batches": {},
    }
    for i, chunk in enumerate(batches, 1):
        name = f"batch-{i:03d}"
        (out / f"{name}-1-solve.md").write_text(solve_md(name, chunk, exam))
        (out / f"{name}-2-check.md").write_text(check_md(name, chunk, exam))
        manifest["batches"][name] = [
            {"question_id": it["question_id"], "version": it["version"]} for it in chunk
        ]
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    (out / "HOW_TO.md").write_text(
        HOW_TO.format(
            exam_name=EXAM_NAMES[exam],
            exam_code=exam,
            n_batches=len(batches),
            size=size,
            n_items=len(items),
            packet=PACKET_VERSION,
            checklist=CHECKLIST_VERSION,
            bank_hash=manifest["bank_hash"],
        )
    )
    print(f"{len(items)} items -> {len(batches)} batches in {out}")


if __name__ == "__main__":
    main(sys.argv[1:])

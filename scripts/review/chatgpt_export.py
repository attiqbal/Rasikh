"""Export the draft bank as ChatGPT review packets (blind solve, then check).

Usage: python scripts/review/chatgpt_export.py OUT_DIR [--batch-size 50] [--only 'rw-open-*.json']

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
ITEMS = ROOT / "content" / "sat" / "items"
PACKET_VERSION = "chatgpt-packet-v2"
CHECKLIST_VERSION = "review-checklist-v1"

SOLVE_COLUMNS = "question_id,answer,confidence,note"
CHECK_COLUMNS = (
    "question_id,key_correct,single_answer,distractors_ok,no_cueing,clear,fair,"
    "skill_match,difficulty_band,verdict,issue,suggested_fix"
)

SOLVE_PROMPT = f"""# Examutor blind solve: {{batch}}

You are an expert Digital SAT tutor checking original practice questions.
Solve every question below on your own. No answer key is given on purpose.

Rules:
- Work each question carefully, as a strong student would. For math, check your arithmetic.
- Multiple choice: answer with the letter only (A, B, C or D).
- Student-produced response: answer with the number only, in simplest form
  (fraction or decimal).
- confidence: 3 = certain, 2 = fairly sure, 1 = unsure.
- note: up to 20 words. Write "AMBIGUOUS" if more than one choice could be defended,
  "NO ANSWER" if no choice is correct, otherwise anything a reviewer should know.

Reply with ONE csv code block and nothing else, one row per question, in this order,
with this header exactly:

```
{SOLVE_COLUMNS}
```
"""

CHECK_PROMPT = f"""# Examutor question check: {{batch}}

Now compare your blind answers with the keys below and review each question.
Be strict: these questions will be shown to students preparing for the Digital SAT.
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
- difficulty_band: 1 (easiest) to 7 (hardest), the SAT score band of a student who
  would typically get it right: 1 <370, 2 370-410, 3 420-480, 4 490-540, 5 550-600,
  6 610-670, 7 680+.
- verdict: accept, fix or reject.
- issue: the problem in up to 25 words (empty if accept).
- suggested_fix: the exact rewrite, if verdict is fix (empty otherwise).
Never use commas inside a field; use semicolons instead.

Reply with ONE csv code block and nothing else, one row per question, with this header exactly:

```
{CHECK_COLUMNS}
```
"""

HOW_TO = """# Reviewing Examutor questions with ChatGPT

{n_batches} batches of up to {size} questions ({n_items} in total). Each batch has two files.

For each batch, in a NEW ChatGPT chat:
1. Upload `batch-NNN-1-solve.md` and send: "Follow the instructions in the file."
2. Save ChatGPT's csv reply as `results/batch-NNN-solve.csv` (paste it into a text file).
3. In the SAME chat, upload `batch-NNN-2-check.md` and send:
   "Follow the instructions in the file."
4. Save that csv reply as `results/batch-NNN-check.csv`.

Then tell Claude the results are in. Claude imports them with
`scripts/review/chatgpt_import.py`, which lists every disagreement for you.

Why two steps: ChatGPT must answer before it sees the key, otherwise it tends to agree
with whatever key it is shown. Use a new chat per batch so batches do not influence each other.

What ChatGPT's review means: it is a strong second check, not an approval. Questions
where ChatGPT disagrees with the key, calls a question ambiguous or recommends
fix/reject come to you (or your reviewer) to decide. Clean questions can be approved
in bulk after a person spot-checks a sample.

Packet version: {packet}. Checklist version: {checklist}. Bank hash: {bank_hash}.
"""


def load_items(pattern: str = "*.json") -> list[dict]:
    items: list[dict] = []
    for path in sorted(ITEMS.glob(pattern)):
        data = json.loads(path.read_text())
        items.extend(data["items"] if isinstance(data, dict) else data)
    return items


def bank_hash(items: list[dict]) -> str:
    blob = json.dumps(items, sort_keys=True).encode()
    return hashlib.sha256(blob).hexdigest()[:16]


def header(it: dict, n: int) -> str:
    kind = "multiple choice" if it["answer_type"] == "multiple_choice" else "typed answer"
    return f"## {n}. {it['question_id']} ({it['skill_id']}, {kind})"


def body(it: dict) -> list[str]:
    out = []
    if it.get("stimulus"):
        out += ["", "> " + it["stimulus"].replace("\n", "\n> ")]
    out += ["", it["stem"]]
    if it.get("options"):
        out += [""] + [f"- {o}" for o in it["options"]]
    return out


def solve_md(batch: str, items: list[dict]) -> str:
    lines = [SOLVE_PROMPT.format(batch=batch)]
    for n, it in enumerate(items, 1):
        lines += [header(it, n)] + body(it) + [""]
    return "\n".join(lines)


def check_md(batch: str, items: list[dict]) -> str:
    lines = [CHECK_PROMPT.format(batch=batch)]
    for n, it in enumerate(items, 1):
        lines += [header(it, n)] + body(it)
        key = it["correct_answer"]
        if it.get("accepted_answers"):
            key += " (also accepted: " + "; ".join(it["accepted_answers"]) + ")"
        lines += ["", f"**Key:** {key}", f"**Explanation:** {it['explanation']}"]
        for letter, why in (it.get("distractor_rationales") or {}).items():
            lines.append(f"- Why {letter} is wrong: {why}")
        lines += [f"**Author's difficulty band:** {it['difficulty_initial']}", ""]
    return "\n".join(lines)


def main(argv: list[str]) -> None:
    out = Path(argv[0])
    size = int(argv[argv.index("--batch-size") + 1]) if "--batch-size" in argv else 50
    items = load_items(argv[argv.index("--only") + 1] if "--only" in argv else "*.json")
    out.mkdir(parents=True, exist_ok=True)
    (out / "results").mkdir(exist_ok=True)
    batches = [items[i : i + size] for i in range(0, len(items), size)]
    manifest = {
        "packet_version": PACKET_VERSION,
        "checklist_version": CHECKLIST_VERSION,
        "bank_hash": bank_hash(items),
        "batches": {},
    }
    for i, chunk in enumerate(batches, 1):
        name = f"batch-{i:03d}"
        (out / f"{name}-1-solve.md").write_text(solve_md(name, chunk))
        (out / f"{name}-2-check.md").write_text(check_md(name, chunk))
        manifest["batches"][name] = [
            {"question_id": it["question_id"], "version": it["version"]} for it in chunk
        ]
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1))
    (out / "HOW_TO.md").write_text(
        HOW_TO.format(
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

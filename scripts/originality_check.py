"""Flag draft items that overlap a reference text (e.g. a private copy of practice tests).

Usage: python scripts/originality_check.py [--shingle N] content/sat/items/batch-001.json REF.txt [REF2.txt ...]
The reference texts are never committed. Standard task prompts are ignored. Exit code 1 if any item
shares a run of SHINGLE or more consecutive words with a reference.
"""
import json
import re
import sys

SHINGLE = 7  # overridden by --shingle N

# Standard task wording used across the whole test; reusing it is not copying content.
STANDARD_PROMPTS = [
    r"which choice completes the text with the most logical and precise word or phrase",
    r"which choice completes the text with the most logical transition",
    r"which choice completes the text so that it conforms to the conventions of standard english",
    r"which choice most logically completes the text",
    r"which choice most effectively uses data from the table to support the claim",
]


def strip_standard(text: str) -> str:
    out = text.lower()
    for pat in STANDARD_PROMPTS:
        out = re.sub(pat, " ", out)
    return out


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def shingles(ws: list[str]) -> set[tuple[str, ...]]:
    return {tuple(ws[i : i + SHINGLE]) for i in range(len(ws) - SHINGLE + 1)}


def main(argv: list[str]) -> int:
    global SHINGLE
    if "--shingle" in argv:
        i = argv.index("--shingle")
        SHINGLE = int(argv[i + 1])
        del argv[i : i + 2]
    batch = json.load(open(argv[1]))
    ref: set[tuple[str, ...]] = set()
    for path in argv[2:]:
        ref |= shingles(words(open(path, errors="ignore").read()))
    bad = 0
    for it in batch["items"]:
        text = strip_standard(" ".join([it.get("stimulus", ""), it["stem"], *it.get("options", [])]))
        hits = shingles(words(text)) & ref
        if hits:
            bad += 1
            print(f"{it['question_id']}: {len(hits)} overlapping {SHINGLE}-word runs, e.g. {' '.join(next(iter(hits)))}")
    print(f"checked {len(batch['items'])} items, {bad} flagged")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

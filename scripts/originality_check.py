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
    r'as used in the text, what does the word "?[a-z]+"? most nearly mean',
    r"which choice most effectively uses data from the table to support the claim",
    r"which choice most effectively uses data from the table to (complete the statement|evaluate the student's claim|support the coach's claim)",
    r"which choice most effectively uses data from the (table|graph) to (support|weaken) [^?]*'s (hypothesis|claim)",
    r"which choice most effectively uses data from the (table|graph) to complete the example",
    r"which choice best (states the main idea|states the main purpose|describes the overall structure) of the text",
    r"which choice best describes the function of [^?]* in the text as a whole",
    r"based on the texts, how would the author of text 2 most likely respond to the claim made by the author of text 1",
    r"based on the texts, which choice best describes (the relationship between text 1 and text 2|how the information in text 2 relates to the claim in text 1|how text 2 relates to text 1)",
    r"which choice most effectively uses relevant information from the notes to accomplish this goal",
    r"the student wants to make a generalization about the kind of (study|research|project)",
    r"while researching a topic, a student has taken the following notes",
    r"which finding, if true, would most directly (support|weaken)",
    r"which quotation from [^?]* most effectively illustrates the claim",
    r"based on the texts, how would the author of text 2 most likely respond to [^?]*",
    r"which choice best describes the relationship between the two texts",
    r"based on the texts, how would the author of text 2 most likely view",
    r"the student wants to (emphasize|present|introduce|explain|highlight|contrast|announce)",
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

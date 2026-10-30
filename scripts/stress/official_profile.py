"""Measure the shape of official practice-test questions (aggregate numbers only).

Usage: python scripts/stress/official_profile.py OUT_JSON TEST.txt [TEST2.txt ...]
       [--explanations EXPL1.txt,EXPL2.txt,...]

TEST.txt is `pdftotext` output (no -layout) of a College Board linear practice test.
EXPL*.txt are `pdftotext` outputs of the matching answer explanations, in the same order as
the tests ("-" for none); they are used only to count where keys sit and whether the
key is the longest option. The PDFs are College Board
copyright and stay out of the repo; this script writes counts and length statistics only,
never question text.
"""

import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

NOISE = re.compile(
    r"^(Module|\d{1,3}|CO ?NTI ?N ?U ?E|Unauthorized copying.*|\.{5,}.*|STOP|"
    r"If you finish before time is called.*|Do not turn to any other module.*|-\d+-)$"
)
OPTION = re.compile(r"^([A-D])\)\s*(.*)$")

# R&W task types, recognised from the standard question wording.
RW_TYPES = [
    ("words_in_context", r"most logical and precise word or phrase"),
    ("transitions", r"most logical transition"),
    ("conventions", r"conforms to the conventions of standard english"),
    ("rhetorical_synthesis", r"relevant information from the notes"),
    ("cross_text", r"text 2"),
    ("function_structure", r"function of|overall structure"),
    ("purpose", r"main purpose"),
    ("main_idea", r"main idea"),
    ("quantitative_evidence", r"data from the (table|graph)"),
    ("textual_evidence", r"quotation|most directly support|most directly weaken|if true"),
    ("inference", r"most logically completes the text"),
    ("detail", r"according to the text|based on the text"),
]


def words(s: str) -> int:
    return len(s.split())


def clean_lines(text: str) -> list[str]:
    return [ln.strip() for ln in text.splitlines() if ln.strip() and not NOISE.match(ln.strip())]


def split_sections(text: str) -> tuple[str, str]:
    m = re.search(r"\nMath\n+27 QUESTIONS", text)
    return (text[: m.start()], text[m.start() :]) if m else (text, "")


def mc_blocks(lines: list[str]) -> list[dict]:
    """Group lines into (lead text, options) blocks around each A)-D) run."""
    blocks, lead, opts, cur = [], [], {}, None
    for ln in lines:
        m = OPTION.match(ln)
        if m and (m.group(1) == "A" or cur is not None):
            cur = m.group(1)
            opts[cur] = m.group(2)
            if cur == "D":
                pass
            continue
        if cur is not None and cur != "D":
            opts[cur] += " " + ln
            continue
        if cur == "D" and not ln.endswith((".", "?")) and len(ln) < 60 and opts["D"][-1:] not in ".?":
            opts["D"] += " " + ln
            continue
        if cur == "D":
            blocks.append({"lead": " ".join(lead), "options": opts})
            lead, opts, cur = [], {}, None
        lead.append(ln)
    if cur == "D":
        blocks.append({"lead": " ".join(lead), "options": opts})
    return blocks


def rw_type(lead: str) -> str:
    low = lead.lower()
    for name, pat in RW_TYPES:
        if re.search(pat, low):
            return name
    return "other"


def stem_split(lead: str) -> tuple[str, str]:
    """Last question-like sentence is the stem; the rest is the passage."""
    m = re.search(r"([A-Z][^.?!]*\?)\s*$", lead) or re.search(r"(Which choice[^?]*\?)", lead)
    if not m:
        return lead, ""
    return lead[: m.start()].strip(), m.group(1)


def pct(xs: list[float], q: float) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))] if xs else 0.0


def summary(xs: list[float]) -> dict:
    return {"n": len(xs), "p10": pct(xs, 0.1), "median": statistics.median(xs) if xs else 0,
            "p90": pct(xs, 0.9)}


def profile(paths: list[Path], expl: list[Path | None] | None) -> dict:
    rw_passage, rw_stem, rw_opt, math_opt = [], [], [], []
    types: Counter[str] = Counter()
    by_type: dict[str, dict[str, list[float]]] = {}
    math_mc_per_test, rw_blocks_per_test = [], []
    for p in paths:
        rw_text, math_text = split_sections(p.read_text())
        rw = mc_blocks(clean_lines(rw_text))
        rw_blocks_per_test.append(len(rw))
        for b in rw:
            passage, stem = stem_split(b["lead"])
            rw_passage.append(words(passage))
            rw_stem.append(words(stem))
            kind = rw_type(b["lead"])
            types[kind] += 1
            rw_opt += [words(o) for o in b["options"].values()]
            t = by_type.setdefault(kind, {"lead": [], "option": []})
            t["lead"].append(words(b["lead"]))
            t["option"] += [words(o) for o in b["options"].values()]
        if math_text:
            mb = mc_blocks(clean_lines(math_text))
            math_mc_per_test.append(len(mb))
            math_opt += [words(o) for b in mb for o in b["options"].values()]
    out: dict = {
        "source_note": "Counts from College Board linear practice tests; no text stored.",
        "tests": len(paths),
        "rw": {
            "mc_blocks_found_per_test": rw_blocks_per_test,
            "passage_words": summary(rw_passage),
            "stem_words": summary(rw_stem),
            "option_words": summary(rw_opt),
            "task_type_share": {k: round(v / sum(types.values()), 3) for k, v in types.most_common()},
            "by_type_median_words": {
                k: {"text_and_stem": statistics.median(v["lead"]),
                    "option": statistics.median(v["option"])}
                for k, v in sorted(by_type.items())
            },
        },
        "math": {
            "questions_per_test": 54,
            "mc_found_per_test": math_mc_per_test,
            "spr_share_estimate": round(1 - statistics.mean(math_mc_per_test) / 54, 3)
            if math_mc_per_test else None,
            "option_words": summary(math_opt),
        },
    }
    if expl:
        out["keys"] = key_stats(list(zip(paths, expl, strict=True)))
    return out


def key_stats(pairs: list[tuple[Path, Path | None]]) -> dict:
    """Key position over all keyed items; key-is-longest over R&W items paired by order."""
    keys_all: list[str] = []
    longest = matched = 0
    for test_path, expl in pairs:
        if expl is None:
            continue
        text = expl.read_text()
        rw_keys = re.findall(r"Choice ([A-D]) is the best answer", text)
        keys_all += rw_keys + re.findall(r"Choice ([A-D]) is correct\b", text)
        rw_text, _ = split_sections(test_path.read_text())
        blocks = mc_blocks(clean_lines(rw_text))
        if len(blocks) != len(rw_keys):
            continue  # cannot pair reliably
        for k, b in zip(rw_keys, blocks, strict=True):
            matched += 1
            longest += len(b["options"].get(k, "")) >= max(len(o) for o in b["options"].values())
    return {
        "keys_found": len(keys_all),
        "position_share": {c: round(keys_all.count(c) / len(keys_all), 3) for c in "ABCD"}
        if keys_all else {},
        "rw_key_is_longest_share": round(longest / matched, 3) if matched else None,
        "rw_items_paired": matched,
    }


def main(argv: list[str]) -> None:
    expl = None
    if "--explanations" in argv:
        i = argv.index("--explanations")
        expl = [Path(x) if x != "-" else None for x in argv[i + 1].split(",")]
        argv = argv[:i] + argv[i + 2 :]
    out, tests = Path(argv[0]), [Path(a) for a in argv[1:]]
    out.write_text(json.dumps(profile(tests, expl), indent=1) + "\n")
    print(out.read_text())


if __name__ == "__main__":
    main(sys.argv[1:])

"""Shared helpers for the 2018 MoEHE standards extractors (English, maths, science, computing).

Each extractor reads one text copy from the project's Qatar education library and writes one
Rasikh standards file. These helpers keep the parts that must agree across subjects in one place:
the source hash, page tracking, competency codes, the derived weights and prerequisite links,
and the review flags that tell a proof-reader where to look first.
"""

import hashlib
import json
import re
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any

# QNCF competencies, shared by every framework (codes match the Arabic file).
COMPETENCIES = [
    ("communication", "التواصل", "Communication"),
    ("creative_thinking", "التفكير الإبداعي", "Creative thinking"),
    ("critical_thinking", "التفكير الناقد", "Critical thinking"),
    ("inquiry_research", "التقصي والبحث", "Inquiry and research"),
    ("problem_solving", "حل المشكلات", "Problem solving"),
    ("cooperation", "التعاون والمشاركة", "Cooperation and participation"),
    ("numeracy", "الكفاية العددية", "Numeracy"),
    ("linguistic", "الكفاية اللغوية", "Linguistic competence"),
]
COMPETENCY_CODES = {c[0] for c in COMPETENCIES}

# A body line that is only a page number (the PDF footer or header).
PAGE_LINE = re.compile(r"^\s*(\d{1,3})\s*$")


def sha256_text(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def body_lines(path: Path) -> list[str]:
    """The text copy without its YAML front matter, one string per line."""
    text = path.read_text(encoding="utf-8")
    if text.startswith("---"):
        end = text.index("\n---", 3)
        text = text[end + 4:]
    return text.splitlines()


def clean(s: str) -> str:
    s = s.replace("\t", " ").replace(" ", " ")
    s = re.sub(r"(\w)- (\w)", r"\1\2", s)  # words split across lines ("indepen- dently")
    s = re.sub(r"\s+", " ", s).strip()
    s = re.sub(r"\s+([,.;:)])", r"\1", s)
    return s


def competency_list(codes: Iterable[str]) -> list[str]:
    out = []
    for c in codes:
        if c not in COMPETENCY_CODES:
            raise ValueError(f"unknown competency {c}")
        if c not in out:
            out.append(c)
    return out


def equal_weights(standards: list[dict[str, Any]]) -> None:
    """Per-standard weight: 1 split equally between the standards of a grade (and stream).
    Rasikh's derivation (unofficial_mapping), so a grade's standards add up to 1."""
    groups: dict[tuple[int, str | None], list[dict[str, Any]]] = defaultdict(list)
    for s in standards:
        groups[(s["grade"], s.get("stream"))].append(s)
    for rows in groups.values():
        for s in rows:
            s["weight"] = round(1 / len(rows), 6)


def previous_grade_links(standards: list[dict[str, Any]], key: str, method: str,
                         limit: int = 3) -> list[dict[str, str]]:
    """Link each standard to the standards with the same `key` value (a strand or a code
    stem) in the nearest earlier grade that has any. At most `limit` links per standard, in
    source order. Rasikh's derivation: for planning only, never a score."""
    by_key: dict[Any, dict[int, list[dict[str, Any]]]] = defaultdict(lambda: defaultdict(list))
    for s in standards:
        by_key[s[key]][s["grade"]].append(s)
    links = []
    for s in standards:
        grades = by_key[s[key]]
        earlier = [g for g in grades if g < s["grade"]]
        if not earlier:
            continue
        prev = grades[max(earlier)]
        if s.get("stream"):  # a stream's own previous-grade rows first
            same = [p for p in prev if p.get("stream") in (None, s["stream"])]
            prev = same or prev
        for p in prev[:limit]:
            links.append({"standard": s["code"], "prerequisite": p["code"], "method": method,
                          "provenance": "unofficial_mapping"})
    return links


def flag_text(s: dict[str, Any], text: str, field: str) -> None:
    """Add review reasons a proof-reader should check first."""
    reasons = s.setdefault("review", [])
    if len(text) < 12:
        reasons.append(f"{field}: very short")
    if len(text) > 400:
        reasons.append(f"{field}: very long (may have swallowed neighbouring text)")
    if re.search(r"\b[A-Z]{1,2}\d{2,4}(\.\d+)?\b", text) or re.search(r"\bG\d+\.[A-Z]", text):
        reasons.append(f"{field}: contains a code")


def write(out: Path, data: dict[str, Any]) -> None:
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

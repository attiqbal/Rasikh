"""Audit S6 fixes to Reading and Writing options (2026-12-04), read from rw_s6_fixes.txt.

Each block rewrites the wording of some options so the correct option is no longer the longest (S6-01) and gives
every rewritten wrong option a reason that fits this item (S6-03). The meaning of the correct option never changes.
Applied through rw_errata.apply, so an edited item moves to a new version (bump_versions.py).
"""
from __future__ import annotations

from pathlib import Path

FILE = Path(__file__).resolve().with_name("rw_s6_fixes.txt")


EXPL: dict[str, str] = {}


def load() -> dict[str, list[tuple[str, str, str | None]]]:
    blocks: dict[str, list[tuple[str, str, str | None]]] = {}
    current: list[tuple[str, str, str | None]] | None = None
    for raw in FILE.read_text().splitlines():
        line = raw.rstrip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            current = blocks.setdefault(line[1:].strip(), [])
        elif line.startswith("expl: "):
            assert current is not None
            EXPL[list(blocks)[-1]] = line[6:].strip()
        else:
            assert current is not None and line[1:3] == ": ", line
            text, _, why = line[3:].partition(" || ")
            current.append((line[0], text.strip(), why.strip() or None))
    return blocks


def table(items_by_id: dict[str, str] | None = None) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for qid, rows in load().items():
        out[qid] = dict(set={letter: text for letter, text, _ in rows}, why={letter: why for letter, _, why in rows if why})
        if qid in EXPL:
            out[qid]["expl"] = EXPL[qid]
    return out


TABLE = table()

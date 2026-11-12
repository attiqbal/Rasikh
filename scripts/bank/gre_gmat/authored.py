"""Loader for hand-authored GRE/GMAT item files in authored/*.json (2026-11-12 bank expansion).

Each file is {"exam": "gre"|"gmat", "tag": "<unique id letters>", "note": "...", "items": [...]} with item kinds:

* {"kind": "mc", "skill", "diff", "stem", "key", "wrong": [4 texts], "explanation", "stimulus"?, "passage_id"?}
  The five options are shuffled with a seeded RNG; the key must not repeat a wrong option.
* {"kind": "ds", "skill": "GM-DI-01", "diff", "stem", "s1", "s2", "key": "A".."E", "explanation"}
* {"kind": "ta", "skill": "GM-DI-02", "diff", "stem", "table": [[head...], [row...]...],
   "statements": [[text, true|false] x3], "explanation"}

Every key is an author key and the item is a draft: approval comes only through a blind-solve record in
content/<exam>/review/approvals-*.json (scripts/review/ai_compare.py).
"""
from __future__ import annotations

import json
import re
import zlib
from pathlib import Path
from typing import Any

from common import DS_OPTIONS, LETTERS, Bank, lettered

HERE = Path(__file__).resolve().parent


def files() -> list[Path]:
    return sorted((HERE / "authored").glob("*.json"))


def build(path: Path) -> tuple[Bank, dict[str, Any]]:
    doc = json.loads(path.read_text())
    bank = Bank(doc["exam"], seed=zlib.crc32(path.name.encode()), written_tag=doc["tag"])
    rng = bank.rng
    for n, it in enumerate(doc["items"], 1):
        where = f"{path.name}#{n}"
        kind = it["kind"]
        skill, diff, stem, expl = it["skill"], int(it["diff"]), it["stem"].strip(), it["explanation"].strip()
        if kind == "mc":
            wrong = [w.strip() for w in it["wrong"]]
            key = it["key"].strip()
            assert len(wrong) == 4 and key not in wrong and len(set(wrong)) == 4, where
            opts = [key, *wrong]
            rng.shuffle(opts)
            extra: dict[str, Any] = {"options": lettered(opts)}
            if it.get("stimulus"):
                extra["stimulus"] = it["stimulus"].strip()
            if it.get("passage_id"):
                extra["passage_id"] = it["passage_id"]
            q = bank.written(skill, diff, "multiple_choice", stem, LETTERS[opts.index(key)], expl, **extra)
        elif kind == "ds":
            assert it["key"] in "ABCDE" and len(it["key"]) == 1, where
            q = bank.written(skill, diff, "data_sufficiency", f"{stem}\n\n(1) {it['s1']}\n(2) {it['s2']}", it["key"],
                             expl, options=list(DS_OPTIONS), calculator_allowed=True)
        elif kind == "ta":
            st = [(t, bool(v)) for t, v in it["statements"]]
            assert len(st) == 3, where
            stem = re.sub(r"\s*For each statement, select True.*$", "", stem, flags=re.S).strip()
            rng.shuffle(st)
            q = bank.written(skill, diff, "table_analysis",
                             f"{stem}\n\nFor each statement, select Yes if it is true based on the information in the "
                             "table. Otherwise select No.", "|".join("Y" if v else "N" for _t, v in st), expl,
                             table=it["table"], statements=[t for t, _v in st], statement_options=["Yes", "No"],
                             calculator_allowed=True)
        else:
            raise AssertionError(f"{where}: unknown kind {kind}")
        q["validation_results"]["check"] = "author key (authored/" + path.name + "); blind solve decides approval"
    return bank, doc

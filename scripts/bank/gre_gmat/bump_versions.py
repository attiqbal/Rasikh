"""Pin baseline version + 1 for every GRE/GMAT item whose content changed since a git ref (invariant 4).

Usage (repo root): python3 scripts/bank/gre_gmat/build.py && python3 scripts/bank/gre_gmat/bump_versions.py <ref> \\
                   && python3 scripts/bank/gre_gmat/build.py

Run build.py once after editing a generator: items whose text changed show up in the working tree still at their old
version. This script compares them with the committed files at <ref>, ignoring review bookkeeping (status, reviewer,
tier, approval), and pins version + 1 in item_versions.json. The second build then stamps the new version, which has no
approval record, so the item is a draft until it is reviewed again.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
VERSIONS_FILE = HERE / "item_versions.json"
IGNORED = {"version", "status", "reviewer", "tier", "created_at", "updated_at"}


def content(item: dict) -> str:
    kept = {k: v for k, v in item.items() if k not in IGNORED}
    vr = dict(kept.get("validation_results") or {})
    for k in ("approval", "retired"):
        vr.pop(k, None)
    kept["validation_results"] = vr
    return json.dumps(kept, sort_keys=True)


def main(ref: str) -> None:
    pins = json.loads(VERSIONS_FILE.read_text()) if VERSIONS_FILE.exists() else {}
    bumped = 0
    for exam in ("gre", "gmat"):
        for path in sorted((ROOT / "content" / exam / "items").glob("*.json")):
            rel = path.relative_to(ROOT).as_posix()
            old = subprocess.run(["git", "show", f"{ref}:{rel}"], cwd=ROOT, capture_output=True, text=True)
            if old.returncode:
                continue
            base = {it["question_id"]: it for it in json.loads(old.stdout)["items"]}
            for it in json.loads(path.read_text())["items"]:
                prev = base.get(it["question_id"])
                if prev is None or it["version"] != prev["version"] or content(prev) == content(it):
                    continue
                pins[it["question_id"]] = prev["version"] + 1
                bumped += 1
    VERSIONS_FILE.write_text(json.dumps(dict(sorted(pins.items())), indent=1) + "\n")
    print(f"{bumped} items bumped; {len(pins)} pinned")  # noqa: T201


if __name__ == "__main__":
    main(sys.argv[1])

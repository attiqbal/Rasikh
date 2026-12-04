"""Record a new version for every item whose content changed since a baseline git ref.

Usage (repo root): python scripts/bank/bump_versions.py <reading-writing-baseline-ref> [<math-baseline-ref>]

Run it after regenerating the banks. Items whose content differs from the baseline get
baseline version + 1 in item_versions.json; the generators then stamp that version on every build,
so regeneration stays reproducible.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import gen_math  # noqa: E402
import gen_math_exam  # noqa: E402
import gen_rw  # noqa: E402
import rw_open_pd  # noqa: E402
from common import ROOT, VERSIONS_FILE  # noqa: E402

# Learning aids and bank metadata: adding them does not change the question, options or key, so existing reviews stay valid.
VOLATILE = {"version", "created_at", "updated_at", "clone_group", "hints", "solution_steps", "evidence_span", "distractor_traps"}


# Review bookkeeping: stamping a first approval on a draft does not change the question, so it needs no new version.
APPROVAL_FIELDS = {"status", "reviewer", "second_reviewer", "tier"}
FROZEN = ("approved", "published", "retired")


def content(item: dict, baseline_status: str = "draft") -> str:
    """Item text and metadata that a student or reviewer sees; provenance bookkeeping does not need a new version.

    Once a version is approved it is frozen (the importer rejects any change to it), so every field counts except
    the dates and the version itself.
    """
    if baseline_status in FROZEN:
        kept = {k: v for k, v in item.items() if k not in {"version", "created_at", "updated_at"}}
        return json.dumps(kept, sort_keys=True)
    kept = {k: v for k, v in item.items() if k not in VOLATILE | APPROVAL_FIELDS}
    kept["validation_results"] = {k: v for k, v in item.get("validation_results", {}).items()
                                  if k not in {"difficulty_basis", "approval", "key_verified_by"}}
    return json.dumps(kept, sort_keys=True)


def baseline_items(ref: str, prefix: str) -> dict[str, dict]:
    out: dict[str, dict] = {}
    names = subprocess.run(["git", "ls-tree", "--name-only", ref, "content/sat/items/"],
                           cwd=ROOT, capture_output=True, text=True, check=True).stdout.split()
    for name in names:
        if not Path(name).name.startswith(prefix):
            continue
        raw = subprocess.run(["git", "show", f"{ref}:{name}"], cwd=ROOT, capture_output=True,
                             text=True, check=True).stdout
        for it in json.loads(raw)["items"]:
            out[it["question_id"]] = it
    return out


def main(rw_ref: str, math_ref: str) -> None:
    base = {**baseline_items(rw_ref, "rw-"), **baseline_items(math_ref, "math-")}
    pinned = json.loads(VERSIONS_FILE.read_text()) if VERSIONS_FILE.exists() else {}
    fresh = [it for items in [*gen_rw.build().values(), *gen_math.build().values()] for it in items]
    fresh += gen_math_exam.build_final() + rw_open_pd.build_final()
    bumped = 0
    for it in fresh:
        old = base.get(it["question_id"])
        if old is None or content(old, old.get("status", "draft")) == content(it, old.get("status", "draft")):
            continue
        want = old["version"] + 1
        if pinned.get(it["question_id"], 0) < want:
            pinned[it["question_id"]] = want
            bumped += 1
    VERSIONS_FILE.write_text(json.dumps(dict(sorted(pinned.items())), indent=1) + "\n")
    print(f"{bumped} items bumped; {len(pinned)} pinned")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else sys.argv[1])

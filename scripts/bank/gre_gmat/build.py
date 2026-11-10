"""Build the GRE and GMAT draft banks.

Usage (from the repo root): python3 scripts/bank/gre_gmat/build.py [--check]

Writes content/gre/items/*.json and content/gmat/items/*.json (batch-001 seeds are left alone).
With --check nothing is written; the exit code is 1 if a committed file differs from what the
generators produce now (the test suite runs this).
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import di  # noqa: E402
import quant  # noqa: E402
import quant_hard_gre  # noqa: E402
import verbal_gmat  # noqa: E402
import verbal_gre  # noqa: E402
from common import ROOT, Bank, write_batch  # noqa: E402

VARIANTS = 3


def gre_quant() -> Bank:
    bank = Bank("gre", seed=2026_11_09)
    for name, skill, fmt, _gm in quant.REGISTRY:
        if fmt == "ne":  # GRE numeric entry is a minority format: one variant in three
            bank.run(skill, f"{skill}:{name}", quant.TEMPLATES[name], "ne", 1)
            bank.run(skill, f"{skill}:{name}", quant.TEMPLATES[name], "mc", VARIANTS - 1)
        else:
            bank.run(skill, f"{skill}:{name}", quant.TEMPLATES[name], fmt, VARIANTS)
    return bank


def gmat_quant() -> Bank:
    bank = Bank("gmat", seed=2026_11_10)
    for name, _skill, fmt, gm in quant.REGISTRY:
        if gm is None or fmt in ("qc", "ms"):
            continue
        bank.run(gm, f"{gm}:{name}", quant.TEMPLATES[name], "mc", VARIANTS)
    return bank


def outputs() -> dict[Path, tuple[str, str, list]]:
    gre_v = verbal_gre.build()
    gm_v = verbal_gmat.build()
    gm_di = di.build()
    return {
        ROOT / "content/gre/items/quant-generated.json": (
            "GRE-QG1", "Generated GRE Quantitative drafts: parametric templates, keys computed exactly. "
            "Three number variants per template share a clone_group. Needs subject review before approval.",
            gre_quant().items),
        ROOT / "content/gre/items/quant-written.json": (
            "GRE-QW1", "Hand-written hard GRE Quantitative drafts (difficulty 6-7) for the harder part 2. "
            "Each key is re-computed in quant_hard_gre.py at build time. Needs subject review.",
            quant_hard_gre.build().items),
        ROOT / "content/gre/items/verbal-written.json": (
            "GRE-VW1", "Hand-written GRE Verbal drafts (text completion, sentence equivalence, reading, "
            "arguments, vocabulary). Author keys: each needs an independent blind solve and review.",
            gre_v.items),
        ROOT / "content/gmat/items/quant-generated.json": (
            "GM-QG1", "Generated GMAT Quantitative drafts (problem solving, no calculator): keys computed "
            "exactly. Needs subject review before approval.", gmat_quant().items),
        ROOT / "content/gmat/items/verbal-written.json": (
            "GM-VW1", "Hand-written GMAT Verbal drafts (reading comprehension, critical reasoning). "
            "Author keys: each needs an independent blind solve and review.", gm_v.items),
        ROOT / "content/gmat/items/data-insights.json": (
            "GM-DI1", "GMAT Data Insights drafts: data sufficiency, table analysis, graphics "
            "interpretation and two-part items are generated with computed keys; multi-source sets and "
            "verbal two-part items are hand-written (author keys).", gm_di.items),
    }


def main(argv: list[str]) -> int:
    check = "--check" in argv
    bad = 0
    for path, (batch, note, items) in outputs().items():
        if check:
            import json
            want = json.dumps({"batch": batch, "status": "draft_ai_assisted", "note": note,
                               "items": items}, indent=1, ensure_ascii=False) + "\n"
            if not path.exists() or path.read_text() != want:
                print(f"stale: {path.relative_to(ROOT)}")  # noqa: T201
                bad = 1
        else:
            write_batch(path, batch, note, items)
            print(f"{path.relative_to(ROOT)}: {len(items)} items")  # noqa: T201
    return bad


if __name__ == "__main__":
    sys.exit(main(sys.argv))

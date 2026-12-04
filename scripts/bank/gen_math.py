"""Generate the Math drill-tier bank deterministically.

Run from backend/: uv run python ../scripts/bank/gen_math.py [outdir]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import bands  # noqa: E402
import math_adv as V  # noqa: E402
import math_alg as A  # noqa: E402
import math_geo as G  # noqa: E402
import math_hard as H  # noqa: E402
import math_figures as FG  # noqa: E402
import math_hard2 as H2  # noqa: E402
import math_hard4 as H4  # noqa: E402
import math_hard5 as H5  # noqa: E402
import math_psd as P  # noqa: E402
import math_topup6 as T6  # noqa: E402
import math_topup7 as T7  # noqa: E402
import s6_text  # noqa: E402
from common import ROOT, Maker, apply_approvals, apply_math_traps, apply_versions, write_batch  # noqa: E402

PLAN = [
    ("MATH-ALG-01", "M-ALG01", A.ALG01, 90), ("MATH-ALG-02", "M-ALG02", A.ALG02, 80), ("MATH-ALG-03", "M-ALG03", A.ALG03, 70),
    ("MATH-ALG-04", "M-ALG04", A.ALG04, 70), ("MATH-ALG-05", "M-ALG05", A.ALG05, 40),
    ("MATH-ADV-01", "M-ADV01", V.ADV01, 130), ("MATH-ADV-02", "M-ADV02", V.ADV02, 140), ("MATH-ADV-03", "M-ADV03", V.ADV03, 130),
    ("MATH-PSD-01", "M-PSD01", P.PSD01, 60), ("MATH-PSD-02", "M-PSD02", P.PSD02, 60), ("MATH-PSD-03", "M-PSD03", P.PSD03, 60),
    ("MATH-PSD-04", "M-PSD04", P.PSD04, 50), ("MATH-PSD-05", "M-PSD05", P.PSD05, 50), ("MATH-PSD-06", "M-PSD06", P.PSD06, 35),
    ("MATH-PSD-07", "M-PSD07", P.PSD07, 35),
    ("MATH-ADV-02", "M-ADV02H", H.HARD_ADV02, 150), ("MATH-ADV-03", "M-ADV03H", H.HARD_ADV03, 30),
    ("MATH-ALG-03", "M-ALG03H", H.HARD_ALG03, 30),
    ("MATH-GEO-01", "M-GEO01", G.GEO01, 80), ("MATH-GEO-02", "M-GEO02", G.GEO02, 70), ("MATH-GEO-03", "M-GEO03", G.GEO03, 60),
    ("MATH-GEO-04", "M-GEO04", G.GEO04, 40),
    # Added after the competitor review. Appended last so earlier item ids and numbering are untouched.
    ("MATH-ADV-02", "M-ADV02H2", H2.HARD2["MATH-ADV-02"], 60), ("MATH-ADV-03", "M-ADV03H2", H2.HARD2["MATH-ADV-03"], 40),
    ("MATH-ALG-05", "M-ALG05H2", H2.HARD2["MATH-ALG-05"], 20), ("MATH-GEO-01", "M-GEO01H2", H2.HARD2["MATH-GEO-01"], 20),
    ("MATH-GEO-02", "M-GEO02H2", H2.HARD2["MATH-GEO-02"], 12), ("MATH-GEO-04", "M-GEO04H2", H2.HARD2["MATH-GEO-04"], 20),
    ("MATH-PSD-01", "M-PSD01H2", H2.HARD2["MATH-PSD-01"], 20), ("MATH-PSD-02", "M-PSD02H2", H2.HARD2["MATH-PSD-02"], 20),
    ("MATH-PSD-03", "M-PSD03H2", H2.HARD2["MATH-PSD-03"], 15), ("MATH-PSD-05", "M-PSD05H2", H2.HARD2["MATH-PSD-05"], 25),
    # Items with a drawn figure (inline SVG built from the item's own numbers). Appended last again.
    ("MATH-ALG-02", "M-ALG02F", FG.FIGURES["MATH-ALG-02"], 10), ("MATH-ALG-03", "M-ALG03F", FG.FIGURES["MATH-ALG-03"], 14),
    ("MATH-PSD-02", "M-PSD02F", FG.FIGURES["MATH-PSD-02"], 6), ("MATH-PSD-03", "M-PSD03F", FG.FIGURES["MATH-PSD-03"], 10),
    ("MATH-PSD-04", "M-PSD04F", FG.FIGURES["MATH-PSD-04"], 8), ("MATH-GEO-02", "M-GEO02F", FG.FIGURES["MATH-GEO-02"], 8),
    ("MATH-GEO-03", "M-GEO03F", FG.FIGURES["MATH-GEO-03"], 15), ("MATH-ADV-03", "M-ADV03F", FG.FIGURES["MATH-ADV-03"], 12),
    # Coverage top-up batch 6 (2026-11-03): skills short for the Mastery plan, bands 5 to 7. Appended last again.
    ("MATH-PSD-06", "M-PSD06H3", T6.TOPUP6["MATH-PSD-06"], 30), ("MATH-PSD-07", "M-PSD07H3", T6.TOPUP6["MATH-PSD-07"], 30),
    ("MATH-ALG-05", "M-ALG05H3", T6.TOPUP6["MATH-ALG-05"], 25), ("MATH-ALG-04", "M-ALG04H3", T6.TOPUP6["MATH-ALG-04"], 15),
    ("MATH-GEO-04", "M-GEO04H3", T6.TOPUP6["MATH-GEO-04"], 10), ("MATH-PSD-04", "M-PSD04H3", T6.TOPUP6["MATH-PSD-04"], 10),
    # batch 12 (2026-11-04): hard items for the six skills that had none
    ("MATH-ADV-01", "M-ADV01H4", H4.HARD4["MATH-ADV-01"], 20), ("MATH-ALG-01", "M-ALG01H4", H4.HARD4["MATH-ALG-01"], 20),
    ("MATH-ALG-02", "M-ALG02H4", H4.HARD4["MATH-ALG-02"], 20), ("MATH-ALG-03", "M-ALG03H4", H4.HARD4["MATH-ALG-03"], 20),
    ("MATH-GEO-03", "M-GEO03H4", H4.HARD4["MATH-GEO-03"], 20), ("MATH-PSD-03", "M-PSD03H4", H4.HARD4["MATH-PSD-03"], 20),
    # batch 13 (2026-11-11): more hard items where the bank had fewest (mock capacity)
    ("MATH-ALG-01", "M-ALG01H5", H5.HARD5["MATH-ALG-01"], 20), ("MATH-ALG-04", "M-ALG04H5", H5.HARD5["MATH-ALG-04"], 20),
    ("MATH-ADV-01", "M-ADV01H5", H5.HARD5["MATH-ADV-01"], 20), ("MATH-ALG-02", "M-ALG02H5", H5.HARD5["MATH-ALG-02"], 20),
    ("MATH-ALG-03", "M-ALG03H5", H5.HARD5["MATH-ALG-03"], 20), ("MATH-PSD-04", "M-PSD04H5", H5.HARD5["MATH-PSD-04"], 20),
    # batch 14 (2026-12-03): easy and medium items where the bank was thinnest
    ("MATH-GEO-01", "M-GEO01M7", T7.TOPUP7["MATH-GEO-01"], 24), ("MATH-GEO-02", "M-GEO02M7", T7.TOPUP7["MATH-GEO-02"], 24),
    ("MATH-PSD-04", "M-PSD04M7", T7.TOPUP7["MATH-PSD-04"], 24), ("MATH-ALG-04", "M-ALG04E7", T7.TOPUP7["MATH-ALG-04"], 16),
    ("MATH-PSD-07", "M-PSD07E7", T7.TOPUP7["MATH-PSD-07"], 8),
]
# Share of integer-answer typed items emitted as multiple choice. The official tests are about 28% typed;
# the first bank was 60% typed, so about half of those items become multiple choice with generic numeric distractors.
MC_RATE = 0.6
NOTE = ("Drill tier: parametric items with machine-verified keys. Repetitive by design; not exam-grade. "
        "Approved only through content/sat/review/approvals.json (delegated AI review, provisional).")


def build(strict: bool = True) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for skill, tag, tpls, n in PLAN:
        m = Maker(skill, tag, sum(map(ord, tag)) * 7919)
        m.mc_rate = 0.0 if tag.endswith(("H2", "F")) else MC_RATE
        try:
            items = m.run(tpls, n)
        except RuntimeError:
            if strict:
                raise
            items = m.items
        out.setdefault(m.skill["domain"], []).extend(items)
    for items in out.values():
        for it in items:
            bands.apply_band(it)
        apply_math_traps(items)
        for it in items:
            s6_text.apply(it)
        apply_versions(items)
        apply_approvals(items)
    return out


if __name__ == "__main__":
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "content/sat/items"
    outdir.mkdir(parents=True, exist_ok=True)
    total = 0
    for domain, items in build(strict="--loose" not in sys.argv).items():
        name = "math-drill-" + domain.lower().replace(" ", "-").replace("--", "-") + ".json"
        write_batch(outdir / name, name[:-5], items, NOTE)
        total += len(items)
        print(domain, len(items))
    print("total", total)

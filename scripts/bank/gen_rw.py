"""Generate the hand-written Reading and Writing candidate items into content/sat/items.

Run from backend/: uv run python ../scripts/bank/gen_rw.py [outdir]
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import rw_b2a  # noqa: E402
import rw_b2b  # noqa: E402
import rw_b2c  # noqa: E402
import rw_b3a  # noqa: E402
import rw_b3b  # noqa: E402
import rw_b4  # noqa: E402
import rw_balance_cas  # noqa: E402
import rw_balance_iai1  # noqa: E402
import rw_balance_iai2  # noqa: E402
import rw_balance_iai3  # noqa: E402
import rw_balance_misc  # noqa: E402
import rw_cas1  # noqa: E402
import rw_data  # noqa: E402
import rw_eoi1  # noqa: E402
import rw_errata  # noqa: E402
import rw_errata_s6  # noqa: E402
import rw_evidence  # noqa: E402
import rw_iai3_fix  # noqa: E402
import rw_long1  # noqa: E402
import rw_long2  # noqa: E402
import rw_pass1  # noqa: E402
import rw_pass2  # noqa: E402
import rw_sec1  # noqa: E402
import rw_sec2  # noqa: E402
import rw_sec2_why  # noqa: E402
import rw_synth  # noqa: E402
import rw_topup_cas2  # noqa: E402
import rw_topup_cas3  # noqa: E402
import rw_topup_eoi2  # noqa: E402
import rw_topup_iai1  # noqa: E402
import rw_topup_iai2  # noqa: E402
import rw_topup_iai4  # noqa: E402
import rw_topup_hard  # noqa: E402
import rw_topup_eoi1  # noqa: E402
import rw_topup_iai3  # noqa: E402
import rw_topup_b8  # noqa: E402
import rw_topup_b9  # noqa: E402
import rw_topup_b10  # noqa: E402
import rw_topup_b11  # noqa: E402
import rw_topup_b12  # noqa: E402
import rw_topup_b13  # noqa: E402
import rw_topup_b14  # noqa: E402
import rw_topup_sec  # noqa: E402
import rw_topup_speech  # noqa: E402
import rw_transitions  # noqa: E402
import s6_text  # noqa: E402
from common import ROOT, apply_approvals, apply_versions, write_batch  # noqa: E402

FILES = {
    "Standard English Conventions": "standard-english-conventions",
    "Expression of Ideas": "expression-of-ideas",
    "Craft and Structure": "craft-and-structure",
    "Information and Ideas": "information-and-ideas",
}
NOTE = ("Exam-grade candidates: individually written, not parametric. Keys were checked by independent blind solves. "
        "Approved only through content/sat/review/approvals.json (delegated AI review, provisional).")


def build() -> dict[str, list[dict]]:
    parts = [
        rw_sec1.build(), rw_sec2.build(), rw_eoi1.build(), rw_synth.build(),
        rw_cas1.build(), rw_pass1.build_cas2(), rw_pass2.build_cas3(),
        rw_pass1.build_iai1(), rw_pass2.build_iai2(), rw_pass2.build_iai3(), rw_pass1.build_iai4(),
        # batch 2
        rw_b2a.sec1(), rw_b2a.sec2(), rw_b2b.sec2_mod(), rw_b2a.eoi1(), rw_b2a.cas1(),
        rw_b2b.cas2(), rw_b2c.cas3(), rw_b2b.iai1(), rw_b2c.iai2(), rw_b2c.iai3(), rw_b2b.iai4(),
        # batch 3
        rw_b3a.sec1(), rw_b3a.sec2(), rw_b3b.eoi1(), rw_b3b.cas1(),
        # long-passage items
        rw_long1.func(), rw_long1.evidence(), rw_long1.detail(), rw_long1.inference(),
        # batch 4
        rw_b4.iai4(), rw_b4.iai1(), rw_b4.cas2(), rw_b4.iai2(), rw_b4.iai3(), rw_b4.cas3(),
        # longer synthesis, cross-text and inference items (after the competitor review)
        rw_long2.synthesis(), rw_long2.cross_text(), rw_long2.inference(),
        # generated data-table items; every key is checked by a predicate over the table
        rw_data.build(),
        # coverage top-up batch 1 (2026-11-02): textual evidence and text structure, incl. public-domain excerpts
        rw_topup_iai2.literary(), rw_topup_iai2.findings(), rw_topup_cas2.literary(), rw_topup_cas2.informational(),
        # coverage top-up batch 2 (2026-11-02): rhetorical synthesis and cross-text
        rw_topup_eoi2.build(), rw_topup_cas3.build(),
        # coverage top-up batch 3 (2026-11-03): central ideas and inferences
        rw_topup_iai1.literary(), rw_topup_iai1.informational(), rw_topup_iai4.build(),
        # coverage top-up batch 4 (2026-11-03): hard words in context and conventions
        rw_topup_hard.words(), rw_topup_hard.boundaries(), rw_topup_hard.form(),
        # coverage top-up batch 5 (2026-11-03): harder quantitative evidence and transitions
        rw_topup_iai3.build(), rw_topup_eoi1.build(),
        # coverage top-up batch 7 (2026-11-03): public-domain presidential addresses; conventions second pass
        rw_topup_speech.build_cas1(), rw_topup_speech.build_cas2(), rw_topup_speech.build_iai1(),
        rw_topup_sec.boundaries(), rw_topup_sec.form(),
        # coverage top-up batch 8 (2026-11-03): synthesis, textual evidence, text structure
        rw_topup_b8.synthesis(), rw_topup_b8.findings(), rw_topup_b8.structure(),
        # coverage top-up batch 9 (2026-11-04): words, structure, synthesis, boundaries, inferences
        rw_topup_b9.words(), rw_topup_b9.structure(), rw_topup_b9.synthesis(),
        rw_topup_b9.boundaries(), rw_topup_b9.inferences(),
        # coverage top-up batch 10 (2026-11-04): structure, synthesis, textual evidence, form
        rw_topup_b10.structure(), rw_topup_b10.synthesis(), rw_topup_b10.findings(), rw_topup_b10.form(),
        # coverage top-up batch 11 (2026-11-04): the last R&W gaps
        rw_topup_b11.words(), rw_topup_b11.transitions(), rw_topup_b11.quantitative(), rw_topup_b11.boundaries(),
        rw_topup_b11.central(), rw_topup_b11.inferences(), rw_topup_b11.cross(),
        # batch 12 (2026-11-11): hard items for the harder Module 2 (mock capacity)
        *[f() for f in rw_topup_b12.ALL],
        *[f() for f in rw_topup_b13.ALL],
        *[f() for f in rw_topup_b14.ALL],
    ]
    out: dict[str, list[dict]] = {d: [] for d in FILES}
    for items in parts:
        for it in items:
            it = rw_iai3_fix.add_lead_in(it)
            it = rw_errata.apply(it)
            it = rw_errata.apply(it, rw_balance_iai3.BALANCE)
            it = rw_errata.apply(it, rw_balance_cas.BALANCE)
            it = rw_errata.apply(it, rw_balance_iai1.BALANCE)
            it = rw_errata.apply(it, rw_balance_iai2.BALANCE)
            it = rw_errata.apply(it, rw_balance_misc.BALANCE)
            it = rw_errata.apply(it, rw_errata_s6.TABLE)
            it = rw_transitions.improve(it)
            it = rw_sec2_why.apply(it)
            it = s6_text.apply(it)
            out[it["domain"]].append(rw_evidence.annotate(rw_errata.apply_band(it)))
    for items in out.values():
        apply_versions(items)
        apply_approvals(items)
    return out


def main() -> None:
    outdir = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "content" / "sat" / "items"
    outdir.mkdir(parents=True, exist_ok=True)
    for domain, items in build().items():
        write_batch(outdir / f"rw-candidate-{FILES[domain]}.json", f"rw-candidate-{FILES[domain]}", items, NOTE)
        print(domain, len(items))


if __name__ == "__main__":
    main()

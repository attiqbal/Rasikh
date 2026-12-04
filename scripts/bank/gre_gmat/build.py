"""Build the GRE and GMAT draft banks.

Usage (from the repo root): python3 scripts/bank/gre_gmat/build.py [--check]

Writes content/gre/items/*.json and content/gmat/items/*.json (batch-001 seeds are left alone).
With --check nothing is written; the exit code is 1 if a committed file differs from what the
generators produce now (the test suite runs this).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import authored  # noqa: E402
import di  # noqa: E402
import di_hard  # noqa: E402
import di_hard2  # noqa: E402
import ds_frames  # noqa: E402
import quant  # noqa: E402
import quant_frames  # noqa: E402
import quant_hard2  # noqa: E402
import quant_topup4  # noqa: E402
import quant_hard_gre  # noqa: E402
import quant_hard_tpl  # noqa: E402
import verbal_gmat  # noqa: E402
import verbal_gmat3  # noqa: E402
import verbal_gmat4  # noqa: E402
import verbal_gmat_rc3  # noqa: E402
import verbal_gre  # noqa: E402
import verbal_gre3  # noqa: E402
import verbal_gre4a  # noqa: E402
import verbal_gre4b  # noqa: E402
import verbal_gre4h  # noqa: E402
import verbal_more  # noqa: E402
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


def stories(exam: str) -> Bank:
    """Story templates, one clone group per wording. GRE: 1 numeric entry + 3 multiple choice
    per wording for numeric-entry templates, else 4 multiple choice. GMAT: 6 multiple choice."""
    bank = Bank(exam, seed=2026_11_14 if exam == "gre" else 2026_11_15, gen_tag="S")
    for name, gre, fmt, gm in quant_frames.REGISTRY:
        skill = gre if exam == "gre" else gm
        if skill is None:
            continue
        for fi, frame in enumerate(quant_frames.FRAMES[name]):
            group = f"{skill}:{name}:{fi}"
            make = (lambda f, n: (lambda r: quant_frames.TEMPLATES[n](r, f)))(frame, name)
            if exam == "gre" and fmt == "ne":
                bank.run(skill, group, make, "ne", 1, at_most=True)
                bank.run(skill, group, make, "mc", 3, at_most=True)
            else:
                bank.run(skill, group, make, "mc", 4 if exam == "gre" else 6, at_most=True)
    for it in bank.items:
        it["difficulty_initial"] = story_difficulty(it)
        it["estimated_time_seconds"] = 60 + 15 * it["difficulty_initial"]
    return bank


def story_difficulty(item: dict) -> int:
    """Author estimate by rule for story items, before any response data: small whole numbers
    make a variant easier; fractions, decimals or large numbers worked without a calculator
    make it harder. Calibration from responses replaces this later."""
    import re
    d = item["difficulty_initial"]
    nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\.?\d*", item["stem"])]
    key = item["correct_answer"]
    shown = next((o[3:] for o in item.get("options", []) if o.startswith(key + ")")), key)
    if re.search(r"\d/\d|\.\d", shown):
        d += 1
    if nums and max(nums) >= 1000 and not item.get("calculator_allowed"):
        d += 1
    if nums and max(nums) <= 20:
        d -= 1
    return max(2, min(7, d))


def data_insights_more(first: Bank) -> Bank:
    """DS story templates plus more number variants of the first DI templates. Signatures the
    first DI file already used are skipped, so nothing is repeated exactly."""
    bank = Bank("gmat", seed=2026_11_16, gen_tag="D")
    bank.seen = {k: set(v) for k, v in first.seen.items()}
    used = {k: 0 for k in "ABCDE"}
    for it in first.items:
        if it["answer_type"] == "data_sufficiency":
            used[it["correct_answer"]] += 1
    for tmpl, frames in ds_frames.TEMPLATES:
        for fi, frame in enumerate(frames):
            make = (lambda f, t: (lambda r: t(r, f)))(frame, tmpl)
            bank.run("GM-DI-01", f"GM-DI-01:{tmpl.__name__}:{fi}", di.spread_keys(di.consistent(make), used),
                     "ds", 3, at_most=True)
    for t in di.DS_TEMPLATES:
        bank.run("GM-DI-01", f"GM-DI-01:{t.__name__}", di.spread_keys(di.consistent(t), used), "ds", 3, at_most=True)
    for skill, templates in (("GM-DI-02", di.TA_TEMPLATES), ("GM-DI-03", di.GI_TEMPLATES), ("GM-DI-04", di.TP_TEMPLATES)):
        for t in templates:
            bank.run(skill, f"{skill}:{t.__name__}", t, "seq", 5, at_most=True)
    for it in bank.items:
        it.setdefault("calculator_allowed", True)
    return bank


def outputs() -> dict[Path, tuple[str, str, list]]:
    gre_v = verbal_gre.build()
    gm_v = verbal_gmat.build()
    gm_di = di.build()
    gm_di2 = data_insights_more(gm_di)
    out = {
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
        ROOT / "content/gre/items/quant-stories.json": (
            "GRE-QS1", "GRE Quantitative story drafts: each template has several wordings (one clone group "
            "per wording), keys computed exactly. Needs subject review before approval.", stories("gre").items),
        ROOT / "content/gmat/items/quant-stories.json": (
            "GM-QS1", "GMAT Quantitative story drafts (problem solving, no calculator): several wordings per "
            "template for wording variety, keys computed exactly. Needs subject review.", stories("gmat").items),
        ROOT / "content/gmat/items/data-insights-2.json": (
            "GM-DI2", "More GMAT Data Insights drafts: data sufficiency stories keyed by enumeration (checked "
            "against a much larger domain), and more variants of the table, graphics and two-part templates.",
            gm_di2.items),
        ROOT / "content/gre/items/verbal-written-2.json": (
            "GRE-VW2", "Second batch of hand-written GRE Verbal drafts (text completion, sentence equivalence, "
            "reading). Author keys: each needs an independent blind solve and review.", verbal_more.gre().items),
        ROOT / "content/gmat/items/verbal-written-2.json": (
            "GM-VW2", "Second batch of hand-written GMAT Verbal drafts (critical reasoning, reading). Author keys: "
            "each needs an independent blind solve and review.", verbal_more.gmat().items),
        ROOT / "content/gmat/items/data-insights.json": (
            "GM-DI1", "GMAT Data Insights drafts: data sufficiency, table analysis, graphics "
            "interpretation and two-part items are generated with computed keys; multi-source sets and "
            "verbal two-part items are hand-written (author keys).", gm_di.items),
        # 2026-11-11 expansion (mocks and thin spots): hard maths, hard Data Insights, GMAT verbal batch 3
        ROOT / "content/gre/items/quant-hard-2.json": (
            "GRE-QH2", "Second batch of hand-written hard GRE Quantitative drafts (difficulty 6-7) for the harder "
            "part 2. Each key is re-computed in quant_hard2.py at build time. Needs subject review.",
            quant_hard2.build_gre().items),
        ROOT / "content/gmat/items/quant-hard.json": (
            "GM-QH1", "Hand-written hard GMAT Quantitative drafts (problem solving, no calculator, difficulty 6-7). "
            "Each key is re-computed in quant_hard2.py at build time. Needs subject review.",
            quant_hard2.build_gmat().items),
        ROOT / "content/gmat/items/data-insights-hard.json": (
            "GM-DIH", "Hard GMAT Data Insights drafts: data sufficiency keys computed by enumeration, table, graph, "
            "two-part and multi-source answers computed from the data; verbal two-part items are author keys.",
            di_hard.build().items),
        ROOT / "content/gre/items/verbal-written-3.json": (
            "GRE-VW3", "Third batch of hand-written GRE Verbal drafts (completions, sentence equivalence, reading on 14 "
            "passages, argument evaluation), weighted to hard. Author keys: each needs an independent blind solve.",
            verbal_gre3.build().items),
        ROOT / "content/gmat/items/verbal-written-3.json": (
            "GM-VW3", "Third batch of hand-written GMAT Verbal drafts: 130 critical reasoning and 84 reading items "
            "on 24 passages, weighted to hard. Author keys: each needs an independent blind solve and review.",
            verbal_gmat3.build().items + verbal_gmat_rc3.build().items),
        # 2026-11-11 expansion round 2 (band gaps for more distinct mocks)
        ROOT / "content/gre/items/verbal-written-4.json": (
            "GRE-VW4", "Fourth batch of hand-written GRE Verbal drafts: easy (difficulty 2-3), medium (4-5) and hard "
            "(6-7) completions, sentence equivalence, reading on 34 passages and argument evaluation. Author keys: "
            "each needs an independent blind solve.",
            verbal_gre4a.build().items + verbal_gre4b.build().items + verbal_gre4h.build().items),
        ROOT / "content/gre/items/quant-hard-3.json": (
            "GRE-QH3", "Third batch of hard GRE Quantitative drafts from 30 templates (difficulty 6-7). Keys are "
            "computed and checked in quant_hard_tpl.py at build time. Needs subject review.",
            quant_hard_tpl.build().items),
        ROOT / "content/gmat/items/data-insights-hard-2.json": (
            "GM-DIH2", "Second batch of hard GMAT Data Insights drafts: hand-written data sufficiency checked by "
            "enumeration, table, graph, two-part and multi-source answers computed from the data.",
            di_hard2.build().items),
        ROOT / "content/gmat/items/verbal-written-4.json": (
            "GM-VW4", "Fourth batch of hand-written GMAT Verbal drafts: easy and hard critical reasoning and reading. "
            "Author keys: each needs an independent blind solve and review.",
            verbal_gmat4.build().items),
        # 2026-12-03 top-up: thinnest quantitative skills, easy to hard
        ROOT / "content/gre/items/quant-topup-4.json": (
            "GRE-QT4", "GRE Quantitative top-up drafts for the thinnest skills (exponents and functions, fractions "
            "and estimation, quantitative comparison, data interpretation, coordinate geometry). Keys are recomputed "
            "in quant_topup4.py at build time. Needs a blind solve and subject review.",
            quant_topup4.build_gre().items),
        ROOT / "content/gmat/items/quant-topup-4.json": (
            "GM-QT4", "GMAT Quantitative top-up drafts: mental maths and estimation (no calculator). Keys are "
            "recomputed in quant_topup4.py at build time. Needs a blind solve and subject review.",
            quant_topup4.build_gmat().items),
    }
    # 2026-11-12 expansion: hand-authored files in authored/*.json, one output file each
    for path in authored.files():
        bank, doc = authored.build(path)
        out[ROOT / f"content/{doc['exam']}/items/authored-{path.stem}.json"] = (
            f"{doc['exam'].upper()}-A-{doc['tag']}", doc["note"], bank.items)
    return out


AUDIT = json.loads((Path(__file__).resolve().parent / "audit_bands.json").read_text())
VERSIONS_FILE = Path(__file__).resolve().parent / "item_versions.json"
PINS: dict[str, int] = json.loads(VERSIONS_FILE.read_text()) if VERSIONS_FILE.exists() else {}


def apply_pins(items: list[dict]) -> list[dict]:
    """Stamp the pinned version on items whose generated content changed after approval (invariant 4).

    scripts/bank/gre_gmat/bump_versions.py records baseline version + 1 here; generators emit version 1, so the pin
    keeps a regeneration reproducible. A pinned version has no approval record, so the item is a draft until reviewed."""
    for it in items:
        pin = PINS.get(it["question_id"])
        if pin is not None and pin > it["version"]:
            it["version"] = pin
    return items


def apply_audit_bands(items: list[dict]) -> list[dict]:
    """One band lower where the 2026-11-11 blind solve found an item easier than tagged
    (scripts/review/audit_bands.py). difficulty_basis stays "author"."""
    for it in items:
        band = AUDIT["bands"].get(it["question_id"])
        if band is not None and band != it["difficulty_initial"]:
            vr = it.setdefault("validation_results", {})
            vr["difficulty_before_audit"] = it["difficulty_initial"]
            vr["difficulty_review"] = AUDIT["method"]
            it["difficulty_initial"] = band
    return items


def _exam_of(question_id: str) -> str:
    return {"GRE": "gre", "GM": "gmat"}[question_id.split("-")[0]]


def apply_rewrites(items: list[dict]) -> list[dict]:
    """Swap in the rewritten version of an item (content/<exam>/review/rewrites-*.json, a full item at version + 1).

    A rewrite is a new version of a published-immutable question (invariant 4); it starts as draft and needs its own
    review record before it is approved."""
    cache: dict[str, dict[str, dict]] = {}
    for n, it in enumerate(items):
        exam = _exam_of(it["question_id"])
        if exam not in cache:
            cache[exam] = {}
            for f in sorted((ROOT / "content" / exam / "review").glob("rewrites*.json")):
                cache[exam].update(json.loads(f.read_text())["items"])
        new = cache[exam].get(it["question_id"])
        if new is not None and new["version"] > it["version"]:
            items[n] = new
    return items


def apply_retirements(items: list[dict]) -> list[dict]:
    """Mark items listed in content/<exam>/review/retired-*.json as retired (exact duplicates, bad items)."""
    cache: dict[str, dict[str, str]] = {}
    for it in items:
        exam = _exam_of(it["question_id"])
        if exam not in cache:
            cache[exam] = {}
            for f in sorted((ROOT / "content" / exam / "review").glob("retired*.json")):
                cache[exam].update(json.loads(f.read_text())["items"])
        if it["question_id"] in cache[exam]:
            it["status"] = "retired"
            it.setdefault("validation_results", {})["retired"] = cache[exam][it["question_id"]]
    return items


def apply_approvals(items: list[dict]) -> list[dict]:
    """Stamp `approved` on every item whose current version is in a content/<exam>/review/approvals-*.json record.

    Same rule as scripts/bank/common.py for the SAT bank: a record names the exact version a reviewer approved, so an
    edit (new version) returns the item to draft until it is reviewed again (invariant 4)."""
    records: dict[str, list[dict]] = {}
    for it in items:
        exam = _exam_of(it["question_id"])
        if exam not in records:
            files = sorted((ROOT / "content" / exam / "review").glob("approvals*.json"))
            records[exam] = [json.loads(f.read_text()) for f in files]
        rec = next((r for r in records[exam] if r["items"].get(it["question_id"]) == it["version"]), None)
        if rec is None:
            continue
        it["status"] = "approved"
        it["reviewer"] = rec["reviewer"]
        it.setdefault("validation_results", {})["approval"] = {
            "approval_id": rec["approval_id"], "date": rec["date"], "method": rec["method_id"], "provisional": True}
        if it.get("tier") == "exam_grade_candidate" and not it.get("clone_group"):
            it["tier"] = "exam_grade"  # individually written and independently solved; provisional until pilot statistics
    return items


def stamp_batch001(check: bool) -> int:
    """batch-001.json files are hand-kept (not generated): stamp approvals into them in place."""
    bad = 0
    for exam in ("gre", "gmat"):
        path = ROOT / "content" / exam / "items" / "batch-001.json"
        doc = json.loads(path.read_text())
        apply_rewrites(doc["items"])
        apply_retirements(doc["items"])
        apply_approvals(doc["items"])
        want = json.dumps(doc, indent=2, ensure_ascii=False) + "\n"
        if check:
            if path.read_text() != want:
                print(f"stale: {path.relative_to(ROOT)}")  # noqa: T201
                bad = 1
        else:
            path.write_text(want)
    return bad


def main(argv: list[str]) -> int:
    check = "--check" in argv
    bad = 0
    for path, (batch, note, items) in outputs().items():
        apply_pins(items)
        apply_audit_bands(items)
        apply_rewrites(items)
        apply_retirements(items)
        apply_approvals(items)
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
    return bad | stamp_batch001(check)


if __name__ == "__main__":
    sys.exit(main(sys.argv))

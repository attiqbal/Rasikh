"""Build the CFA course structure for Levels I, II and III from the blueprints.

Run from backend/:  uv run python ../scripts/bank/cfa/build_structure.py [--check]

Writes per level (content/<level>/):
  learning_path.json            subjects (topics) -> units -> skills, with the suggested study order
  lessons/<SKILL>.json          lesson outlines; worked examples come from the code-checked families
  formula_sheet.json            formulas with a worked numeric example that code evaluates
  flashcard_source/decks.json         one deck per topic (concept cards plus formula cards)
  blueprint/mock_forms.json     how a typical mock is put together from the official weights
Everything is generated, so rerun after changing the data files; --check fails if a file is stale.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_level1 as b1  # noqa: E402
import finmath as fm  # noqa: E402
import level1_families as lf  # noqa: E402
import structure_cards as cards  # noqa: E402
import structure_formulas as formulas  # noqa: E402
import structure_units as su  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
LEVELS = {"cfa-l1": ("CFA1", formulas.L1, cards.L1), "cfa-l2": ("CFA2", formulas.L2, cards.L2),
          "cfa-l3": ("CFA3", formulas.L3, cards.L3)}
SHORT = {"cfa-l1": "CFA Level I", "cfa-l2": "CFA Level II", "cfa-l3": "CFA Level III"}
COPYRIGHT = "Original text written for Examutor. No CFA Institute or prep-provider text."


def _ncdf(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


SAFE = {"sqrt": math.sqrt, "exp": math.exp, "log": math.log, "ncdf": _ncdf, "sum": sum, "len": len,
        "zip": zip, "abs": abs, "max": max, "min": min, "range": range, "enumerate": enumerate,
        "prod": math.prod}


def evaluate(expr: str, given: dict, with_fm: bool = False) -> float:
    """Evaluate a worked-example expression on the given values (no builtins)."""
    env = {"__builtins__": {}, **SAFE, **given}
    if with_fm:
        env["fm"] = fm
    return float(eval(expr, env))  # noqa: S307 - our own data files, no builtins


def sig(x: float, digits: int = 8) -> float:
    return float(f"{x:.{digits}g}")


def load(level: str, name: str) -> dict:
    return json.loads((ROOT / "content" / level / "blueprint" / name).read_text())


def skills_of(level: str) -> list[dict]:
    return load(level, "skills.json")["skills"]


def weights_of(level: str) -> list[dict]:
    return load(level, "test_structure.json")["topic_weights"]


def dump(data: object) -> str:
    return json.dumps(data, indent=1, ensure_ascii=False) + "\n"


# ----------------------------------------------------------------------------- learning path
def learning_path(level: str) -> dict:
    prefix = LEVELS[level][0]
    sk = skills_of(level)
    by_topic: dict[str, list[dict]] = {}
    for s in sk:
        by_topic.setdefault(s["section"], []).append(s)
    weights = {w["topic"]: w for w in weights_of(level)}
    names = {s["section"]: s["domain"] for s in sk}
    order, note = su.STUDY_ORDER[level]
    topics = [t for t in order if t in by_topic]
    assert set(topics) == set(by_topic), (level, set(by_topic) - set(topics))
    subjects = []
    for topic in topics:
        listing = by_topic[topic]
        units = []
        used: list[int] = []
        for n, (title, summary, positions) in enumerate(su.UNITS[level][topic], start=1):
            used += positions
            units.append({"id": f"{prefix}-{topic}-U{n}", "title": title, "summary": summary,
                          "basics": [], "skills": [listing[p - 1]["skill_id"] for p in positions]})
        assert sorted(used) == list(range(1, len(listing) + 1)), (level, topic, sorted(used))
        w = weights.get(topic)
        subject = {"id": topic, "name": names[topic],
                   "goal": f"{len(listing)} modules in {len(units)} units.",
                   "weight": w["weight"] if w else None, "units": units}
        if level == "cfa-l3" and topic in ("PMP", "PMK", "PWP"):
            subject["pathway"] = True
        subjects.append(subject)
    return {"path_version": "cfa-path-v1", "exam": level,
            "note": "Learn teaches in this order: per topic, units in teaching order, then a unit check "
                    "(a mixed practice set). Every skill appears in exactly one unit. "
                    "Checked by backend/tests/test_cfa_structure.py.",
            "study_order": topics, "study_order_note": note,
            "pathways_choose_one": level == "cfa-l3", "subjects": subjects}


# ----------------------------------------------------------------------------- lessons
def worked_examples() -> dict[str, list[dict]]:
    """One code-computed example per family, grouped by skill name."""
    out: dict[str, list[dict]] = {}
    for fam in lf.FAMILIES:
        rnd = random.Random(f"lesson-{fam.__name__}")
        spec = None
        for _ in range(50):
            spec = fam(rnd)
            if spec is not None:
                break
        assert spec is not None, fam.__name__
        steps = [s.strip() + ("" if s.strip().endswith(".") else ".")
                 for s in spec["explanation"].replace("? ", "?|").split(". ") if s.strip()]
        out.setdefault(spec["skill"], []).append({
            "type": "worked_example", "title": f"Worked example: {fam.__name__.replace('_', ' ')}",
            "problem": spec["stem"], "steps": steps + [f"Computed in code and checked a second way: {b1.fmt(spec['fmt'], spec['correct'])}."],
            "answer": b1.fmt(spec["fmt"], spec["correct"])})
    return out


def lessons(level: str) -> dict[str, dict]:
    prefix, flist, _ = LEVELS[level]
    sk = skills_of(level)
    weights = {w["topic"]: w["weight"] for w in weights_of(level)}
    names = {s["name"]: s for s in sk}
    examples = worked_examples() if level == "cfa-l1" else {}
    by_skill_formula: dict[str, list[tuple]] = {}
    for f in flist:
        assert f[0] in names, (level, "formula skill not found", f[0])
        by_skill_formula.setdefault(f[0], []).append(f)
    out: dict[str, dict] = {}
    for s in sk:
        blocks: list[dict] = [{
            "type": "text", "title": "Where this fits",
            "body": f"This lesson is about \"{s['name']}\" in {s['domain']}, which carries "
                    f"{weights.get(s['section'], 'a share of the exam')} of {SHORT[level]}."}]
        fs = by_skill_formula.get(s["name"], [])
        if fs:
            blocks.append({"type": "key_points", "title": "Formulas to know",
                           "items": [f"{f[1]}: {f[2]}" for f in fs]})
        ex = examples.get(s["name"], []) if level == "cfa-l1" else []
        blocks += ex[:2]
        has_content = bool(fs or ex)
        blocks.append({"type": "text", "title": "Status",
                       "body": "Outline only. The full explanation, more worked examples and a unit "
                               "check are still being written, and every lesson is reviewed before "
                               "students see it."})
        blocks.append({"type": "checkpoint", "title": "Try one yourself",
                       "prompt": "Here is a practice question on this skill."})
        out[s["skill_id"]] = {
            "lesson_id": f"LESSON-{s['skill_id']}", "version": 1,
            "status": "draft" if has_content else "skeleton", "skill_id": s["skill_id"],
            "title": s["name"], "summary": f"{s['domain']}: {s['name']}.",
            "minutes": 10 if ex else 8, "provenance": "original_ai_assisted",
            "author": "Claude (AI-assisted outline)", "copyright_declaration": COPYRIGHT,
            "blocks": blocks}
    return out


# ----------------------------------------------------------------------------- formula sheet
def formula_sheet(level: str) -> dict:
    prefix, flist, _ = LEVELS[level]
    names = {s["name"]: s for s in skills_of(level)}
    rows = []
    for i, (skill, name, expr, symbols, use, given, compute, cross) in enumerate(flist, start=1):
        s = names[skill]
        result = evaluate(compute, given)
        ex = {"given": given, "compute": compute, "result": sig(result)}
        if cross:
            other = evaluate(cross, given, with_fm=True)
            assert math.isclose(result, other, rel_tol=1e-7, abs_tol=1e-9), (name, result, other)
            ex["cross_check"] = cross
        rows.append({"formula_id": f"{prefix}-F{i:03d}", "topic": s["section"], "skill_id": s["skill_id"],
                     "name": name, "expression": expr, "symbols": symbols, "use": use, "example": ex})
    return {"sheet_version": "formulas-v1", "exam": level,
            "note": "A revision aid in Examutor's own wording. It is not the exam's own formula list, and "
                    "the real exam may give or withhold any formula. Each example is evaluated by code "
                    "(see backend/tests/test_cfa_structure.py).",
            "formulas": rows}


# ----------------------------------------------------------------------------- flashcards
def flashcards(level: str) -> dict:
    prefix, _, clist = LEVELS[level]
    names = {s["name"]: s for s in skills_of(level)}
    sheet = formula_sheet(level)["formulas"]
    decks: dict[str, list[dict]] = {}
    for skill, front, back in clist:
        s = names[skill]
        decks.setdefault(s["section"], []).append(
            {"skill_id": s["skill_id"], "kind": "concept", "front": front, "back": back})
    for f in sheet:
        decks.setdefault(f["topic"], []).append(
            {"skill_id": f["skill_id"], "kind": "formula", "front": f"Formula: {f['name']}",
             "back": f"{f['expression']}. {f['use']}"})
    domain = {s["section"]: s["domain"] for s in skills_of(level)}
    out = []
    for topic in su.STUDY_ORDER[level][0]:
        if topic not in decks:
            continue
        cs = []
        for n, c in enumerate(decks[topic], start=1):
            cs.append({"card_id": f"{prefix}-{topic}-C{n:03d}", **c})
        out.append({"deck_id": f"{prefix}-{topic}", "topic": topic, "name": domain[topic], "cards": cs})
    return {"deck_version": "cfa-decks-v1", "exam": level, "status": "draft",
            "note": "Original wording. Draft until reviewed; cards come from the concept list and the formula sheet.",
            "decks": out}


def study_decks(level: str) -> dict[str, dict]:
    """The flashcard source in the shape the study-deck loader reads (learn/decks.py).

    One deck per topic. A topic with fewer than four cards cannot make a quiz, so such topics
    are gathered into one "Short topics" deck. Concept cards are `rule` cards, formula cards
    `formula`; a deck holding both is a `formula` deck ("Formulas and facts"). Card ids are
    kept, so a learner's review history keeps pointing at the same card. Draft until reviewed.
    """
    src = flashcards(level)
    prefix = LEVELS[level][0]

    def deck(deck_id: str, title: str, blurb: str, cards: list[dict]) -> dict:
        seen: set[str] = set()
        rows = []
        for c in cards:
            if c["back"] in seen:  # a quiz needs every answer to be different
                continue
            seen.add(c["back"])
            rows.append({"id": c["card_id"], "v": 1, "level": "medium", "skill": c["skill_id"],
                         "front": c["front"], "back": c["back"]})
        kinds = {c["kind"] for c in cards}
        return {"id": deck_id, "exam": level, "kind": "formula" if "formula" in kinds else "rule",
                "title": title, "blurb": blurb, "skills": sorted({r["skill"] for r in rows}),
                "version": 1, "status": "draft", "source": "original",
                "review": {"reviewed_by": None, "reviewed_at": None}, "cards": rows}

    out: dict[str, dict] = {}
    short: list[dict] = []
    for d in src["decks"]:
        if len(d["cards"]) < 4:
            short += d["cards"]
            continue
        out[d["deck_id"].lower()] = deck(
            d["deck_id"].lower(), d["name"], f"Key ideas and formulas for {d['name']}.", d["cards"])
    if len(short) >= 4:
        did = f"{prefix}-short-topics".lower()
        out[did] = deck(did, "Short topics", "Cards for topics with only a few of their own.", short)
    return out


# ----------------------------------------------------------------------------- mock forms
def largest_remainder(total: int, shares: dict[str, float]) -> dict[str, int]:
    s = sum(shares.values())
    raw = {k: total * v / s for k, v in shares.items()}
    base = {k: int(math.floor(v)) for k, v in raw.items()}
    left = total - sum(base.values())
    for k in sorted(raw, key=lambda k: (-(raw[k] - base[k]), list(shares).index(k)))[:left]:
        base[k] += 1
    return base


def mock_forms(level: str) -> dict:
    ts = load(level, "test_structure.json")
    mids = {w["topic"]: w["midpoint"] for w in ts["topic_weights"]}
    if level == "cfa-l1":
        sessions = []
        for sess in ts["sessions"]:
            counts = largest_remainder(sess["questions"], {t: mids[t] for t in sess["topics"]})
            sessions.append({"session": sess["session"], "questions": sess["questions"],
                             "minutes": sess["minutes"], "topic_counts": counts})
        forms = [{"form_id": "typical", "sessions": sessions}]
        rules = ["Non-adaptive: every candidate sees the same kind of form.",
                 "Three options per question; no negative marking.",
                 "Questions are free to revisit inside a session."]
    elif level == "cfa-l2":
        sets = largest_remainder(ts["item_sets"], mids)
        flat = [t for t in mids for _ in range(sets[t])]
        sessions = []
        for n in (1, 2):
            mine = flat[n - 1::2]
            counts: dict[str, int] = {}
            for t in mine:
                counts[t] = counts.get(t, 0) + 1
            sessions.append({"session": n, "item_sets": len(mine), "questions": 4 * len(mine),
                             "minutes": ts["sessions"][n - 1]["minutes"], "topic_sets": counts})
        forms = [{"form_id": "typical", "item_sets": sets, "sessions": sessions}]
        rules = ["Each item set is a case (a vignette with exhibits) followed by four questions.",
                 "Topics are mixed across both sessions.",
                 "Three options per question."]
    else:
        pathway_mid = 32.5
        core_mids = {t: mids[t] for t in ("AA", "PC", "PM", "DRM", "ETH")}
        sets = largest_remainder(22, {**core_mids, "PATH": pathway_mid})
        split = {"AA": (2, 2), "PC": (2, 2), "PM": (0, 1), "DRM": (2, 1), "ETH": (1, 2), "PATH": (4, 3)}
        for t, (a, b) in split.items():
            assert a + b == sets[t], (t, sets[t])
        forms = []
        for code in ("PMP", "PMK", "PWP"):
            items, essays = [], []
            for t, (a, b) in split.items():
                topic = code if t == "PATH" else t
                items += [topic] * a
                essays += [topic] * b
            s1 = {"item_sets": items[0::2], "essay_sets": essays[1::2]}
            s2 = {"item_sets": items[1::2], "essay_sets": essays[0::2]}
            sess = []
            for n, s in ((1, s1), (2, s2)):
                sess.append({"session": n, "minutes": ts["sessions"][n - 1]["minutes"],
                             "item_sets": len(s["item_sets"]), "essay_sets": len(s["essay_sets"]),
                             "points": 12 * (len(s["item_sets"]) + len(s["essay_sets"])),
                             "item_set_topics": s["item_sets"], "essay_set_topics": s["essay_sets"]})
            forms.append({"form_id": f"typical-{code}", "pathway": code, "sessions": sess})
        rules = ["A candidate sits core topics plus one chosen pathway.",
                 "Each set is worth 12 points: an item set has four questions of three points; an essay set has constructed-response questions.",
                 "Constructed responses get a labelled practice mark (ADR 0002); item sets are marked by code."]
        sets = {**{k: v for k, v in sets.items() if k != "PATH"}, "pathway": sets["PATH"]}
        forms[0]["topic_sets"] = sets
    return {"mock_version": "cfa-mock-v1", "exam": level,
            "note": "A typical mock built from the midpoint of each official weight range. Real forms "
                    "vary inside the ranges; this is Examutor's own blueprint, not an official one.",
            "rules": rules, "topic_ranges": {w["topic"]: w["weight"] for w in ts["topic_weights"]},
            "forms": forms}


# ----------------------------------------------------------------------------- main
def outputs() -> dict[Path, str]:
    out: dict[Path, str] = {}
    for level in LEVELS:
        base = ROOT / "content" / level
        out[base / "learning_path.json"] = dump(learning_path(level))
        out[base / "formula_sheet.json"] = dump(formula_sheet(level))
        out[base / "flashcard_source" / "decks.json"] = dump(flashcards(level))
        for name, sd in study_decks(level).items():
            out[base / "flashcards" / f"{name}.json"] = dump(sd)
        out[base / "blueprint" / "mock_forms.json"] = dump(mock_forms(level))
        for skill_id, lesson in lessons(level).items():
            out[base / "lessons" / f"{skill_id}.json"] = dump(lesson)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    args = ap.parse_args()
    outs = outputs()
    if args.check:
        stale = [str(p.relative_to(ROOT)) for p, t in outs.items() if not p.exists() or p.read_text() != t]
        assert not stale, f"stale generated files, rerun build_structure.py: {stale[:5]}"
        print("structure up to date:", len(outs), "files")
        return
    for p, t in outs.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(t)
    print("wrote", len(outs), "files")


if __name__ == "__main__":
    main()

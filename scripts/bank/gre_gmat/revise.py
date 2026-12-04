"""Revise published GMAT items as new versions (GMAT content audit S6, 2026-12-04).

Usage (repo root): python3 scripts/bank/gre_gmat/revise.py
then:              python3 scripts/bank/gre_gmat/build.py

A published question is immutable (invariant 4). Every item this script changes becomes the next
version of its id, written in full to content/gmat/review/rewrites-2026-12-04.json, status draft,
with its approval record dropped. build.py swaps the rewrite in; the item stays out of mocks and
practice until a new review record names the new version. Run it once on a clean build (it refuses
to run when the rewrites file already exists; delete the file and rebuild to start again).

What it does, by audit finding:
  F6   re-draws the 52 generated items whose keys piled on one letter (new statements, keys by enumeration)
  F7   six ds_compare items with identical statements, 12 ds_change explanations quoting raw decimals,
       numeric options put in ascending order (key letter follows)
  F10  re-tags 43 critical-reasoning items filed as reading (new skills GM-VR-06 and GM-VR-07)
  F8, F9, F11, F13  verbal and ambiguity edits from revisions/*.json (hand-written patches)
"""
from __future__ import annotations

import copy
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import revise_di  # noqa: E402
from common import LETTERS, ROOT  # noqa: E402
from ds_frames import TEMPLATES  # noqa: E402

BATCH = "revise-2026-12-04"
DATE = "2026-12-04"
OUT = ROOT / "content/gmat/review/rewrites-2026-12-04.json"
PATCH_DIR = Path(__file__).resolve().parent / "revisions"


def load_base() -> dict[str, dict]:
    out: dict[str, dict] = {}
    for f in sorted((ROOT / "content/gmat/items").glob("*.json")):
        for it in json.loads(f.read_text())["items"]:
            out[it["question_id"]] = it
    return out


def revise(it: dict, note: str, checked: str, **changes) -> dict:
    """The next version of `it`: draft, no approval, with what changed and how the key was checked."""
    new = copy.deepcopy(it)
    new.update(changes)
    new["version"] = it["version"] + 1
    new["status"] = "draft"
    new.pop("reviewer", None)
    new["updated_at"] = DATE
    if new.get("tier") == "exam_grade":
        new["tier"] = "exam_grade_candidate"
    vr = new.setdefault("validation_results", {})
    vr.pop("approval", None)
    vr["key_verified_by"] = checked
    vr["revision"] = {"batch": BATCH, "from_version": it["version"], "note": note}
    return new


# ------------------------------------------------------------------ F7: ascending numeric options
_UNIT = re.compile(r"\s*(%|[a-zA-Z$°²/ .]+)$")


def parse_option(text: str) -> Fraction | None:
    t = text.strip().replace(",", "").replace("$", "").replace("−", "-")
    t = t.rstrip("%").strip()
    t = re.sub(r"\s+[A-Za-z][A-Za-z/ .]*$", "", t)
    m = re.fullmatch(r"(-?\d+)\s+(\d+)/(\d+)", t)
    try:
        if m:
            w, n, d = int(m[1]), int(m[2]), int(m[3])
            return Fraction(w) + (1 if w >= 0 else -1) * Fraction(n, d)
        return Fraction(t)
    except (ValueError, ZeroDivisionError):
        return None


LETTER_REF = re.compile(r"\((?:[A-E])\)|\b(?:option|choice|answer)s?\s+\(?[A-E]\b|\b[A-E]\)")


def sort_options(it: dict) -> dict | None:
    """New options and key for an item whose numeric options are out of order, or None."""
    if it.get("answer_type") != "multiple_choice" or not it.get("options") or it["status"] == "retired":
        return None
    if it["section"] == "verbal_reasoning":
        return None
    texts = [re.sub(r"^[A-F]\) ", "", o) for o in it["options"]]
    vals = [parse_option(t) for t in texts]
    if None in vals or len(set(vals)) != len(vals) or vals == sorted(vals):
        return None
    blob = " ".join([it["stem"], it.get("explanation", ""), *it.get("solution_steps", []), *texts])
    if LETTER_REF.search(blob):
        return None
    order = sorted(range(len(vals)), key=lambda i: vals[i])
    old_key = LETTERS.index(it["correct_answer"])
    new_opts = [f"{LETTERS[n]}) {texts[i]}" for n, i in enumerate(order)]
    new_key = LETTERS[order.index(old_key)]
    return {"options": new_opts, "correct_answer": new_key}


def sorted_version(it: dict, fields: dict) -> dict:
    return revise(it, "numeric options put in ascending order, as on the real test; the key letter follows its value",
                  "key letter re-derived from the unchanged correct option; needs an independent blind solve", **fields)


# ------------------------------------------------------------------ F7: ds_change explanation
def fix_change(it: dict) -> dict | None:
    m = re.search(r"\(here (-?[\d.]+)%\)", it["explanation"])
    if not m:
        return None
    v = float(m[1])
    shown = f"{v:g}%" if abs(v - round(v)) < 1e-9 else f"about {v:.1f}%"
    expl = it["explanation"].replace(m[0], f"(here {shown})")
    return revise(it, "explanation no longer quotes a raw ground-truth decimal",
                  "wording only; key unchanged and re-checked by enumeration in revise_di", explanation=expl)


# ------------------------------------------------------------------ F6: re-drawn DS and two-part items
def redraw_di(base: dict[str, dict]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    seen_stems = {it["stem"] for it in base.values()}
    frames_of = {fn.__name__: frames for fn, frames in TEMPLATES}
    for name, (fn, _frames) in revise_di.FAMILIES.items():
        ids = sorted(q for q, it in base.items() if (it.get("clone_group") or "").startswith(f"GM-DI-01:{name}:"))
        assert len(ids) == 12, (name, len(ids))
        for n, qid in enumerate(ids):
            it = base[qid]
            fi = int(it["clone_group"].rsplit(":", 1)[1])
            want = revise_di.KEY_PLAN[name][n]
            for attempt in range(40):
                q = fn(revise_di.rng_for(f"{qid}:{attempt}"), frames_of[name][fi], want)
                if q.stem not in seen_stems:
                    break
            else:
                raise RuntimeError(qid)
            seen_stems.add(q.stem)
            diff = q.diff
            out[qid] = revise(it, "statements re-drawn so the answer key is spread over A to E in this family",
                              "computed in scripts/bank/gre_gmat (key found by enumerating every case the statements allow)",
                              stem=q.stem, explanation=q.explanation, correct_answer=q.key, difficulty_initial=diff)
    for name, fn in (("tp_profit", revise_di.tp_profit), ("tp_rates", revise_di.tp_rates)):
        ids = sorted(q for q, it in base.items() if it.get("clone_group") == f"GM-DI-04:{name}")
        assert len(ids) == 8, (name, len(ids))
        used: dict[str, int] = {}
        for qid in ids:
            it = base[qid]
            for attempt in range(60):
                q = fn(revise_di.rng_for(f"{qid}:{attempt}"), {k for k, c in used.items() if c >= 2})
                if q.stem not in seen_stems:
                    break
            else:
                raise RuntimeError(qid)
            seen_stems.add(q.stem)
            used[q.key] = used.get(q.key, 0) + 1
            out[qid] = revise(it, "options re-drawn so the correct pair sits in different places in this family",
                              "computed in scripts/bank/gre_gmat (every pair of options tried; exactly one satisfies the conditions)",
                              stem=q.stem, explanation=q.explanation, correct_answer=q.key,
                              options=[f"{LETTERS[i]}) {o}" for i, o in enumerate(q.options)])
    # six ds_compare items: two different statements each, keys by enumeration (revise_di.verify_compare)
    revise_di.verify_compare()
    ids = sorted(q for q, it in base.items() if it.get("clone_group") == "GM-DI-01:ds_compare")
    assert len(ids) == len(revise_di.COMPARE) == 6
    from di import DS_EXPL
    for qid, (stem, t1, t2, key) in zip(ids, revise_di.COMPARE):
        it = base[qid]
        out[qid] = revise(it, "the two statements said the same thing; replaced with two different statements",
                          "computed in scripts/bank/gre_gmat (key found by enumerating every case the statements allow)",
                          stem=f"{stem}\n\n(1) {t1}\n(2) {t2}", correct_answer=key,
                          explanation=f"{revise_di._WHY[key]} {DS_EXPL[key]}",
                          difficulty_initial=3 + (1 if key in "CE" else 0))
    return out


# ------------------------------------------------------------------ F10: critical reasoning filed as reading
RETAG = {
    "GM-VR-07": [f"GM-VR-01-AC20{n:02d}" for n in range(1, 11)] + [f"GM-VR-01-AV300{n}" for n in range(1, 6)]
    + [f"GM-VR-02-AC10{n}" for n in (14, 15, 16, 17, 18)],
    "GM-VR-06": [f"GM-VR-02-AC20{n:02d}" for n in range(1, 11)] + [f"GM-VR-02-AC100{n}" for n in range(1, 10)]
    + [f"GM-VR-02-AC10{n}" for n in (10, 11, 12, 13)],
}


def retag(base: dict[str, dict]) -> dict[str, dict]:
    out = {}
    for skill, ids in RETAG.items():
        for qid in ids:
            it = base[qid]
            out[qid] = revise(it, "critical reasoning item filed as reading comprehension; moved to its own skill",
                              "key and wording unchanged; skill and domain re-tagged", skill_id=skill,
                              domain="Critical Reasoning")
    return out


# ------------------------------------------------------------------ hand-written patches
def patches(base: dict[str, dict]) -> dict[str, dict]:
    """revisions/*.py: PATCHES = {question_id: (note, {letter: new option text}, new explanation or None)}.
    The key letter never moves; the new text replaces the option under that letter."""
    import importlib
    out: dict[str, dict] = {}
    for f in sorted(PATCH_DIR.glob("*.py")):
        if f.name.startswith("_"):
            continue
        mod = importlib.import_module(f"revisions.{f.stem}")
        for qid, (note, opts, expl) in getattr(mod, "PATCHES", {}).items():
            assert qid not in out, qid
            it = base[qid]
            options = list(it["options"])
            for letter, text in opts.items():
                i = LETTERS.index(letter)
                assert i < len(options) and options[i].startswith(letter + ") "), (qid, letter)
                options[i] = f"{letter}) {text}"
            fields: dict = {"options": options}
            if expl:
                fields["explanation"] = expl
            out[qid] = revise(it, note, "wording revised by hand, key letter unchanged and re-read; needs an independent blind solve",
                              **fields)
        for qid, (note, change) in getattr(mod, "FIELD_PATCHES", {}).items():
            assert qid not in out, qid
            it = base[qid]
            fields = change(it) if callable(change) else change
            assert all(fields[k] != it[k] for k in fields), qid
            out[qid] = revise(it, note, "ambiguity removed; key re-computed from the changed data and unchanged; needs an independent blind solve",
                              **fields)
    return out


def difficulty(base: dict[str, dict]) -> dict[str, dict]:
    from revisions.fixes import DIFFICULTY
    out = {}
    for qid, band in DIFFICULTY.items():
        it = base[qid]
        new = revise(it, f"difficulty band {it['difficulty_initial']} to {band}: a plain item read at the higher band in the audit",
                     "difficulty re-tagged by hand; key and wording unchanged", difficulty_initial=band)
        new["validation_results"]["difficulty_before_review"] = it["difficulty_initial"]
        out[qid] = new
    return out


def merge(*parts: dict[str, dict], base: dict[str, dict]) -> dict[str, dict]:
    """Later parts re-revise earlier ones on top of the same new version (one version bump per id)."""
    out: dict[str, dict] = {}
    for part in parts:
        for qid, new in part.items():
            if qid in out:
                prev = out[qid]
                changed = {k: v for k, v in new.items() if new[k] != base[qid].get(k) and k not in ("validation_results",)}
                prev.update(changed)
                prev["version"] = base[qid]["version"] + 1
                notes = prev["validation_results"]["revision"]["note"] + "; " + new["validation_results"]["revision"]["note"]
                prev["validation_results"]["revision"]["note"] = notes
            else:
                out[qid] = new
    return out


def main() -> int:
    if OUT.exists():
        print(f"{OUT} exists: delete it and rebuild first")  # noqa: T201
        return 1
    base = load_base()
    parts = [redraw_di(base), retag(base)]
    parts.append({q: n for q, it in base.items() if (n := fix_change(it)) and it.get("clone_group", "").startswith("GM-DI-01:ds_change")})
    parts.append(patches(base))
    parts.append(difficulty(base))
    # ascending options last so a patched item is sorted too: apply to the patched version
    merged = merge(*parts, base=base)
    for qid, it in base.items():
        fields = sort_options(merged.get(qid, it))
        if fields is None:
            continue
        if qid in merged:
            merged[qid].update(fields)
            rev = merged[qid]["validation_results"]["revision"]
            rev["note"] += "; numeric options in ascending order"
        else:
            merged[qid] = sorted_version(it, fields)
    OUT.write_text(json.dumps({"note": "Revised 2026-12-04 after the GMAT content audit S6 (scripts/bank/gre_gmat/revise.py): "
                               "one new version each, draft until re-reviewed.", "items": merged},
                              indent=1, ensure_ascii=False) + "\n")
    kinds: dict[str, int] = {}
    for it in merged.values():
        kinds[it["validation_results"]["revision"]["note"][:60]] = kinds.get(it["validation_results"]["revision"]["note"][:60], 0) + 1
    print(len(merged), "items revised")  # noqa: T201
    for k, v in sorted(kinds.items()):
        print(v, k)  # noqa: T201
    return 0


if __name__ == "__main__":
    sys.exit(main())

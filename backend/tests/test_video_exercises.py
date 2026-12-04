"""The video exercise sets must say how many approved items back them (audit S6-12)."""
import json
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _approved_by_skill() -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for path in sorted((REPO / "content/sat/items").glob("*.json")):
        for it in json.loads(path.read_text())["items"]:
            if it["status"] == "approved":
                out.setdefault(it["skill_id"], []).append(it)
    return out


def test_pool_size_matches_the_bank() -> None:
    path = REPO / "content/sat/exercises/video-exercises.json"
    sets = json.loads(path.read_text())["exercises"]
    items = _approved_by_skill()
    stale = []
    for entry in sets:
        ex = entry.get("exercise")
        if not ex:
            continue
        pool = items[entry["skill_id"]]
        lo, hi = ex["difficulty_min"], ex["difficulty_max"]
        band = [i for i in pool if lo <= i["difficulty_initial"] <= hi]
        if ex.get("pool_size") != len(band):
            stale.append(entry["video"])
        if entry["kind"] == "traps":
            seen = Counter(c for i in pool for c in (i.get("distractor_traps") or {}).values())
            codes = sorted(seen)
            assert ex.get("trap_codes_in_pool") == codes, entry["video"]
    assert not stale, (f"pool_size is stale for {len(stale)} sets; "
                       "run python3 scripts/bank/make_video_exercises.py --refresh")

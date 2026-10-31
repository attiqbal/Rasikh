"""Traps that catch me: `trap-profile-v1`, a per-student count of traps from practice answers.

For every answered practice question whose wrong options carry trap codes, each code on a wrong
option counts as *offered* once; if the student chose that option, it also counts as *caught*.
A trap is called out as one of the student's top traps only after it caught them at least
MIN_CAUGHT times, so a single slip does not label anyone. Deterministic, recomputed from the
answer log on every request, nothing stored. A study aid: it feeds no score, routing or mastery.
"""

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.modules.assessment.service import practice_choices
from app.modules.learn import traps
from app.modules.question_bank import service as qb

METHOD = "trap-profile-v1"
MIN_CAUGHT = 3
TOP = 3


def counts(db: Session, student_id: UUID) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = {}
    cache: dict[UUID, dict[str, str]] = {}
    for vid, answer, correct in practice_choices(db, student_id):
        if vid not in cache:
            qv = qb.get_version(db, vid)
            cache[vid] = qb.trap_codes(qv) if qv is not None else {}
        codes = cache[vid]
        for code in set(codes.values()):
            out.setdefault(code, {"offered": 0, "caught": 0})["offered"] += 1
        if not correct and answer in codes:
            out[codes[answer]]["caught"] += 1
    return out


def profile(raw: dict[str, dict[str, int]], spotting: dict[str, dict[str, int]],
            library: list[traps.Trap]) -> dict[str, Any]:
    pages = {t.code: t for t in library}
    zero_c, zero_s = {"offered": 0, "caught": 0}, {"asked": 0, "named": 0}

    def rank(code: str) -> tuple[int, float, str]:
        c = raw.get(code, zero_c)
        return (-c["caught"], -(c["caught"] / c["offered"]) if c["offered"] else 0.0, code)

    order = sorted(set(raw) | set(spotting), key=rank)
    rows: list[dict[str, Any]] = []
    for code in order:
        c, s = raw.get(code, zero_c), spotting.get(code, zero_s)
        rows.append({"code": code, "name": pages[code].name if code in pages else None,
                     "has_page": code in pages, "offered": c["offered"], "caught": c["caught"],
                     "spot_asked": s["asked"], "spot_named": s["named"]})
    top = [code for code in order if raw.get(code, zero_c)["caught"] >= MIN_CAUGHT][:TOP]
    return {"method_version": METHOD, "min_caught": MIN_CAUGHT, "top": top, "traps": rows,
            "misses_with_traps": sum(raw.get(code, zero_c)["caught"] for code in order)}

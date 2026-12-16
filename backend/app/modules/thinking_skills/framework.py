"""The thinking framework: moves, routines and reflection choices (content/thinking).

Rasikh-authored and versioned (`VERSION`). Arabic text is marked `needs_review` until a Qatari
Arabic teacher has checked it. Moves link to the QNCF competency codes already tagged on WS2
standards, so a teacher sees which moves fit the standard the class is working on.
"""

import json
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

PATH = Path(__file__).resolve().parents[4] / "content" / "thinking" / "framework.json"
EVIDENCE = ("strong", "moderate", "mixed", "promising")
QNCF = frozenset({"communication", "creative_thinking", "critical_thinking", "inquiry_research",
                  "problem_solving", "cooperation", "numeracy", "linguistic"})
LANGS = ("en", "ar")


class FrameworkError(ValueError):
    pass


@dataclass(frozen=True)
class Move:
    code: str
    competencies: tuple[str, ...]
    evidence: str
    bands: tuple[str, ...]
    name: dict[str, str]
    prompt: dict[str, str]


@dataclass(frozen=True)
class Routine:
    code: str
    moves: tuple[str, ...]
    evidence: str
    bands: tuple[str, ...]
    minutes: int
    origin: str
    name: dict[str, str]
    steps: dict[str, tuple[str, ...]]


@dataclass(frozen=True)
class Choice:
    code: str
    text: dict[str, str]


@dataclass(frozen=True)
class Framework:
    version: str
    text_status: dict[str, str]
    bands: dict[str, tuple[int, int]]
    moves: tuple[Move, ...]
    routines: tuple[Routine, ...]
    goals: tuple[Choice, ...]
    strategies: tuple[Choice, ...]
    outcomes: tuple[Choice, ...]
    next_steps: tuple[Choice, ...]
    calibration_messages: dict[str, dict[str, str]]

    def band_of(self, grade: int) -> str:
        for code, (lo, hi) in self.bands.items():
            if lo <= grade <= hi:
                return code
        raise FrameworkError(f"no band for grade {grade}")

    def moves_for(self, grade: int, competencies: Iterable[str] | None = None) -> list[Move]:
        band = self.band_of(grade)
        wanted = set(competencies) if competencies is not None else None
        return [m for m in self.moves if band in m.bands
                and (wanted is None or wanted & set(m.competencies))]

    def routines_for(self, grade: int, moves: Iterable[str] | None = None) -> list[Routine]:
        band = self.band_of(grade)
        wanted = set(moves) if moves is not None else None
        return [r for r in self.routines if band in r.bands
                and (wanted is None or wanted & set(r.moves))]

    def routine(self, code: str) -> Routine | None:
        return next((r for r in self.routines if r.code == code), None)

    def codes(self, kind: str) -> frozenset[str]:
        group: Sequence[Choice] = {"goal": self.goals, "strategy": self.strategies,
                                   "outcome": self.outcomes, "next": self.next_steps}[kind]
        return frozenset(c.code for c in group)


def _texts(d: Any, where: str) -> dict[str, str]:
    if not isinstance(d, dict) or any(not isinstance(d.get(lang), str) or not d[lang].strip()
                                      for lang in LANGS):
        raise FrameworkError(f"{where}: needs non-empty en and ar text")
    return {lang: d[lang] for lang in LANGS}


def _choices(items: list[dict[str, Any]], where: str) -> tuple[Choice, ...]:
    out = tuple(Choice(i["code"], _texts(i, f"{where}.{i['code']}")) for i in items)
    if len({c.code for c in out}) != len(out):
        raise FrameworkError(f"{where}: duplicate codes")
    return out


def parse(raw: dict[str, Any]) -> Framework:
    """Build and check a framework. Every move and routine needs both languages, a known
    evidence level, known bands, and (moves) QNCF competencies; routines use known moves."""
    bands = {k: (int(v[0]), int(v[1])) for k, v in raw["bands"].items()}
    moves = []
    for m in raw["moves"]:
        where = f"move {m['code']}"
        if m["evidence"] not in EVIDENCE or not set(m["bands"]) <= set(bands):
            raise FrameworkError(f"{where}: unknown evidence level or band")
        if not m["competencies"] or not set(m["competencies"]) <= QNCF:
            raise FrameworkError(f"{where}: competencies must be QNCF codes")
        moves.append(Move(m["code"], tuple(m["competencies"]), m["evidence"], tuple(m["bands"]),
                          _texts(m["name"], where), _texts(m["prompt"], where)))
    move_codes = {m.code for m in moves}
    if len(move_codes) != len(moves):
        raise FrameworkError("duplicate move codes")
    routines = []
    for r in raw["routines"]:
        where = f"routine {r['code']}"
        if r["evidence"] not in EVIDENCE or not set(r["bands"]) <= set(bands):
            raise FrameworkError(f"{where}: unknown evidence level or band")
        if not r["moves"] or not set(r["moves"]) <= move_codes:
            raise FrameworkError(f"{where}: unknown moves")
        steps = r["steps"]
        if any(not steps.get(lang) for lang in LANGS) or len(steps["en"]) != len(steps["ar"]):
            raise FrameworkError(f"{where}: steps need matching en and ar lists")
        routines.append(Routine(r["code"], tuple(r["moves"]), r["evidence"], tuple(r["bands"]),
                                int(r["minutes"]), r["origin"], _texts(r["name"], where),
                                {lang: tuple(steps[lang]) for lang in LANGS}))
    if len({r.code for r in routines}) != len(routines):
        raise FrameworkError("duplicate routine codes")
    ref = raw["reflection"]
    msgs = {k: _texts(v, f"calibration {k}") for k, v in raw["calibration_messages"].items()}
    return Framework(raw["version"], dict(raw["text_status"]), bands, tuple(moves),
                     tuple(routines), _choices(ref["goals"], "goals"),
                     _choices(ref["strategies"], "strategies"), _choices(ref["outcomes"],
                                                                         "outcomes"),
                     _choices(ref["next"], "next"), msgs)


@cache
def load() -> Framework:
    return parse(json.loads(PATH.read_text(encoding="utf-8")))


def move_json(m: Move) -> dict[str, Any]:
    return {"code": m.code, "competencies": list(m.competencies), "evidence": m.evidence,
            "bands": list(m.bands), "name": m.name, "prompt": m.prompt}


def routine_json(r: Routine) -> dict[str, Any]:
    return {"code": r.code, "moves": list(r.moves), "evidence": r.evidence,
            "bands": list(r.bands), "minutes": r.minutes, "origin": r.origin, "name": r.name,
            "steps": {k: list(v) for k, v in r.steps.items()}}


def choices_json(cs: Sequence[Choice]) -> list[dict[str, str]]:
    return [{"code": c.code, **c.text} for c in cs]

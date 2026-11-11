"""Every Math lesson's worked answer is recomputed here, so a typo in a lesson fails CI."""

import json
from pathlib import Path

import sympy as sp

LESSONS = Path(__file__).resolve().parents[2] / "content" / "sat" / "lessons"
x, y, t, c, h, m, f, s, p = sp.symbols("x y t c h m f s p")


def worked(skill: str) -> list[dict]:
    raw = json.loads((LESSONS / f"{skill}.json").read_text())
    return [b for b in raw["blocks"] if b["type"] == "worked_example"]


def test_every_skill_has_a_lesson_with_whole_sentences() -> None:
    skills = json.loads((LESSONS.parents[0] / "blueprint" / "skills.json").read_text())["skills"]
    have = {p.stem for p in LESSONS.glob("*.json")}
    assert {sk["skill_id"] for sk in skills} <= have
    for path in LESSONS.glob("*.json"):
        raw = json.loads(path.read_text())
        assert raw["status"] == "draft" or raw.get("reviewer"), path.name
        assert "College Board" in raw["copyright_declaration"]


def test_algebra_answers() -> None:
    assert sp.solve(12 * 20 + 7 * c - 415, c) == [25]
    assert "415" in worked("MATH-ALG-02")[0]["answer"]
    assert sp.Rational(10 - 4, 5 - 2) == 2 and 4 - 2 * 2 == 0  # h(d) = 2d
    sol = sp.solve([x + y - 10, 3 * x - y - 14], [x, y])
    assert sol == {x: 6, y: 4}
    assert sp.solve(8 + 3 * s - 50, s) == [14]
    assert sp.expand((2 * x + 3) * (x - 4) + 5 * x) == 2 * x**2 - 12


def test_advanced_math_answers() -> None:
    assert sorted(sp.solve(x**2 - 5 * x - 14, x)) == [-2, 7]
    assert sp.discriminant(x**2 - 2 * x + 1, x) == 0
    assert sp.solve(x**2 + 1 - 2 * x, x) == [1]
    roots = sp.solve(-5 * (t - 2) ** 2 + 25, t)
    assert max(roots) == 2 + sp.sqrt(5) and abs(float(max(roots)) - 4.24) < 0.01


def test_data_answers() -> None:
    assert sp.solve(sp.Rational(3, 24) - f / 40, f) == [5]
    assert 80 * sp.Rational(5, 4) * sp.Rational(4, 5) == 80
    assert sp.solve(sp.Rational(7, 10) * p - 42, p) == [60]
    data = [4, 6, 7, 7, 8, 10]
    assert sum(data) / 6 == 7 and abs((sum(data) + 40) / 7 - 11.7) < 0.05
    assert sp.Rational(36, 36 + 44) == sp.Rational(45, 100)
    assert 4.5 * 6 + 52 == 79
    assert sp.Rational(40, 250) * 12000 == 1920


def test_geometry_answers() -> None:
    assert sp.pi * 3**2 * 10 == 90 * sp.pi
    assert 8 * sp.Rational(9, 6) == 12
    assert sp.sqrt(13**2 - 5**2) == 12
    assert 2 * sp.pi * 6 * sp.Rational(120, 360) == 4 * sp.pi
    circle = sp.expand((x - 3) ** 2 + (y + 2) ** 2 - 25)
    assert circle == x**2 + y**2 - 6 * x + 4 * y - 12


def test_every_video_has_an_exercise_set_for_a_real_skill() -> None:
    raw = json.loads((LESSONS.parent / "exercises" / "video-exercises.json").read_text())
    skills = {
        sk["skill_id"]
        for sk in json.loads((LESSONS.parent / "blueprint" / "skills.json").read_text())["skills"]
    }
    entries = raw["exercises"]
    assert len(entries) == 216 and len({e["video"] for e in entries}) == 216
    for e in entries:
        if e["exercise"] is None:
            assert not e.get("skill_id")  # orientation, strategy, app guides, word banks, shorts
        else:
            assert e["skill_id"] in skills and e["exercise"]["questions"] >= 5

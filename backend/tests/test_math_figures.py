# ruff: noqa: E501, S314
"""Checks on Math items that carry a drawn figure.

The SVG files are our own generated content, not untrusted input, so the XML parser warning does not apply.
The key checks work from the alt text alone (the same numbers a screen reader gets) so they do not trust the generator.
"""
import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import sympy as sp

ITEMS_DIR = Path(__file__).resolve().parents[2] / "content" / "sat" / "items"
ITEMS = [it for f in sorted(ITEMS_DIR.glob("math-drill-*.json")) for it in json.loads(f.read_text())["items"]]


def _key_text(it: dict) -> str:
    if it["answer_type"] != "multiple_choice":
        return str(it["correct_answer"])
    return next(o for o in it["options"] if o.startswith(it["correct_answer"] + ")"))[3:]

# ---------------------------------------------------------------- items with a figure
FIGURE_ITEMS = [it for it in ITEMS if "figure" in it]
SAFE_TAGS = {"svg", "rect", "path", "circle", "text", "clipPath", "g"}


def _pairs(text: str) -> list[tuple[int, int]]:
    return [(int(a), int(b)) for a, b in re.findall(r"\((-?\d+), (-?\d+)\)", text)]


def _nums(text: str) -> list[int]:
    return [int(n) for n in re.findall(r"-?\d+", text)]


def test_figure_items_exist_and_carry_alt_text() -> None:
    assert len(FIGURE_ITEMS) >= 80
    for it in FIGURE_ITEMS:
        assert it["figure"]["alt_text"].strip() and it["figure"]["svg"].startswith("<svg"), it["question_id"]


def test_figures_are_plain_shapes_with_no_scripts_links_or_images() -> None:
    """The web app shows the SVG through an <img> tag, but the file should still be inert."""
    for it in FIGURE_ITEMS:
        root = ET.fromstring(it["figure"]["svg"])
        for el in root.iter():
            assert el.tag.split("}")[-1] in SAFE_TAGS, (it["question_id"], el.tag)
            assert not any(a.lower().startswith("on") or "href" in a.lower() for a in el.attrib), it["question_id"]


def test_figures_never_state_the_answer_in_words() -> None:
    for it in FIGURE_ITEMS:
        assert not re.search(r"\b(answer|slope is|equals)\b", it["figure"]["alt_text"], re.I), it["question_id"]


def test_labelled_points_in_alt_text_are_drawn_in_the_svg() -> None:
    for it in FIGURE_ITEMS:
        for x, y in _pairs(it["figure"]["alt_text"]):
            assert f"({x}, {y})" in it["figure"]["svg"] or "marked" in it["figure"]["alt_text"], it["question_id"]


def test_marked_points_are_drawn_where_the_alt_text_says() -> None:
    """Slope items mark two lattice points without labels: check the circles sit on those coordinates."""
    for it in FIGURE_ITEMS:
        if it["clone_group"] != "MATH-ALG-03:fig_slope":
            continue
        root = ET.fromstring(it["figure"]["svg"])
        circles = [(float(c.get("cx")), float(c.get("cy"))) for c in root.iter() if c.tag.endswith("circle")]
        want = []
        for x, y in _pairs(it["figure"]["alt_text"]):
            want.append((round(40 + (x + 6) / 12 * (340 - 40 - 14), 1), round(14 + (6 - y) / 12 * (300 - 14 - 30), 1)))
        assert sorted(circles) == sorted(want), it["question_id"]


def test_figure_keys_agree_with_the_givens_in_the_alt_text() -> None:
    """Re-derive each key from the alt text alone (the same numbers a screen reader gets), not from the generator."""
    for it in FIGURE_ITEMS:
        alt, group, key = it["figure"]["alt_text"], it["clone_group"].split(":")[1], _key_text(it)
        if group == "fig_slope":
            (x1, y1), (x2, y2) = _pairs(alt)
            assert sp.Rational(y2 - y1, x2 - x1) == sp.Rational(key), it["question_id"]
        elif group == "fig_line_value":
            (x1, y1), (x2, y2) = _pairs(alt)
            t = int(re.search(r"x-coordinate is (-?\d+)", it["stem"]).group(1))  # type: ignore[union-attr]
            assert y1 + sp.Rational(y2 - y1, x2 - x1) * (t - x1) == sp.Rational(key), it["question_id"]
        elif group == "fig_hypotenuse":
            a, b = _nums(alt)[:2]
            assert sp.sqrt(a * a + b * b) == int(key), it["question_id"]
        elif group == "fig_missing_leg":
            a, c = _nums(alt)[:2]
            assert sp.sqrt(c * c - a * a) == int(key), it["question_id"]
        elif group == "fig_similar_triangles":
            p, q, r = _nums(alt)[:3]
            assert sp.Rational(r * (p + q), p) == sp.Rational(key), it["question_id"]
        elif group == "fig_bar_percent":
            counts = [int(n) for n in re.findall(r": (\d+)", alt)]
            name = re.search(r"chose (\w+)\?", it["stem"]).group(1)  # type: ignore[union-attr]
            count = int(re.search(rf"{name}: (\d+)", alt).group(1))  # type: ignore[union-attr]
            assert sp.Rational(count * 100, sum(counts)) == sp.Rational(key.rstrip("%")), it["question_id"]
        elif group in ("fig_bar_median", "fig_bar_mean"):
            freqs = [int(n) for n in re.findall(r": (\d+) students", alt)]
            data = [v for v, f in enumerate(freqs, 1) for _ in range(f)]
            want = sp.Rational(sum(data), len(data)) if group == "fig_bar_mean" else sp.nsimplify(float(sp.Rational(sorted(data)[(len(data) - 1) // 2] + sorted(data)[len(data) // 2], 2)))
            assert want == sp.nsimplify(key), it["question_id"]
        elif group == "fig_scatter_predict":
            (x1, y1), (x2, y2) = _pairs(alt)
            t = int(re.search(r"is (\d+)\?", it["stem"]).group(1))  # type: ignore[union-attr]
            assert y2 + sp.Rational(y2 - y1, x2 - x1) * (t - x2) == sp.Rational(key), it["question_id"]
        elif group in ("fig_parabola_a", "fig_parabola_extreme"):
            (p, _), (q, _), (_, c) = _pairs(alt)
            a = sp.Rational(c, p * q)
            if group == "fig_parabola_a":
                assert a == int(key), it["question_id"]
            else:
                assert a * (sp.Rational(p + q, 2) - p) * (sp.Rational(p + q, 2) - q) == int(key), it["question_id"]
        elif group == "fig_trig_ratio":
            a, b, c = _nums(alt.split("Right triangle ABC")[1])[:3]
            ratio = re.search(r"value of (\w+) A", it["stem"]).group(1)  # type: ignore[union-attr]
            assert {"sin": sp.Rational(a, c), "cos": sp.Rational(b, c), "tan": sp.Rational(a, b)}[ratio] == sp.Rational(key), it["question_id"]
        elif group == "fig_equation_of_line":
            (_, b), (_, y1) = _pairs(alt)
            want = f"y = {'' if y1 - b == 1 else '-' if y1 - b == -1 else y1 - b}x" + (f" {'+' if b > 0 else '-'} {abs(b)}" if b else "")
            assert want == key, it["question_id"]

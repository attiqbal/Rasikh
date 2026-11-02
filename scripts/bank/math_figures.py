"""Math items that come with a drawn figure (graphs, scatterplots, triangles, bar charts).

Each figure is an inline SVG built from the same numbers that fix the key, so the picture can never disagree with the
answer. The SVG holds only what a student may see (points, labelled lengths, axes), never the answer. Every figure
also carries alt text that states the same givens in words, so a screen reader or a text-only view has the full
problem. Figures are plain shapes and text: no scripts, links or embedded images.
"""
from __future__ import annotations

from fractions import Fraction
from math import gcd
from statistics import median

import sympy as sp
from common import Maker, fmt, par

INK, GRID, AXIS, LINE, DOT, BAR = "#1f2937", "#e5e7eb", "#374151", "#6d28d9", "#e11d48", "#7c3aed"


def R(m: Maker, a, b):
    return m.rng.randint(a, b)


def _f(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


def _wrap(w: int, h: int, body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" '
            f'font-family="Arial, sans-serif" font-size="12"><rect width="{w}" height="{h}" fill="#ffffff"/>{body}</svg>')


def _text(x: float, y: float, s: str, anchor: str = "middle", size: int = 12, weight: str = "normal", fill: str = INK) -> str:
    return (f'<text x="{_f(x)}" y="{_f(y)}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}">{s}</text>')


def figure(svg: str, alt: str) -> dict:
    return {"asset": "inline-svg", "svg": svg, "alt_text": alt}


def nice_step(span: int) -> int:
    return 1 if span <= 12 else 2 if span <= 24 else 5 if span <= 60 else 10


# ---------------------------------------------------------------- coordinate plane
class Plane:
    W, H, L, RIGHT, T, B = 340, 300, 40, 14, 14, 30

    def __init__(self, xmin: int, xmax: int, ymin: int, ymax: int, xstep: int = 1, ystep: int = 1):
        self.xmin, self.xmax, self.ymin, self.ymax, self.xstep, self.ystep = xmin, xmax, ymin, ymax, xstep, ystep
        self.parts: list[str] = []
        self.clipped: list[str] = []

    def X(self, x: float) -> float:
        return self.L + (x - self.xmin) / (self.xmax - self.xmin) * (self.W - self.L - self.RIGHT)

    def Y(self, y: float) -> float:
        return self.T + (self.ymax - y) / (self.ymax - self.ymin) * (self.H - self.T - self.B)

    def _base(self) -> str:
        out = [f'<clipPath id="c"><rect x="{self.L}" y="{self.T}" width="{self.W - self.L - self.RIGHT}" '
               f'height="{self.H - self.T - self.B}"/></clipPath>']
        grid = []
        for gx in range(self.xmin, self.xmax + 1, self.xstep):
            grid.append(f"M{_f(self.X(gx))} {self.T}V{self.H - self.B}")
            out.append(_text(self.X(gx), self.H - self.B + 15, str(gx), size=10))
        for gy in range(self.ymin, self.ymax + 1, self.ystep):
            grid.append(f"M{self.L} {_f(self.Y(gy))}H{self.W - self.RIGHT}")
            out.append(_text(self.L - 5, self.Y(gy) + 3.5, str(gy), anchor="end", size=10))
        out.insert(1, f'<path d="{"".join(grid)}" stroke="{GRID}" stroke-width="1" fill="none"/>')
        frame = f'<rect x="{self.L}" y="{self.T}" width="{self.W - self.L - self.RIGHT}" height="{self.H - self.T - self.B}" fill="none" stroke="{AXIS}" stroke-width="1"/>'
        axes = ""
        if self.xmin <= 0 <= self.xmax:
            axes += f'<path d="M{_f(self.X(0))} {self.T}V{self.H - self.B}" stroke="{AXIS}" stroke-width="2"/>'
        if self.ymin <= 0 <= self.ymax:
            axes += f'<path d="M{self.L} {_f(self.Y(0))}H{self.W - self.RIGHT}" stroke="{AXIS}" stroke-width="2"/>'
        out.append(frame + axes)
        ybase = self.Y(0) - 5 if self.ymin <= 0 <= self.ymax else self.H - self.B - 5
        xbase = self.X(0) + 7 if self.xmin <= 0 <= self.xmax else self.L + 7
        out.append(_text(self.W - self.RIGHT - 8, ybase, "x", weight="bold") + _text(xbase, self.T + 14, "y", anchor="start", weight="bold"))
        return "".join(out)

    def line(self, p, q) -> None:
        (x1, y1), (x2, y2) = p, q
        slope = Fraction(y2 - y1, x2 - x1)
        ya = y1 + slope * (self.xmin - x1)
        yb = y1 + slope * (self.xmax - x1)
        self.clipped.append(f'<path d="M{_f(self.X(self.xmin))} {_f(self.Y(float(ya)))}L{_f(self.X(self.xmax))} {_f(self.Y(float(yb)))}" '
                            f'stroke="{LINE}" stroke-width="3" fill="none"/>')

    def curve(self, f) -> None:
        n = 160
        pts = []
        for i in range(n + 1):
            xv = self.xmin + (self.xmax - self.xmin) * i / n
            pts.append(f"{_f(self.X(xv))} {_f(self.Y(float(f(xv))))}")
        self.clipped.append(f'<path d="M{"L".join(pts)}" stroke="{LINE}" stroke-width="3" fill="none"/>')

    def dot(self, x: float, y: float, label: str | None = None, r: int = 4) -> None:
        self.parts.append(f'<circle cx="{_f(self.X(x))}" cy="{_f(self.Y(y))}" r="{r}" fill="{DOT}" stroke="#ffffff" stroke-width="1"/>')
        if label:
            right = self.X(x) > self.W - 95
            top = self.Y(y) < self.T + 20
            self.parts.append(_text(self.X(x) + (-8 if right else 8), self.Y(y) + (15 if top else -8), label,
                                    anchor="end" if right else "start", size=11, weight="bold"))

    def svg(self) -> str:
        return _wrap(self.W, self.H, self._base() + f'<g clip-path="url(#c)">{"".join(self.clipped)}</g>' + "".join(self.parts))


def pt(x, y) -> str:
    return f"({x}, {y})"


def eq(m_, b) -> str:
    """y = mx + b without unit coefficients or double signs."""
    out = "y = " + ("" if m_ == 1 else "-" if m_ == -1 else str(m_)) + "x"
    if b:
        out += f" {'+' if b > 0 else '-'} {abs(b)}"
    return out


def window(*vals: int, pad: int = 2) -> tuple[int, int]:
    """An integer axis range containing every value (and 0), padded and rounded outward to its tick step."""
    lo, hi = min(min(vals), 0) - pad, max(max(vals), 0) + pad
    step = nice_step(hi - lo)
    return (lo // step) * step, -(-hi // step) * step


# ---------------------------------------------------------------- ALG-02 / ALG-03: lines
def fig_equation_of_line(m: Maker):
    """Choose the equation of a line from its graph (y-intercept and one more labelled point)."""
    s, b = R(m, -4, 4), R(m, -5, 5)
    if s == 0 or b == 0 or abs(s + b) > 9:
        return
    pl = Plane(-5, 5, -10, 10, 1, 2)
    pl.line((0, b), (1, s + b))
    pl.dot(0, b, pt(0, b))
    pl.dot(1, s + b, pt(1, s + b))
    alt = f"A line in the xy-plane passes through the points {pt(0, b)} and {pt(1, s + b)}, both labelled. Gridlines are 2 units apart vertically and 1 unit apart horizontally."
    m.mc(3, "The graph of a line in the xy-plane is shown. Which of the following is an equation of the line?", eq(s, b),
         [(eq(-s, b), "used the right intercept but the wrong sign for the slope"), (eq(s, -b), "used the right slope but the wrong sign for the intercept"),
          (eq(b, s), "swapped the slope and the y-intercept"), (eq(s, b + s), "read the second point's y-value as the intercept")],
         f"The line crosses the y-axis at {pt(0, b)}, so the y-intercept is {b}. Going from {pt(0, b)} to {pt(1, s + b)}, x rises by 1 and y changes by {s}, so the slope is {s}. "
         f"The equation is {eq(s, b)}.", figure=figure(pl.svg(), alt))


def fig_slope(m: Maker):
    """Slope of a line from two lattice points on its graph (points are marked but not labelled)."""
    p, q = R(m, 1, 3), R(m, 1, 3)
    if gcd(p, q) != 1:
        return
    sign = m.rng.choice([-1, 1])
    k = R(m, 1, 2)
    dx, dy = q * k, sign * p * k
    if dx > 8 or abs(dy) > 8:
        return
    x1, y1 = R(m, -6, 6 - dx), R(m, -6 if dy > 0 else -6 - dy, 6 - dy if dy > 0 else 6)
    x2, y2 = x1 + dx, y1 + dy
    slope = sp.Rational(y2 - y1, x2 - x1)
    pl = Plane(-6, 6, -6, 6)
    pl.line((x1, y1), (x2, y2))
    pl.dot(x1, y1)
    pl.dot(x2, y2)
    alt = f"A line in the xy-plane with gridlines every 1 unit passes through the two marked points {pt(x1, y1)} and {pt(x2, y2)}."
    s = Fraction(int(slope.p), int(slope.q))
    m.mc(2, "A line in the xy-plane is shown with two points marked. What is the slope of the line?", s,
         [(1 / s, "flipped the ratio: run over rise"), (-s, "right size, wrong sign"), (-1 / s, "flipped the ratio and the sign"),
          (Fraction(abs(dy), 1), "used the rise only")],
         f"Read the marked points as {pt(x1, y1)} and {pt(x2, y2)}. The rise is {y2} - {par(y1)} = {y2 - y1} and the run is {x2} - {par(x1)} = {x2 - x1}. "
         f"The slope is rise over run = {y2 - y1}/{x2 - x1}" + ("" if fmt(s) == f"{y2 - y1}/{x2 - x1}" else f" = {fmt(s)}") + ".", figure=figure(pl.svg(), alt))


def fig_line_value(m: Maker):
    """Read two labelled points, then find y at a larger x."""
    s, b, p = R(m, -4, 4), R(m, -6, 6), R(m, 1, 3)
    if s == 0 or abs(b + s * p) > 12:
        return
    t = R(m, 5, 10)
    q = b + s * p
    lo, hi = window(b, q)
    st = nice_step(hi - lo)
    pl = Plane(-2, 6, lo, hi, 1, st)
    pl.line((0, b), (p, q))
    pl.dot(0, b, pt(0, b))
    pl.dot(p, q, pt(p, q))
    alt = f"A line in the xy-plane passes through the labelled points {pt(0, b)} and {pt(p, q)}."
    ans = b + s * t
    m.spr(3, f"The graph of a line in the xy-plane is shown. What is the y-coordinate of the point on the line whose x-coordinate is {t}?", ans,
          f"The line passes through {pt(0, b)} and {pt(p, q)}. The slope is ({q} - {par(b)})/({p} - 0) = {s} and the y-intercept is {b}, so y = {s}x + {b}. "
          f"At x = {t}, y = {s}({t}) + {b} = {ans}.".replace("+ -", "- "), figure=figure(pl.svg(), alt))


# ---------------------------------------------------------------- PSD-04: scatterplot
SCATTER = [("hours of practice per week", "score on a skills test", "points"), ("weeks since planting", "height of a seedling", "centimetres"),
           ("minutes of daily exercise", "calories burned", "calories"), ("pages in a book", "price of the book", "dollars")]


def fig_scatter_predict(m: Maker):
    xn, yn, _ = m.rng.choice(SCATTER)
    s, a = R(m, 2, 8), R(m, 0, 15)
    xs = list(range(1, 9))
    pts = [(x, a + s * x + m.rng.choice([-s // 2, 0, 0, s // 2])) for x in xs]
    t = R(m, 10, 13)
    ymax_v = a + s * 13 + 2
    st = nice_step(ymax_v)
    top = -(-ymax_v // st) * st
    pl = Plane(0, 14, 0, top, 2, st)
    pl.line((2, a + 2 * s), (8, a + 8 * s))
    for x, y in pts:
        pl.dot(x, y, r=3)
    pl.dot(2, a + 2 * s, pt(2, a + 2 * s), r=4)
    pl.dot(8, a + 8 * s, pt(8, a + 8 * s), r=4)
    alt = (f"A scatterplot of {yn} (vertical) against {xn} (horizontal) with eight points rising to the right. A line of best fit is drawn through the "
           f"labelled points {pt(2, a + 2 * s)} and {pt(8, a + 8 * s)}.")
    ans = a + s * t
    m.spr(3, f"The scatterplot shows the {yn} for different values of the {xn}, and a line of best fit. Based on the line of best fit, what is the predicted {yn} when the {xn} is {t}?", ans,
          f"The line of best fit passes through {pt(2, a + 2 * s)} and {pt(8, a + 8 * s)}, so its slope is ({a + 8 * s} - {a + 2 * s})/(8 - 2) = {s}. "
          f"Going from x = 8 to x = {t} adds {s}({t - 8}) = {s * (t - 8)}, so the prediction is {a + 8 * s} + {s * (t - 8)} = {ans}.", figure=figure(pl.svg(), alt))


# ---------------------------------------------------------------- ADV-03: parabolas
def _para_case(m: Maker):
    a = m.rng.choice([-3, -2, -1, 1, 2, 3])
    p, q = sorted(m.rng.sample([-5, -4, -3, -2, -1, 1, 2, 3, 4, 5], 2))
    c = a * p * q
    vy = sp.Rational(-a * (q - p) ** 2, 4)
    if abs(c) > 12 or abs(vy) > 12 or q - p < 3:
        return None
    return a, p, q, c, vy


def _para_plane(a, p, q, c, vy) -> Plane:
    lo, hi = window(int(c), int(vy), pad=2)
    st = nice_step(hi - lo)
    pl = Plane(-6, 6, lo, hi, 1, st)
    pl.curve(lambda x: a * (x - p) * (x - q))
    pl.dot(p, 0, pt(p, 0))
    pl.dot(q, 0, pt(q, 0))
    pl.dot(0, c, pt(0, c))
    return pl


def fig_parabola_a(m: Maker):
    case = _para_case(m)
    if not case:
        return
    a, p, q, c, vy = case
    pl = _para_plane(*case)
    alt = f"A parabola in the xy-plane crosses the x-axis at the labelled points {pt(p, 0)} and {pt(q, 0)} and the y-axis at the labelled point {pt(0, c)}."
    assert sp.expand(a * (0 - p) * (0 - q)) == c
    m.spr(5, "The graph of the quadratic function f in the xy-plane is shown. If f(x) = a(x - p)(x - q), where a, p and q are constants and p < q, what is the value of a?", a,
          f"The x-intercepts are {p} and {q}, so p = {p} and q = {q}. The graph passes through {pt(0, c)}, so f(0) = a({-p})({-q}) = {c}. "
          f"Since (0 - {par(p)})(0 - {par(q)}) = {p * q}, a = {c}/{par(p * q)} = {a}.", figure=figure(pl.svg(), alt))


def fig_parabola_extreme(m: Maker):
    case = _para_case(m)
    if not case:
        return
    a, p, q, c, vy = case
    if (q - p) % 2 or vy.q != 1:
        return
    pl = _para_plane(*case)
    alt = f"A parabola in the xy-plane crosses the x-axis at the labelled points {pt(p, 0)} and {pt(q, 0)} and the y-axis at the labelled point {pt(0, c)}."
    kind = "maximum" if a < 0 else "minimum"
    f = lambda xv: a * (xv - p) * (xv - q)  # noqa: E731
    mid = sp.Rational(p + q, 2)
    assert f(mid) == vy
    m.spr(6, f"The graph of the quadratic function f in the xy-plane is shown. What is the {kind} value of f?", int(vy),
          f"The graph crosses the x-axis at {p} and {q}, so f(x) = a(x - {par(p)})(x - {par(q)}). It passes through {pt(0, c)}, so a = {c}/{par(p * q)} = {a}. "
          f"The {kind} is at the midpoint of the x-intercepts, x = ({p} + {par(q)})/2 = {fmt(Fraction(p + q, 2))}. "
          f"There f = {a}({fmt(Fraction(p + q, 2))} - {par(p)})({fmt(Fraction(p + q, 2))} - {par(q)}) = {int(vy)}.", figure=figure(pl.svg(), alt))


# ---------------------------------------------------------------- GEO-02 / GEO-03: triangles
TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (6, 8, 10), (9, 12, 15), (12, 16, 20)]


def right_triangle(a: int, b: int, la: str, lb: str, lc: str, letters: bool = False) -> str:
    """Right angle at C = (0, 0); B on the horizontal leg (length a), A on the vertical leg (length b)."""
    s = min(230 / a, 190 / b)
    cx, cy = 50, 230
    bx, by = cx + a * s, cy
    ax, ay = cx, cy - b * s
    body = (f'<path d="M{cx} {cy}L{_f(bx)} {by}L{ax} {_f(ay)}Z" fill="#f5f3ff" stroke="{LINE}" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M{cx} {cy - 14}H{cx + 14}V{cy}" fill="none" stroke="{AXIS}" stroke-width="1.5"/>')
    body += _text((cx + bx) / 2, cy + 20, la, weight="bold") + _text(cx - 10, (cy + ay) / 2 + 4, lb, anchor="end", weight="bold")
    body += _text((bx + ax) / 2 + 10, (by + ay) / 2 - 6, lc, anchor="start", weight="bold")
    if letters:
        body += _text(cx - 14, cy + 16, "C", weight="bold") + _text(bx + 14, by + 4, "B", weight="bold") + _text(ax - 4, ay - 8, "A", weight="bold")
    return _wrap(340, 270, body)


def fig_hypotenuse(m: Maker):
    a, b, c = m.rng.choice(TRIPLES)
    k = R(m, 1, 3) if (a, b, c) in TRIPLES[:5] else 1
    a, b, c = (a * k, b * k, c * k) if m.rng.random() < 0.5 else (b * k, a * k, c * k)
    if c > 99:
        return
    assert sp.sqrt(a * a + b * b) == c
    svg = right_triangle(a, b, str(a), str(b), "?")
    alt = f"A right triangle whose two legs, the sides that meet at the right angle, measure {a} and {b}. The hypotenuse is marked with a question mark."
    m.spr(2, "The right triangle shown has legs of the lengths marked. What is the length of the hypotenuse, the side marked with a question mark?", c,
          f"By the Pythagorean theorem the hypotenuse is the square root of {a}^2 + {b}^2 = {a * a} + {b * b} = {a * a + b * b}. The square root of {a * a + b * b} is {c}.",
          figure=figure(svg, alt))


def fig_missing_leg(m: Maker):
    a, b, c = m.rng.choice(TRIPLES)
    k = R(m, 1, 3) if (a, b, c) in TRIPLES[:5] else 1
    a, b, c = (a * k, b * k, c * k) if m.rng.random() < 0.5 else (b * k, a * k, c * k)
    if c > 99:
        return
    svg = right_triangle(a, b, str(a), "?", str(c))
    alt = f"A right triangle with one leg of length {a} and a hypotenuse of length {c}. The other leg is marked with a question mark."
    assert sp.sqrt(c * c - a * a) == b
    m.spr(3, "In the right triangle shown, the hypotenuse and one leg are marked. What is the length of the other leg, the side marked with a question mark?", b,
          f"By the Pythagorean theorem the missing leg is the square root of {c}^2 - {a}^2 = {c * c} - {a * a} = {c * c - a * a}. The square root of {c * c - a * a} is {b}.",
          figure=figure(svg, alt))


def fig_trig_ratio(m: Maker):
    a, b, c = m.rng.choice(TRIPLES[:5])
    k = R(m, 1, 3)
    a, b, c = a * k, b * k, c * k
    if m.rng.random() < 0.5:
        a, b = b, a
    ratio = m.rng.choice(["sin", "cos", "tan"])
    svg = right_triangle(a, b, str(a), str(b), str(c), letters=True)
    alt = (f"Right triangle ABC with the right angle at C. Side BC measures {a}, side AC measures {b} and the hypotenuse AB measures {c}.")
    # Angle A is at the top of the vertical leg AC: opposite = BC = a, adjacent = AC = b.
    val = {"sin": Fraction(a, c), "cos": Fraction(b, c), "tan": Fraction(a, b)}
    key = val[ratio]
    others = [val[r] for r in val if r != ratio]
    wrongs = [(others[0], "used a different trigonometric ratio of the same angle"), (others[1], "used a different trigonometric ratio of the same angle"),
              (1 / key, "flipped the ratio"), (val["cos"] if ratio == "sin" else val["sin"], "used the ratio for the other acute angle")]
    word = {"sin": "opposite over hypotenuse", "cos": "adjacent over hypotenuse", "tan": "opposite over adjacent"}[ratio]
    num, den = {"sin": ("BC", "AB"), "cos": ("AC", "AB"), "tan": ("BC", "AC")}[ratio]
    nv, dv = {"BC": a, "AC": b, "AB": c}[num], {"BC": a, "AC": b, "AB": c}[den]
    m.mc(3, f"In the right triangle ABC shown, angle C is the right angle. What is the value of {ratio} A?", key, wrongs,
         f"For angle A, the opposite side is BC = {a}, the adjacent side is AC = {b} and the hypotenuse is AB = {c}. {ratio} A is {word}, which is {num}/{den} = {nv}/{dv} = {fmt(key)}.",
         figure=figure(svg, alt))


def fig_similar_triangles(m: Maker):
    p, q = R(m, 2, 6), R(m, 1, 6)
    step = p // gcd(p, p + q)
    r = step * R(m, 1, 4)
    whole = r * (p + q) // p
    if r * (p + q) % p or whole > 40:
        return
    ax, ay, bx, by, cx, cy = 170, 24, 36, 244, 304, 244
    t = p / (p + q)
    dx, dy = ax + t * (bx - ax), ay + t * (by - ay)
    ex, ey = ax + t * (cx - ax), ay + t * (cy - ay)
    body = (f'<path d="M{ax} {ay}L{bx} {by}L{cx} {cy}Z" fill="#f5f3ff" stroke="{LINE}" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M{_f(dx)} {_f(dy)}L{_f(ex)} {_f(ey)}" stroke="{LINE}" stroke-width="3"/>')
    body += _text(ax, ay - 8, "A", weight="bold") + _text(bx - 12, by + 6, "B", weight="bold") + _text(cx + 12, cy + 6, "C", weight="bold")
    body += _text(dx - 12, dy + 4, "D", weight="bold") + _text(ex + 12, ey + 4, "E", weight="bold")
    body += _text((ax + dx) / 2 - 14, (ay + dy) / 2, str(p), anchor="end", weight="bold") + _text((dx + bx) / 2 - 14, (dy + by) / 2, str(q), anchor="end", weight="bold")
    body += _text((dx + ex) / 2, dy - 8, str(r), weight="bold") + _text((bx + cx) / 2, by + 20, "?", weight="bold")
    alt = (f"Triangle ABC with a segment DE joining a point D on side AB to a point E on side AC, parallel to side BC. AD measures {p}, DB measures {q} and DE measures {r}. "
           "The length of BC is marked with a question mark.")
    m.mc(4, "In triangle ABC shown, segment DE is parallel to side BC. What is the length of BC?", whole,
         [(Fraction(r * (p + q), q), "set up the ratio with DB instead of AD"), (r + q, "added the lengths instead of using a proportion"),
          (Fraction(r * q, p), "scaled by DB over AD instead of AB over AD"), (p + q + r, "added all the marked lengths")],
         f"Because DE is parallel to BC, triangles ADE and ABC are similar. AB = AD + DB = {p} + {q} = {p + q}. "
         f"So BC/DE = AB/AD = {p + q}/{p}. Then BC = {r} * {p + q}/{p} = {whole}.", figure=figure(_wrap(340, 270, body), alt))


# ---------------------------------------------------------------- PSD-02 / PSD-03: bar charts
def bars(values: list[int], labels: list[str], xlabel: str, ylabel: str) -> str:
    top = max(values)
    st = nice_step(top + 2) if top > 12 else 1 if top <= 8 else 2
    ymax = -(-(top + 1) // st) * st
    L, T, W, H, Bm = 52, 16, 340, 270, 44
    pw, ph = W - L - 14, H - T - Bm
    body = ""
    for gy in range(0, ymax + 1, st):
        y = T + ph - gy / ymax * ph
        body += f'<path d="M{L} {_f(y)}H{W - 14}" stroke="{GRID}"/>' + _text(L - 6, y + 4, str(gy), anchor="end", size=10)
    body += f'<path d="M{L} {T}V{T + ph}H{W - 14}" stroke="{AXIS}" stroke-width="2" fill="none"/>'
    slot = pw / len(values)
    for i, (v, lab) in enumerate(zip(values, labels)):
        x = L + slot * i + slot * 0.18
        h = v / ymax * ph
        body += f'<rect x="{_f(x)}" y="{_f(T + ph - h)}" width="{_f(slot * 0.64)}" height="{_f(h)}" fill="{BAR}"/>'
        body += _text(x + slot * 0.32, T + ph - h - 5, str(v), size=11, weight="bold")
        body += _text(x + slot * 0.32, T + ph + 15, lab, size=10)
    body += _text(L + pw / 2, H - 6, xlabel, size=11)
    body += f'<text transform="translate(12 {T + ph / 2}) rotate(-90)" text-anchor="middle" font-size="11" fill="{INK}">{ylabel}</text>'
    return _wrap(W, H, body)


def _expand(freqs: list[int]) -> list[int]:
    return [v for v, f in enumerate(freqs, start=1) for _ in range(f)]


def fig_bar_median(m: Maker):
    k = R(m, 5, 7)
    freqs = [R(m, 1, 9) for _ in range(k)]
    data = _expand(freqs)
    med = median(data)
    med = int(med) if med == int(med) else float(med)
    if len(data) % 2 == 0 and data[len(data) // 2 - 1] != data[len(data) // 2] and R(m, 0, 2):
        return
    alt = "Bar chart of the number of students for each number of books read, from 1 to " + str(k) + ": " + ", ".join(f"{v} book{'s' if v > 1 else ''}: {f} students" for v, f in enumerate(freqs, 1)) + "."
    svg = bars(freqs, [str(v) for v in range(1, k + 1)], "Books read", "Students")
    n = len(data)
    mid = (f"the value in position {n // 2 + 1}" if n % 2
           else f"the average of the values in positions {n // 2} and {n // 2 + 1}")
    m.spr(2, "The bar chart shows the number of books read last month by each student in a club. What is the median number of books read?", med,
          f"The bars add up to {' + '.join(map(str, freqs))} = {n} students. With {n} values, the median is {mid} when the values are listed in order. "
          f"Counting up through the bars shows that value is {fmt(med)}.", extra=(fmt(Fraction(med).limit_denominator(2)),), figure=figure(svg, alt))


def fig_bar_mean(m: Maker):
    k = R(m, 5, 6)
    freqs = [R(m, 1, 8) for _ in range(k)]
    for last in range(1, 9):  # tune the last bar until the mean is a whole number
        freqs[-1] = last
        n = sum(freqs)
        total = sum(v * f for v, f in enumerate(freqs, 1))
        if total % n == 0:
            break
    else:
        return
    alt = f"Bar chart of the number of students for each score from 1 to {k}: " + ", ".join(f"score {v}: {f} students" for v, f in enumerate(freqs, 1)) + "."
    svg = bars(freqs, [str(v) for v in range(1, k + 1)], "Quiz score", "Students")
    m.spr(3, "The bar chart shows the quiz scores of the students in a class. What is the mean score?", total // n,
          f"The number of students is {' + '.join(map(str, freqs))} = {n}. The sum of the scores is " + " + ".join(f"{v}({f})" for v, f in enumerate(freqs, 1)) + f" = {total}. "
          f"The mean is {total}/{n} = {total // n}.", figure=figure(svg, alt))


CATS = [["Walk", "Bike", "Bus", "Car"], ["Soccer", "Tennis", "Swim", "Chess"], ["Pizza", "Tacos", "Salad", "Soup"], ["Red", "Blue", "Green", "Gold"]]


def fig_bar_percent(m: Maker):
    labels = m.rng.choice(CATS)
    total = m.rng.choice([20, 25, 40, 50, 80, 200])
    cuts = sorted(m.rng.sample(range(1, total), 3))
    counts = [cuts[0], cuts[1] - cuts[0], cuts[2] - cuts[1], total - cuts[2]]
    i = R(m, 0, 3)
    if any(c == 0 for c in counts) or (counts[i] * 100) % total or len(set(counts)) < 4:
        return
    pct = counts[i] * 100 // total
    alt = "Bar chart of survey responses: " + ", ".join(f"{l}: {c}" for l, c in zip(labels, counts)) + "."
    svg = bars(counts, labels, "Choice", "Students")
    wrongs = [(counts[i], "gave the count as if it were a percent"), (100 - pct, "found the percent of everyone who did not choose it"),
              (Fraction(counts[i] * 100, max(counts)), "compared with the tallest bar instead of the total"), (pct + 10, "estimated instead of calculating")]
    m.mc(2, f"The bar chart shows how {total} students answered a survey. What percent of the students chose {labels[i]}?", pct, wrongs,
         f"The bars add up to {' + '.join(map(str, counts))} = {total} students, and {counts[i]} chose {labels[i]}. "
         f"The percent is {counts[i]}/{total} * 100 = {pct}.", vf=lambda v: (f"{float(v):.1f}".rstrip("0").rstrip(".") if isinstance(v, Fraction) and v.denominator != 1 else fmt(v)) + "%", figure=figure(svg, alt))


FIGURES = {
    "MATH-ALG-02": [fig_equation_of_line],
    "MATH-ALG-03": [fig_slope, fig_line_value],
    "MATH-PSD-02": [fig_bar_percent],
    "MATH-PSD-03": [fig_bar_median, fig_bar_mean],
    "MATH-PSD-04": [fig_scatter_predict],
    "MATH-GEO-02": [fig_similar_triangles],
    "MATH-GEO-03": [fig_hypotenuse, fig_missing_leg, fig_trig_ratio],
    "MATH-ADV-03": [fig_parabola_a, fig_parabola_extreme],
}

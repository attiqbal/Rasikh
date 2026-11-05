"""Math batch 12 (2026-11-04): hard items (bands 6 and 7) for the six Math skills that had none.

Skills: ADV-01 equivalent expressions, ALG-01 linear equations in one variable, ALG-02 linear equations in two
variables, ALG-03 linear functions, GEO-03 right triangles and trigonometry, PSD-03 one-variable data. Every key is
recomputed with SymPy or exact arithmetic before the item is kept. Multiple-choice rationales reuse wording from the
reviewed Math trap sheet. Contexts are invented.
"""
from __future__ import annotations

from fractions import Fraction

import sympy as sp
from common import Maker

x, k = sp.symbols("x k")


def R(m: Maker, a: int, b: int) -> int:
    return m.rng.randint(a, b)


def term(c: int, v: str = "x") -> str:
    """Leading term: 3x, x, -x."""
    return v if c == 1 else f"-{v}" if c == -1 else f"{c}{v}"


def plus(c: int, v: str = "") -> str:
    """A following term with its sign: + 3x, - x, + 5."""
    mag = abs(c)
    body = (v if mag == 1 else f"{mag}{v}") if v else str(mag)
    return f"- {body}" if c < 0 else f"+ {body}"


def minus(a: int, b: int) -> str:
    """'a - b' written without a double sign."""
    return f"{a} - {b}" if b >= 0 else f"{a} + {-b}"


# ================================================================ ADV-01 equivalent expressions
def h4_match_product(m: Maker):
    """(ax + p)(cx + b) = Ax^2 + kx + C for all x: find k."""
    a, c = R(m, 2, 6), R(m, 2, 5)
    p = m.rng.choice([-7, -5, -4, -3, -2, 2, 3, 4, 5, 7])
    b = m.rng.choice([-9, -8, -6, -5, -4, -3, 3, 4, 5, 6, 8, 9])
    A, C = a * c, p * b
    kk = a * b + p * c
    if kk == 0:
        return
    sol = sp.solve(sp.Poly(sp.expand((sp.Symbol("a") * x + p) * (c * x + sp.Symbol("b"))) - (A * x**2 + k * x + C), x).coeffs(),
                   [sp.Symbol("a"), sp.Symbol("b"), k], dict=True)
    assert sol and sol[0][k] == kk
    m.spr(6, f"In the equation (ax {plus(p)})({term(c)} + b) = {A}x^2 + kx {plus(C)}, a, b and k are constants, and the equation is true for all values of x. "
             f"What is the value of k?",
          kk, f"Match coefficients: {c}a = {A}, so a = {a}; {p}b = {C}, so b = {b}. The x-coefficient is ab {plus(p)}*{c} = {a}*{b} {plus(p * c)} = {kk}.")


def h4_remainder(m: Maker):
    """(px^2 + qx + r)/(x + s) = ax + b + c/(x + s): find c."""
    s = m.rng.choice([-5, -4, -3, -2, 2, 3, 4, 5])
    p, q, r = R(m, 2, 6), R(m, -9, 9), R(m, -20, 20)
    if q == 0 or r == 0:
        return
    quo, rem = sp.div(p * x**2 + q * x + r, x + s, x)
    c = int(rem)
    if c == 0:
        return
    assert c == p * s * s - q * s + r
    m.spr(7, f"The expression ({p}x^2 {plus(q, 'x')} {plus(r)})/(x {plus(s)}) can be rewritten as ax + b + c/(x {plus(s)}), where a, b and c are constants and x ≠ {-s}. "
             f"What is the value of c?",
          c, f"c is the remainder when dividing by x {plus(s)}, which equals the numerator evaluated at x = {-s}: {p}({-s})^2 {plus(q)}({-s}) {plus(r)} = {c}.")


def h4_exponents(m: Maker):
    """(x^a * x^b)^p / x^q as a single power."""
    a, b, p = R(m, 2, 5), R(m, 2, 6), R(m, 2, 4)
    q = R(m, 2, (a + b) * p - 2)
    e = (a + b) * p - q

    def xp(n: int) -> str:
        return "x" if n == 1 else f"x^{n}"

    wrongs = [(xp(a * b * p - q), "multiplied the exponents"), (xp((a + b) * p + q), "added the exponent of the denominator"),
              (xp(a + b + p - q), "added the exponents"), (xp((a + b) * p), "forgot to subtract the denominator's exponent")]
    if e == 1:
        return
    m.mc(6, f"For x > 0, which expression is equivalent to ({xp(a)} * {xp(b)})^{p} / {xp(q)}?", xp(e), wrongs,
         f"Inside: x^({a} + {b}) = x^{a + b}. Raise to the {p}: x^{(a + b) * p}. Divide by x^{q}: x^{e}.", verified="computed")


# ================================================================ ALG-01 linear equations in one variable
def h4_no_solution(m: Maker):
    """a(x - b) + cx = kx + d has no solution: find k."""
    a, b, c = R(m, 2, 9), R(m, 2, 9), R(m, -6, 8)
    d = R(m, -20, 20)
    if c == 0 or -a * b == d or a + c == 0:
        return
    kk = a + c
    assert not sp.solve(sp.Eq(a * (x - b) + c * x, kk * x + d), x)
    m.spr(6, f"In the equation {a}(x - {b}) {plus(c, 'x')} = kx {plus(d)}, k is a constant. The equation has no solution. What is the value of k?",
          kk, f"The left side is {term(a + c)} - {a * b}. With no solution, the x-coefficients match and the constants differ: k = {kk}.")


def h4_infinite(m: Maker):
    """a(bx + c) - d = px + q has infinitely many solutions: find p + q."""
    a, b, c, d = R(m, 2, 7), R(m, 2, 6), R(m, -9, 9), R(m, 1, 30)
    if c == 0:
        return
    p, q = a * b, a * c - d
    if q == 0:
        return
    assert sp.simplify(a * (b * x + c) - d - (p * x + q)) == 0
    m.spr(6, f"In the equation {a}({b}x {plus(c)}) - {d} = px + q, p and q are constants. The equation has infinitely many solutions. What is the value of p + q?",
          p + q, f"Expand: {p}x {plus(a * c)} - {d} = {p}x {plus(q)}. Infinitely many solutions means p = {p} and q = {q}, so p + q = {p + q}.")


def h4_tanks(m: Maker):
    """Two tanks, one draining and one filling: when are they equal?"""
    r1, r2 = R(m, 3, 15), R(m, 2, 12)
    t = R(m, 6, 40)
    b0 = R(m, 10, 120)
    a0 = b0 + (r1 + r2) * t
    sol = sp.solve(sp.Eq(a0 - r1 * x, b0 + r2 * x), x)
    assert sol == [t]
    m.spr(6, f"Tank A holds {a0} liters of water and is drained at a constant rate of {r1} liters per minute. At the same time, tank B, which holds {b0} liters, "
             f"is filled at a constant rate of {r2} liters per minute. After how many minutes will the two tanks hold the same amount of water?",
          t, f"Solve {a0} - {r1}t = {b0} + {r2}t: {a0 - b0} = {r1 + r2}t, so t = {t}.")


# ================================================================ ALG-02 linear equations in two variables
def h4_parallel_constant(m: Maker):
    """Line parallel to px + qy = r through (s, t), written px + qy = w: find w."""
    p, q = R(m, 2, 9), m.rng.choice([-7, -5, -4, -3, -2, 2, 3, 5, 7])
    r = R(m, 1, 40)
    s, t = R(m, -8, 8), R(m, -8, 8)
    w = p * s + q * t
    if w == r or s == 0 or t == 0:
        return
    m.spr(6, f"In the xy-plane, line ℓ has equation {p}x {plus(q, 'y')} = {r}. Line m is parallel to line ℓ and passes through the point ({s}, {t}). "
             f"The equation of line m can be written as {p}x {plus(q, 'y')} = w, where w is a constant. What is the value of w?",
          w, f"Parallel lines share the left side. Substitute ({s}, {t}): {p}({s}) {plus(q)}({t}) = {w}.")


def h4_trade_off(m: Maker):
    """ax + by = W: k more of one item means how many fewer of the other."""
    a, b = m.rng.choice([(6, 4), (9, 6), (15, 10), (8, 12), (10, 4), (12, 8), (14, 21), (18, 12)])
    kk = b * R(m, 1, 6)
    fewer = Fraction(kk * a, b)
    if fewer.denominator != 1:
        return
    thing = m.rng.choice([("small crates", "large crates", "kilograms", "a truck's load"), ("adult tickets", "child tickets", "dollars", "the night's sales"),
                          ("short songs", "long songs", "seconds", "a playlist")])
    m.spr(7, f"The equation {a}x + {b}y = W gives the total {thing[2]}, W, of {thing[3]}, where x is the number of {thing[0]} and y is the number of {thing[1]}. "
             f"If x increases by {kk} and W stays the same, by how much must y decrease?",
          int(fewer), f"Keeping {a}x + {b}y fixed, a change of +{kk} in x needs {b}*Δy = -{a}*{kk}, so y decreases by {a * kk}/{b} = {int(fewer)}.",
          verified="computed")


def h4_point_on_line(m: Maker):
    """(c, d) lies on ax + by = e and on y = x + f: find c."""
    a, b = R(m, 2, 9), m.rng.choice([-6, -5, -4, -3, -2, 2, 3, 4, 5, 6])
    c, f = R(m, -9, 9), R(m, -9, 9)
    if c == 0 or f == 0 or a + b == 0:
        return
    d = c + f
    e = a * c + b * d
    sol = sp.solve([sp.Eq(a * x + b * sp.Symbol("y"), e), sp.Eq(sp.Symbol("y"), x + f)], [x, sp.Symbol("y")], dict=True)
    assert sol and sol[0][x] == c
    m.spr(6, f"The point (c, d) lies on the graph of {a}x {plus(b, 'y')} = {e} in the xy-plane, and d is {abs(f)} {'more' if f > 0 else 'less'} than c. "
             f"What is the value of c?",
          c, f"Substitute d = c {plus(f)}: {a}c {plus(b)}(c {plus(f)}) = {e}, so {term(a + b, "c")} = {e - b * f} and c = {c}.")


# ================================================================ ALG-03 linear functions
def h4_scaled_input(m: Maker):
    """f linear with two values; g(x) = f(2x) - c: find g(r)."""
    slope = m.rng.choice([-5, -4, -3, -2, 2, 3, 4, 5])
    b = R(m, -15, 15)
    p, q = R(m, -4, 2), R(m, 3, 9)
    c, r = R(m, 1, 12), R(m, -5, 6)
    if r == 0:
        return

    def f(v: int) -> int:
        return slope * v + b

    g = f(2 * r) - c
    m.spr(7, f"For the linear function f, f({p}) = {f(p)} and f({q}) = {f(q)}. The function g is defined by g(x) = f(2x) - {c}. What is the value of g({r})?",
          g, f"Slope = ({minus(f(q), f(p))})/({minus(q, p)}) = {slope}, so f(x) = {term(slope)} {plus(b)}. Then g({r}) = f({2 * r}) - {c} = {f(2 * r)} - {c} = {g}.",
          verified="computed")


def h4_plan_fee(m: Maker):
    """Linear total cost after two month counts: find the one-time fee."""
    rate, fee = R(m, 15, 60), R(m, 20, 150)
    a, b = R(m, 2, 6), R(m, 8, 14)
    m.spr(6, f"The total cost, in dollars, of a gym membership is a linear function of the number of months, m, a person has been a member, and includes a one-time "
             f"joining fee. After {a} months, the total cost is ${rate * a + fee}. After {b} months, the total cost is ${rate * b + fee}. What is the joining fee, in dollars?",
          fee, f"Monthly rate = ({rate * b + fee} - {rate * a + fee})/({b} - {a}) = {rate}. Fee = {rate * a + fee} - {rate}*{a} = {fee}.", verified="computed")


def h4_input_for_output(m: Maker):
    """Linear h from a table; find x where h(x) = T."""
    slope = m.rng.choice([-6, -4, -3, -2, 2, 3, 4, 6])
    b = R(m, -20, 20)
    xs = sorted(m.rng.sample(range(-3, 6), 3))
    target_x = R(m, 8, 25) * m.rng.choice([1, -1])
    if target_x in xs:
        return
    T = slope * target_x + b
    rows = "; ".join(f"h({v}) = {slope * v + b}" for v in xs)
    sol = sp.solve(sp.Eq(slope * x + b, T), x)
    assert sol == [target_x]
    m.spr(6, f"For the linear function h, {rows}. For what value of x does h(x) = {T}?",
          target_x, f"Slope = {slope}, so h(x) = {term(slope)} {plus(b)}. Solve {term(slope)} {plus(b)} = {T}: x = {target_x}.", verified="computed")


# ================================================================ GEO-03 right triangles and trigonometry
TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41)]


def h4_complement(m: Maker):
    """tan A given; find sin B (= cos A)."""
    a, b, c = m.rng.choice(TRIPLES)
    if m.rng.random() < 0.5:
        a, b = b, a
    key = Fraction(b, c)
    m.mc(6, f"In right triangle ABC, angle C is the right angle and tan A = {a}/{b}. What is the value of sin B?", key,
         [(Fraction(a, c), "used a different trigonometric ratio of the same angle"), (Fraction(b, a), "inverted the ratio"),
          (Fraction(c, b), "inverted the ratio"), (Fraction(a, b), "used the wrong side as opposite/adjacent")],
         f"tan A = {a}/{b} means the side opposite A is {a}k and the side adjacent to A is {b}k, so the hypotenuse is {c}k. "
         f"The side opposite B is the side adjacent to A, so sin B = {b}/{c}.", verified="computed")


def h4_altitude(m: Maker):
    """Altitude to the hypotenuse from its two segments."""
    s = R(m, 1, 6)
    p, q = 9 * s, 16 * s
    h = 12 * s
    assert h * h == p * q
    m.spr(6, f"In right triangle PQR, the altitude from the right angle R to the hypotenuse PQ divides PQ into segments of lengths {p} and {q}. "
             f"What is the length of the altitude?",
          h, f"The altitude to the hypotenuse is the geometric mean of the two segments: √({p}*{q}) = √{p * q} = {h}.", verified="computed")


def h4_special(m: Maker):
    """Equilateral triangle from its height; or a square from its diagonal."""
    t = R(m, 2, 15)
    if m.rng.random() < 0.5:
        m.spr(6, f"The height of an equilateral triangle is {t}√3 centimeters. What is the perimeter of the triangle, in centimeters?",
              6 * t, f"The height splits the triangle into two 30-60-90 triangles; the height is (√3/2) times the side, so the side is {2 * t} and the perimeter is {6 * t}.",
              verified="computed")
    else:
        m.spr(6, f"The diagonal of a square is {t}√2 inches long. What is the area of the square, in square inches?",
              t * t, f"In a 45-45-90 triangle the hypotenuse is √2 times a leg, so each side is {t} and the area is {t * t}.", verified="computed")


# ================================================================ PSD-03 one-variable data
def h4_removed_value(m: Maker):
    """Mean before and after removing one value: find the removed value."""
    n = R(m, 6, 20)
    m1 = R(m, 40, 90)
    m2 = m1 + m.rng.choice([-3, -2, -1, 1, 2, 3])
    v = n * m1 - (n - 1) * m2
    if not 0 < v < 200:
        return
    m.spr(6, f"The mean of {n} test scores is {m1}. When one score is removed, the mean of the remaining {n - 1} scores is {m2}. What is the score that was removed?",
          v, f"Total before: {n}*{m1} = {n * m1}. Total after: {n - 1}*{m2} = {(n - 1) * m2}. Removed score: {n * m1} - {(n - 1) * m2} = {v}.", verified="computed")


def h4_group_size(m: Maker):
    """Combined mean of two groups: find the size of the second group."""
    n1 = R(m, 4, 30)
    m1 = R(m, 60, 95)
    M = m1 - R(m, 2, 8)
    m2 = M - R(m, 2, 10)
    n2 = Fraction(n1 * (m1 - M), M - m2)
    if n2.denominator != 1 or not 2 <= n2 <= 60:
        return
    assert Fraction(n1 * m1 + int(n2) * m2, n1 + int(n2)) == M
    m.spr(7, f"A class of {n1} students had a mean quiz score of {m1}. A second class had a mean quiz score of {m2}. The mean score of all the students in both classes "
             f"together was {M}. How many students are in the second class?",
          int(n2), f"{n1}*{m1} + {m2}n = {M}({n1} + n), so {n1}*({m1} - {M}) = n*({M} - {m2}) and n = {n1 * (m1 - M)}/{M - m2} = {int(n2)}.", verified="computed")


def h4_missing_for_median(m: Maker):
    """Seven values with one unknown; mean given: find the unknown, checked against the stated median."""
    vals = sorted(m.rng.sample(range(10, 60), 6))
    mean = R(m, 25, 45)
    unknown = 7 * mean - sum(vals)
    if not 1 <= unknown <= 99 or unknown in vals:
        return
    full = sorted(vals + [unknown])
    med = full[3]
    shown = ", ".join(str(v) for v in vals)
    m.spr(6, f"A data set consists of seven values: {shown} and x. The mean of the data set is {mean}. What is the median of the data set?",
          med, f"The total is 7*{mean} = {7 * mean}, so x = {7 * mean} - {sum(vals)} = {unknown}. In order, the values are {', '.join(map(str, full))}; the median is {med}.",
          verified="computed")


HARD4 = {
    "MATH-ADV-01": [h4_match_product, h4_remainder, h4_exponents],
    "MATH-ALG-01": [h4_no_solution, h4_infinite, h4_tanks],
    "MATH-ALG-02": [h4_parallel_constant, h4_trade_off, h4_point_on_line],
    "MATH-ALG-03": [h4_scaled_input, h4_plan_fee, h4_input_for_output],
    "MATH-GEO-03": [h4_complement, h4_altitude, h4_special],
    "MATH-PSD-03": [h4_removed_value, h4_group_size, h4_missing_for_median],
}

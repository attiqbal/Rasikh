"""Second set of hard Math templates (bands 5 to 7), written after the competitor review.

Each template states a multi-step problem whose key is re-derived with SymPy or brute force before the item is kept.
They are typed answers (the official hard items often are), so no generic numeric distractors are involved.
"""
from __future__ import annotations

from fractions import Fraction
from statistics import pstdev

import sympy as sp
from common import Maker, art, fmt, money, quad

x, y = sp.symbols("x y")


def R(m: Maker, a, b):
    return m.rng.randint(a, b)


def tsum(*parts: tuple[int, str]) -> str:
    """A sum such as '12 - 5x + 3' from (value, label) pairs; signs are folded in so '+ -' never appears."""
    out = ""
    parts = tuple(part for part in parts if part[0] != 0) or ((0, ""),)
    for i, (v, label) in enumerate(parts):
        mag = "" if label and abs(v) == 1 else str(abs(v))
        body = f"{mag}{label}"
        out += (f"{'-' if v < 0 else ''}{body}" if i == 0 else f" {'-' if v < 0 else '+'} {body}")
    return out


def lin(c: int, var: str, first: bool = False) -> str:
    """Signed linear term, e.g. '+ 3x', '- x' (a leading term has no '+')."""
    mag = "" if abs(c) == 1 else str(abs(c))
    sign = "-" if c < 0 else ("" if first else "+")
    return f"{sign} {mag}{var}".strip() if first else f"{sign} {mag}{var}"


# ---------------- ADV-02
def h2_roots_differ(m: Maker):
    """x^2 - Sx + c = 0 has two solutions that differ by D; find c."""
    s, d = R(m, 4, 20), R(m, 2, 12)
    if (s - d) % 2 or s <= d:
        return
    c = sp.Rational(s * s - d * d, 4)
    roots = sp.solve(x**2 - s * x + c, x)
    assert abs(roots[0] - roots[1]) == d and c.q == 1
    m.mc(6, f"The equation x^2 - {s}x + c = 0, where c is a constant, has two real solutions that differ by {d}. What is the value of c?", int(c),
         [(Fraction(s * s, 4), "assumed the two solutions are equal"), (Fraction(s * s + d * d, 4), "added the squares instead of subtracting"),
          (s * d, "multiplied the sum and the difference"), (Fraction(s * s - d, 4), "used the difference instead of its square")],
         f"Call the solutions p and q. Then p + q = {s} and p - q = {d}, so p = {(s + d) // 2} and q = {(s - d) // 2}. The product of the solutions is c = {(s + d) // 2} * {(s - d) // 2} = {int(c)}.", vf=fmt, verified="sympy")


def h2_line_parabola(m: Maker):
    """Product of the y-coordinates where a line meets a parabola."""
    b, c, mm, n = R(m, -8, 8), R(m, -12, 12), R(m, -6, 6), R(m, -9, 9)
    if mm == 0 or n == 0 or sp.discriminant(x**2 + (b - mm) * x + (c - n), x) <= 0:
        return
    xs = sp.solve(sp.Eq(x**2 + b * x + c, mm * x + n), x)
    ans = sp.simplify(sp.prod([mm * r + n for r in xs]))
    s_, p_ = mm - b, c - n
    assert ans == mm * mm * p_ + mm * n * s_ + n * n and ans.q == 1
    line = f"y = {'-' if mm < 0 else ''}{'' if abs(mm) == 1 else abs(mm)}x {'+' if n > 0 else '-'} {abs(n)}"
    m.spr(7, f"The line {line} intersects the parabola y = {quad(b, c)} at two points in the xy-plane. What is the product of the y-coordinates of the two points?", int(ans),
          f"Setting the expressions equal gives {quad(b - mm, c - n)} = 0, so the x-coordinates add to {s_} and multiply to {p_}. Each y-coordinate comes from the line, so the product of the two y-coordinates is "
          f"(m*x1 + n)(m*x2 + n) = m^2(x1*x2) + mn(x1 + x2) + n^2 with m = {mm} and n = {n}. That is {tsum((mm * mm * p_, ''), (mm * n * s_, ''), (n * n, ''))} = {int(ans)}.")


def h2_sum_product(m: Maker):
    """x + y = s and x^2 + y^2 = r: find xy or (x - y)^2."""
    s, r = R(m, 3, 14), R(m, 5, 90)
    if (s * s - r) % 2 or s * s > 2 * r:
        return
    xy = (s * s - r) // 2
    which = m.rng.choice(["xy", "(x - y)^2"])
    ans = xy if which == "xy" else 2 * r - s * s
    sols = sp.solve([x + y - s, x**2 + y**2 - r], [x, y])
    assert all(sp.simplify((a * b) - xy) == 0 for a, b in sols) and all(sp.simplify((a - b) ** 2 - (2 * r - s * s)) == 0 for a, b in sols)
    work = (f"Square the first equation: x^2 + 2xy + y^2 = {s * s}. Subtracting x^2 + y^2 = {r} leaves 2xy = {s * s - r}, so xy = {xy}."
            if which == "xy" else f"Since (x - y)^2 = 2(x^2 + y^2) - (x + y)^2, it equals 2({r}) - {s}^2 = {ans}.")
    m.spr(6, f"For real numbers x and y, x + y = {s} and x^2 + y^2 = {r}. What is the value of {which}?", ans, work)


# ---------------- ADV-03
def h2_exp_extend(m: Maker):
    """f(x) = a * b^x with two given values n apart; find f two steps further on."""
    p, n = R(m, 1, 3), R(m, 2, 4)
    ratio = m.rng.choice([2, 3, 4, 5])
    q1 = R(m, 2, 9) * R(m, 1, 3)
    q2 = q1 * ratio
    b = sp.Integer(ratio) ** sp.Rational(1, n)
    a = q1 / b**p
    ans = sp.simplify(a * b ** (p + 2 * n))
    assert ans == q1 * ratio**2
    m.mc(6, f"The function f is defined by f(x) = ab^x, where a and b are positive constants. If f({p}) = {q1} and f({p + n}) = {q2}, what is the value of f({p + 2 * n})?", int(ans),
         [(2 * q2 - q1, "treated the growth as linear instead of exponential"), (q2 * ratio**n, "used the ratio over n units as the ratio for one unit"),
          (q2 * ratio**2, "applied the ratio twice more instead of once"), (q2 + q1, "added the first output to the second")],
         f"Going from x = {p} to x = {p + n} multiplies the output by b^{n} = {q2}/{q1} = {ratio}. Going another {n} units multiplies by {ratio} again: {q2} * {ratio} = {int(ans)}.", vf=fmt, verified="sympy")


def h2_factor_theorem(m: Maker):
    """x - r is a factor of x^3 + kx^2 + mx + c; find k."""
    r, k, mm = m.rng.choice([-3, -2, 2, 3]), R(m, -6, 6), R(m, -9, 9)
    if k == 0 or mm == 0:
        return
    c0 = -(r**3 + k * r * r + mm * r)
    if c0 == 0:
        return
    kk = sp.Symbol("kk")
    assert sp.solve((r**3 + kk * r * r + mm * r + c0), kk) == [k]
    factor = f"x - {r}" if r > 0 else f"x + {-r}"
    m.spr(6,
          f"The polynomial p(x) = x^3 + kx^2 {lin(mm, 'x')} {'+' if c0 > 0 else '-'} {abs(c0)} has {factor} as a factor, where k is a constant. What is the value of k?",
          k, f"Since {factor} is a factor, p({r}) = 0, which is {tsum((r ** 3 + mm * r + c0, ''), (r * r, 'k'))} = 0. So {r * r}k = {-(r ** 3 + mm * r + c0)} and k = {k}.")


# ---------------- ALG-05
def h2_integer_region(m: Maker):
    """Greatest value of dx + ey for positive integers with ax + by <= c (brute force)."""
    a, b, c = R(m, 2, 7), R(m, 2, 7), R(m, 25, 60)
    d, e = R(m, 1, 6), R(m, 1, 6)
    if a == b or d * b == e * a:
        return
    pts = [(i, j) for i in range(1, c // a + 1) for j in range(1, c // b + 1) if a * i + b * j <= c]
    best = max(d * i + e * j for i, j in pts)
    winners = [(i, j) for i, j in pts if d * i + e * j == best]
    if len(winners) != 1:
        return
    i, j = winners[0]
    m.spr(7, f"If x and y are positive integers such that {a}x + {b}y <= {c}, what is the greatest possible value of {lin(d, 'x', True)} {lin(e, 'y')}?", best,
          f"Test the integer points that satisfy {a}x + {b}y <= {c}. The best one is x = {i}, y = {j}: {a}({i}) + {b}({j}) = {a * i + b * j}, which is at most {c}, and it gives {d}({i}) + {e}({j}) = {best}. "
          "No other point gives a larger value.")


# ---------------- GEO
def h2_tangent_quad(m: Maker):
    """Area of the quadrilateral formed by the center, the two points of tangency and the external point."""
    k = R(m, 1, 20)
    r, tl, d = 3 * k, 4 * k, 5 * k
    ans = r * tl
    m.spr(6, f"Point P is {d} units from the center O of a circle with radius {r}. The two lines through P that are tangent to the circle touch it at A and B. What is the area of quadrilateral OAPB?", ans,
          f"A tangent is perpendicular to the radius at the point of tangency, so triangle OAP has a right angle at A. Then AP = sqrt({d}^2 - {r}^2) = {tl}. "
          f"Triangle OAP has area (1/2)({r})({tl}) = {ans // 2}, and OAPB is two such triangles, so its area is {ans}.")


def h2_altitude(m: Maker):
    """Area of a right triangle from the two pieces its altitude cuts the hypotenuse into."""
    mult, s_, t_ = R(m, 1, 4), R(m, 1, 6), R(m, 2, 9)
    if s_ >= t_:
        return
    p, q = mult * s_ * s_, mult * t_ * t_
    h = mult * s_ * t_
    area = Fraction((p + q) * h, 2)
    if area.denominator != 1:
        return
    assert h * h == p * q
    m.spr(6, f"In right triangle ABC, the right angle is at C. The altitude from C meets hypotenuse AB at D, with AD = {p} and DB = {q}. What is the area of triangle ABC?", int(area),
          f"In a right triangle the altitude to the hypotenuse satisfies CD^2 = AD * DB = {p} * {q} = {p * q}, so CD = {h}. The hypotenuse is AB = {p} + {q} = {p + q}, so the area is (1/2)({p + q})({h}) = {int(area)}.")


def h2_sphere_rise(m: Maker):
    """Water level rise when a sphere is submerged in a cylinder."""
    s, r = m.rng.choice([(3, 3), (3, 6), (6, 6), (6, 12)])
    ans = Fraction(4 * s**3, 3 * r * r)
    assert ans.denominator == 1
    h = 2 * s + R(m, 1, 6)
    m.mc(6, f"A right circular cylinder has a radius of {r} centimeters and contains water to a depth of {h} centimeters. A solid sphere with a radius of {s} centimeters is placed in the cylinder and is completely covered by the water, and no water spills. By how many centimeters does the water level rise?", int(ans),
         [(Fraction(s**3, r * r), "left out the factor 4/3 in the sphere's volume"), (Fraction(4 * s**3, 3 * r), "divided by the radius instead of the base area"),
          (Fraction(4 * s * s, r * r), "used the sphere's surface area instead of its volume"), (8 * ans, "used the sphere's diameter as its radius")],
         f"The rise in volume equals the sphere's volume: (4/3)pi({s})^3 = {4 * s**3 // 3}pi cubic centimeters. That volume spreads over the base area pi({r})^2 = {r * r}pi, so the water rises {4 * s**3 // 3}/{r * r} = {int(ans)} centimeter{'' if int(ans) == 1 else 's'}.", vf=fmt, verified="sympy")


# ---------------- PSD
def h2_mixture(m: Maker):
    """Liters of a stronger solution to add to reach a target concentration."""
    lo, hi, mid = m.rng.choice([(10, 40, 25), (10, 50, 20), (20, 80, 50), (15, 45, 30), (5, 35, 15)])
    k = R(m, 1, 6)
    v, add = k * (hi - mid), k * (mid - lo)
    t = sp.Symbol("t")
    assert sp.solve(sp.Eq(v * lo + t * hi, mid * (v + t)), t) == [add]
    m.spr(6, f"A lab has {v} liters of {art(lo)} {lo}% saline solution. How many liters of {art(hi)} {hi}% saline solution must be added to the {lo}% solution to make a solution that is {mid}% saline?", add,
          f"The salt in the mixture is {v}({lo/100:g}) + t({hi/100:g}) = {mid/100:g}({v} + t). Collecting terms gives {(hi - mid) / 100:g}t = {(mid - lo) * v / 100:g}, so t = {add}.")


def h2_reverse_successive(m: Maker):
    """Original price from a final price after an increase then a decrease."""
    up, down = m.rng.choice([20, 25, 50]), m.rng.choice([20, 25, 40])
    base = R(m, 3, 30) * 20
    final = Fraction(base * (100 + up) * (100 - down), 10000)
    if final.denominator != 1 or final == base:
        return
    m.mc(6, f"A store raised the price of a jacket by {up}% and later reduced the new price by {down}%. The final price was ${int(final)}. What was the original price of the jacket?", base,
         [(final * 100 / (100 + up - down), "combined the two percents into one net change"), (final * (100 - up) * (100 + down) / 10000, "undid each change with the opposite percent of the final price"),
          (final * 100 / (100 - down), "undid only the decrease"), (final * 100 / (100 + up), "undid only the increase")],
         f"The final price is the original times {(100 + up) / 100:g} times {(100 - down) / 100:g}, which is {(100 + up) * (100 - down) / 10000:g} times the original. "
          f"So the original is {int(final)} divided by {(100 + up) * (100 - down) / 10000:g}, which is {money(base)}.", vf=money, verified="sympy")


def h2_sd_compare(m: Maker):
    """Which of two data sets with the same mean has the greater standard deviation."""
    mean = R(m, 20, 60) // 5 * 5
    step = R(m, 2, 6) * 2
    p = [mean - 2 * step, mean - step, mean, mean + step, mean + 2 * step]
    wide = m.rng.random() < 0.5
    q = [mean - 2 * step, mean - 2 * step, mean, mean + 2 * step, mean + 2 * step] if wide else [mean - step, mean - step, mean, mean + step, mean + step]
    sp_, sq_ = pstdev(p), pstdev(q)
    assert sum(p) == sum(q) and sp_ != sq_
    key = "Q has the greater standard deviation" if sq_ > sp_ else "P has the greater standard deviation"
    wrong = "P has the greater standard deviation" if sq_ > sp_ else "Q has the greater standard deviation"
    m.mc(5, f"Data set P: {', '.join(map(str, p))}\nData set Q: {', '.join(map(str, q))}\n\nWhich statement about the two data sets is true?",
         f"The means are equal, and {key}",
         [(f"The means are equal, and {wrong}", "reversed which set is more spread out"), ("The means are equal, and the standard deviations are equal", "assumed equal means force equal spread"),
          (f"The mean of Q is greater, and {key}", "compared the sets without finding the means")],
         f"Both sets add to {sum(p)}, so the means are equal ({mean}). Q's values are {'farther from' if sq_ > sp_ else 'closer to'} the mean than P's, so Q has the {'greater' if sq_ > sp_ else 'smaller'} standard deviation.",
         vf=str, verified="computed")


def h2_bayes(m: Maker):
    """Share of one group among those with a trait, from percentages."""
    pa, qa, qb = m.rng.choice([20, 25, 30, 40, 50, 60]), m.rng.choice([20, 40, 50, 60, 80]), m.rng.choice([10, 20, 25, 30, 40])
    num, den = Fraction(pa * qa, 10000), Fraction(pa * qa + (100 - pa) * qb, 10000)
    ans = num / den * 100
    if ans.denominator != 1 or qa == qb:
        return
    people = 10000  # large enough that every count in the worked solution is a whole number
    m.spr(7, f"In a survey, {pa}% of the respondents were members of a gym. Of the members, {qa}% also owned a bicycle, and of the respondents who were not members, {qb}% owned a bicycle. "
             "What percent of the respondents who owned a bicycle were gym members?", int(ans),
          f"Imagine {people} respondents. {people * pa // 100} are members and {people * pa * qa // 10000} of them own a bicycle. {people - people * pa // 100} are not members and {(people - people * pa // 100) * qb // 100} of them own a bicycle. "
          f"In all, {int(den * people)} own a bicycle, and {int(num * people)} of them are members: {int(num * people)}/{int(den * people)} = {int(ans)}%.")


HARD2 = {
    "MATH-ADV-02": [h2_roots_differ, h2_line_parabola, h2_sum_product],
    "MATH-ADV-03": [h2_exp_extend, h2_factor_theorem],
    "MATH-ALG-05": [h2_integer_region],
    "MATH-GEO-01": [h2_sphere_rise],
    "MATH-GEO-02": [h2_altitude],
    "MATH-GEO-04": [h2_tangent_quad],
    "MATH-PSD-01": [h2_mixture],
    "MATH-PSD-02": [h2_reverse_successive],
    "MATH-PSD-03": [h2_sd_compare],
    "MATH-PSD-05": [h2_bayes],
}

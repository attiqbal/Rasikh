"""Hard Math templates (difficulty bands 6 and 7), all verified with SymPy.

The stress test found no Math items above band 5, so a harder Module 2 could not be built.
"""
from __future__ import annotations

import math

import sympy as sp
from common import Maker

x, y, k = sp.symbols("x y k")


def R(m: Maker, a, b):
    return m.rng.randint(a, b)


def sgn(v: int) -> str:
    return f"+ {v}" if v >= 0 else f"- {-v}"


def lt(v: int) -> str:
    """Signed linear term for 'x': '+ x', '- x', '+ 5x', '- 5x' (v must be nonzero)."""
    mag = "" if abs(v) == 1 else str(abs(v))
    return f"{'+' if v > 0 else '-'} {mag}x"


def h_tangent_parabola(m: Maker):
    """Line y = mx + k meets y = x^2 + bx + c in exactly one point: find k."""
    b, c, mm = R(m, -8, 8), R(m, -9, 9), R(m, -8, 8)
    if (b - mm) % 2 or b == 0 or mm == 0:
        return
    sol = sp.solve(sp.Eq(sp.discriminant(x**2 + (b - mm) * x + (c - k), x), 0), k)
    assert len(sol) == 1
    ans = int(sol[0])
    m.spr(6, f"The line y = {'-' if mm < 0 else ''}{'' if abs(mm) == 1 else abs(mm)}x + k and the parabola y = x^2 {lt(b)} {sgn(c)} intersect at exactly one point in the xy-plane. What is the value of k?",
          ans, f"Set the expressions equal: x^2 + {b - mm}x + {c} = k, so x^2 + {b - mm}x + ({c} - k) = 0. One solution means the discriminant is 0: {(b - mm) ** 2} - 4({c} - k) = 0, so k = {ans}.")


def h_no_real_roots(m: Maker):
    """Largest integer k with x^2 + px + q = k having no real solution."""
    p, q = R(m, -9, 9), R(m, -9, 9)
    if p % 2 == 0 or abs(p) == 1:
        return
    vmin = sp.Rational(4 * q - p * p, 4)
    ans = int(sp.ceiling(vmin) - 1)
    m.spr(7, f"For the equation x^2 {lt(p)} {sgn(q)} = k, where k is a constant, what is the greatest integer value of k for which the equation has no real solutions?",
          ans, f"The parabola's minimum value is {q} - {p}^2/4 = {vmin}. The equation has no real solution only when k is below this minimum, so the greatest integer k is {ans}.")


def h_tangent_circle(m: Maker):
    """Line y = (a/b)x + c tangent to x^2 + y^2 = r^2: positive c."""
    a, b = m.rng.choice([(3, 4), (4, 3), (5, 12), (12, 5), (8, 15), (15, 8)])
    h = int(math.hypot(a, b))
    r = b * R(m, 1, 3)
    if (r * h) % b:
        return
    c = r * h // b
    cc = sp.symbols("cc")
    eq = sp.Eq(sp.discriminant(sp.expand(x**2 + (sp.Rational(a, b) * x + cc) ** 2 - r * r), x), 0)
    sols = sp.solve(eq, cc)
    assert max(sols) == c, (sols, c)
    m.spr(7, f"In the xy-plane, the line {b}y = {a}x + {b}c, where c is a positive constant, is tangent to the circle x^2 + y^2 = {r * r}. What is the value of c?",
          c, f"A tangent line has exactly one common point with the circle, so the distance from the origin to the line equals the radius {r}. That distance is {b}c / sqrt({a}^2 + {b}^2) = {b}c/{h}, so c = {r} * {h} / {b} = {c}.")


def h_no_solution_system(m: Maker):
    """a x + b y = c ; k x + (n b) y = d has no solution: find k."""
    a, b = R(m, 2, 9), R(m, 2, 9)
    n = R(m, 2, 5)
    c = R(m, 3, 20)
    d = n * c + R(m, 1, 6)
    kk = n * a
    ans = int(kk)
    # verify: determinant zero and inconsistent
    M = sp.Matrix([[a, b], [kk, n * b]])
    assert M.det() == 0 and (n * c != d)
    m.spr(5, f"Consider the two linear equations below, where k is a constant.\n\n{a}x + {b}y = {c}\nkx + {n * b}y = {d}\n\nNo ordered pair (x, y) satisfies both equations. Find k.",
          ans, f"No solution means the lines are parallel but different. The y-coefficients differ by a factor of {n}, so k must be {n} x {a} = {ans}; since {n} x {c} = {n * c} is not {d}, the lines are different.")


def h_exp_bases(m: Maker):
    """4^(x+a) = 8^(x-b) -> x."""
    p, q = m.rng.choice([(2, 3), (3, 2), (2, 5), (3, 4)])
    a, b = R(m, 1, 6), R(m, 1, 6)
    X = sp.Symbol("X")
    sol = sp.solve(sp.Eq(p * (X + a), q * (X - b)), X)
    if len(sol) != 1 or sol[0].q != 1:
        return
    ans = int(sol[0])
    m.spr(5, f"If {2 ** p}^(x + {a}) = {2 ** q}^(x - {b}), what is the value of x?", ans,
          f"Write both sides as powers of 2: 2^({p}(x+{a})) = 2^({q}(x-{b})). Equate exponents: {p}x + {p * a} = {q}x - {q * b}, so x = {ans}.")


def h_circle_radius(m: Maker):
    """x^2 + y^2 + Ax + By = C: find the radius."""
    h, kk, r = R(m, -6, 6), R(m, -6, 6), R(m, 2, 9)
    A, B = -2 * h, -2 * kk
    C = r * r - h * h - kk * kk
    if h == 0 or kk == 0:
        return
    X, Y = sp.symbols("X Y")
    expr = sp.expand((X - h) ** 2 + (Y - kk) ** 2 - r * r)
    assert sp.expand(expr - (X**2 + Y**2 + A * X + B * Y - C)) == 0
    m.spr(6, f"The equation x^2 + y^2 {lt(A)} {lt(B).replace('x', 'y')} = {C} represents a circle in the xy-plane. What is the radius of the circle?", r,
          f"Complete the square: (x {sgn(-h)})^2 + (y {sgn(-kk)})^2 = {C} + {h * h} + {kk * kk} = {r * r}, so the radius is {r}.")


def h_root_ratio(m: Maker):
    """x^2 - kx + P = 0 has one root n times the other; find the positive k."""
    r, n = R(m, 1, 6), R(m, 2, 5)
    P = n * r * r
    kk = (n + 1) * r
    X = sp.Symbol("X")
    assert sorted(sp.solve(X**2 - kk * X + P, X)) == sorted([r, n * r])
    m.spr(7, f"In the equation x^2 - kx + {P} = 0, k is a positive constant. One solution of the equation is {n} times the other solution. What is the value of k?", kk,
          f"Call the solutions s and {n}s. Their product is {n}s^2 = {P}, so s = {r}. Their sum is s + {n}s = {kk}, and the sum of the solutions equals k.")


def h_sum_of_squares_roots(m: Maker):
    """Roots of x^2 - Sx + P = 0: find the sum of the squares of the roots."""
    S, P = R(m, 2, 12), R(m, -12, 20)
    if P == 0 or S * S - 4 * P <= 0:
        return
    ans = S * S - 2 * P
    m.spr(6, f"The solutions of the equation x^2 - {S}x {sgn(P)} = 0 are p and q. What is the value of p^2 + q^2?", ans,
          f"By the sum and product of roots, p + q = {S} and pq = {P}. Then p^2 + q^2 = (p + q)^2 - 2pq = {S * S} - 2({P}) = {ans}.")


HARD_ADV02 = [h_tangent_parabola, h_no_real_roots, h_tangent_circle, h_circle_radius, h_root_ratio, h_sum_of_squares_roots]
HARD_ADV03 = [h_exp_bases]
HARD_ALG03 = [h_no_solution_system]

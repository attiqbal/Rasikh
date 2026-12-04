"""Math batch 13 (2026-11-11): hard items (bands 6 and 7) for the six Math skills with the fewest hard items.

Skills: ALG-01 linear equations in one variable, ALG-04 systems of two linear equations, ADV-01 equivalent
expressions, ALG-02 linear equations in two variables, ALG-03 linear functions, PSD-04 two-variable data.
Modelled on math_hard4.py. The batch-12 items were lowered one band by the 2026-11-11 blind solve, so these
templates add a step (a symbolic constant, a unit change, a second representation) and are tagged conservatively.

Every key is recomputed with SymPy or exact Fraction arithmetic before the item is kept, and every multiple-choice
distractor is checked to be wrong. Wrong-answer rationales reuse wording from the reviewed Math trap sheet
(content/sat/review/math_trap_mapping.csv), so apply_math_traps can tag them. Typed (student-produced response)
items list the grid-in forms a student could enter. Contexts are invented.

The hint ladders for these templates live in HINTS5 below and are merged into math_hints.HINTS on import.
"""
from __future__ import annotations

import functools
import re
from fractions import Fraction
from math import gcd

import sympy as sp
from common import Maker, art, fmt
from math_hints import HINTS
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
)

x, y, k, t = sp.symbols("x y k t")


def R(m: Maker, a: int, b: int) -> int:
    return m.rng.randint(a, b)


def term(c: int | Fraction, v: str = "x") -> str:
    """Leading term: 3x, x, -x."""
    return v if c == 1 else f"-{v}" if c == -1 else f"{fmt(c)}{v}"


def plus(c: int, v: str = "") -> str:
    """A following term with its sign: + 3x, - x, + 5."""
    mag = abs(c)
    body = (v if mag == 1 else f"{mag}{v}") if v else str(mag)
    return f"- {body}" if c < 0 else f"+ {body}"


def par(v: int | Fraction) -> str:
    return f"({fmt(v)})" if v < 0 else fmt(v)


def dec(v: Fraction | int) -> str:
    """A terminating value as a decimal: 9/4 -> 2.25."""
    v = Fraction(v)
    assert terminating(v), v
    s = f"{float(v):.6f}".rstrip("0").rstrip(".")
    assert Fraction(s) == v
    return s


def dval(v: Fraction | int) -> str:
    """A decimal option: exact when it terminates, otherwise to two places."""
    v = Fraction(v)
    return dec(v) if terminating(v) else f"{float(v):.2f}"


def terminating(v: Fraction) -> bool:
    d = v.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    return d == 1


def typable(s: str) -> bool:
    return len(s) <= (6 if s.startswith("-") else 5)


def grid_forms(v: Fraction) -> list[str]:
    """Other grid-in forms of a non-integer answer: the exact decimal, or a repeating decimal truncated
    and rounded to fill the entry (5 characters, 6 with a minus sign), with and without the leading 0."""
    if v.denominator == 1:
        return []
    sign = "-" if v < 0 else ""
    a = abs(v)
    ip = int(a)
    leads = [str(ip)] if ip else ["", "0"]
    out: list[str] = []
    for lead in leads:
        nd = 5 - len(lead) - 1
        if nd < 1:
            continue
        if terminating(a) and len(dec(a).split(".")[1]) <= nd:
            out.append(sign + lead + "." + dec(a).split(".")[1])
            continue
        scale = 10**nd
        tr = (a.numerator * scale) // a.denominator
        rd = (a.numerator * scale * 2 + a.denominator) // (2 * a.denominator)
        for n in dict.fromkeys([tr, rd]):
            whole, frac = divmod(n, scale)
            if (str(whole) if whole else lead) != lead:
                continue
            out.append(sign + lead + "." + str(frac).zfill(nd))
    return [s for s in dict.fromkeys(out) if typable(s)]


def typed(m: Maker, diff: int, stem: str, answer: int | Fraction, expl: str, stimulus: str | None = None,
          decimal_key: bool = False) -> bool:
    """A typed item that stays typed: the runner's integer-to-multiple-choice conversion is switched off, because
    this module sets its own split of typed and multiple-choice items (about 30% typed)."""
    ans = Fraction(answer)
    if ans.denominator == 1:
        key: int | str = int(ans)
        extra: tuple[str, ...] = ()
    else:
        key = dec(ans) if decimal_key and terminating(ans) else fmt(ans)
        extra = tuple(s for s in [fmt(ans), *grid_forms(ans)] if s != key)
    if not typable(str(key)):
        return False
    rate, m.mc_rate = m.mc_rate, 0.0
    try:
        return m.spr(diff, stem, key, expl, extra=extra, stimulus=stimulus, verified="sympy")
    finally:
        m.mc_rate = rate


def choice(m: Maker, diff: int, stem: str, key, wrongs, expl: str, vf=fmt, stimulus: str | None = None) -> bool:
    """Multiple choice with item-specific distractors. A distractor that happens to equal the key is dropped, and Maker.mc
    then refuses an item left with fewer than three distinct distractors, so the template simply draws again."""
    wrongs = [(w, why) for w, why in wrongs if vf(w) != vf(key)]
    return m.mc(diff, stem, key, wrongs, expl, vf=vf, stimulus=stimulus, verified="sympy")


def retry(fn):
    """Call a template until it adds one item (at most 80 draws), so Maker.run spreads items evenly over templates and the
    typed/multiple-choice split stays where the template order puts it. The name is kept for hints and clone groups."""
    @functools.wraps(fn)
    def inner(m: Maker) -> None:
        start = len(m.items)
        for _ in range(80):
            fn(m)
            if len(m.items) > start:
                return
    return inner


def kexpr(c: Fraction) -> str:
    """c*k written as 7k/4, k, -k/2, 3k."""
    c = Fraction(c)
    num = term(c.numerator, "k")
    return num if c.denominator == 1 else f"{num}/{c.denominator}"


# ================================================================ ALG-01 linear equations in one variable
@retry
def h5_k_no_solution(m: Maker):
    """a(kx - b) = kx + c(x - d) has no solution: k = c/(a - 1), a fraction."""
    a, c = R(m, 3, 7), R(m, 2, 11)
    b, d = R(m, 1, 9), R(m, 1, 9)
    if c % (a - 1) == 0 or a * b == c * d:
        return
    key = Fraction(c, a - 1)
    lhs, rhs = a * (k * x - b), k * x + c * (x - d)
    sol = sp.solve(sp.Poly(sp.expand(lhs - rhs), x).coeff_monomial(x), k)
    assert sol == [sp.Rational(key.numerator, key.denominator)]
    assert sp.solve(sp.Eq(lhs.subs(k, sol[0]), rhs.subs(k, sol[0])), x) == []
    wrongs = [(Fraction(c, a), "algebra slip when isolating the variable"), (Fraction(c, a + 1), "sign error"),
              (Fraction(a - 1, c), "flipped the ratio"), (-key, "right size, wrong sign")]
    for w, _ in wrongs:  # every distractor leaves exactly one solution
        assert len(sp.solve(sp.Eq(lhs.subs(k, sp.Rational(w.numerator, w.denominator)), rhs.subs(k, sp.Rational(w.numerator, w.denominator))), x)) == 1
    choice(m, 6, f"In the equation {a}(kx - {b}) = kx + {c}(x - {d}), k is a constant. For what value of k does the equation have no solution?",
           key, wrongs,
           f"Expand: {a}kx - {a * b} = kx + {c}x - {c * d}. Collect the x terms: ({a}k - k - {c})x = {a * b - c * d}. "
           f"The right side is not 0, so there is no solution exactly when {a - 1}k - {c} = 0, that is k = {fmt(key)}.")


@retry
def h5_three_fractions(m: Maker):
    """(px + q)/a - (x - r)/b = (x + s)/c, solved exactly; the answer is often a fraction."""
    a, b, c = m.rng.sample([2, 3, 4, 5, 6, 8, 9, 10, 12], 3)
    p = R(m, 2, 4)
    q, r, s = R(m, -9, 9), R(m, 1, 9), R(m, 1, 9)
    if q == 0:
        return
    sol = sp.solve(sp.Eq((p * x + q) / sp.Integer(a) - (x - r) / sp.Integer(b), (x + s) / sp.Integer(c)), x)
    if len(sol) != 1:
        return
    ans = Fraction(int(sp.numer(sol[0])), int(sp.denom(sol[0])))
    if ans.denominator > 9 or abs(ans) > 60:
        return
    lcm = sp.ilcm(a, b, c)
    typed(m, 6, f"What value of x satisfies the equation ({term(p)} {plus(q)})/{a} - (x - {r})/{b} = (x + {s})/{c}?", ans,
          f"Multiply every term by {lcm}: {lcm // a}({term(p)} {plus(q)}) - {lcm // b}(x - {r}) = {lcm // c}(x + {s}). "
          f"Expand and collect: {term(p * lcm // a - lcm // b - lcm // c)} = {lcm // c * s - lcm // a * q - lcm // b * r}"
          + (f", so x = {fmt(ans)}." if p * lcm // a - lcm // b - lcm // c != 1 else "."))


@retry
def h5_inf_two_constants(m: Maker):
    """a(bx - k) + cx = jx + d has infinitely many solutions: find j + k."""
    a, b = R(m, 2, 7), R(m, 2, 6)
    c = m.rng.choice([-5, -4, -3, -2, 2, 3, 4, 5, 6, 7])
    k0 = m.rng.choice([-8, -7, -6, -5, -4, -3, -2, 2, 3, 4, 5, 6, 7, 8])
    d = -a * k0
    j0 = a * b + c
    jj = sp.Symbol("j")
    sol = sp.solve(sp.Poly(sp.expand(a * (b * x - k) + c * x - (jj * x + d)), x).coeffs(), [jj, k], dict=True)
    assert sol == [{jj: j0, k: k0}]
    key = j0 + k0
    if j0 == 0 or key == 0:
        return
    wrongs = [(j0 - k0, "sign error"), (a * b + k0, "algebra slip when isolating the variable"),
              (j0 + d, "confused the coefficient with the variable"), (key + 2, "Off by two: an arithmetic slip.")]
    choice(m, 6, f"In the equation {a}({b}x - k) {plus(c, 'x')} = jx {plus(d)}, j and k are constants. The equation has infinitely many solutions. "
                 f"What is the value of j + k?", key, wrongs,
           f"The left side is {j0}x - {a}k. For infinitely many solutions both sides must match: j = {a}*{b} {plus(c)} = {j0} and "
           f"-{a}k = {d}, so k = {k0}. Then j + k = {j0} {plus(k0)} = {key}.")


@retry
def h5_repair_bill(m: Maker):
    """Bill = (1 + tax)(fee + rate per quarter hour); find the hours of labor."""
    tax = m.rng.choice([5, 6, 8, 10])
    fee, rate = m.rng.choice([25, 30, 35, 40, 45, 60]), m.rng.choice([9, 11, 12, 14, 15, 18])
    n = R(m, 5, 15)
    if n % 4 == 0:
        return
    pre = fee + rate * n
    bill = Fraction(100 + tax, 100) * pre
    sol = sp.solve(sp.Eq(sp.Rational(100 + tax, 100) * (fee + rate * 4 * t), sp.Rational(bill.numerator, bill.denominator)), t)
    key = Fraction(n, 4)
    assert sol == [sp.Rational(n, 4)]
    wrongs = [(Fraction(n), "unit conversion error"), (Fraction(4 * n), "conversion factor inverted or wrong"),
              (Fraction(pre + fee, 4 * rate), "added instead of subtracting")]
    choice(m, 6, f"A repair shop charges a flat fee of ${fee} plus ${rate} for each 15 minutes of labor, and then adds {"an" if tax == 8 else "a"} {tax}% sales tax to that amount. "
                 f"A customer's total bill was ${float(bill):.2f}. How many hours of labor were charged?", key, wrongs,
           f"Remove the tax first: {float(bill):.2f}/{(100 + tax) / 100:.2f} = {pre}. Subtract the fee: {pre} - {fee} = {pre - fee}, "
           f"which is {pre - fee}/{rate} = {n} quarter hours. That is {n}/4 = {dec(key)} hours.", vf=dval)


@retry
def h5_half_block(m: Maker):
    """(px - q)/a + (px - q)/b = c: find 2px - 2q without solving for x."""
    p = R(m, 2, 5)
    q = R(m, 1, 9)
    a, b = m.rng.sample([2, 3, 4, 5, 6, 7, 8, 9], 2)
    u = Fraction(R(m, 2, 9) * (a * b), gcd(a * b, a + b))
    c = u * Fraction(a + b, a * b)
    if c.denominator != 1 or c > 60:
        return
    sol = sp.solve(sp.Eq((p * x - q) / sp.Integer(a) + (p * x - q) / sp.Integer(b), int(c)), x)
    xv = Fraction(int(sp.numer(sol[0])), int(sp.denom(sol[0])))
    assert 2 * (p * xv - q) == 2 * u
    key = 2 * u
    wrongs = [(u, "Half the correct value: divided one time too many."), (xv, "confused the coefficient with the variable"),
              (2 * c * Fraction(a + b, a * b), "flipped the ratio")]
    choice(m, 6, f"If ({term(p)} - {q})/{a} + ({term(p)} - {q})/{b} = {c}, what is the value of {2 * p}x - {2 * q}?", key, wrongs,
           f"Let u = {term(p)} - {q}. Then u/{a} + u/{b} = {c}, so u*({fmt(Fraction(a + b, a * b))}) = {c} and u = {fmt(u)}. "
           f"The expression {2 * p}x - {2 * q} is 2u = {fmt(key)}.")


@retry
def h5_catch_up(m: Maker):
    """Second rider leaves later and faster: minutes until she catches up."""
    v1 = m.rng.choice([12, 14, 15, 16, 18, 20])
    v2 = v1 + m.rng.choice([2, 3, 4, 5, 6, 8])
    delay = m.rng.choice([10, 12, 15, 18, 20, 24, 25, 30, 36, 40, 45])
    T = Fraction(v1 * delay, v2 - v1)
    if T.denominator != 1:
        return
    sol = sp.solve(sp.Eq(v2 * t / 60, v1 * (t + delay) / sp.Integer(60)), t)
    assert sol == [int(T)]
    names = m.rng.sample(["Ines", "Kofi", "Rhea", "Tomas", "Yuki", "Bram", "Leda", "Arjun"], 2)
    typed(m, 6, f"{names[0]} starts cycling along a trail at a constant {v1} kilometers per hour. {delay} minutes later, {names[1]} starts from the same "
                f"point and follows the same trail at a constant {v2} kilometers per hour. How many minutes after {names[1]} starts does {names[1]} catch up with {names[0]}?",
          int(T), f"Let t be {names[1]}'s riding time in minutes. Distances match when {v2}(t/60) = {v1}((t + {delay})/60), so "
                  f"{v2}t = {v1}t + {v1 * delay}, {v2 - v1}t = {v1 * delay} and t = {int(T)}.")


@retry
def h5_x_in_terms_of_k(m: Maker):
    """ax - b(k - x) = c(x + k): x = (b + c)k/(a + b - c)."""
    a, b, c = R(m, 2, 9), R(m, 2, 9), R(m, 2, 9)
    den = a + b - c
    if den in (0, 1, -1) or a - b - c == 0 or c == b:
        return
    key = Fraction(b + c, den)
    if key.denominator == 1:
        return
    sol = sp.solve(sp.Eq(a * x - b * (k - x), c * (x + k)), x)
    assert sp.simplify(sol[0] - sp.Rational(key.numerator, key.denominator) * k) == 0
    wrongs = [(Fraction(c - b, den), "sign error"), (Fraction(b + c, a - b - c), "flipped one sign"),
              (Fraction(den, b + c), "flipped the ratio")]
    choice(m, 6, f"In the equation {a}x - {b}(k - x) = {c}(x + k), k is a positive constant. Which expression gives x in terms of k?",
           key, wrongs,
           f"Distribute: {a}x - {b}k + {b}x = {c}x + {c}k. Collect: {term(den)} = {b + c}k, so x = {kexpr(key)}.", vf=kexpr)


# ================================================================ ALG-04 systems of two linear equations
def _solve2(e1, e2):
    sol = sp.solve([e1, e2], [x, y], dict=True)
    return sol


@retry
def h5_sys_k_no_solution(m: Maker):
    """ax + ky = c and bx + dy = e: no solution when k = ad/b (a fraction) and the constants are not in proportion."""
    a, b = m.rng.sample([2, 3, 4, 5, 6, 7, 8, 9], 2)
    d = m.rng.choice([-7, -5, -4, -3, -2, 2, 3, 4, 5, 7])
    c, e = R(m, 2, 40), R(m, 2, 40)
    key = Fraction(a * d, b)
    if key.denominator == 1 or Fraction(c, e) == Fraction(a, b):
        return
    kk = sp.Rational(key.numerator, key.denominator)
    assert _solve2(sp.Eq(a * x + kk * y, c), sp.Eq(b * x + d * y, e)) == []
    wrongs = [(Fraction(b * d, a), "flipped the ratio"), (-key, "right size, wrong sign"), (key + 1, "Off by one: a small arithmetic slip.")]
    for w, _ in wrongs:
        assert len(_solve2(sp.Eq(a * x + sp.Rational(w.numerator, w.denominator) * y, c), sp.Eq(b * x + d * y, e))) == 1
    choice(m, 6, f"In the system of equations below, k is a constant.\n{a}x + ky = {c}\n{b}x {plus(d, 'y')} = {e}\n"
                 f"For what value of k does the system have no solution?", key, wrongs,
           f"A system of two linear equations has no solution when the lines are parallel and distinct. Parallel needs the coefficients in "
           f"proportion: {a}/{b} = k/{par(d)}, so k = {a}*{par(d)}/{b} = {fmt(key)}. The constants {c} and {e} are not in the ratio {a}:{b}, "
           f"so the lines are distinct and the system has no solution.")


@retry
def h5_sys_combo(m: Maker):
    """Ask for ex + fy, which is a small combination of the two equations; solving for x and y is messy."""
    al, be = m.rng.choice([(1, 1), (2, 1), (1, -1), (2, -1), (1, 2), (3, -1), (1, -2)])
    a1, b1 = R(m, 2, 9), m.rng.choice([-7, -5, -4, -3, -2, 2, 3, 4, 5, 6, 7])
    a2, b2 = m.rng.choice([-6, -5, -4, -3, -2, 2, 3, 4, 5, 6]), R(m, 2, 9)
    det = a1 * b2 - a2 * b1
    if abs(det) < 3:
        return
    ex, fy = al * a1 + be * a2, al * b1 + be * b2
    if 0 in (ex, fy) or abs(ex) == 1 or abs(fy) == 1:
        return
    c1, c2 = R(m, -30, 40), R(m, -30, 40)
    if 0 in (c1, c2):
        return
    sol = _solve2(sp.Eq(a1 * x + b1 * y, c1), sp.Eq(a2 * x + b2 * y, c2))
    if len(sol) != 1 or sol[0][x].is_integer or sol[0][y].is_integer:
        return
    key = al * c1 + be * c2
    assert sp.simplify(ex * sol[0][x] + fy * sol[0][y] - key) == 0
    wrongs = [(al * c1 - be * c2, "sign error"), (be * c1 + al * c2, "swapped the factors"),
              (c1 + c2 if (al, be) != (1, 1) else c1 - c2, "arithmetic slip"), (key + 2, "Off by two: an arithmetic slip.")]
    how = {1: "", 2: "2 times ", 3: "3 times "}
    combo = f"{how[abs(al)]}the first equation {'plus' if be > 0 else 'minus'} {how[abs(be)]}the second"
    choice(m, 6, f"{term(a1)} {plus(b1, 'y')} = {c1}\n{term(a2)} {plus(b2, 'y')} = {c2}\n"
                 f"If (x, y) is the solution to the system of equations above, what is the value of {term(ex)} {plus(fy, 'y')}?", key, wrongs,
           f"There is no need to find x and y. Take {combo}: {term(ex)} {plus(fy, 'y')} = {al * c1} {plus(be * c2)} = {key}.")


@retry
def h5_sys_infinite_ab(m: Maker):
    """qy = r - px and ax + by = c have infinitely many solutions: find a + b."""
    p, q = R(m, 2, 9), R(m, 2, 9)
    if gcd(p, q) != 1:
        return
    r = R(m, 3, 30)
    s = m.rng.choice([Fraction(1, 2), Fraction(3, 2), Fraction(2, 3), Fraction(4, 3), Fraction(5, 2), Fraction(3, 4), Fraction(5, 3)])
    c = s * r
    if c.denominator != 1:
        return
    A, B = s * p, s * q
    aa, bb = sp.symbols("a b")
    # infinitely many solutions <=> the second equation is a multiple of px + qy = r
    lam = sp.Symbol("lam")
    sol = sp.solve([aa - lam * p, bb - lam * q, int(c) - lam * r], [aa, bb, lam], dict=True)
    assert sol and sol[0][aa] == sp.Rational(A.numerator, A.denominator) and sol[0][bb] == sp.Rational(B.numerator, B.denominator)
    typed(m, 6, f"In the system of equations below, a and b are constants.\n{q}y = {r} - {term(p)}\nax + by = {int(c)}\n"
                f"If the system has infinitely many solutions, what is the value of a + b?", A + B,
          f"Rewrite the first equation as {term(p)} + {q}y = {r}. For infinitely many solutions the second equation must be a multiple of it. "
          f"The constants give the multiple: {int(c)}/{r} = {fmt(s)}. So a = {fmt(s)}*{p} = {fmt(A)} and b = {fmt(s)}*{q} = {fmt(B)}, and a + b = {fmt(A + B)}.")


@retry
def h5_sys_passes(m: Maker):
    """Count, revenue and a what-if price rise: the what-if gives the season-pass count directly; find the season price."""
    p = m.rng.choice([12, 14, 15, 16, 18, 20])
    q = m.rng.choice([35, 40, 45, 48, 55, 60, 65])
    sn, dn = R(m, 20, 70), R(m, 60, 160)
    u = m.rng.choice([5, 8, 10, 12, 15])
    n, rev = sn + dn, p * dn + q * sn
    rev2 = rev + u * sn
    qq = sp.Symbol("q")
    sol = sp.solve([x + y - n, p * x + qq * y - rev, p * x + (qq + u) * y - rev2], [x, y, qq], dict=True)
    assert sol == [{x: dn, y: sn, qq: q}]
    avg = round(Fraction(rev, n))  # shown rounded to the nearest dollar
    wrongs = [(q + u, "ignored the condition"), (sn, "confused the coefficient with the variable"), (avg, "treated every ticket as the same price")]
    place = m.rng.choice(["A science museum", "A botanical garden", "A city aquarium", "A rock-climbing gym"])
    choice(m, 7, f"{place} charges ${p} for a day pass. Last month it sold {n} passes, some day passes and the rest season passes, for a total of ${rev:,}. "
                 f"If each season pass had cost ${u} more, the total would have been ${rev2:,}. What is the price, in dollars, of one season pass?", q, wrongs,
           f"Only the season passes change the total, so there were ({rev2} - {rev})/{u} = {sn} season passes and {n} - {sn} = {dn} day passes. "
           f"The day passes brought in {p}*{dn} = {p * dn}, so the season passes brought in {rev} - {p * dn} = {q * sn}, and one costs {q * sn}/{sn} = {q}.")


@retry
def h5_sys_mixture(m: Maker):
    """Two acid solutions mixed to a target concentration: litres of the stronger one."""
    p, q = m.rng.choice([(10, 40), (15, 35), (12, 30), (20, 50), (5, 25), (8, 32), (18, 48)])
    V = m.rng.choice([30, 36, 40, 45, 48, 50, 60, 72, 80, 90])
    r = R(m, p + 2, q - 2)
    Y = Fraction(V * (r - p), q - p)
    if Y.denominator != 1 or Y * 2 == V:
        return
    sol = _solve2(sp.Eq(x + y, V), sp.Eq(sp.Rational(p, 100) * x + sp.Rational(q, 100) * y, sp.Rational(r * V, 100)))
    assert sol[0][y] == int(Y)
    wrongs = [(V - Y, "reversed x and y"), (Fraction(V * r, q), "ignored the condition"),
              (Fraction(V * (r - p), q), "algebra slip when isolating the variable")]
    choice(m, 6, f"A lab technician mixes {art(p)} {p}% saline solution with {art(q)} {q}% saline solution to make {V} liters of {art(r)} {r}% saline solution. "
                 f"How many liters of the {q}% solution does the technician use?", int(Y), wrongs,
           f"Let w and s be the liters of the {p}% and {q}% solutions: w + s = {V} and 0.{p:02d}w + 0.{q:02d}s = 0.{r:02d}({V}). "
           f"Substitute w = {V} - s: {p}({V}) + {q - p}s = {r}({V}), so {q - p}s = {V * (r - p)} and s = {int(Y)}.", vf=dval)


@retry
def h5_sys_on_diagonal(m: Maker):
    """y = mx + k and px - qy = r; the solution has y = cx. Find k."""
    mm = m.rng.choice([-4, -3, -2, 2, 3, 4, 5])
    cc = m.rng.choice([2, 3, -1, -2])
    p, q = R(m, 2, 9), R(m, 2, 9)
    if p - q * cc == 0 or cc == mm:
        return
    x0 = m.rng.choice([-6, -5, -4, -3, -2, 2, 3, 4, 5, 6])
    r = (p - q * cc) * x0
    y0 = cc * x0
    kk = y0 - mm * x0
    if kk == 0:
        return
    sol = _solve2(sp.Eq(y, mm * x + kk), sp.Eq(p * x - q * y, r))
    assert sol == [{x: x0, y: y0}]
    rel = {2: "twice", 3: "three times", -1: "the opposite of", -2: "-2 times"}[cc]
    if cc == -2:
        rel = "the opposite of twice"
    typed(m, 6, f"In the system of equations below, k is a constant.\ny = {term(mm)} + k\n{p}x - {q}y = {r}\n"
                f"The solution (x, y) of the system has y equal to {rel} x. What is the value of k?", kk,
          f"Put y = {term(cc)} into the second equation: {p}x - {q}({term(cc)}) = {r}, so {term(p - q * cc)} = {r} and x = {x0}. "
          f"Then y = {y0}. From the first equation, k = y - {par(mm)}x = {y0} {plus(-mm * x0)} = {kk}.")


@retry
def h5_sys_fraction_coeffs(m: Maker):
    """x/a + y/b = c and x/d - y/e = f: find x - y."""
    a, b, d, e = (m.rng.choice([2, 3, 4, 5, 6]) for _ in range(4))
    if a == d and b == e:
        return
    x0 = sp.ilcm(a, d) * m.rng.choice([1, 2, 3, -1, -2])
    y0 = sp.ilcm(b, e) * m.rng.choice([1, 2, 3, -1, 4])
    if x0 == y0 or x0 == -y0:
        return
    c, f = sp.Rational(x0, a) + sp.Rational(y0, b), sp.Rational(x0, d) - sp.Rational(y0, e)
    if not (c.is_integer and f.is_integer) or c == 0 or f == 0:
        return
    sol = _solve2(sp.Eq(x / a + y / b, c), sp.Eq(x / d - y / e, f))
    assert sol == [{x: x0, y: y0}]
    key = int(x0 - y0)
    wrongs = [(int(y0 - x0), "right size, wrong sign"), (int(x0 + y0), "sign error"), (int(x0), "ignored the condition")]
    L1, L2 = sp.ilcm(a, b), sp.ilcm(d, e)
    choice(m, 6, f"x/{a} + y/{b} = {c}\nx/{d} - y/{e} = {f}\nIf (x, y) is the solution to the system of equations above, what is the value of x - y?",
           key, wrongs,
           f"Clear the fractions: multiply the first equation by {L1} and the second by {L2} to get {term(L1 // a)} {plus(L1 // b, 'y')} = {L1 * c} "
           f"and {term(L2 // d)} {plus(-(L2 // e), 'y')} = {L2 * f}. Solving gives x = {x0} and y = {y0}, so x - y = {key}.")


# ================================================================ ADV-01 equivalent expressions
def lin(a: int, b: int) -> str:
    """ax + b with clean signs (a, b nonzero)."""
    return f"{term(a)} {plus(b)}"


def _parse(s: str) -> sp.Expr:
    return parse_expr(re.sub(r"√(\d+)", r"sqrt(\1)", s), local_dict={"x": x}, transformations=standard_transformations + (implicit_multiplication_application, convert_xor))


def _one_equivalent(expr: str, key: str, wrongs: list[str]) -> bool:
    """The key is equivalent to the expression and no distractor is (parsed the way the bank test parses them)."""
    e = _parse(expr)
    return sp.simplify(_parse(key) - e) == 0 and all(sp.simplify(_parse(w) - e) != 0 for w in wrongs)


@retry
def h5_rational_diff(m: Maker):
    """a/(x - p) - b/(x + q) as one fraction."""
    a, b = m.rng.sample(range(2, 10), 2)
    p, q = R(m, 1, 9), R(m, 1, 9)
    if p == q:
        return
    den = f"((x - {p})(x + {q}))"
    A, B = a - b, a * q + b * p
    key = f"({lin(A, B)})/{den}" if A else None
    cands = [(a - b, a * q - b * p, "sign error"), (a + b, a * q - b * p, "added instead of subtracting"),
             (a - b, -a * p - b * q, "swapped the factors")]
    if key is None or any(u == 0 or v == 0 for u, v, _ in cands) or B == 0:
        return
    wrongs = [(f"({lin(u, v)})/{den}", why) for u, v, why in cands]
    expr = f"{a}/(x - {p}) - {b}/(x + {q})"
    assert _one_equivalent(expr, key, [w for w, _ in wrongs])
    choice(m, 6, f"For x > {p}, which expression is equivalent to {expr}?", key, wrongs,
           f"Use the common denominator (x - {p})(x + {q}). The numerator is {a}(x + {q}) - {b}(x - {p}) = {a}x + {a * q} - {b}x + {b * p} = {lin(A, B)}. "
           f"So the expression equals ({lin(A, B)})/((x - {p})(x + {q})).")


@retry
def h5_diff_products(m: Maker):
    """(x^2 - a)(x^2 + a) - (x^2 - b)^2 = 2bx^2 - a^2 - b^2."""
    a, b = m.rng.sample(range(2, 10), 2)
    S, D = a * a + b * b, b * b - a * a

    def q2(c: int, d: int) -> str:
        return f"{term(c, 'x^2')} {plus(d)}"

    key = q2(2 * b, -S)
    wrongs = [(q2(-2 * b, D), "sign error"), (q2(2 * b, D), "flipped one sign"), (q2(-2 * b, S), "flipped both signs")]
    expr = f"(x^2 - {a})(x^2 + {a}) - (x^2 - {b})^2"
    assert _one_equivalent(expr, key, [w for w, _ in wrongs])
    choice(m, 6, f"Which expression is equivalent to {expr}?", key, wrongs,
           f"The first product is a difference of squares: x^4 - {a * a}. The square is x^4 - {2 * b}x^2 + {b * b}. "
           f"Subtracting the whole square changes every sign in it: x^4 - {a * a} - x^4 + {2 * b}x^2 - {b * b} = {key}.")


@retry
def h5_vertex_k(m: Maker):
    """ax^2 + bx + c = a(x - h)^2 + k: find k (often a fraction)."""
    a = m.rng.choice([2, 3, 4, 5])
    b = m.rng.choice([-9, -7, -6, -5, -3, -2, 2, 3, 5, 6, 7, 9, 10])
    c = R(m, -12, 15)
    if c == 0 or b % (2 * a) == 0:
        return
    h = Fraction(-b, 2 * a)
    kk = Fraction(c) - Fraction(b * b, 4 * a)
    hs, ks = sp.symbols("h ks")
    sol = sp.solve(sp.Poly(sp.expand(a * (x - hs) ** 2 + ks - (a * x**2 + b * x + c)), x).coeffs(), [hs, ks], dict=True)
    assert sol == [{hs: sp.Rational(h.numerator, h.denominator), ks: sp.Rational(kk.numerator, kk.denominator)}]
    if kk == 0:
        return
    typed(m, 6, f"The expression {a}x^2 {plus(b, 'x')} {plus(c)} can be rewritten as {a}(x - h)^2 + k, where h and k are constants. What is the value of k?", kk,
          f"Expanding {a}(x - h)^2 + k gives {a}x^2 - {2 * a}hx + {a}h^2 + k. Match the x terms: -{2 * a}h = {b}, so h = {fmt(h)}. "
          f"Match the constants: {a}({fmt(h)})^2 + k = {c}, so k = {c} - {fmt(Fraction(b * b, 4 * a))} = {fmt(kk)}.")


@retry
def h5_rational_cancel(m: Maker):
    """(px + s)(x - r) / ((x - r)(qx + u)) = (px + s)/(qx + u)."""
    p, q = m.rng.sample([2, 3, 4, 5], 2)
    s, u = m.rng.choice([-7, -5, -3, -1, 1, 3, 5, 7]), m.rng.choice([-5, -4, -2, 2, 4, 5])
    r = R(m, 1, 6)
    num = sp.expand((p * x + s) * (x - r))
    den = sp.expand((x - r) * (q * x + u))
    if sp.gcd(num, den) != x - r:
        return

    def show(e: sp.Expr) -> str:
        c2, c1, c0 = (int(e.coeff(x, i)) for i in (2, 1, 0))
        out = term(c2, "x^2")
        if c1:
            out += f" {plus(c1, 'x')}"
        if c0:
            out += f" {plus(c0)}"
        return out

    expr = f"({show(num)})/({show(den)})"
    key = f"({lin(p, s)})/({lin(q, u)})"
    wrongs = [(f"({lin(p, -s)})/({lin(q, -u)})", "sign error in the factorisation"), (f"({lin(p, s)})/({lin(q, -u)})", "flipped one sign"),
              (f"({lin(1, s)})/({lin(1, u)})", "cancelled incorrectly")]
    if len({key, *(w for w, _ in wrongs)}) < 4:
        return
    assert _one_equivalent(expr, key, [w for w, _ in wrongs])
    bound = max(r, abs(Fraction(-u, q))) + 1
    choice(m, 6, f"For x > {int(bound)}, which expression is equivalent to {expr}?", key, wrongs,
           f"Factor both parts. The numerator is ({lin(p, s)})(x - {r}) and the denominator is (x - {r})({lin(q, u)}). "
           f"Cancel the common factor x - {r} to get {key}.")


@retry
def h5_rational_exponent(m: Maker):
    """(x^(a/b) * x^(c/d))^e / x^(f/g) as a single power of x."""
    a, b = m.rng.choice([(1, 2), (2, 3), (3, 4), (1, 3), (3, 2), (5, 4), (4, 3)])
    c, d = m.rng.choice([(1, 2), (1, 3), (2, 3), (1, 4), (5, 6), (1, 6)])
    e = m.rng.choice([2, 3, 4, 6])
    f, g = m.rng.choice([(1, 2), (2, 3), (5, 4), (3, 2), (1, 3), (7, 6)])
    s1, s2, s3 = Fraction(a, b), Fraction(c, d), Fraction(f, g)
    E = (s1 + s2) * e - s3

    def xp(v: Fraction) -> str:
        return "x" if v == 1 else f"x^{v.numerator}" if v.denominator == 1 else f"x^({v.numerator}/{v.denominator})"

    cands = [(s1 * s2 * e - s3, "multiplied the exponents"), ((s1 + s2) * e + s3, "added the exponent of the denominator"),
             ((s1 + s2) * e, "forgot to subtract the denominator's exponent")]
    if E <= 0 or any(v <= 0 or v == E for v, _ in cands):
        return
    expr = f"(x^({a}/{b}) * x^({c}/{d}))^{e} / x^({f}/{g})"
    xx = sp.Symbol("x", positive=True)
    assert sp.simplify((xx ** sp.Rational(a, b) * xx ** sp.Rational(c, d)) ** e / xx ** sp.Rational(f, g) - xx ** sp.Rational(E.numerator, E.denominator)) == 0
    choice(m, 6, f"For x > 0, which expression is equivalent to {expr}?", xp(E), [(xp(v), why) for v, why in cands],
           f"Inside the parentheses add the exponents: {a}/{b} + {c}/{d} = {fmt(s1 + s2)}. Raising to the power {e} multiplies: {fmt((s1 + s2) * e)}. "
           f"Dividing by x^({f}/{g}) subtracts: {fmt((s1 + s2) * e)} - {f}/{g} = {fmt(E)}, so the expression is {xp(E)}.")


@retry
def h5_coeff_sum(m: Maker):
    """Sum of coefficients of an expanded polynomial: evaluate at x = 1."""
    p, q = R(m, 2, 4), R(m, 1, 5)
    r, s = R(m, 1, 6), R(m, 1, 7)
    if p == q:
        return
    poly = sp.Poly(sp.expand((p * x - q) ** 3 + (x + r) ** 2 * (x - s)), x)
    total = sum(int(cf_) for cf_ in poly.all_coeffs())
    assert total == (p - q) ** 3 + (1 + r) ** 2 * (1 - s)
    if total == 0 or len(poly.all_coeffs()) != 4:
        return
    typed(m, 6, f"When the expression ({term(p)} - {q})^3 + (x + {r})^2(x - {s}) is written in the form ax^3 + bx^2 + cx + d, where a, b, c and d are constants, "
                f"what is the value of a + b + c + d?", total,
          f"Setting x = 1 in ax^3 + bx^2 + cx + d gives a + b + c + d, so there is no need to expand. At x = 1 the expression is "
          f"({p - q})^3 + ({1 + r})^2({1 - s}) = {(p - q) ** 3} {plus((1 + r) ** 2 * (1 - s))} = {total}.")


@retry
def h5_radical_conj(m: Maker):
    """a/(√b - c) with the denominator rationalised."""
    c = R(m, 2, 6)
    b = R(m, c * c + 2, c * c + 30)
    if sp.sqrt(b).is_integer or sp.sqrt(b) != sp.sqrt(sp.Integer(b)) or any(b % (s * s) == 0 for s in range(2, 7)):
        return
    a = R(m, 2, 12)
    D = b - c * c

    def show(sign: int, den: int) -> str | None:
        g = gcd(a, abs(den))
        n, d_ = a // g, den // g
        if d_ in (1, -1) or d_ < 0:
            return None
        lead = "" if n == 1 else str(n)
        return f"{lead}(√{b} {'+' if sign > 0 else '-'} {c})/{d_}"

    key = show(1, D)
    cands = [(show(-1, D), "flipped one sign"), (show(1, b + c * c), "sign error"), (show(1, b - c), f"used {c} instead of {c * c}")]
    if key is None or any(w is None for w, _ in cands):
        return
    sq = sp.sqrt(b)
    target = sp.Integer(a) / (sq - c)

    def val(s: str) -> sp.Expr:
        return _parse(s)

    assert sp.simplify(val(key) - target) == 0 and all(sp.simplify(val(w) - target) != 0 for w, _ in cands)
    choice(m, 6, f"Which of the following is equal to {a}/(√{b} - {c})?", key, cands,
           f"Multiply the top and bottom by the conjugate √{b} + {c}. The denominator becomes (√{b})^2 - {c}^2 = {b} - {c * c} = {D}, "
           f"so the expression is {a}(√{b} + {c})/{D}" + (f", which simplifies to {key}." if gcd(a, D) > 1 else "."))


# ================================================================ ALG-02 linear equations in two variables
@retry
def h5_perp_yint(m: Maker):
    """Line s: ax - by = c. Line t is perpendicular to s through (p, q): its y-intercept."""
    a, b = m.rng.sample([2, 3, 4, 5, 6, 7], 2)
    if gcd(a, b) != 1:
        return
    c = R(m, 1, 30)
    p, q = m.rng.choice([-6, -5, -4, -3, -2, 2, 3, 4, 5, 6]), R(m, -9, 9)
    slope = Fraction(-b, a)
    key = q - slope * p
    tline = sp.Rational(q) + sp.Rational(-b, a) * (x - p)
    assert sp.Rational(a, b) * sp.Rational(-b, a) == -1 and tline.subs(x, 0) == sp.Rational(key.numerator, key.denominator)
    wrongs = [(q - Fraction(b, a) * p, "reciprocal without the sign change"), (q + Fraction(a, b) * p, "negative without taking the reciprocal"),
              (q - Fraction(a, b) * p, "used the slope of line s")]
    choice(m, 6, f"In the xy-plane, line s has equation {a}x - {b}y = {c}. Line t is perpendicular to line s and passes through the point ({p}, {q}). "
                 f"What is the y-coordinate of the y-intercept of line t?", key, wrongs,
           f"Line s is y = ({a}/{b})x - {fmt(Fraction(c, b))}, so its slope is {a}/{b}. Line t has slope {fmt(slope)}, the negative reciprocal. "
           f"Its y-intercept is {q} - ({fmt(slope)})({p}) = {fmt(key)}.")


@retry
def h5_intercept_gap(m: Maker):
    """ax + qy = r has x-intercept g more than its y-intercept: find a."""
    q = R(m, 2, 9)
    r = q * R(m, 2, 6)
    g = R(m, 1, 9)
    yint = Fraction(r, q)
    xint = yint + g
    key = Fraction(r) / xint
    if key.denominator == 1:
        return
    aa = sp.Symbol("a")
    sol = sp.solve(sp.Eq(sp.Integer(r) / aa, sp.Rational(r, q) + g), aa)
    assert sol == [sp.Rational(key.numerator, key.denominator)]
    wrongs = [(Fraction(r) / (yint - g) if yint != g else Fraction(r * 2), "sign error"), (xint / r, "flipped the ratio"),
              (Fraction(r, r + g) if r + g else Fraction(1), "algebra slip when isolating the variable")]
    choice(m, 6, f"In the xy-plane, the graph of ax + {q}y = {r}, where a is a positive constant, has an x-intercept whose x-coordinate is {g} more than "
                 f"the y-coordinate of its y-intercept. What is the value of a?", key, wrongs,
           f"The y-intercept is at y = {r}/{q} = {fmt(yint)}. The x-intercept is at x = {r}/a, so {r}/a = {fmt(yint)} + {g} = {fmt(xint)} "
           f"and a = {r}/{fmt(xint)}.")


@retry
def h5_xint_two_points(m: Maker):
    """Line through two points: the x-intercept (often a fraction)."""
    x1, x2 = sorted(m.rng.sample(range(-8, 9), 2))
    y1, y2 = R(m, 1, 12), R(m, -12, 12)
    if y1 == y2:
        return
    slope = Fraction(y2 - y1, x2 - x1)
    x0 = x1 - y1 / slope
    sol = sp.solve(sp.Eq(0, y1 + sp.Rational(slope.numerator, slope.denominator) * (x - x1)), x)
    assert sol == [sp.Rational(x0.numerator, x0.denominator)]
    if x0.denominator == 1 and m.rng.random() < 0.7:
        return
    typed(m, 6, f"A line in the xy-plane passes through the points ({x1}, {y1}) and ({x2}, {y2}). What is the x-coordinate of the line's x-intercept?", x0,
          f"The slope is ({y2} - {par(y1)})/({x2} - {par(x1)}) = {fmt(slope)}. Set y = 0 in y - {par(y1)} = {fmt(slope)}(x - {par(x1)}): "
          f"x - {par(x1)} = -{y1}/({fmt(slope)}) = {fmt(-Fraction(y1) / slope)}, so x = {fmt(x0)}.")


@retry
def h5_fuel_rate(m: Maker):
    """ad + bg = C (distance d km, fuel g litres left): litres used per 100 km."""
    a, b = m.rng.choice([(3, 50), (2, 25), (9, 125), (7, 100), (3, 40), (1, 16), (3, 25), (11, 200)])
    C = b * R(m, 40, 90)
    dist = m.rng.choice([100, 100, 150, 250, 400])
    key = Fraction(dist * a, b)
    gg = sp.solve(sp.Eq(a * x + b * y, C), y)[0]
    assert sp.Rational(key.numerator, key.denominator) == -(gg.subs(x, dist) - gg.subs(x, 0))
    if not terminating(key):
        return
    vehicle = m.rng.choice(["delivery van", "tour bus", "farm truck", "camper van"])
    wrongs = [(Fraction(dist * b, a), "flipped the ratio"), (Fraction(a, b), "unit conversion error"), (Fraction(C, b), "confused the slope with the intercept")]
    choice(m, 6, f"The equation {a}d + {b}g = {C:,} relates the distance d, in kilometers, that a {vehicle} has traveled since its last refueling and the amount "
                 f"of fuel g, in liters, left in its tank. According to the equation, how many liters of fuel does the {vehicle} use per {dist} kilometers?",
           key, wrongs,
           f"Solve for g: g = {fmt(Fraction(C, b))} - ({a}/{b})d. Each kilometer uses {a}/{b} liter, so {dist} kilometers use {dist}*{a}/{b} = {dval(key)} liters.",
           vf=dval)


@retry
def h5_point_param(m: Maker):
    """(ck, k + d) lies on px - qy = r: find k."""
    cc = m.rng.choice([2, 3, -2])
    d = R(m, 1, 6)
    p, q = R(m, 2, 7), R(m, 2, 7)
    den = cc * p - q
    if den in (0, 1, -1) or p - q == 0:
        return
    k0 = Fraction(R(m, -12, 12), m.rng.choice([1, 1, abs(den)]))
    r = den * k0 - q * d
    if r.denominator != 1 or k0 == 0:
        return
    r = int(r)
    sol = sp.solve(sp.Eq(p * cc * k - q * (k + d), r), k)
    assert sol == [sp.Rational(k0.numerator, k0.denominator)]
    wrongs = [(Fraction(r - q * d, den), "sign error"), (Fraction(r + q * d, p - q), "algebra slip when isolating the variable"),
              (Fraction(r + q, den), "arithmetic slip")]
    choice(m, 6, f"The point ({term(cc, 'k')}, k + {d}) lies on the line {p}x - {q}y = {r} in the xy-plane, where k is a constant. What is the value of k?",
           k0, wrongs,
           f"Substitute x = {term(cc, 'k')} and y = k + {d}: {p}({term(cc, 'k')}) - {q}(k + {d}) = {r}, so {term(den, 'k')} - {q * d} = {r}. "
           f"Then {term(den, 'k')} = {r + q * d} and k = {fmt(k0)}.")


@retry
def h5_drain_minutes(m: Maker):
    """aV + bh = C (V litres after h hours): litres drained per m minutes."""
    a = m.rng.choice([2, 4, 5, 8])
    b = m.rng.choice([45, 60, 75, 90, 120, 150])
    mins = m.rng.choice([10, 15, 20, 30, 40, 45])
    key = Fraction(b, a) * Fraction(mins, 60)
    if not terminating(key) or key.denominator == 1 and m.rng.random() < 0.5:
        return
    C = a * R(m, 200, 900)
    V = sp.solve(sp.Eq(a * y + b * x, C), y)[0]
    assert sp.Rational(key.numerator, key.denominator) == V.subs(x, 0) - V.subs(x, sp.Rational(mins, 60))
    typed(m, 6, f"The equation {a}V + {b}h = {C:,} gives the volume V, in liters, of water left in a tank h hours after it starts draining. "
                f"According to the equation, how many liters of water drain from the tank every {mins} minutes?", key,
          f"Solve for V: V = {fmt(Fraction(C, a))} - ({fmt(Fraction(b, a))})h, so the tank loses {fmt(Fraction(b, a))} liters per hour. "
          f"{mins} minutes is {fmt(Fraction(mins, 60))} hour, so it loses {fmt(Fraction(b, a))}*{fmt(Fraction(mins, 60))} = {dec(key)} liters.", decimal_key=True)


# ================================================================ ALG-03 linear functions
@retry
def h5_f_ratio_values(m: Maker):
    """f(x) = ax + b with f(p) = n*f(q) and f(r) = s: find f(0)."""
    a = m.rng.choice([-5, -4, -3, -2, 2, 3, 4, 5])
    b = R(m, -12, 12)
    p, q, r = m.rng.sample(range(-4, 9), 3)
    fq, fp = a * q + b, a * p + b
    if b == 0 or fq == 0 or fp % fq or fp // fq in (0, 1, -1) or abs(fp // fq) > 6 or b == a:
        return
    n = fp // fq
    s = a * r + b
    aa, bb = sp.symbols("a b")
    sol = sp.solve([aa * p + bb - n * (aa * q + bb), aa * r + bb - s], [aa, bb], dict=True)
    if len(sol) != 1 or len(sol[0]) != 2:
        return  # the two facts do not pin down f
    assert sol == [{aa: a, bb: b}]
    wrongs = [(a, "confused the slope with the intercept"), (-b, "right size, wrong sign"), (s, "ignored the condition")]
    choice(m, 6, f"For the linear function f, f({p}) = {n}f({q}) and f({r}) = {s}. What is the value of f(0)?", b, wrongs,
           f"Write f(x) = ax + b. The first fact gives {term(p, 'a')} + b = {n}({term(q, 'a')} + b), so {term(p - n * q, 'a')} = {n - 1}b"
           f". The second gives {term(r, 'a')} + b = {s}. Solving, a = {a} and b = {b}, so f(0) = {b}.".replace("0a + b", "b").replace("(0a + b)", "(b)"))


@retry
def h5_compose_back(m: Maker):
    """f(f(x)) = a^2 x + (a + 1)b with a > 0: find f(n)."""
    a = R(m, 2, 5)
    b = m.rng.choice([-9, -7, -6, -5, -4, -3, -2, 2, 3, 4, 5, 6, 7, 9])
    n = R(m, -6, 8)
    A, B = a * a, (a + 1) * b
    aa, bb = sp.symbols("a b", real=True)
    sols = sp.solve([aa * aa - A, aa * bb + bb - B], [aa, bb], dict=True)
    pos = [s_ for s_ in sols if s_[aa] > 0]
    assert pos == [{aa: a, bb: b}]
    key = a * n + b
    if n == 0:
        return
    typed(m, 7, f"For the linear function f, the graph of y = f(x) has a positive slope, and f(f(x)) = {A}x {plus(B)} for all x. What is the value of f({n})?",
          key, f"Write f(x) = ax + b. Then f(f(x)) = a(ax + b) + b = a^2x + (a + 1)b. Match: a^2 = {A}, and a > 0, so a = {a}; "
               f"then {a + 1}b = {B}, so b = {b}. So f({n}) = {a}({n}) {plus(b)} = {key}.".replace("(-", "(-"))


@retry
def h5_perp_at_xint(m: Maker):
    """g is perpendicular to f and meets it at f's x-intercept: find g(0)."""
    sl = m.rng.choice([Fraction(1, 2), Fraction(2, 3), Fraction(3, 2), Fraction(-1, 2), Fraction(-3, 4), Fraction(4, 3), Fraction(-2, 5), Fraction(3)])
    x0 = R(m, -8, 8)
    if x0 == 0:
        return
    p = R(m, -5, 6)
    r = p + sl.denominator * R(m, 1, 3)
    fp, fr = sl * (p - x0), sl * (r - x0)
    if fp.denominator != 1 or fr.denominator != 1:
        return
    key = x0 / sl
    g = sp.Rational(-sl.denominator, sl.numerator) * (x - x0)
    assert g.subs(x, 0) == sp.Rational(key.numerator, key.denominator)
    wrongs = [(-x0 / sl, "reciprocal without the sign change"), (sl * x0, "negative without taking the reciprocal"),
              (-sl * x0, "ignored the condition")]
    choice(m, 7, f"For the linear function f, f({p}) = {int(fp)} and f({r}) = {int(fr)}. The graph of the linear function g is perpendicular to the graph of f, "
                 f"and the two graphs intersect at the x-intercept of the graph of f. What is the value of g(0)?", key, wrongs,
           f"The slope of f is ({int(fr)} - {par(int(fp))})/({r} - {par(p)}) = {fmt(sl)}, and f is 0 at x = {x0}. The slope of g is {fmt(-1 / sl)}, "
           f"and g passes through ({x0}, 0), so g(0) = ({fmt(-1 / sl)})(0 - {par(x0)}) = {fmt(key)}.")


@retry
def h5_two_tables_meet(m: Maker):
    """f and g given by tables; find x where f(x) = g(x)."""
    a1, a2 = m.rng.sample([-4, -3, -2, 2, 3, 4, 5, 6], 2)
    xm = m.rng.choice([-9, -8, -7, -6, 7, 8, 9, 10, 11, 12])
    ym = R(m, -20, 20)
    b1, b2 = ym - a1 * xm, ym - a2 * xm
    xs = [0, 2, 4]
    tbl = "| x | f(x) | g(x) |\n| --- | --- | --- |\n" + "\n".join(f"| {v} | {a1 * v + b1} | {a2 * v + b2} |" for v in xs)
    sol = sp.solve(sp.Eq(a1 * x + b1, a2 * x + b2), x)
    assert sol == [xm]
    if ym in (xm, -xm):
        return
    wrongs = [(ym, "reversed x and y"), (-xm, "right size, wrong sign"), (xm + 2, "Off by two: an arithmetic slip.")]
    choice(m, 6, "The table shows three values of the linear functions f and g. For what value of x is f(x) = g(x)?", xm, wrongs,
           f"From the table, f changes by {2 * a1} and g by {2 * a2} for every 2 units of x, so f(x) = {term(a1)}{' ' + plus(b1) if b1 else ''} "
           f"and g(x) = {term(a2)}{' ' + plus(b2) if b2 else ''}. Setting them equal: {term(a1 - a2)} = {b2 - b1}, so x = {xm}.", stimulus=tbl)


@retry
def h5_transform_values(m: Maker):
    """y = f(x - c) + d passes through two points: find f(0)."""
    mm = m.rng.choice([-4, -3, -2, 2, 3, 4])
    b = R(m, -10, 10)
    c, d = R(m, 2, 6), m.rng.choice([-6, -5, -4, -3, 3, 4, 5, 6])
    u1, u2 = m.rng.sample(range(-3, 9), 2)
    v1, v2 = mm * (u1 - c) + b + d, mm * (u2 - c) + b + d
    if b == 0 or c in (u1, u2):
        return
    mm_s, b_s = sp.symbols("m b")
    sol = sp.solve([mm_s * (u1 - c) + b_s + d - v1, mm_s * (u2 - c) + b_s + d - v2], [mm_s, b_s], dict=True)
    assert sol == [{mm_s: mm, b_s: b}]
    wrongs = [(v1 - d - mm * (u1 + c), "flipped one sign"), (v1 + d - mm * (u1 - c), "added instead of subtracting"),
              (v1 - mm * u1, "ignored the condition")]
    choice(m, 7, f"For the linear function f, the graph of y = f(x - {c}) {plus(d)} in the xy-plane passes through the points ({u1}, {v1}) and ({u2}, {v2}). "
                 f"What is the value of f(0)?", b, wrongs,
           f"Shifting a line does not change its slope, so f has slope ({v2} - {par(v1)})/({u2} - {par(u1)}) = {mm}. The first point gives "
           f"f({u1} - {c}) {plus(d)} = {v1}, so f({u1 - c}) = {v1 - d}. Then f(0) = {v1 - d} - ({mm})({u1 - c}) = {b}.")


@retry
def h5_candle(m: Maker):
    """Candle height after t1 minutes and after t2 hours: minutes from lighting until it burns out."""
    rate = m.rng.choice([Fraction(1, 20), Fraction(1, 25), Fraction(1, 40), Fraction(3, 100), Fraction(1, 50), Fraction(3, 50)])
    total = R(m, 240, 720)
    h0 = rate * total
    t1 = m.rng.choice([30, 40, 45, 50, 60])
    t2h = m.rng.choice([2, 3, 4])
    h1, h2 = h0 - rate * t1, h0 - rate * 60 * t2h
    if not (terminating(h0) and terminating(h1) and terminating(h2)) or h2 <= 0 or len(dec(h1)) > 6 or len(dec(h2)) > 6:
        return
    sol = sp.solve(sp.Eq(sp.Rational(h1.numerator, h1.denominator) - sp.Rational(rate.numerator, rate.denominator) * (t - t1), 0), t)
    assert sol == [total]
    typed(m, 6, f"A candle burns at a constant rate, so its height is a linear function of the time since it was lit. {t1} minutes after it was lit, the candle "
                f"was {dec(h1)} centimeters tall, and {t2h} hours after it was lit, it was {dec(h2)} centimeters tall. How many minutes after it was lit will "
                f"the candle burn down completely?", total,
          f"{t2h} hours is {60 * t2h} minutes. The candle loses ({dec(h1)} - {dec(h2)})/({60 * t2h} - {t1}) = {dec(rate)} centimeter per minute. "
          f"Its height when lit was {dec(h1)} + {dec(rate)}*{t1} = {dec(h0)}, and it reaches 0 after {dec(h0)}/{dec(rate)} = {total} minutes.")


# ================================================================ PSD-04 two-variable data: models and scatterplots
def pct(v: Fraction) -> str:
    """0.2775 -> 27.75%."""
    return dval(v * 100) + "%"


@retry
def h5_avg_rate_table(m: Maker):
    """Average rate of change over a non-adjacent interval of a curved data table."""
    base = R(m, 120, 400)
    steps = [R(m, 4, 30) for _ in range(4)]
    if len(set(steps)) < 3:
        return
    grow = m.rng.random() < 0.6
    years = [2000 + 5 * i for i in range(5)] if m.rng.random() < 0.5 else [2010 + 2 * i for i in range(5)]
    vals = [base]
    for st in steps:
        vals.append(vals[-1] + (st if grow else -st))
    i, j = sorted(m.rng.sample(range(5), 2))
    if j - i < 2:
        return
    step = years[1] - years[0]
    vals[j] += (-(vals[j] - vals[i])) % (step * (j - i) // (2 if step * (j - i) % 2 == 0 and m.rng.random() < 0.5 else 1))
    if any((vals[n + 1] - vals[n]) * (1 if grow else -1) <= 0 for n in range(4)):
        return
    dy, dx = vals[j] - vals[i], years[j] - years[i]
    key = Fraction(dy, dx)
    if not terminating(key):
        return
    what = m.rng.choice([("number of members of a hiking club", "members"), ("number of nesting pairs of terns on an island", "pairs"),
                         ("number of electric buses in a city fleet", "buses"), ("number of stalls at a weekend market", "stalls")])
    tbl = "| Year | " + " | ".join(map(str, years)) + " |\n| --- |" + " --- |" * 5 + f"\n| {what[1].capitalize()} | " + " | ".join(map(str, vals)) + " |"
    wrongs = [(Fraction(dy), "forgot to divide by the change in x"), (Fraction(dx, dy), "inverted run over rise"),
              (Fraction(vals[i + 1] - vals[i], years[i + 1] - years[i]), "arithmetic slip")]
    assert sp.Rational(dy, dx) == sp.Rational(key.numerator, key.denominator)
    choice(m, 6, f"The table shows the {what[0]} in selected years. What is the average rate of change, in {what[1]} per year, "
                 f"from {years[i]} to {years[j]}?", key, wrongs,
           f"Average rate of change = (change in {what[1]})/(change in years) = ({vals[j]} - {vals[i]})/({years[j]} - {years[i]}) = {dy}/{dx} = {dval(key)}.",
           vf=dval, stimulus=tbl)


@retry
def h5_model_percent(m: Maker):
    """y = a(b)^t: percent change over two (or three) periods."""
    grow = m.rng.random() < 0.5
    r = Fraction(m.rng.choice([5, 8, 10, 12, 15, 20, 25]), 100)
    b = 1 + r if grow else 1 - r
    n = m.rng.choice([2, 2, 3])
    a = R(m, 2, 90) * 10
    key = abs(b**n - 1)
    tt = sp.Symbol("t")
    model = a * sp.Rational(b.numerator, b.denominator) ** tt
    assert sp.simplify(model.subs(tt, tt + n) / model - sp.Rational(b.numerator, b.denominator) ** n) == 0
    if not terminating(key * 100) or len(dval(key * 100)) > 6:
        return
    unit = m.rng.choice([("year", "years"), ("week", "weeks"), ("month", "months")])
    word = "increase" if grow else "decrease"
    wrongs = [(n * r, "treated the growth as linear instead of exponential"), (r, "used the ratio over n units as the ratio for one unit"),
              (b**n, "misread the factor as a percent")]
    thing = m.rng.choice(["the estimated number of downloads of a free app", "the estimated area, in square meters, covered by a moss colony",
                          "the estimated number of visitors to a small museum"] if grow else
                         ["the estimated mass, in grams, of a sample of a decaying substance", "the estimated number of visitors to a small museum",
                          "the estimated value, in dollars, of a used laptop"])
    choice(m, 6, f"A researcher fit the model y = {a}({dec(b)})^t to data, where y is {thing} t {unit[1]} after the study began. "
                 f"According to the model, by what percent does y {word} every {n} {unit[1]}?", key, wrongs,
           f"Each {unit[0]} multiplies y by {dec(b)}, so {n} {unit[1]} multiply it by ({dec(b)})^{n} = {dec(b**n)}. "
           f"That is {"an" if grow else "a"} {word} of {pct(key)}, not {n} times {pct(r)}.", vf=pct)


@retry
def h5_residual(m: Maker):
    """Line of best fit through two given points; the residual of a data point."""
    slope = Fraction(m.rng.choice([5, 8, 12, 15, 25, 35, 45, 6, 14]), 10)
    icpt = Fraction(R(m, 20, 200), 10)
    x1, x2 = m.rng.sample(range(2, 16), 2)
    x3 = R(m, 1, 18)
    if x3 in (x1, x2):
        return
    res = Fraction(m.rng.choice([-1, 1]) * R(m, 3, 45), 10)
    y1, y2 = slope * x1 + icpt, slope * x2 + icpt
    pred = slope * x3 + icpt
    y3 = pred + res
    if y3 <= 0:
        return
    line = sp.Rational(y1.numerator, y1.denominator) + sp.Rational((y2 - y1).numerator, (y2 - y1).denominator) / (x2 - x1) * (x - x1)
    assert sp.Rational(y3.numerator, y3.denominator) - line.subs(x, x3) == sp.Rational(res.numerator, res.denominator)
    study = m.rng.choice([("hours of practice", "score on a typing test"), ("weeks since planting", "height, in centimeters, of a bean plant"),
                          ("temperature, in degrees Celsius", "number of iced drinks sold, in dozens"), ("hours of sunlight per day", "growth, in millimeters, of a seedling")])
    typed(m, 6, f"A scatterplot shows {study[0]}, x, and {study[1]}, y, for a group of observations. The line of best fit passes through the points "
                f"({x1}, {dec(y1)}) and ({x2}, {dec(y2)}). One observation has x = {x3} and y = {dec(y3)}. What is the residual for this observation "
                f"(actual value minus predicted value)?", res,
          f"Slope = ({dec(y2)} - {dec(y1)})/({x2} - {x1}) = {dec(slope)}. Predicted y at x = {x3}: {dec(y1)} + {dec(slope)}({x3} - {x1}) = {dec(pred)}. "
          f"Residual = {dec(y3)} - {dec(pred)} = {dec(res)}.", decimal_key=True)


@retry
def h5_rate_units(m: Maker):
    """W = ad + c in grams per day: predicted change per week in milligrams."""
    a = Fraction(R(m, 12, 95), 100)
    c = Fraction(R(m, 11, 60), 10)
    days = m.rng.choice([7, 14, 30])
    key = a * days * 1000
    span = {7: "week", 14: "two weeks", 30: "30 days"}[days]
    wrongs = [(a * 1000, "unit conversion error"), (a * days, "conversion factor inverted or wrong"), ((a * days + c) * 1000, "read the rate as a total")]
    dd = sp.Symbol("d")
    W = sp.Rational(a.numerator, a.denominator) * dd + sp.Rational(c.numerator, c.denominator)
    assert (W.subs(dd, dd + days) - W) * 1000 == sp.Rational(key.numerator, key.denominator)
    creature = m.rng.choice(["a hatchling turtle", "a seedling", "a lab-grown crystal", "a young snail"])
    choice(m, 6, f"For {creature}, the line of best fit for its mass W, in grams, d days after the study began is W = {dec(a)}d + {dec(c)}. "
                 f"According to the model, by how many milligrams does the predicted mass increase every {span}? (1 gram = 1,000 milligrams)", key, wrongs,
           f"The slope {dec(a)} is the predicted increase in grams per day. Over {days} days that is {dec(a)}*{days} = {dec(a * days)} grams, "
           f"which is {dec(a * days)}*1,000 = {dval(key)} milligrams. The intercept {dec(c)} does not affect the change.", vf=dval)


@retry
def h5_actual_vs_model(m: Maker):
    """The actual value is p% above (or below) the value a linear model predicts."""
    mm = Fraction(R(m, 15, 90), 10)
    b = R(m, 10, 120)
    x0 = R(m, 4, 30)
    pred = mm * x0 + b
    p = m.rng.choice([5, 10, 12, 15, 20, 25, 30, 40])
    up = m.rng.random() < 0.5
    key = pred * Fraction(100 + p if up else 100 - p, 100)
    if key.denominator != 1 or dec(mm).endswith("1"):  # "5.1x" would read as a stray "1x"
        return
    other = pred * Fraction(100 - p if up else 100 + p, 100)
    wrongs = [(other, "wrong direction"), (pred, "ignored the increase" if up else "ignored the discount"),
              (pred + p if up else pred - p, "treated the factor as a dollar amount")]
    if not up:
        wrongs[1] = (pred * Fraction(p, 100), "gave the dollar change as a percent")
    assert sp.Rational(key.numerator, key.denominator) == (sp.Rational(mm.numerator, mm.denominator) * x0 + b) * sp.Rational(100 + (p if up else -p), 100)
    ctx = m.rng.choice([("daily high temperature, in degrees Fahrenheit,", "ice cream cones sold", "day"),
                        ("number of flyers handed out, in hundreds,", "visitors to a pop-up shop", "day"),
                        ("advertising spending, in hundreds of dollars,", "online orders received", "week")])
    word = "greater" if up else "less"
    choice(m, 6, f"For data collected by a business, the line of best fit y = {dec(mm)}x + {b} models the {ctx[1]}, y, against the {ctx[0]} x. "
                 f"On one {ctx[2]} with x = {x0}, the actual number was {p}% {word} than the number the model predicts. What was the actual number?", key, wrongs,
           f"Predicted: {dec(mm)}({x0}) + {b} = {dval(pred)}. {p}% {word} means multiplying by {dec(Fraction(100 + (p if up else -p), 100))}: "
           f"{dval(pred)}*{dec(Fraction(100 + (p if up else -p), 100))} = {dval(key)}.", vf=dval)


@retry
def h5_cross_models(m: Maker):
    """Two linear models; the value of t at which they predict the same amount."""
    r1 = Fraction(R(m, 5, 40), 10)
    r2 = -Fraction(R(m, 2, 20), 10)
    tt0 = Fraction(R(m, 5, 60), 4)
    if not 2 < tt0 < 15:
        return
    b1 = Fraction(R(m, 100, 600), 10)
    b2 = b1 + (r1 - r2) * tt0
    if not terminating(b2) or len(dec(b2)) > 6:
        return
    sol = sp.solve(sp.Eq(sp.Rational(r1.numerator, r1.denominator) * t + sp.Rational(b1.numerator, b1.denominator),
                         sp.Rational(r2.numerator, r2.denominator) * t + sp.Rational(b2.numerator, b2.denominator)), t)
    assert sol == [sp.Rational(tt0.numerator, tt0.denominator)]
    pair = m.rng.choice([("print books", "audiobooks", "thousands of copies"), ("bus passes", "bike-share memberships", "thousands"),
                         ("landline accounts", "fiber accounts", "thousands")])
    typed(m, 6, f"A company models its yearly sales of {pair[1]} with A = {dec(r1)}t + {dec(b1)} and of {pair[0]} with B = {dec(r2)}t + {dec(b2)}, "
                f"where t is the number of years since 2015 and A and B are in {pair[2]}. According to the models, for what value of t are the two "
                f"predicted amounts equal?", tt0,
          f"Set {dec(r1)}t + {dec(b1)} = {dec(r2)}t + {dec(b2)}. Then {dec(r1 - r2)}t = {dec(b2 - b1)}, so t = {dec(b2 - b1)}/{dec(r1 - r2)} = {dec(tt0)}.",
          decimal_key=True)


# ================================================================ hint ladders (no digits; merged into math_hints.HINTS)
HINTS5: dict[str, tuple[str, str, str]] = {
    "h5_avg_rate_table": ("Which two columns of the table matter for this interval?",
                          "Average rate of change is the change in the quantity divided by the change in time.",
                          "Read the values at the two end years only, and ignore the years in between."),
    "h5_model_percent": ("What happens to the output each time the input goes up by one?",
                         "Each period multiplies by the base, so several periods multiply by a power of the base.",
                         "Raise the base to the number of periods, then compare the result with one."),
    "h5_residual": ("What is the difference between an observed value and a predicted value?",
                    "Find the line from the two points, predict the value at the observation, then subtract the prediction from the actual value.",
                    "Compute the slope first, then use one of the given points to make the prediction."),
    "h5_rate_units": ("Which part of a linear model tells you how fast the output changes?",
                      "The slope is the change per day; scale it to the time asked about and convert the units.",
                      "Multiply the slope by the number of days, then change grams to milligrams."),
    "h5_actual_vs_model": ("What does the model predict for this input?",
                           "Find the predicted value, then apply the percent change as a multiplier.",
                           "A percent more or less than a value means multiplying by one plus or minus that percent."),
    "h5_cross_models": ("When do two models predict the same amount?",
                        "Set the two expressions equal and solve for the time variable.",
                        "Collect the time terms on one side and the constants on the other."),
    "h5_perp_yint": ("How are the slopes of two perpendicular lines related?",
                     "Find the slope of the given line, take its negative reciprocal, then use the point to find the intercept.",
                     "Solve the given equation for y to read its slope."),
    "h5_intercept_gap": ("Where does a line cross each axis?",
                         "Set y to zero for the x-intercept and x to zero for the y-intercept, then use the stated relationship.",
                         "Find the y-intercept first, since it does not depend on the unknown constant."),
    "h5_xint_two_points": ("At the x-intercept, what is the value of y?",
                           "Find the slope from the two points, then find where the line reaches a height of zero.",
                           "Write the line in point-slope form, set y equal to zero and solve for x."),
    "h5_fuel_rate": ("Which quantity changes when the other one increases by one unit?",
                     "Solve the equation for the fuel left; the coefficient of distance is the fuel used per kilometer.",
                     "Rearrange so the fuel variable is alone, then scale the rate to the distance asked about."),
    "h5_point_param": ("If a point lies on a line, what must its coordinates do?",
                       "Substitute both coordinates, written in terms of the constant, into the equation and solve.",
                       "Replace x and y with their expressions in k, distribute, and collect the k terms."),
    "h5_drain_minutes": ("Which number in the equation tells you how fast the volume changes per hour?",
                         "Solve for the volume to find the hourly rate, then convert the time interval to hours.",
                         "Write the volume as a starting amount minus a rate times the hours."),
    "h5_f_ratio_values": ("What two unknowns describe any linear function?",
                          "Write the function with an unknown slope and intercept, turn each fact into an equation, and solve the system.",
                          "Translate the first fact carefully: one output equals a multiple of another output."),
    "h5_compose_back": ("What do you get when you put a linear function inside itself?",
                        "Write the function with unknown slope and intercept, compose it with itself, and match coefficients.",
                        "Match the coefficients of x first, and use the sign of the slope to choose between the two options."),
    "h5_perp_at_xint": ("What two pieces of information fix a line?",
                        "Find the slope and x-intercept of the first function, then build the perpendicular line through that intercept.",
                        "Use the two given values to find the slope of the first function, then where it equals zero."),
    "h5_two_tables_meet": ("How can you write each function from its table?",
                           "Find each function's slope and intercept from the table, then set the two rules equal.",
                           "The row with the smallest input gives each intercept; use the change between rows for each slope."),
    "h5_transform_values": ("Does shifting a graph change its slope?",
                            "Use the points to find the slope, then undo the horizontal and vertical shifts to get a point on the original graph.",
                            "A point on the shifted graph moves left by the horizontal shift and down by the vertical shift to land on the original graph."),
    "h5_candle": ("What is the candle's height when it has burned down completely?",
                  "Find the rate from the two measurements, use it to find the starting height, then find when the height reaches zero.",
                  "Convert both times to the same unit before you compute the rate."),
    "h5_rational_diff": ("What denominator can both fractions share?",
                         "Rewrite each fraction over the product of the two denominators, then subtract the numerators.",
                         "Multiply each numerator by the other fraction's denominator, and keep the minus sign in front of the whole second product."),
    "h5_diff_products": ("Which pattern does each of the two products follow?",
                         "Use the difference of squares for the first product and the square of a difference for the second.",
                         "Expand both, then subtract the entire second result, changing the sign of each of its terms."),
    "h5_vertex_k": ("What does the form with a squared bracket look like when you expand it?",
                    "Expand the vertex form and match its coefficients with the given expression.",
                    "Match the x terms first to find h, then match the constant terms to find k."),
    "h5_rational_cancel": ("Can the top and the bottom be written as products?",
                           "Factor the numerator and the denominator, then cancel the factor they share.",
                           "Look for one linear factor that appears in both the top and the bottom."),
    "h5_rational_exponent": ("What happens to exponents when you multiply powers, raise a power to a power, or divide powers?",
                             "Add exponents for a product, multiply for a power of a power, and subtract for a quotient.",
                             "Work from the inside out: combine the two powers in the parentheses first."),
    "h5_coeff_sum": ("Which value of x turns the expanded form into the sum of its coefficients?",
                     "Substitute that value into the original expression instead of expanding it.",
                     "Evaluate each bracket at that value, then do the powers and the product."),
    "h5_radical_conj": ("How can you remove a square root from a denominator?",
                        "Multiply the top and the bottom by the conjugate of the denominator.",
                        "Use the difference of squares to simplify the new denominator, then reduce the fraction."),
    "h5_sys_k_no_solution": ("What do the graphs of a system with no solution look like?",
                             "No solution means parallel, distinct lines: the x and y coefficients are in the same ratio, the constants are not.",
                             "Set the ratio of the x coefficients equal to the ratio of the y coefficients and solve for k."),
    "h5_sys_combo": ("Can you get the requested expression straight from the two equations?",
                     "Add or subtract multiples of the equations so the left side becomes the requested expression.",
                     "Find how many of each equation you need by matching the x coefficient first, then check the y coefficient."),
    "h5_sys_infinite_ab": ("What must be true of two equations whose graphs are the same line?",
                           "Infinitely many solutions means one equation is a constant multiple of the other.",
                           "Put both equations in the same form, then use the constants to find the multiple."),
    "h5_sys_passes": ("What two facts does the story give you about the two kinds of passes?",
                      "Write one equation for the number of passes and one for the money, then solve the system.",
                      "Solve the count equation for one variable and substitute it into the money equation."),
    "h5_sys_mixture": ("What two quantities are conserved when the solutions are mixed?",
                       "Write one equation for the total volume and one for the amount of salt, then solve.",
                       "Substitute the volume equation into the salt equation so only one unknown is left."),
    "h5_sys_on_diagonal": ("How does the extra fact about the solution help you?",
                           "Use the stated relation between y and x to solve the equation with no unknown constant first.",
                           "Replace y in the second equation, find x and y, then substitute both into the first equation."),
    "h5_sys_fraction_coeffs": ("What would make these equations easier to work with?",
                               "Clear the fractions in each equation, then solve the system by elimination.",
                               "Multiply each equation by the least common multiple of its denominators."),
    "h5_k_no_solution": ("When can a linear equation in x have no solution at all?",
                         "Collect every x term on one side; there is no solution when the x coefficient is zero but the constants differ.",
                         "Write the coefficient of x as an expression in k and set it equal to zero."),
    "h5_three_fractions": ("What single number clears every denominator at once?",
                           "Multiply each term by the least common multiple of the denominators, then solve the linear equation.",
                           "Distribute carefully, especially the minus sign in front of the middle fraction."),
    "h5_inf_two_constants": ("What must be true of the two sides if every x is a solution?",
                             "Infinitely many solutions means the x coefficients match and the constant terms match.",
                             "Expand the left side, then write one equation for the x terms and one for the constants."),
    "h5_repair_bill": ("Which part of the bill was added last, and how do you undo it?",
                       "Undo the operations in reverse order: remove the tax, remove the fee, then convert units.",
                       "Divide the bill by one plus the tax rate to find the amount before tax."),
    "h5_half_block": ("Do you see the same group of terms appearing more than once?",
                      "Treat the repeated group as one unknown and solve for the group, not for x.",
                      "Call the repeated group u, combine the fractions, then compare the expression asked for with u."),
    "h5_catch_up": ("At the moment of catching up, what is equal for the two riders?",
                    "Set the two distances equal, measuring both riding times from the same moment.",
                    "If the second rider rides for t minutes, the first has ridden for t plus the delay; convert minutes to hours."),
    "h5_x_in_terms_of_k": ("Which terms contain x, and which contain only k?",
                           "Treat k like a number: distribute, collect the x terms on one side, then divide.",
                           "Move every x term to the left and every k term to the right before dividing."),
}

HARD5: dict[str, list] = {
    "MATH-ALG-01": [h5_k_no_solution, h5_three_fractions, h5_inf_two_constants, h5_repair_bill, h5_half_block, h5_catch_up,
                    h5_x_in_terms_of_k],
    "MATH-ALG-04": [h5_sys_k_no_solution, h5_sys_combo, h5_sys_infinite_ab, h5_sys_passes, h5_sys_mixture, h5_sys_on_diagonal,
                    h5_sys_fraction_coeffs],
    "MATH-ADV-01": [h5_rational_diff, h5_diff_products, h5_vertex_k, h5_rational_cancel, h5_rational_exponent, h5_coeff_sum, h5_radical_conj],
    "MATH-ALG-02": [h5_perp_yint, h5_intercept_gap, h5_xint_two_points, h5_fuel_rate, h5_point_param, h5_drain_minutes],
    "MATH-ALG-03": [h5_f_ratio_values, h5_perp_at_xint, h5_compose_back, h5_two_tables_meet, h5_transform_values, h5_candle],
    "MATH-PSD-04": [h5_avg_rate_table, h5_model_percent, h5_residual, h5_rate_units, h5_actual_vs_model, h5_cross_models],
}

HINTS.update(HINTS5)

"""Hard GRE Quantitative templates (difficulty 6-7), batch 2026-11-11.

Thirty parametric templates, each run for four number variants, so one template gives several
different hard items with keys computed here (Fractions, brute-force counts or enumeration over
every allowed case). Distractors come from named mistakes, listed in each template. None of
these repeats a template in quant.py, quant_frames.py, quant_hard_gre.py or quant_hard2.py.

Call `build()`; it returns a Bank with about 120 draft items (gen tag "T").
"""
from __future__ import annotations

import itertools
import math
import random
from fractions import Fraction

from common import Bank, F, Q, dec, lcm, num, qc_key, terminates
from quant import par, pick, sg, table

R = random.Random


# ---------------------------------------------------------------- helpers
def rad(n: int) -> str:
    """√n in simplest form: 12 -> 2√3, 16 -> 4."""
    out, k = 1, 2
    m = n
    while k * k <= m:
        while m % (k * k) == 0:
            out *= k
            m //= k * k
        k += 1
    if m == 1:
        return str(out)
    return f"√{m}" if out == 1 else f"{out}√{m}"


def plus_rad(a: int, n: int) -> str:
    """a + √n, with √n simplified (and folded in when it is a whole number)."""
    r = math.isqrt(n)
    if r * r == n:
        return str(a + r)
    return f"{a} + {rad(n)}"


def divisors(n: int) -> list[int]:
    return [d for d in range(1, n + 1) if n % d == 0]


def change_text(v: Fraction) -> str:
    v = F(v)
    if v == 0:
        return "No change"
    word = "An increase" if v > 0 else "A decrease"
    return f"{word} of {dec(abs(v), 2)}%"


def gain_text(v: Fraction) -> str:
    v = F(v)
    if v == 0:
        return "No gain or loss"
    word = "A gain" if v > 0 else "A loss"
    return f"{word} of {dec(abs(v), 2)}%"


def pi_coef(v: Fraction) -> str:
    v = F(v)
    if v == 1:
        return "π"
    return f"{num(v)}π" if v.denominator == 1 else f"({num(v)})π"


def pct2(v: Fraction) -> str:
    return f"{dec(v, 2)}%"


def factored(ps: list[int], es: list[int]) -> str:
    return " × ".join(f"{p}^{e}" if e > 1 else str(p) for p, e in zip(ps, es, strict=True) if e)


# ================================================================ GRE-QR-01 number properties
def gcd_lcm_pairs(rng: R) -> Q:
    """Mistakes: unordered count, divisor count of L/g or of L, number of primes."""
    while True:
        g = pick(rng, [2, 3, 4, 5, 6, 10, 12])
        k = pick(rng, [2, 3, 3])
        ps = sorted(rng.sample([2, 3, 5, 7, 11], k))
        es = [rng.randint(1, 2) for _ in ps]
        m = math.prod(p**e for p, e in zip(ps, es, strict=True))
        L = g * m
        if 60 <= L <= 3000:
            break
    pairs = [(a, g * L // a) for a in divisors(L)
             if a % g == 0 and math.gcd(a, g * L // a) == g and lcm(a, g * L // a) == L]
    ans = len(pairs)
    assert ans == 2**k
    return Q(7, f"How many ordered pairs (a, b) of positive integers have greatest common divisor {g} and least common multiple {L}?",
             f"Write a = {g}x and b = {g}y, where x and y have no common factor. Then the least common multiple is {g}xy, so xy = {L}/{g} = {m} = {factored(ps, es)}. "
             f"Because x and y share no prime, each of the {k} prime powers goes wholly to x or wholly to y: 2^{k} = {ans} ordered pairs.",
             answer=ans, wrong=[2 ** (k - 1), len(divisors(m)), len(divisors(L)), k, 2 * k],
             steps=[f"a = {g}x, b = {g}y with gcd(x, y) = 1.", f"xy = {m} = {factored(ps, es)}.",
                    f"Each of {k} prime powers goes to x or y: {ans} ordered pairs."])


def qc_odd_even_divisors(rng: R) -> Q:
    """Trap: assuming odd and even divisors are equal in number, or ignoring the power of 2."""
    while True:
        a = rng.randint(1, 4)
        b, c = rng.randint(1, 3), rng.randint(0, 2)
        q = pick(rng, [5, 7])
        n = 2**a * 3**b * q**c
        if 40 <= n <= 3000:
            break
    ds = divisors(n)
    odd = sum(1 for d in ds if d % 2)
    which = pick(rng, ["even", "mult4"]) if a >= 2 else "even"
    if which == "even":
        other, label = sum(1 for d in ds if d % 2 == 0), "The number of positive divisors of n that are even"
    else:
        other, label = sum(1 for d in ds if d % 4 == 0), "The number of positive divisors of n that are multiples of 4"
    flip = rng.random() < 0.5
    A, B = (other, odd) if flip else (odd, other)
    la, lb = (label, "The number of positive divisors of n that are odd") if flip else ("The number of positive divisors of n that are odd", label)
    o = (b + 1) * (c + 1)
    return Q(6, f"n = {n}\n\nQuantity A: {la}\nQuantity B: {lb}",
             f"{n} = {factored([2, 3, q], [a, b, c])}. Odd divisors use no factor of 2: {o}. "
             + (f"Even divisors use 2^1 to 2^{a}: {a} × {o} = {sum(1 for d in ds if d % 2 == 0)}." if which == "even"
                else ("n has only one factor of 2, so no divisor is a multiple of 4." if a == 1
                      else f"Multiples of 4 use 2^2 up to 2^{a}: {a - 1} × {o} = {sum(1 for d in ds if d % 4 == 0)}."))
             + f" So Quantity A is {A} and Quantity B is {B}.",
             kind="qc", key=qc_key([(A, B)]), check="divisors counted by brute force",
             steps=[f"Factor: {n} = {factored([2, 3, q], [a, b, c])}.", f"Odd divisors: {o}.", f"Compare {A} with {B}."])


def square_divisors(rng: R) -> Q:
    """Mistakes: drop the +1 (forget 1 = p^0), halve the divisor count, exclude 1."""
    while True:
        ps = sorted(rng.sample([2, 3, 5, 7], 3))
        es = [rng.randint(1, 6) for _ in ps]
        n = math.prod(p**e for p, e in zip(ps, es, strict=True))
        if sum(1 for e in es if e >= 2) >= 2 and n <= 10**7:
            break
    divs = [math.prod(p**k for p, k in zip(ps, ks, strict=True)) for ks in itertools.product(*[range(e + 1) for e in es])]
    ans = sum(1 for d in divs if math.isqrt(d) ** 2 == d)
    assert ans == math.prod(e // 2 + 1 for e in es)
    shown = f"{n:,}" if n <= 50000 else factored(ps, es)
    return Q(6, f"How many positive divisors of {shown} are perfect squares?",
             (f"{shown} = {factored(ps, es)}." if shown != factored(ps, es) else "A divisor is a perfect square exactly when every prime exponent in it is even.")
             + " For a square divisor, each exponent must be even and at most the exponent in n: "
             + ", ".join((f"{p} has {e // 2 + 1} choices (even exponents 0 to {e - e % 2})" if e > 1 else f"{p} has 1 choice (exponent 0)") for p, e in zip(ps, es, strict=True))
             + f". Total {' × '.join(str(e // 2 + 1) for e in es)} = {ans}, counting 1 as a perfect square.",
             answer=ans, wrong=[math.prod(max(e // 2, 1) for e in es), len(divs) // 2, ans - 1, math.prod(e // 2 for e in es) + 1, ans + 2],
             lo=1, steps=[f"n = {factored(ps, es)}.", "Square divisor: every exponent even.",
                          f"Choices multiply: {' × '.join(str(e // 2 + 1) for e in es)} = {ans}."])


def must_divide_ms(rng: R) -> Q:
    """Trap: taking ab instead of lcm(a, b), or only factors of a or of b."""
    while True:
        a, b = pick(rng, [(12, 18), (10, 15), (8, 12), (6, 14), (9, 12), (14, 21), (12, 20), (15, 18), (18, 24), (20, 30), (8, 20), (12, 15)])
        L = lcm(a, b)
        need = [d for d in divisors(L) if d > 1 and (a % d or b % d)]
        bad = [d for d in divisors(a * b) if L % d and d <= a * b] + [2 * L]
        if len(need) >= 2 and len(bad) >= 3:
            break
    nc = rng.randint(2, min(3, len(need)))
    good = rng.sample(need, nc)
    wrong = rng.sample(sorted(set(bad)), 6 - nc)
    opts = sorted(good + wrong)
    correct = [i for i, x in enumerate(opts) if L % x == 0]
    assert sorted(opts[i] for i in correct) == sorted(good)
    return Q(6, f"The positive integer n is divisible by both {a} and {b}. Which of the following must be a factor of n? Indicate all such integers.",
             f"n must be a multiple of the least common multiple of {a} and {b}, which is {L}, and n = {L} itself is possible. "
             f"So a number must be a factor of n exactly when it is a factor of {L}. "
             + "; ".join(f"{x} {'divides' if L % x == 0 else 'does not divide'} {L}" for x in opts)
             + f". Note that {a} × {b} = {a * b} need not divide n.",
             kind="ms", options=[str(x) for x in opts], correct=correct,
             steps=[f"lcm({a}, {b}) = {L}.", f"n could equal {L}.", f"Must-factors are the factors of {L}."])


# ================================================================ GRE-QR-02 ratio, percent
def _gain_pairs() -> list[tuple[int, int, Fraction]]:
    out = []
    for g in (10, 20, 25, 40, 50, 60, 75, 100):
        for lo in (10, 20, 25, 40, 50, 60):
            C = F(100, 100 + g) + F(100, 100 - lo)
            v = (2 / C - 1) * 100
            if terminates(v, 2) and v != 0:
                out.append((g, lo, v))
    return out


GAIN_PAIRS = _gain_pairs()


def two_sale_profit(rng: R) -> Q:
    """Mistakes: assume gain and loss cancel; subtract the percents; halve the difference; sign."""
    g, lo, v = pick(rng, GAIN_PAIRS)
    unit = lcm((100 + g) // math.gcd(100 + g, 100), (100 - lo) // math.gcd(100 - lo, 100))
    S = unit * rng.randint(1, max(1, 1500 // unit))
    c1, c2 = F(S * 100, 100 + g), F(S * 100, 100 - lo)
    assert (2 * S - c1 - c2) / (c1 + c2) * 100 == v
    return Q(6, f"A dealer sold two used bicycles for ${S:,} each. On one she made a profit of {g} percent of its cost, and on the other she made a loss of {lo} percent of its cost. "
             "Taken together, what was her gain or loss as a percent of the total cost of the two bicycles?",
             f"Cost of the first: {S} / {dec(1 + F(g, 100), 2)} = {num(c1)}. Cost of the second: {S} / {dec(1 - F(lo, 100), 2)} = {num(c2)}. "
             f"Total cost {num(c1 + c2)}, total revenue {2 * S}, so the result is ({2 * S} - {num(c1 + c2)}) / {num(c1 + c2)} = {gain_text(v).lower()}. "
             "The percents cannot simply be combined because they are taken on different costs.",
             answer=v, wrong=[0, g - lo, F(g - lo, 2), -v, -F(g * lo, 100)], show=gain_text,
             steps=[f"Costs: {num(c1)} and {num(c2)}.", f"Revenue {2 * S}.", gain_text(v) + "."])


def replace_mixture_ratio(rng: R) -> Q:
    """Mistake: treating the removed liquid as pure concentrate."""
    while True:
        a, b = rng.sample(range(1, 6), 2)
        if math.gcd(a, b) != 1:
            continue
        T = rng.randint(4, 30) * 5
        x = rng.randint(2, T // 10) * 5 if T >= 20 else 5
        if x >= T:
            continue
        r = F(a * (T - x), (a + b) * T - a * (T - x))
        c, d = r.numerator, r.denominator
        if c <= 30 and d <= 30 and (d * a - c * b) != 0 and F(a * x * (c + d), d * a - c * b) == T:
            break
    wrong_T = F((a + b) * x * (c + d), d * a - c * b)
    return Q(7, f"A tank holds a mixture of juice concentrate and water in the ratio {a} : {b} by volume. {x} litres of the mixture are drained off and replaced with {x} litres of water, "
             f"after which the ratio of concentrate to water is {c} : {d}. How many litres does the tank hold?",
             f"Let the tank hold T litres. Draining {x} litres of mixture leaves {a}/{a + b} of the remaining T - {x} litres as concentrate, and adding water does not change that amount. "
             f"Concentrate {a}(T - {x})/{a + b}, water T - {a}(T - {x})/{a + b}. Setting the ratio to {c} : {d} gives T({d * a} - {c * b}) = {a * x * (c + d)}, so T = {T}. "
             "Treating the drained liquid as pure concentrate is the usual mistake.",
             answer=T, wrong=[wrong_T, x * (c + d), T - x, T + x, F(x * (a + b), a)], lo=1,
             steps=[f"Concentrate left: {a}(T - {x})/{a + b}.", f"Ratio {c} : {d} with water T minus that.", f"T = {T}."])


def leave_percent(rng: R) -> Q:
    """Mistakes: forget the total also drops; divide by p; report the remaining total."""
    while True:
        N = rng.randint(10, 60) * 20
        p = rng.randint(6, 14) * 5
        if p * N % 100:
            continue
        s = p * N // 100
        n = rng.randint(5, s - 5)
        qv = F(100 * (s - n), N - n)
        if qv.denominator == 1 and 5 <= qv < p:
            q = int(qv)
            break
    assert F(n * (100 - q), p - q) == N
    return Q(6, f"At a conference, {p} percent of the attendees were students. After {n} students left and no one else left, students made up {q} percent of the remaining attendees. "
             "How many attendees were there before the students left?",
             f"Let N be the original number. Students: {p}N/100 - {n} = ({q}/100)(N - {n}). Multiply by 100: {p}N - {100 * n} = {q}N - {q * n}, so {p - q}N = {100 * n - q * n} and N = {N}.",
             answer=N, wrong=[F(100 * n, p - q), F(100 * n, p), N - n, F(n * (100 - p), p - q)], lo=1,
             steps=[f"{p}N/100 - {n} = {q}(N - {n})/100.", f"{p - q}N = {n * (100 - q)}.", f"N = {N}."])


def price_revenue(rng: R) -> Q:
    """Mistakes: subtract the percents (both ways); add them."""
    while True:
        p = pick(rng, [10, 20, 25, 40, 50, 60, 75])
        r = pick(rng, [-28, -20, -16, -10, -4, 5, 8, 12, 20, 26, 35, 50])
        v = F(100 + r, 100 + p) * 100 - 100
        if terminates(v, 2) and v != 0 and v != r - p:
            break
    verb = f"rose by {r}" if r > 0 else f"fell by {-r}"
    return Q(6, f"The price of a ticket to a regional theatre rose by {p} percent, and the theatre's total ticket revenue {verb} percent. "
             "Which of the following describes the change in the number of tickets sold?",
             f"Revenue = price × number sold, so the number sold changed by the factor {dec(1 + F(r, 100), 2)} / {dec(1 + F(p, 100), 2)} = {dec(v / 100 + 1, 4)}. "
             f"That is {change_text(v).lower()}. Subtracting {p} from {r} ignores that the factors multiply.",
             answer=v, wrong=[r - p, p - r, r + p, F(r - p, 2)], show=change_text,
             steps=[f"Factor for revenue {dec(1 + F(r, 100), 2)}, for price {dec(1 + F(p, 100), 2)}.",
                    f"Quantity factor {dec(v / 100 + 1, 4)}.", change_text(v) + "."])


# ================================================================ GRE-QR-03 algebra
def sum_product_power(rng: R) -> Q:
    """Mistakes: s^3 - ps, s^3 - 3p, sign slip, forgetting the cross term."""
    while True:
        x, y = rng.sample(range(-7, 11), 2)
        if x * y != 0 and x + y != 0:
            break
    form = pick(rng, ["cube_sum", "cube_diff", "fourth"])
    if form == "cube_sum":
        s, p = x + y, x * y
        ans = x**3 + y**3
        assert ans == s**3 - 3 * p * s
        stem = f"If x + y = {s} and xy = {p}, what is the value of x^3 + y^3?"
        expl = f"(x + y)^3 = x^3 + y^3 + 3xy(x + y), so x^3 + y^3 = {par(s)}^3 - 3({p})({s}) = {s**3} {sg(-3 * p * s)} = {ans}."
        wrong, diff = [s**3 - p * s, s**3 - 3 * p, s**3 + 3 * p * s, s**3], 6
    elif form == "cube_diff":
        d, p = x - y, x * y
        ans = x**3 - y**3
        assert ans == d**3 + 3 * p * d
        stem = f"If x - y = {d} and xy = {p}, what is the value of x^3 - y^3?"
        expl = f"(x - y)^3 = x^3 - y^3 - 3xy(x - y), so x^3 - y^3 = {par(d)}^3 + 3({p})({d}) = {d**3} {sg(3 * p * d)} = {ans}."
        wrong, diff = [d**3 - 3 * p * d, d**3 + p * d, d**3 + 3 * p, d**3], 6
    else:
        s, p = x + y, x * y
        ans = x**4 + y**4
        q2 = s * s - 2 * p
        assert ans == q2 * q2 - 2 * p * p
        stem = f"If x + y = {s} and xy = {p}, what is the value of x^4 + y^4?"
        expl = f"x^2 + y^2 = (x + y)^2 - 2xy = {s * s} {sg(-2 * p)} = {q2}. Then x^4 + y^4 = (x^2 + y^2)^2 - 2(xy)^2 = {q2 * q2} - {2 * p * p} = {ans}."
        wrong, diff = [q2 * q2, q2 * q2 - 2 * p, s**4 - 2 * p * p, q2 * q2 - p * p, q2 * q2 + 2 * p * p], 7
    return Q(diff, stem, expl, answer=ans, wrong=wrong, lo=0 if form == "fourth" else None,
             steps=["Use the identity for (x + y)^n or (x - y)^n.", "Substitute the known sum or difference and product.", f"Value {ans}."])


def qc_abs_bounds(rng: R) -> Q:
    """Trap: subtracting interval widths (a - c ± |b - d|) instead of adding them."""
    a, c = rng.randint(-6, 9), rng.randint(-6, 9)
    b, d = rng.sample(range(2, 8), 2)
    op = pick(rng, ["-", "+"])
    centre = a - c if op == "-" else a + c
    U, L = centre + b + d, centre - b - d
    naive_hi = centre + abs(b - d)
    choice = pick(rng, ["U", "L", "trap", "out"])
    k = {"U": U, "L": L, "trap": rng.randint(naive_hi + 1, U - 1) if U - naive_hi > 1 else U,
         "out": pick(rng, [U + rng.randint(1, 3), L - rng.randint(1, 3)])}[choice]
    ts = [F(i, 16) for i in range(-15, 16)]
    vals = [(a + b * t) - (c + d * u) if op == "-" else (a + b * t) + (c + d * u) for t in ts for u in ts]
    key = qc_key([(v, k) for v in vals])
    return Q(6, f"|x {sg(-a)}| < {b} and |y {sg(-c)}| < {d}\n\nQuantity A: x {op} y\nQuantity B: {k}",
             f"{a - b} < x < {a + b} and {c - d} < y < {c + d}. "
             + (f"x - y is largest when x is near {a + b} and y near {c - d}, and smallest when x is near {a - b} and y near {c + d}, " if op == "-"
                else "x + y ranges between the sums of the endpoints, ")
             + f"so {L} < x {op} y < {U}. The widths add ({b} + {d}), they never subtract. Compared with {k}, the answer is {'D' if key == 'D' else 'that Quantity ' + key + ' is greater'}.",
             kind="qc", key=key, check="checked on a 31 × 31 grid of allowed values",
             steps=[f"{a - b} < x < {a + b}; {c - d} < y < {c + d}.", f"{L} < x {op} y < {U}.", f"Compare with {k}."])


def positive_solutions(rng: R) -> Q:
    """Mistakes: allow zero values; N/(ab) estimate; off by one."""
    while True:
        a, b = rng.sample(range(3, 14), 2)
        if math.gcd(a, b) != 1:
            continue
        N = rng.randint(60, 360)
        ans = sum(1 for x in range(1, N) if (N - a * x) > 0 and (N - a * x) % b == 0)
        nonneg = sum(1 for x in range(0, N + 1) if (N - a * x) >= 0 and (N - a * x) % b == 0)
        if 2 <= ans <= 9 and nonneg != ans:
            break
    sols = [(x, (N - a * x) // b) for x in range(1, N) if (N - a * x) > 0 and (N - a * x) % b == 0]
    return Q(6, f"How many ordered pairs (x, y) of positive integers satisfy {a}x + {b}y = {N}?",
             f"Find one solution, then step x by {b} and y by {a}. The positive solutions are "
             + ", ".join(f"({x}, {y})" for x, y in sols) + f": {ans} pairs. A value of 0 for x or y is not positive.",
             answer=ans, wrong=[nonneg, ans + 1, ans - 1, N // (a * b), N // (a * b) + 1], lo=0,
             steps=[f"One solution: ({sols[0][0]}, {sols[0][1]}).", f"Others differ by ({b}, -{a}).", f"Count {ans}."])


# ================================================================ GRE-QR-04 exponents
def exp_change_base(rng: R) -> Q:
    """Mistakes: treat 4^y = n as 2^y = n; add instead of multiply; drop the power."""
    base = pick(rng, [2, 3])
    powers = {base, base**2, base**3}
    m = pick(rng, [v for v in range(2, 8) if v not in powers])
    s = pick(rng, [v for v in range(2, 7) if v not in powers and v != m])
    n = s * s
    form = pick(rng, ["sum", "diff"])
    if form == "sum":
        ans = F(m * s) ** 3
        stem = f"If {base}^x = {m} and {base * base}^y = {n}, what is the value of {base**3}^(x + y)?"
        expl = (f"{base * base}^y = {base}^(2y) = {n}, so {base}^y = {s}. Then {base**3}^(x + y) = ({base}^x)^3 × ({base}^y)^3 = {m}^3 × {s}^3 = {num(ans)}. "
                f"Using {n} for {base}^y is the trap.")
        wrong = [F(m * n) ** 3, F(m) ** 3 * n, F(m**3 + s**3), F(m + s) ** 3, F(m * s) ** 2]
    else:
        ans = F(m**3, s * s)
        stem = f"If {base}^x = {m} and {base * base}^y = {n}, what is the value of {base}^(3x - 2y)?"
        expl = (f"{base}^(2y) = ({base * base})^y = {n}. Then {base}^(3x - 2y) = ({base}^x)^3 / {base}^(2y) = {m**3}/{n}" + ("" if num(ans) == f"{m**3}/{n}" else f" = {num(ans)}") + ". "
                "Subtracting exponents means dividing powers, not subtracting them.")
        wrong = [F(m**3, n * n), F(m**3 - n), F(3 * m - 2 * s), F(m**3, s), F(m * m * m, 2 * n)]
    return Q(6, stem, expl, answer=ans, wrong=wrong, lo=Fraction(1, 1000),
             steps=[f"{base * base}^y = {base}^(2y).", "Rewrite the target as a product or quotient of powers.", f"Value {num(ans)}."])


# ================================================================ GRE-QR-05 geometry
TRIPLES = [(3, 4, 5), (4, 3, 5), (6, 8, 10), (8, 6, 10), (5, 12, 13), (12, 5, 13), (8, 15, 17), (15, 8, 17), (9, 12, 15), (12, 9, 15)]


def trapezoid_perimeter(rng: R) -> Q:
    """Mistakes: use the leg as the height; use the whole difference of bases as the offset."""
    w, h, Lg = pick(rng, TRIPLES)
    b1 = rng.randint(3, 20)
    b2 = b1 + 2 * w
    P = b1 + b2 + 2 * Lg
    ans = F(b1 + b2, 2) * h
    full = Lg * Lg - (2 * w) ** 2
    wrong = [F(b1 + b2, 2) * Lg, F(b1 + b2) * h, b2 * h, b1 * h]
    if full > 0 and math.isqrt(full) ** 2 == full:
        wrong.append(F(b1 + b2, 2) * math.isqrt(full))
    return Q(6, f"An isosceles trapezoid has parallel sides of lengths {b1} and {b2} and a perimeter of {P}. What is the area of the trapezoid?",
             f"The two equal legs total {P} - {b1} - {b2} = {2 * Lg}, so each leg is {Lg}. Dropping heights from the shorter base leaves {b2 - b1}/2 = {w} on each side, "
             f"so the height is √({Lg}^2 - {w}^2) = {h}. Area = (1/2)({b1} + {b2})({h}) = {num(ans)}.",
             answer=ans, wrong=wrong, lo=1,
             steps=[f"Leg = {Lg}.", f"Offset {w}, height {h}.", f"Area {num(ans)}."])


INCIRCLE = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41)]


def incircle_area(rng: R) -> Q:
    """Mistakes: circumcircle (c/2); diameter used as radius; r instead of r^2; altitude ab/c."""
    a0, b0, c0 = pick(rng, INCIRCLE)
    k = rng.randint(1, 3)
    a, b = rng.sample([a0 * k, b0 * k], 2)
    c = c0 * k
    r = F(a + b - c, 2)
    assert r == F(a * b, a + b + c)
    ans = r * r
    return Q(6, f"A right triangle has a hypotenuse of length {c} and one leg of length {a}. A circle is drawn inside the triangle tangent to all three sides. What is the area of the circle?",
             f"The other leg is √({c}^2 - {a}^2) = {b}. The area is (1/2)({a})({b}) = {a * b // 2}, and it also equals r × s, where s = ({a} + {b} + {c})/2 = {num(F(a + b + c, 2))}. "
             f"So r = {num(r)} (for a right triangle r = (a + b - c)/2 as well), and the area is π({num(r)})^2 = {pi_coef(ans)}.",
             answer=ans, wrong=[F(c, 2) ** 2, (2 * r) ** 2, r, F(r, 2) ** 2, 2 * r * r], show=pi_coef, lo=Fraction(1, 100),
             steps=[f"Other leg {b}.", f"r = area / semi-perimeter = {num(r)}.", f"Area {pi_coef(ans)}."])


def spheres_rise(rng: R) -> Q:
    """Mistakes: drop the 4/3; use the diameter as the radius; use the cylinder diameter as radius."""
    while True:
        D = pick(rng, [6, 8, 10, 12, 16, 20])
        r = D // 2
        s = rng.randint(1, 3)
        k = rng.randint(2, 9)
        if 2 * s >= r:
            continue
        rise = F(4 * k * s**3, 3 * r * r)
        if rise.denominator <= 12 and rise < 20:
            break
    h0 = 2 * s + rng.randint(3, 10)
    return Q(6, f"A cylindrical jar with an inside diameter of {D} centimetres holds water to a depth of {h0} centimetres. {k} solid metal balls, each of radius {s} centimetres, are dropped in and sink completely. "
             "By how many centimetres does the water level rise?",
             f"The balls displace {k} × (4/3)π({s})^3 = {num(F(4 * k * s**3, 3))}π cubic centimetres. The jar's radius is {r}, so its cross-section is {r * r}π. "
             f"Rise = {num(F(4 * k * s**3, 3))}π / {r * r}π = {num(rise)}. The depth {h0} is more than the ball diameter, so the balls are covered.",
             answer=rise, wrong=[F(k * s**3, r * r), F(4 * k * (2 * s) ** 3, 3 * r * r), F(4 * k * s**3, 3 * D * D), F(4 * k * s * s, r * r)], lo=Fraction(1, 100),
             steps=[f"Ball volume total {num(F(4 * k * s**3, 3))}π.", f"Base area {r * r}π.", f"Rise {num(rise)}."])


CHORDS = {5: [(8, 3), (6, 4)], 10: [(16, 6), (12, 8)], 13: [(24, 5), (10, 12)], 15: [(24, 9), (18, 12)],
          17: [(30, 8), (16, 15)], 25: [(48, 7), (14, 24), (40, 15), (30, 20)], 26: [(48, 10), (20, 24)],
          20: [(32, 12), (24, 16)]}


def chords_ms(rng: R) -> Q:
    """Trap: picking only the same-side (or only the opposite-side) distance."""
    r = pick(rng, list(CHORDS))
    (c1, d1), (c2, d2) = sorted(rng.sample(CHORDS[r], 2), reverse=True)
    rng = random.Random(r * 10000 + c1 * 100 + c2)  # same chords give the same item, so run() skips repeats
    for c, d in ((c1, d1), (c2, d2)):
        assert d * d + (c // 2) ** 2 == r * r
    good = {d1 + d2, abs(d1 - d2)}
    pool = [d1, d2, r, F(c1 + c2, 2), F(abs(c1 - c2), 2), 2 * r - d1 - d2, r - abs(d1 - d2)]
    bad = []
    for x in pool:
        x = F(x)
        if x > 0 and x not in good and x not in bad:
            bad.append(x)
    bad = rng.sample(bad, 3)
    opts = sorted([F(x) for x in good] + bad)
    correct = [i for i, x in enumerate(opts) if x in good]
    return Q(7, f"In a circle of radius {r}, two parallel chords have lengths {c1} and {c2}. Which of the following could be the distance between the two chords? Indicate all such distances.",
             f"The perpendicular from the centre bisects each chord. The chord of length {c1} is √({r}^2 - {c1 // 2}^2) = {d1} from the centre, and the chord of length {c2} is {d2} from it. "
             f"On the same side of the centre the chords are {abs(d1 - d2)} apart; on opposite sides they are {d1 + d2} apart. Both are possible.",
             kind="ms", options=[num(x) for x in opts], correct=correct,
             steps=[f"Distances from centre: {d1} and {d2}.", f"Same side: {abs(d1 - d2)}.", f"Opposite sides: {d1 + d2}."])


# ================================================================ GRE-QR-06 counting, probability
DICE = list(itertools.product(range(1, 7), repeat=2))


def dice_conditional(rng: R) -> Q:
    """Mistakes: ignore the condition; condition on the first die; wrong denominator (12, 36)."""
    while True:
        cond = pick(rng, ["atleast", "different", "even"])
        k = rng.randint(1, 6)
        ev = pick(rng, ["sum_ge", "prod_mult", "sum_eq"])
        s = rng.randint(5, 10)
        m = pick(rng, [3, 4, 6])
        cp = {"atleast": lambda d: k in d, "different": lambda d: d[0] != d[1], "even": lambda d: (d[0] + d[1]) % 2 == 0}[cond]
        ep = {"sum_ge": lambda d: d[0] + d[1] >= s, "prod_mult": lambda d: d[0] * d[1] % m == 0, "sum_eq": lambda d: d[0] + d[1] == s}[ev]
        base = [d for d in DICE if cp(d)]
        hit = [d for d in base if ep(d)]
        ans = F(len(hit), len(base))
        unc = F(sum(1 for d in DICE if ep(d)), 36)
        if 0 < ans < 1 and ans != unc:
            break
    ctext = {"atleast": f"at least one of the dice shows a {k}", "different": "the two dice show different numbers",
             "even": "the sum of the two numbers is even"}[cond]
    etext = {"sum_ge": f"the sum is at least {s}", "prod_mult": f"the product of the two numbers is a multiple of {m}", "sum_eq": f"the sum is exactly {s}"}[ev]
    first = [d for d in DICE if d[0] == k] if cond == "atleast" else base
    wrong = [unc, F(len(hit), 36), F(len(hit), 12) if len(hit) < 12 else F(len(hit), 30), F(sum(1 for d in first if ep(d)), len(first))]
    return Q(7 if cond == "atleast" else 6, f"Two fair six-sided dice are rolled. Given that {ctext}, what is the probability that {etext}?",
             f"Of the 36 equally likely ordered outcomes, {len(base)} satisfy the condition"
             + (" (11, not 12: the outcome with both dice showing " + str(k) + " is counted once)" if cond == "atleast" else "")
             + f". Of those, {len(hit)} are favourable ({etext}). The probability is {len(hit)}/{len(base)}" + (f" = {num(ans)}." if F(len(hit), len(base)).numerator != len(hit) else "."),
             answer=ans, wrong=wrong, lo=Fraction(0), hi=Fraction(1),
             steps=[f"Outcomes meeting the condition: {len(base)}.", f"Of these, favourable: {len(hit)}.", f"Probability {num(ans)}."])


def tiles_ends(rng: R) -> Q:
    """Mistakes: total arrangements; the complement; treating tiles as distinct at the ends."""
    while True:
        r, b, g = rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 3)
        n = r + b + g
        if 6 <= n <= 8 and max(r, b, g) >= 2:
            break
    word = "R" * r + "B" * b + "G" * g
    perms = set(itertools.permutations(word))
    same = sum(1 for p in perms if p[0] == p[-1])
    want = pick(rng, ["same", "diff"])
    ans = same if want == "same" else len(perms) - same
    ftext = "the tiles at the two ends are the same colour" if want == "same" else "the tiles at the two ends are different colours"

    def multi(cs: list[int]) -> int:
        return math.factorial(sum(cs)) // math.prod(math.factorial(x) for x in cs)
    parts = []
    for name, cnt, rest in (("red", r, [b, g]), ("blue", b, [r, g]), ("green", g, [r, b])):
        if cnt >= 2:
            parts.append(f"{name} at both ends: {multi([cnt - 2, *rest])}")
    return Q(6, f"{r} red, {b} blue and {g} green tiles are placed in a row. Tiles of the same colour are identical. How many different rows are there in which {ftext}?",
             f"There are {n}!/({r}! {b}! {g}!) = {len(perms)} different rows in all. Same colour at both ends: " + "; ".join(parts) + f", a total of {same}. "
             + (f"So the answer is {same}." if want == "same" else f"Different colours at the ends: {len(perms)} - {same} = {ans}."),
             answer=ans, wrong=[len(perms), len(perms) - ans, ans * 2, ans + 1], lo=1,
             steps=[f"All rows: {len(perms)}.", f"Same-colour ends: {same}.", f"Answer {ans}."])


def qc_replacement(rng: R) -> Q:
    """Traps: assuming with and without replacement give the same probability, or that 'different' is about 1/2."""
    form = pick(rng, ["same", "diff", "half"])
    if form == "half":
        r, b = pick(rng, [(3, 1), (6, 3), (10, 6), (15, 10), (4, 2), (5, 3), (7, 4), (9, 5)])
    else:
        r, b = rng.randint(2, 9), rng.randint(1, 6)
    n = r + b
    with_same = F(r * r + b * b, n * n)
    wo_same = F(r * (r - 1) + b * (b - 1), n * (n - 1))
    if form == "same":
        A, B = with_same, wo_same
        la, lb = "The probability that both marbles are the same colour if the first is replaced before the second draw", "The probability that both marbles are the same colour if the first is not replaced"
    elif form == "diff":
        A, B = 1 - with_same, 1 - wo_same
        la, lb = "The probability that the marbles are different colours if the first is replaced before the second draw", "The probability that the marbles are different colours if the first is not replaced"
    else:
        A, B = 1 - wo_same, F(1, 2)
        la, lb = "The probability that the two marbles are different colours", "1/2"
    if rng.random() < 0.5 and form != "half":
        A, B, la, lb = B, A, lb, la
    head = (f"A bag holds {r} red and {b} blue marbles. Two marbles are drawn at random." if form != "half"
            else f"A bag holds {r} red and {b} blue marbles. Two marbles are drawn at random without replacement.")
    return Q(6, f"{head}\n\nQuantity A: {la}\nQuantity B: {lb}",
             f"With replacement, same colour: ({r}^2 + {b}^2)/{n}^2 = {num(with_same)}. Without replacement: ({r}×{r - 1} + {b}×{b - 1})/({n}×{n - 1}) = {num(wo_same)}. "
             f"So Quantity A is {num(A)} and Quantity B is {num(B)}.",
             kind="qc", key=qc_key([(A, B)]), check="exact fractions",
             steps=[f"With replacement same colour {num(with_same)}.", f"Without replacement same colour {num(wo_same)}.", f"Compare {num(A)} and {num(B)}."])


# ================================================================ GRE-QR-07 fractions
def contfrac_solve(rng: R) -> Q:
    """Mistakes: subtract every whole part at once; stop one reciprocal early; reciprocal of x."""
    while True:
        a, b = rng.randint(1, 3), rng.randint(2, 5)
        x = pick(rng, [F(2), F(3), F(4), F(5), F(3, 2), F(5, 2), F(2, 3), F(4, 3), F(7, 2)])
        V = 1 / (a + 1 / (b + 1 / x))
        if V.denominator <= 60:
            break
    t1 = 1 / V - a
    t2 = 1 / t1 - b
    assert 1 / t2 == x
    wrong = [1 / V - a - b, t2, 1 / t1, 1 / (1 / V - a - b) if 1 / V - a - b else F(9), t1]
    return Q(6, f"If 1/({a} + 1/({b} + 1/x)) = {num(V)}, what is the value of x?",
             f"Take reciprocals one layer at a time. {a} + 1/({b} + 1/x) = {num(1 / V)}, so 1/({b} + 1/x) = {num(t1)} and {b} + 1/x = {num(1 / t1)}. "
             f"Then 1/x = {num(t2)} and x = {num(x)}.",
             answer=x, wrong=wrong, lo=Fraction(1, 100),
             steps=[f"{a} + 1/({b} + 1/x) = {num(1 / V)}.", f"{b} + 1/x = {num(1 / t1)}.", f"1/x = {num(t2)}, x = {num(x)}."])


# ================================================================ GRE-QR-08 rates, work
def _work_cases() -> list[tuple[int, int, int, int, int]]:
    out = []
    for a in range(4, 41):
        for b in range(a + 1, 61):
            T = F(a * b, a + b)
            if T.denominator != 1:
                continue
            for t1 in range(1, a):
                t2 = F(b) * (1 - F(t1, a))
                if t2.denominator == 1 and t2 != t1 and t2 > 0:
                    out.append((a, b, int(T), t1, int(t2)))
    return out


WORK = _work_cases()


def work_split(rng: R) -> Q:
    """Mistakes: report the other worker; double the joint time; add the two shifts."""
    a, b, T, t1, t2 = pick(rng, WORK)
    swap = rng.random() < 0.5
    if swap:  # Tamsin is the slower worker
        a, b, t1, t2 = b, a, t2, t1
    u = (1 - F(t2, T)) / (t1 - t2)
    assert u == F(1, a) and F(t1, a) + F(t2, b) == 1
    return Q(7, f"Working together at their constant rates, Tamsin and Moro can sort a delivery in {T} hours. One day Tamsin worked alone for {t1} hours, and then Moro, working alone, finished the job in {t2} more hours. "
             "How many hours would Tamsin take to sort the delivery working alone?",
             f"Let Tamsin's rate be u and Moro's v (jobs per hour). Then u + v = 1/{T} and {'' if t1 == 1 else t1}u + {t2}v = 1. Substituting v = 1/{T} - u: "
             f"{'' if t1 == 1 else t1}u + {t2}/{T} - {t2}u = 1, so {t1 - t2}u = {num(1 - F(t2, T))} and u = 1/{a}. Tamsin alone takes {a} hours (Moro alone takes {b}).",
             answer=a, wrong=[b, 2 * T, t1 + t2, F(T * (t1 + t2), t1) if t1 else 1, a + T], lo=1,
             steps=["u + v = 1/T and t1·u + t2·v = 1.", f"Solve: u = 1/{a}.", f"Tamsin alone: {a} hours."])


def delayed_meet(rng: R) -> Q:
    """Mistakes: ignore the head start; forget the head-start distance; measure from the wrong town."""
    while True:
        u, v = rng.sample(range(40, 100, 5), 2)
        mins = pick(rng, [20, 30, 40, 45, 60, 90])
        t = F(mins, 60)
        D = rng.randint(12, 60) * 10
        head = u * t
        if head >= D * F(1, 2):
            continue
        tau = (D - head) / (u + v)
        ans = head + u * tau
        if ans.denominator == 1 and (u * tau).denominator == 1:
            break
    from_q = rng.random() < 0.5
    key = D - ans if from_q else ans
    return Q(6, f"Towns P and Q are {D} kilometres apart. A van leaves P for Q at {u} kilometres per hour. {mins} minutes later a car leaves Q for P on the same road at {v} kilometres per hour. "
             f"When they meet, how many kilometres are they from {'Q' if from_q else 'P'}?",
             f"In {mins} minutes the van covers {u} × {num(t)} = {num(head)} km, leaving {num(D - head)} km between them. They close that gap at {u + v} km per hour, "
             f"taking {num(tau)} hours. The van has then gone {num(head)} + {u} × {num(tau)} = {num(ans)} km from P, which is {num(D - ans)} km from Q.",
             answer=key, wrong=[w for w in (F(D * u, u + v) if not from_q else F(D * v, u + v), u * tau if not from_q else v * tau + head, D - key, D * F(u, u + v) - head, key + head, key - head)
                                if F(w).denominator == 1], lo=1,
             steps=[f"Head start {num(head)} km.", f"Closing time {num(tau)} h.", f"Distance from {'Q' if from_q else 'P'}: {num(key)} km."])


def needed_speed(rng: R) -> Q:
    """Mistakes: weight speeds by distance; 2v - u (half-and-half averaging)."""
    while True:
        Dt = rng.randint(8, 40) * 10
        x = rng.randint(2, Dt // 10 - 2) * 10
        u = rng.randint(6, 18) * 5
        v = rng.randint(6, 16) * 5
        rest_time = F(Dt, v) - F(x, u)
        if rest_time <= 0:
            continue
        w = (Dt - x) / rest_time
        dist_w = F(v * Dt - u * x, Dt - x)
        if w.denominator == 1 and 20 <= w <= 150 and w != v and w != dist_w and u != v:
            break
    return Q(7, f"A cyclist plans a {Dt}-kilometre ride. She rides the first {x} kilometres at an average speed of {u} kilometres per hour. "
             f"At what average speed must she ride the remaining {Dt - x} kilometres so that her average speed for the whole ride is {v} kilometres per hour?",
             f"The whole ride must take {Dt}/{v} = {num(F(Dt, v))} hours. The first part took {x}/{u} = {num(F(x, u))} hours, leaving {num(rest_time)} hours for {Dt - x} km, "
             f"so the speed must be {Dt - x} ÷ ({num(rest_time)}) = {num(w)} km per hour. Averaging speeds by distance gives the wrong {num(dist_w)}.",
             answer=w, wrong=[dist_w, 2 * v - u, F(v * Dt, Dt - x), w + 5, F(Dt - x, 1) / F(Dt, v)], lo=1,
             steps=[f"Total time {num(F(Dt, v))} h.", f"Time used {num(F(x, u))} h.", f"Speed {num(w)} km/h."])


# ================================================================ GRE-QR-09 comparison strategy
CONDS = [
    ("0 < x^2 < x", "0 < x < 1", lambda t: 0 < t * t < t),
    ("x < x^3 < 0", "-1 < x < 0", lambda t: t < t**3 < 0),
    ("x^3 < x < 0", "x < -1", lambda t: t**3 < t < 0),
    ("x^2 > x > 0", "x > 1", lambda t: t * t > t > 0),
    ("x^2 < 1 and x is not 0", "-1 < x < 1 with x not 0", lambda t: t * t < 1 and t != 0),
    ("x^3 > x^2", "x > 1", lambda t: t**3 > t * t),
]
EXPRS = {"x^2": lambda t: t * t, "x^3": lambda t: t**3, "1/x": lambda t: 1 / t, "-x": lambda t: -t,
         "2x": lambda t: 2 * t, "x": lambda t: t, "x^4": lambda t: t**4, "1/x^2": lambda t: 1 / (t * t)}
PAIRS = [("x^2", "1/x"), ("x^3", "x^2"), ("x^2", "2x"), ("x^3", "-x"), ("x^4", "x^2"), ("1/x^2", "x^2"),
         ("x^3", "1/x"), ("1/x^2", "-x"), ("x^4", "1/x"), ("x^3", "2x"), ("1/x", "-x")]
GRID = sorted({F(i, 32) for i in range(-640, 641)} | {F(1, 1000), F(-1, 1000), F(999, 1000), F(-999, 1000), F(1001, 1000), F(-1001, 1000)})


def qc_powers_interval(rng: R) -> Q:
    """Trap: testing only one convenient value (often 1/2 or 2) instead of the whole range."""
    while True:
        cond, decoded, ok = pick(rng, CONDS)
        ea, eb = rng.sample(pick(rng, PAIRS), 2)
        pts = [t for t in GRID if t != 0 and ok(t)]
        key = qc_key([(EXPRS[ea](t), EXPRS[eb](t)) for t in pts])
        if key == "C" or {ea, eb} <= set(cond.split()):
            continue
        sa = {EXPRS[ea](t) > 0 for t in pts}
        sb = {EXPRS[eb](t) > 0 for t in pts}
        if len(sa) == 1 and len(sb) == 1 and sa != sb:
            continue
        break
    return Q(6, f"{cond}\n\nQuantity A: {ea}\nQuantity B: {eb}",
             f"First decode the condition: it holds exactly when {decoded}"
             + f". Then compare {ea} and {eb} over that whole range, including values near the ends and, where allowed, on both sides of 0. "
             + ("The relationship changes within the range, so it cannot be determined." if key == "D" else f"Quantity {key} is greater for every allowed x."),
             kind="qc", key=key, check="checked on a fine grid of allowed values",
             steps=["Turn the condition into an interval for x.", f"Compare {ea} with {eb} across the interval.", f"Key {key}."])


# ================================================================ GRE-QR-10 data interpretation
PROGRAMMES = ["Nursing", "Design", "Forestry", "Law", "Surveying"]


def di_share_points(rng: R) -> Q:
    """Mistakes: percent change in the count; one year's share; percent change in share."""
    while True:
        T1 = 1000
        T2 = pick(rng, [1250, 2000, 1600])
        names = rng.sample(PROGRAMMES, 4)

        def split(T: int) -> list[int]:
            cuts = sorted(rng.sample(range(10, T // 10 - 1), 3))
            parts = [b - a for a, b in zip([0, *cuts], [*cuts, T // 10], strict=True)]
            return [p * 10 for p in parts]
        y1, y2 = split(T1), split(T2)
        if min(y1 + y2) < 60:
            continue
        cand = [i for i in range(4) if y2[i] > y1[i] and F(y2[i], T2) < F(y1[i], T1)]
        if not cand:
            continue
        i = pick(rng, cand)
        drop = (F(y1[i], T1) - F(y2[i], T2)) * 100
        if terminates(drop, 2):
            break
    st = "Enrolment at Kestwick College, by programme\n\n" + table(["Programme", "2023", "2024"],
                                                                     [[nm, f"{a:,}", f"{b:,}"] for nm, a, b in zip(names, y1, y2, strict=True)] + [["Total", f"{T1:,}", f"{T2:,}"]])
    return Q(6, f"From 2023 to 2024, by how many percentage points did {names[i]}'s share of total enrolment at Kestwick College decrease?",
             f"{names[i]}'s share was {y1[i]}/{T1:,} = {pct2(F(y1[i], T1) * 100)} in 2023 and {y2[i]:,}/{T2:,} = {pct2(F(y2[i], T2) * 100)} in 2024, a drop of {dec(drop, 2)} percentage points, "
             f"even though its enrolment rose by {y2[i] - y1[i]}.",
             answer=drop, wrong=[(F(y2[i], y1[i]) - 1) * 100, F(y1[i], T1) * 100, F(y2[i], T2) * 100, drop / F(y1[i], T1), F(y2[i] - y1[i], T1) * 100],
             show=lambda v: f"{dec(v, 2)}", stimulus=st, lo=Fraction(0), check="exact fractions from the table",
             steps=[f"2023 share {pct2(F(y1[i], T1) * 100)}.", f"2024 share {pct2(F(y2[i], T2) * 100)}.", f"Drop {dec(drop, 2)} points."])


GOODS = ["Barley", "Lentils", "Olive oil", "Coffee", "Salt"]


def di_index_compare(rng: R) -> Q:
    """Mistakes: subtract index points; compare indexes only; compare base prices only; add the two percents."""
    while True:
        names = rng.sample(GOODS, 4)
        idx = {nm: [rng.randint(18, 32) * 5 for _ in range(3)] for nm in names}
        base = {nm: rng.randint(4, 30) for nm in names}
        y, z = rng.sample(names, 2)
        yr = rng.randint(0, 2)
        pY, pZ = F(base[y] * idx[y][yr], 100), F(base[z] * idx[z][yr], 100)
        ans = (pY / pZ - 1) * 100
        if ans > 0 and terminates(ans, 1) and idx[y][yr] != idx[z][yr] and base[y] != base[z]:
            break
    years = [2022, 2023, 2024]
    st = ("Price index by product (2020 = 100) for the Calder Valley market\n\n"
          + table(["Year", *names], [[str(years[j]), *(str(idx[nm][j]) for nm in names)] for j in range(3)])
          + "\n\nPrice per kilogram in 2020: " + "; ".join(f"{nm} ${base[nm]}" for nm in names) + ".")
    return Q(7, f"In {years[yr]}, the price per kilogram of {y} was what percent greater than the price per kilogram of {z}?",
             f"Actual price = 2020 price × index / 100. {y}: {base[y]} × {idx[y][yr]}/100 = ${dec(pY, 2)}. {z}: {base[z]} × {idx[z][yr]}/100 = ${dec(pZ, 2)}. "
             f"({dec(pY, 2)} - {dec(pZ, 2)}) / {dec(pZ, 2)} = {dec(ans, 1)} percent. Index numbers alone compare each product only with its own 2020 price.",
             answer=ans, wrong=[F(idx[y][yr] - idx[z][yr]), (F(idx[y][yr], idx[z][yr]) - 1) * 100, (F(base[y], base[z]) - 1) * 100,
                                (F(idx[y][yr], idx[z][yr]) - 1) * 100 + (F(base[y], base[z]) - 1) * 100],
             show=lambda v: f"{dec(v, 1)}%" if terminates(v, 1) else f"{dec(v, 2)}%", stimulus=st, lo=Fraction(1, 10),
             check="exact fractions from the table",
             steps=[f"{y} price ${dec(pY, 2)}.", f"{z} price ${dec(pZ, 2)}.", f"Percent greater {dec(ans, 1)}%."])


SHOPS = ["Arden", "Brisco", "Calloway", "Dunmore", "Elstree", "Fenwick", "Garrow"]


def di_margin_ms(rng: R) -> Q:
    """Trap: dividing profit by cost (markup) instead of by revenue (margin)."""
    while True:
        m = pick(rng, [20, 25, 30])
        names = sorted(rng.sample(SHOPS, 5))
        margins = [rng.randint(m - 12, m + 10) for _ in names]
        if m in margins:
            continue
        revs = [rng.randint(3, 12) * 100 for _ in names]
        costs = [R_ * (100 - mg) // 100 for R_, mg in zip(revs, margins, strict=True)]
        ok = [i for i in range(5) if F(revs[i] - costs[i], revs[i]) * 100 > m]
        trap = [i for i in range(5) if i not in ok and F(revs[i] - costs[i], costs[i]) * 100 > m]
        if 1 <= len(ok) <= 3 and trap:
            break
    st = "Revenue and cost by shop, in thousands of dollars\n\n" + table(["Shop", "Revenue", "Cost"], [[nm, str(r_), str(c_)] for nm, r_, c_ in zip(names, revs, costs, strict=True)])
    return Q(6, f"Profit is revenue minus cost. For which of the shops was profit greater than {m} percent of revenue? Indicate all such shops.",
             "Profit as a percent of revenue: " + "; ".join(f"{nm} ({r_} - {c_})/{r_} = {dec(F(r_ - c_, r_) * 100, 2)}%" for nm, r_, c_ in zip(names, revs, costs, strict=True))
             + f". Dividing profit by cost instead would wrongly add {', '.join(names[i] for i in trap)}.",
             kind="ms", options=list(names), correct=ok, stimulus=st, check="computed from the table",
             steps=["Profit = revenue - cost.", "Divide by revenue, not cost.", f"Above {m}%: {', '.join(names[i] for i in ok)}."])


# ================================================================ GRE-QR-11 coordinate geometry
PATH_TRIPLES = [(3, 4, 5), (4, 3, 5), (6, 8, 10), (8, 6, 10), (5, 12, 13), (12, 5, 13), (8, 15, 17), (15, 8, 17), (9, 12, 15), (12, 9, 15), (7, 24, 25), (24, 7, 25), (12, 16, 20), (16, 12, 20)]


def reflection_path(rng: R) -> Q:
    """Mistakes: straight line AB (does not touch the axis); go straight down from A; add the legs."""
    while True:
        dx, Y, H = pick(rng, PATH_TRIPLES)
        if Y < 3:
            continue
        y1 = rng.randint(1, Y - 1)
        y2 = Y - y1
        if y1 == y2:
            continue
        x1 = rng.randint(-6, 6)
        x2 = x1 + dx * pick(rng, [1, -1])
        opts = [str(H), rad(dx * dx + (y1 - y2) ** 2), plus_rad(y1, dx * dx + y2 * y2), str(dx + Y), rad(dx * dx + y1 * y1 + y2 * y2)]
        if len(set(opts)) == 5:
            break
    t = F(y1 * dx, Y)
    best = min(math.hypot(px / 100 - x1, y1) + math.hypot(px / 100 - x2, y2) for px in range(100 * (min(x1, x2) - 2), 100 * (max(x1, x2) + 2)))
    assert abs(best - H) < 1e-3, (best, H)
    return Q(6, f"In the xy-plane, A = ({x1}, {y1}) and B = ({x2}, {y2}). Point P lies on the x-axis. What is the least possible value of AP + PB?",
             f"Reflect A in the x-axis to A' = ({x1}, {-y1}). For any P on the axis, AP = A'P, so AP + PB is least when P lies on segment A'B. "
             f"A'B = √({dx}^2 + ({y1} + {y2})^2) = √{dx * dx + Y * Y} = {H}. (P is {num(t)} units horizontally from A.)",
             kind="text", options=opts, check="minimum by reflection, confirmed on a grid of points P",
             steps=[f"Reflect A: ({x1}, {-y1}).", f"Distance to B: √({dx}^2 + {Y}^2).", f"Least value {H}."])


def lines_triangle_area(rng: R) -> Q:
    """Mistakes: forget the half; use the y-axis triangle; use an intercept as the height."""
    while True:
        m1, m2 = rng.sample([-3, -2, -1, 1, 2, 3, F(1, 2), F(-1, 2)], 2)
        c1, c2 = rng.randint(-8, 8), rng.randint(-8, 8)
        if c1 == c2 or c1 == 0 or c2 == 0:
            continue
        e1, e2 = -F(c1) / m1, -F(c2) / m2
        x0 = F(c2 - c1) / (F(m1) - F(m2))
        y0 = m1 * x0 + c1
        area = abs(e1 - e2) * abs(y0) / 2
        if e1 != e2 and y0 != 0 and terminates(area, 1) and 3 <= area <= 120:
            break
    yaxis = abs(c1 - c2) * abs(x0) / 2

    def line(m: Fraction | int, c: int) -> str:
        ms = "x" if m == 1 else "-x" if m == -1 else f"{num(F(m))}x" if F(m).denominator == 1 else f"({num(F(m))})x"
        return f"y = {ms} {sg(c)}"
    return Q(6, f"In the xy-plane, what is the area of the triangle bounded by the x-axis and the lines {line(m1, c1)} and {line(m2, c2)}?",
             f"x-intercepts: {num(e1)} and {num(e2)}, so the base on the x-axis is {num(abs(e1 - e2))}. The lines meet where {line(m1, c1)[4:]} = {line(m2, c2)[4:]}, at x = {num(x0)}, y = {num(y0)}, "
             f"so the height is {num(abs(y0))}. Area = (1/2)({num(abs(e1 - e2))})({num(abs(y0))}) = {num(area)}.",
             answer=area, wrong=[area * 2, yaxis, abs(e1 - e2) * abs(F(c1)) / 2, abs(e1 - e2) * abs(F(c2)) / 2], lo=Fraction(1, 2),
             steps=[f"Base {num(abs(e1 - e2))}.", f"Vertex ({num(x0)}, {num(y0)}).", f"Area {num(area)}."])


def qc_lattice(rng: R) -> Q:
    """Trap: assuming the longer segment holds more points with integer coordinates."""
    def seg() -> tuple[tuple[int, int], tuple[int, int]]:
        x1, y1 = rng.randint(-8, 8), rng.randint(-8, 8)
        g = rng.randint(1, 8)
        while True:
            p, q = rng.randint(1, 6), rng.randint(-6, 6)
            if math.gcd(p, abs(q)) == 1 and q != 0:
                break
        return (x1, y1), (x1 + g * p, y1 + g * q)

    def count(s: tuple[tuple[int, int], tuple[int, int]]) -> int:
        (x1, y1), (x2, y2) = s
        n = 0
        for x in range(min(x1, x2), max(x1, x2) + 1):
            if (y2 - y1) * (x - x1) % (x2 - x1) == 0:
                n += 1
        return n
    while True:
        sa, sb = seg(), seg()
        A, B = count(sa), count(sb)
        la = math.dist(*sa)
        lb = math.dist(*sb)
        if (A - B) * (la - lb) < 0 or (A == B and rng.random() < 0.3):
            break
    def gcd_s(s: tuple[tuple[int, int], tuple[int, int]]) -> int:
        return math.gcd(abs(s[1][0] - s[0][0]), abs(s[1][1] - s[0][1]))
    for s, c in ((sa, A), (sb, B)):
        assert c == gcd_s(s) + 1
    def fmt(s: tuple[tuple[int, int], tuple[int, int]]) -> str:
        return f"({s[0][0]}, {s[0][1]}) to ({s[1][0]}, {s[1][1]})"
    return Q(6, f"A lattice point is a point whose coordinates are both integers.\n\nQuantity A: The number of lattice points on the line segment from {fmt(sa)}, including its endpoints\n"
             f"Quantity B: The number of lattice points on the line segment from {fmt(sb)}, including its endpoints",
             f"A segment with integer endpoints and horizontal and vertical changes h and v contains gcd(h, v) + 1 lattice points. "
             f"Segment A: changes {abs(sa[1][0] - sa[0][0])} and {abs(sa[1][1] - sa[0][1])}, gcd {gcd_s(sa)}, so {A} points. "
             f"Segment B: changes {abs(sb[1][0] - sb[0][0])} and {abs(sb[1][1] - sb[0][1])}, gcd {gcd_s(sb)}, so {B} points. Length does not decide it.",
             kind="qc", key=qc_key([(A, B)]), check="lattice points counted by brute force",
             steps=["Lattice points = gcd(h, v) + 1.", f"A: {A}.", f"B: {B}."])


# ================================================================ registry and build
REGISTRY = [
    ("gcd_lcm_pairs", "GRE-QR-01", "mc"),
    ("qc_odd_even_divisors", "GRE-QR-01", "qc"),
    ("square_divisors", "GRE-QR-01", "mc"),
    ("must_divide_ms", "GRE-QR-01", "ms"),
    ("two_sale_profit", "GRE-QR-02", "mc"),
    ("replace_mixture_ratio", "GRE-QR-02", "ne"),
    ("leave_percent", "GRE-QR-02", "ne"),
    ("price_revenue", "GRE-QR-02", "mc"),
    ("sum_product_power", "GRE-QR-03", "mc"),
    ("qc_abs_bounds", "GRE-QR-03", "qc"),
    ("positive_solutions", "GRE-QR-03", "ne"),
    ("exp_change_base", "GRE-QR-04", "mc"),
    ("trapezoid_perimeter", "GRE-QR-05", "ne"),
    ("incircle_area", "GRE-QR-05", "mc"),
    ("spheres_rise", "GRE-QR-05", "ne"),
    ("chords_ms", "GRE-QR-05", "ms"),
    ("dice_conditional", "GRE-QR-06", "mc"),
    ("tiles_ends", "GRE-QR-06", "ne"),
    ("qc_replacement", "GRE-QR-06", "qc"),
    ("contfrac_solve", "GRE-QR-07", "mc"),
    ("work_split", "GRE-QR-08", "ne"),
    ("delayed_meet", "GRE-QR-08", "mc"),
    ("needed_speed", "GRE-QR-08", "mc"),
    ("qc_powers_interval", "GRE-QR-09", "qc"),
    ("di_share_points", "GRE-QR-10", "mc"),
    ("di_index_compare", "GRE-QR-10", "mc"),
    ("di_margin_ms", "GRE-QR-10", "ms"),
    ("reflection_path", "GRE-QR-11", "mc"),
    ("lines_triangle_area", "GRE-QR-11", "ne"),
    ("qc_lattice", "GRE-QR-11", "qc"),
]
TEMPLATES = {name: globals()[name] for name, *_ in REGISTRY}
VARIANTS = 4


def build() -> Bank:
    """Four variants per template. Numeric-entry templates give two numeric-entry items and two
    five-option multiple-choice items, so numeric entry stays a minority format."""
    bank = Bank("gre", seed=2026_11_34, gen_tag="T")
    for name, skill, fmt in REGISTRY:
        group = f"{skill}:hard_{name}"
        if fmt == "ne":
            bank.run(skill, group, TEMPLATES[name], "ne", 2)
            bank.run(skill, group, TEMPLATES[name], "mc", VARIANTS - 2)
        else:
            bank.run(skill, group, TEMPLATES[name], fmt, VARIANTS)
    for it in bank.items:
        assert it["difficulty_initial"] in (6, 7), it["question_id"]
    return bank


if __name__ == "__main__":
    b = build()
    print(len(b.items))  # noqa: T201

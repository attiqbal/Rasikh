"""Parametric quantitative templates shared by the GRE and GMAT banks.

Each template draws its numbers from `rng` and returns a `Q` whose key is computed exactly
(Fractions), by brute force over the cases, or by checking every allowed case. A template's
stem keeps the same words across variants; only numbers change, so the engine's near-clone
signature (stem with digits masked) keeps two variants of one template off the same form.

REGISTRY rows: (template id, GRE skill, GRE format, GMAT skill or None). Formats: ne numeric
entry, mc multiple choice, qc quantitative comparison, ms multi-select. GMAT renders every
numeric template as five-option multiple choice and skips qc/ms (GRE-only formats).
"""
from __future__ import annotations

import itertools
import math
import random
from fractions import Fraction

from common import PRIMES, F, Q, dec, lcm, money, num, qc_key, terminates

R = random.Random


def sg(v: object) -> str:
    """'+ 3' or '- 3' for writing a signed term after another term."""
    v = F(v)  # type: ignore[arg-type]
    return f"+ {num(v)}" if v >= 0 else f"- {num(-v)}"


def par(v: object) -> str:
    """A number in brackets when negative, for substitution steps."""
    v = F(v)  # type: ignore[arg-type]
    return f"({num(v)})" if v < 0 else num(v)


def pick(rng: R, xs):  # type: ignore[no-untyped-def]
    return xs[rng.randrange(len(xs))]


def pct(v: Fraction) -> str:
    return f"{dec(v, 2)}%" if terminates(v, 2) else f"{num(v)}%"


# ---------------------------------------------------------------- arithmetic, number properties
def divisors_qc(rng: R) -> Q:
    p, q = rng.sample([2, 3, 5, 7], 2)
    a, b = rng.randint(1, 3), rng.randint(1, 3)
    n = p**a * q**b
    d = sum(1 for k in range(1, n + 1) if n % k == 0)
    assert d == (a + 1) * (b + 1)
    B = d + rng.choice([-1, 0, 1, 2])
    return Q(3, f"Compare the two quantities.\n\nQuantity A: The number of positive divisors of {n}\nQuantity B: {B}",
             f"{n} = {p}^{a} × {q}^{b}, so it has ({a}+1)({b}+1) = {d} positive divisors, compared with {B}.",
             kind="qc", key=qc_key([(d, B)]), steps=[f"{n} = {p}^{a} × {q}^{b}.", f"Divisors: ({a}+1)({b}+1) = {d}.", f"Compare {d} with {B}."])


def remainder_multiple(rng: R) -> Q:
    d = rng.randint(5, 11)
    r = rng.randint(2, d - 1)
    k = rng.randint(2, 6)
    while k * r < d:
        k += 1
    ans = (k * r) % d
    assert all((k * (r + d * m)) % d == ans for m in range(30))
    return Q(4, f"When the positive integer n is divided by {d}, the remainder is {r}. What is the remainder when {k}n is divided by {d}?",
             f"Write n = {d}q + {r}. Then {k}n = {d}({k}q) + {k * r}, and {k * r} leaves remainder {ans} when divided by {d}.",
             answer=ans, wrong=[k * r % (d + 1), r, (k + r) % d, (ans + 1) % d, (ans + d - 1) % d], lo=0, hi=d - 1,
             steps=[f"n = {d}q + {r}.", f"{k}n = {d}({k}q) + {k * r}.", f"{k * r} = {d} × {k * r // d} + {ans}."])


def lcm_three(rng: R) -> Q:
    while True:
        a, b, c = sorted(rng.sample(range(4, 19), 3))
        m = lcm(a, b, c)
        if m <= 720 and m not in (a * b * c, c):
            break
    return Q(3, f"What is the least positive integer that is divisible by each of {a}, {b} and {c}?",
             f"Take the highest power of each prime in {a}, {b} and {c}: the least common multiple is {m}.",
             answer=m, wrong=[a * b * c, m * 2, m // 2 if m % 2 == 0 else m + c, lcm(a, b), b * c],
             steps=[f"Factor {a}, {b} and {c} into primes.", "Keep the highest power of each prime.", f"Multiply: {m}."])


def units_digit(rng: R) -> Q:
    a = pick(rng, [2, 3, 7, 8, 13, 17])
    k = rng.randint(21, 99)
    ans = pow(a, k, 10)
    cycle = []
    x = a % 10
    while x not in cycle:
        cycle.append(x)
        x = x * a % 10
    return Q(4, f"What is the units digit of {a}^{k}?",
             f"The units digits of powers of {a} repeat in the cycle {', '.join(map(str, cycle))} (length {len(cycle)}). {k} leaves remainder {k % len(cycle)} on division by {len(cycle)}, so the units digit is {ans}.",
             answer=ans, wrong=[d for d in cycle if d != ans] + [a % 10, (ans + 5) % 10], lo=0, hi=9,
             steps=[f"Cycle of units digits: {cycle}.", f"{k} mod {len(cycle)} = {k % len(cycle)}.", f"Units digit {ans}."])


def multiples_between(rng: R) -> Q:
    k = rng.randint(3, 13)
    lo = rng.randint(10, 90)
    hi = lo + rng.randint(60, 400)
    ans = hi // k - (lo - 1) // k
    assert ans == sum(1 for x in range(lo, hi + 1) if x % k == 0)
    return Q(3, f"How many integers between {lo} and {hi}, inclusive, are multiples of {k}?",
             f"Multiples of {k} up to {hi}: {hi // k}. Up to {lo - 1}: {(lo - 1) // k}. The difference is {ans}.",
             answer=ans, wrong=[ans + 1, ans - 1, (hi - lo) // k, ans + 2],
             steps=[f"floor({hi}/{k}) = {hi // k}.", f"floor({lo - 1}/{k}) = {(lo - 1) // k}.", f"{hi // k} - {(lo - 1) // k} = {ans}."])


def prime_factor_sum(rng: R) -> Q:
    while True:
        ps = sorted(rng.sample(PRIMES[:8], 3))
        es = [rng.randint(1, 3) for _ in ps]
        n = math.prod(p**e for p, e in zip(ps, es, strict=True))
        if 100 <= n <= 6000:
            break
    ans = sum(ps)
    return Q(2, f"What is the sum of the distinct prime factors of {n}?",
             f"{n} = " + " × ".join(f"{p}^{e}" if e > 1 else str(p) for p, e in zip(ps, es, strict=True)) + f". The distinct primes add to {ans}.",
             answer=ans, wrong=[sum(p * e for p, e in zip(ps, es, strict=True)), ans + 2, sum(es), ps[-1]],
             steps=[f"Factor {n}.", f"Distinct primes: {ps}.", f"Sum {ans}."])


def consecutive_sum(rng: R) -> Q:
    n = pick(rng, [5, 6, 7, 8, 9])
    a = rng.randint(4, 60)
    S = n * a + n * (n - 1) // 2
    ans = a + n - 1
    return Q(4, f"The sum of {n} consecutive integers is {S}. What is the greatest of these integers?",
             f"The integers are a, a+1, ..., a+{n - 1}, with sum {n}a + {n * (n - 1) // 2} = {S}, so a = {a} and the greatest is {ans}.",
             answer=ans, wrong=[a, ans + 1, S // n, ans - 1],
             steps=[f"{n}a + {n * (n - 1) // 2} = {S}.", f"a = {a}.", f"Greatest = a + {n - 1} = {ans}."])


def or_not_both(rng: R) -> Q:
    a, b = pick(rng, [(4, 6), (6, 9), (6, 10), (4, 10), (6, 8), (9, 12), (8, 12)])
    N = rng.randint(8, 30) * 10 + 1
    xs = range(1, N)
    ans = sum(1 for x in xs if (x % a == 0) != (x % b == 0))
    either = sum(1 for x in xs if x % a == 0 or x % b == 0)
    both = sum(1 for x in xs if x % a == 0 and x % b == 0)
    return Q(6, f"How many positive integers less than {N} are divisible by {a} or by {b}, but not by both?",
             f"Divisible by {a}: {(N - 1) // a}; by {b}: {(N - 1) // b}; by both (multiples of {lcm(a, b)}): {both}. Exactly one: {(N - 1) // a} + {(N - 1) // b} - 2 × {both} = {ans}.",
             answer=ans, wrong=[either, (N - 1) // a + (N - 1) // b, either - 2 * both + 1, (N - 1) // a + (N - 1) // b - (N - 1) // (a * b) * 2],
             steps=[f"Count multiples of {a} and of {b}.", f"Both means a multiple of lcm = {lcm(a, b)}: {both}.", f"Exactly one: {ans}."])


def remainder_square_qc(rng: R) -> Q:
    d = rng.randint(5, 12)
    r = rng.randint(2, d - 1)
    A = r * r % d
    assert all(((r + d * m) ** 2) % d == A for m in range(40))
    B = A + rng.choice([-1, 0, 1])
    return Q(5, f"When the positive integer x is divided by {d}, the remainder is {r}.\n\nQuantity A: The remainder when x^2 is divided by {d}\nQuantity B: {B}",
             f"x = {d}q + {r}, so x^2 = {d}(...) + {r * r}, and {r * r} leaves remainder {A} on division by {d}. Quantity A is always {A}.",
             kind="qc", key=qc_key([(A, B)]), check="checked for 40 values of x")


def legendre_two(rng: R) -> Q:
    k = rng.randint(10, 30)
    p = pick(rng, [2, 3, 5])
    ans = 0
    pp = p
    while pp <= k:
        ans += k // pp
        pp *= p
    fact = math.factorial(k)
    assert fact % p**ans == 0 and fact % p ** (ans + 1) != 0
    return Q(6, f"What is the greatest integer m for which {p}^m is a factor of the product of the integers from 1 to {k}, inclusive?",
             f"Count factors of {p}: floor({k}/{p}) + floor({k}/{p}^2) + ... = {ans}.",
             answer=ans, wrong=[k // p, ans + 1, ans - 1, k // p + 1],
             steps=[f"Multiples of {p} up to {k}: {k // p}.", f"Add multiples of {p}^2, {p}^3, ...", f"Total {ans}."])


# ---------------------------------------------------------------- ratio, percent, rates
def successive_percent(rng: R) -> Q:
    while True:
        p = rng.choice(range(5, 55, 5))
        q = rng.choice(range(5, 55, 5))
        v = (100 + F(p)) * (100 - F(q)) / 100
        if terminates(v, 2) and v != 100:
            break
    return Q(3, f"A price is increased by {p} percent, and the new price is then decreased by {q} percent. The final price is what percent of the original price?",
             f"Multiply the factors: {dec(1 + F(p, 100), 2)} × {dec(1 - F(q, 100), 2)} = {dec(v / 100, 4)}, so the final price is {dec(v)} percent of the original.",
             answer=v, wrong=[100 + p - q, 100 - q, 100 + p, v + 1], show=lambda x: dec(x, 2),
             steps=[f"Increase: × {dec(1 + F(p, 100), 2)}.", f"Decrease: × {dec(1 - F(q, 100), 2)}.", f"Product {dec(v / 100, 4)} = {dec(v)}%."])


def reverse_percent(rng: R) -> Q:
    while True:
        p = pick(rng, [4, 5, 8, 10, 12, 15, 20, 25, 40])
        base = rng.randint(20, 300) * 25
        if base * (100 + p) % 100 == 0:
            break
    new = base * (100 + p) // 100
    return Q(4, f"After an increase of {p} percent, the population of a town was {new:,}. What was the population before the increase?",
             f"{new:,} = {dec(1 + F(p, 100), 2)} × original, so the original is {new:,} / {dec(1 + F(p, 100), 2)} = {base:,}.",
             answer=base, wrong=[new - new * p // 100, new * (100 - p) // 100, base - 25, base + 50],
             steps=[f"New = {dec(1 + F(p, 100), 2)} × old.", f"Old = {new} / {dec(1 + F(p, 100), 2)}.", f"= {base}."])


def ratio_split(rng: R) -> Q:
    a, b, c = sorted(rng.sample(range(1, 10), 3))
    t = rng.randint(4, 40) * 5
    T = (a + b + c) * t
    ans = c * t
    return Q(2, f"A sum of ${T:,} is divided among three people in the ratio {a}:{b}:{c}. How many dollars does the person with the largest share receive?",
             f"The ratio has {a + b + c} parts, each worth {T} / {a + b + c} = {t}. The largest share is {c} × {t} = {ans}.",
             answer=ans, wrong=[a * t, b * t, T // 3, T * c // (a + b + c + 1)],
             steps=[f"Parts: {a}+{b}+{c} = {a + b + c}.", f"One part = {t}.", f"Largest = {c} × {t} = {ans}."])


def combined_ratio(rng: R) -> Q:
    while True:
        a1, b1, b2, c2 = (rng.randint(2, 9) for _ in range(4))
        ac = F(a1 * b2, b1 * c2)
        if math.gcd(a1, b1) == 1 and math.gcd(b2, c2) == 1 and b1 != b2 and ac.denominator > 1:
            break

    def r(x: Fraction) -> str:
        return f"{x.numerator}:{x.denominator}"
    vals: list[Fraction] = []
    for v in [ac, F(a1, c2), 1 / ac, F(a1 * c2, b1 * b2), F(a1 + b2, b1 + c2), F(a1, b1) + F(b2, c2), ac * 2, ac / 2]:
        if v not in vals and v != 1:
            vals.append(v)
    return Q(5, f"The ratio of a to b is {a1}:{b1}, and the ratio of b to c is {b2}:{c2}. What is the ratio of a to c?",
             f"a/c = (a/b)(b/c) = ({a1}/{b1})({b2}/{c2}) = {num(ac)}, so a:c = {r(ac)}.",
             kind="text", options=[r(v) for v in vals[:5]], steps=[f"a/b = {a1}/{b1}, b/c = {b2}/{c2}.", "Multiply.", f"a:c = {r(ac)}."])


def percent_of_percent(rng: R) -> Q:
    while True:
        p, q = rng.choice(range(10, 160, 5)), rng.choice(range(10, 160, 5))
        v = F(p * q, 100)
        if terminates(v, 2) and p != q:
            break
    return Q(4, f"If x is {p} percent of y, and y is {q} percent of z, then x is what percent of z?",
             f"x = {dec(F(p, 100), 2)}y and y = {dec(F(q, 100), 2)}z, so x = {dec(v / 100, 4)}z: {dec(v)} percent.",
             answer=v, wrong=[p + q, F(p, q) * 100 if terminates(F(p, q) * 100, 2) else p * q, abs(p - q), v * 10], show=lambda x: dec(x, 2),
             steps=["x = (p/100)y.", "y = (q/100)z.", f"x = {dec(v / 100, 4)}z."])


def updown_qc(rng: R) -> Q:
    P = rng.randint(4, 40) * 10
    p = pick(rng, [10, 20, 25, 30, 40, 50])
    final = F(P) * (100 + p) * (100 - p) / 10000
    B = pick(rng, [P, final, final])
    order = pick(rng, ["increased", "decreased"])
    other = "decreased" if order == "increased" else "increased"
    return Q(3, f"A jacket priced at ${P} has its price {order} by {p} percent, and the resulting price is then {other} by {p} percent.\n\nQuantity A: The final price, in dollars\nQuantity B: {num(B) if F(B).denominator == 1 else dec(B, 4)}",
             f"Either way the factors multiply to {dec(1 + F(p, 100), 2)} × {dec(1 - F(p, 100), 2)} = {dec(final / P, 4)}, so the final price is {dec(final, 4)} dollars.",
             kind="qc", key=qc_key([(final, B)]))


def ratio_change(rng: R) -> Q:
    while True:
        a, b = rng.randint(2, 7), rng.randint(2, 9)
        t = rng.randint(3, 12)
        k = rng.randint(2, 20)
        if math.gcd(a, b) != 1 or a == b:
            continue
        new = F(a * t + k, b * t)
        if new.numerator < 20 and new.denominator < 20 and new != F(a, b):
            break
    girls = b * t
    c, d = new.numerator, new.denominator
    # Check: unique t solves (a t + k)/(b t) = c/d.
    sols = [s for s in range(1, 200) if F(a * s + k, b * s) == new]
    assert sols == [t]
    return Q(6, f"In a club, the ratio of boys to girls is {a}:{b}. After {k} more boys join and no one leaves, the ratio of boys to girls is {c}:{d}. How many girls are in the club?",
             f"Let the club have {a}t boys and {b}t girls. Then ({a}t + {k})/({b}t) = {c}/{d}, so t = {t} and there are {girls} girls.",
             answer=girls, wrong=[a * t, a * t + k, girls + k, t * (a + b)],
             steps=[f"Boys {a}t, girls {b}t.", f"{d}({a}t + {k}) = {c}({b}t).", f"t = {t}; girls = {girls}."])


def unit_rate(rng: R) -> Q:
    while True:
        n, m = rng.randint(3, 12), pick(rng, [4, 5, 6, 8, 9, 10, 12, 15, 20])
        h = pick(rng, [1, 2, 3])
        tot = F(n, m) * 3600 * h
        if tot.denominator == 1 and math.gcd(n, m) == 1:
            break
    return Q(3, f"A machine fills {n} bottles every {m} seconds. At this rate, how many bottles does it fill in {h} hour{'s' if h > 1 else ''}?",
             f"{h} hour{'s' if h > 1 else ''} = {3600 * h} seconds, which is {3600 * h // m} groups of {m} seconds, so {n} × {3600 * h // m} = {num(tot)} bottles.",
             answer=tot, wrong=[F(n, m) * 60 * h, n * m * 60 * h, tot / 2, tot + n * 60],
             steps=[f"{h} h = {3600 * h} s.", f"{3600 * h} / {m} = {3600 * h // m}.", f"x {n} = {num(tot)}."])


def markup_discount(rng: R) -> Q:
    while True:
        cost = rng.randint(4, 40) * 10
        m = pick(rng, [20, 25, 40, 50, 60, 80])
        d = pick(rng, [10, 20, 25, 30])
        sell = F(cost) * (100 + m) / 100 * (100 - d) / 100
        profit = sell - cost
        if profit > 0 and profit.denominator == 1:
            break
    return Q(6, f"A store prices an item at {m} percent above its cost. During a sale the item is sold at {d} percent off that price, and the store's profit on the sale is ${num(profit)}. What was the cost of the item, in dollars?",
             f"The sale price is {dec(1 + F(m, 100), 2)} × {dec(1 - F(d, 100), 2)} = {dec(sell / cost, 4)} times the cost, so profit = {dec(sell / cost - 1, 4)} × cost = {num(profit)}, and cost = {cost}.",
             answer=cost, wrong=[profit * 100 / (m - d) if (profit * 100 / (m - d)).denominator == 1 else cost + 10, sell, cost * 2, cost + num_int(profit)],
             steps=[f"Sale price = {dec(sell / cost, 4)} × cost.", f"Profit = {dec(sell / cost - 1, 4)} × cost.", f"Cost = {num(profit)} / {dec(sell / cost - 1, 4)} = {cost}."])


def num_int(v: Fraction) -> int:
    return int(v)


# ---------------------------------------------------------------- equations, inequalities
def linear_solve(rng: R) -> Q:
    while True:
        a, c = rng.randint(2, 12), rng.randint(1, 11)
        if a <= c:
            continue
        x = F(rng.randint(-12, 12), pick(rng, [1, 1, 1, 2, 3]))
        b = rng.randint(1, 30)
        d = (a - c) * x - b
        if d.denominator == 1 and d != 0:
            break
    sign = "+" if d > 0 else "-"
    return Q(2, f"If {a}x - {b} = {c}x {sign} {abs(num_int(d))}, what is the value of x?",
             f"Collect terms: {a - c}x = {b} {sign} {abs(num_int(d))} = {num(d + b)}, so x = {num(x)}.",
             answer=x, wrong=[-x, x + 1, F(num_int(d) - b, a - c), F(b + num_int(d), a + c)],
             steps=[f"{a}x - {c}x = {b} {sign} {abs(num_int(d))}.", f"{a - c}x = {num(d + b)}.", f"x = {num(x)}."])


def abs_count(rng: R) -> Q:
    a = rng.randint(-9, 15)
    b = F(rng.randint(3, 20), pick(rng, [1, 2]))
    ans = sum(1 for x in range(-200, 200) if abs(x - a) < b)
    return Q(4, f"How many integers x satisfy |x - {a}| < {num(b)}?" if a >= 0 else f"How many integers x satisfy |x + {-a}| < {num(b)}?",
             f"The inequality means {num(a - b)} < x < {num(a + b)}. Counting the integers in that open interval gives {ans}.",
             answer=ans, wrong=[ans + 1, ans + 2, ans - 1, 2 * num_int(b)],
             steps=[f"{num(a - b)} < x < {num(a + b)}.", "List the integers strictly inside.", f"{ans} integers."])


def ineq_multiselect(rng: R) -> Q:
    while True:
        b = rng.choice([-4, -3, -2, 2, 3, 4, 5])
        c = pick(rng, [v for v in range(-8, 9) if v])
        lo, hi = sorted(rng.sample(range(-20, 25), 2))
        opts = sorted(rng.sample(range(-8, 10), 6))
        ok = [i for i, x in enumerate(opts) if lo < b * x + c <= hi]
        if 1 <= len(ok) <= 4:
            break
    cs = f"+ {c}" if c >= 0 else f"- {-c}"
    return Q(5 if b < 0 else 4, f"Which of the following values of x satisfy {lo} < {b}x {cs} <= {hi}? Indicate all such values.",
             f"Check each value in {b}x {cs}: " + "; ".join(f"x = {x} gives {b * x + c}" for x in opts) + f". Only values giving more than {lo} and at most {hi} work."
             + (" Dividing by a negative number reverses the inequality signs." if b < 0 else ""),
             kind="ms", options=[str(x) for x in opts], correct=ok)


def system_sum(rng: R) -> Q:
    while True:
        a, b = rng.sample(range(1, 9), 2)
        x, y = rng.randint(-6, 12), rng.randint(-6, 12)
        if x != y:
            break
    p, q = a * x + b * y, b * x + a * y
    return Q(4, f"If {a}x + {b}y = {p} and {b}x + {a}y = {q}, what is the value of x + y?",
             f"Add the equations: {a + b}x + {a + b}y = {p + q}, so x + y = {p + q} / {a + b} = {x + y}.",
             answer=x + y, wrong=[x - y, x, y, p + q],
             steps=["Add the two equations.", f"{a + b}(x + y) = {p + q}.", f"x + y = {x + y}."])


def square_root_qc(rng: R) -> Q:
    k = rng.randint(2, 12)
    B = pick(rng, [0, k - 1, -k, k, -k - 1, k + 1, 1 - k])
    return Q(3, f"x^2 = {k * k}\n\nQuantity A: x\nQuantity B: {B}",
             f"x can be {k} or -{k}. Compare both with {B}.",
             kind="qc", key=qc_key([(k, B), (-k, B)]))


def abs_sum_solutions(rng: R) -> Q:
    while True:
        a, b, c = rng.randint(2, 6), rng.randint(1, 20), rng.randint(1, 15)
        if b % a and (2 * b) % a == 0 or rng.random() < 0.3:
            break
    sols = {F(b + c, a), F(b - c, a)}
    ans = sum(sols)
    return Q(5, f"What is the sum of all values of x that satisfy |{a}x - {b}| = {c}?",
             f"{a}x - {b} = {c} gives x = {num(F(b + c, a))}; {a}x - {b} = -{c} gives x = {num(F(b - c, a))}. Their sum is {num(ans)}.",
             answer=ans, wrong=[F(b + c, a), F(b - c, a), F(2 * c, a), F(b, a)],
             steps=["Two cases: inside = c or inside = -c.", f"x = {num(F(b + c, a))} or {num(F(b - c, a))}.", f"Sum {num(ans)}."])


def greatest_integer_neg(rng: R) -> Q:
    a = rng.randint(2, 7)
    c = rng.randint(-10, 30)
    d = rng.randint(-30, 10)
    bound = F(c - d, a)  # x < bound
    ans = math.ceil(bound) - 1
    assert c - a * ans > d and not c - a * (ans + 1) > d
    return Q(5, f"What is the greatest integer x for which {c} - {a}x > {d}?",
             f"{c} - {a}x > {d} means {a}x < {c - d}, so x < {num(bound)}. The greatest integer less than {num(bound)} is {ans}.",
             answer=ans, wrong=[ans + 1, -ans, math.floor(bound) if bound.denominator != 1 else ans + 2, ans - 1],
             steps=[f"-{a}x > {d - c}.", f"Divide by -{a} and flip: x < {num(bound)}.", f"Greatest integer: {ans}."])


def roots_square_sum(rng: R) -> Q:
    r, s = rng.randint(-7, 9), rng.randint(1, 9)
    S, P = r + s, r * s
    ans = S * S - 2 * P
    assert ans == r * r + s * s
    ps = f"+ {P}" if P >= 0 else f"- {-P}"
    Ss = f"- {S}x" if S >= 0 else f"+ {-S}x"
    return Q(6, f"If r and s are the two roots of x^2 {Ss} {ps} = 0, what is the value of r^2 + s^2?",
             f"r + s = {S} and rs = {P}, so r^2 + s^2 = (r + s)^2 - 2rs = {S * S} - {par(2 * P)} = {ans}.",
             answer=ans, wrong=[S * S, S * S + 2 * P, S * S - P, abs(S)],
             steps=[f"r + s = {S}, rs = {P}.", "r^2 + s^2 = (r + s)^2 - 2rs.", f"= {ans}."])


def diff_squares(rng: R) -> Q:
    x, y = rng.randint(3, 30), rng.randint(1, 20)
    if x == y:
        x += 1
    A, B = x * x - y * y, x + y
    return Q(3, f"If x^2 - y^2 = {A} and x + y = {B}, what is the value of x - y?",
             f"x^2 - y^2 = (x + y)(x - y), so x - y = {A} / {B} = {x - y}.",
             answer=x - y, wrong=[A - B, A // 2 if A % 2 == 0 else A + 1, x + y, -(x - y)],
             steps=["Factor the difference of squares.", f"{B}(x - y) = {A}.", f"x - y = {x - y}."])


# ---------------------------------------------------------------- exponents and functions
def exp_combine(rng: R) -> Q:
    p = pick(rng, [2, 3])
    a, b, c = rng.randint(1, 9), rng.randint(1, 6), rng.randint(1, 4)
    n = a + 2 * b + 3 * c
    return Q(3, f"If {p}^{a} × {p * p}^{b} × {p**3}^{c} = {p}^n, what is the value of n?",
             f"Write every factor as a power of {p}: {p}^{a} × {p}^{2 * b} × {p}^{3 * c} = {p}^{n}.",
             answer=n, wrong=[a + b + c, a * b * c, a + 2 * b + c, n + 1],
             steps=[f"{p * p}^{b} = {p}^{2 * b}; {p**3}^{c} = {p}^{3 * c}.", "Add exponents.", f"n = {n}."])


def func_eval(rng: R) -> Q:
    a, b, c, k = rng.randint(2, 6), rng.randint(1, 9), pick(rng, [v for v in range(-9, 10) if v]), rng.randint(2, 5)
    val = a * k * k + b * k + c
    cs = f"+ {c}" if c >= 0 else f"- {-c}"
    return Q(2, f"If f(x) = {a}x^2 - {b}x {cs} for all x, what is the value of f(-{k})?",
             f"f(-{k}) = {a}({k * k}) - {b}(-{k}) {cs} = {a * k * k} + {b * k} {cs} = {val}.",
             answer=val, wrong=[a * k * k - b * k + c, -a * k * k + b * k + c, a * k * k + c, val - 2 * c if c else val + 1],
             steps=[f"Square: (-{k})^2 = {k * k}.", f"-{b}(-{k}) = +{b * k}.", f"Total {val}."])


def composite(rng: R) -> Q:
    a, b, c, k = rng.randint(2, 6), rng.randint(-9, 9), rng.randint(1, 12), rng.randint(2, 6)
    g = k * k - c
    ans = a * g + b
    alt = (a * k + b) ** 2 - c
    bs = f"+ {b}" if b >= 0 else f"- {-b}"
    return Q(3, f"If f(x) = {a}x {bs} and g(x) = x^2 - {c}, what is the value of f(g({k}))?",
             f"g({k}) = {k * k} - {c} = {g}, and f({g}) = {a}({g}) {bs} = {ans}.",
             answer=ans, wrong=[alt, g, a * k + b, ans + c],
             steps=[f"g({k}) = {g}.", f"f({g}) = {a} × {g} {bs}.", f"= {ans}."])


def exp_equation(rng: R) -> Q:
    p = pick(rng, [2, 3])
    x, m = rng.randint(1, 5), rng.randint(1, 3)
    N = p ** (x + m) - p**x
    assert [t for t in range(0, 20) if p ** (t + m) - p**t == N] == [x]
    return Q(6, f"If {p}^(x + {m}) - {p}^x = {N}, what is the value of x?",
             f"Factor: {p}^x({p}^{m} - 1) = {p}^x x {p**m - 1} = {N}, so {p}^x = {p**x} and x = {x}.",
             answer=x, wrong=[x + m, x - 1, m, x + 1],
             steps=[f"{p}^x({p**m} - 1) = {N}.", f"{p}^x = {N // (p**m - 1)}.", f"x = {x}."])


def power_qc(rng: R) -> Q:
    a = rng.randint(2, 5)
    m, n = rng.randint(1, 4), rng.randint(1, 4)
    A, B = F(a) ** (m * n), F(a) ** (m + n)
    return Q(3, f"Quantity A: ({a}^{m})^{n}\nQuantity B: {a}^{m} × {a}^{n}",
             f"Quantity A is {a}^{m * n} and Quantity B is {a}^{m + n}. With base {a} > 1, compare the exponents {m * n} and {m + n}.",
             kind="qc", key=qc_key([(A, B)]))


def frac_exponent(rng: R) -> Q:
    base, q = pick(rng, [(8, 3), (27, 3), (16, 4), (32, 5), (81, 4), (64, 3), (125, 3), (64, 6), (243, 5)])
    p = rng.choice([x for x in range(1, 5) if math.gcd(x, q) == 1])
    root = round(base ** (1 / q))
    assert root**q == base
    ans = F(1, root**p)
    return Q(5, f"What is the value of {base}^(-{p}/{q})?",
             f"{base}^(1/{q}) = {root}, so {base}^({p}/{q}) = {root}^{p} = {root**p}, and the negative exponent gives 1/{root**p}.",
             answer=ans, wrong=[F(root**p), -F(root**p), F(1, root * p), F(-1, root**p)],
             steps=[f"{q}th root of {base} = {root}.", f"Raise to {p}: {root**p}.", f"Reciprocal: 1/{root**p}."])


def linear_function(rng: R) -> Q:
    while True:
        m = F(rng.randint(-6, 6), pick(rng, [1, 1, 2, 3]))
        b = rng.randint(-10, 10)
        p, r, u = rng.sample(range(-6, 10), 3)
        vals = [m * t + b for t in (p, r, u)]
        if m != 0 and all(v.denominator == 1 for v in vals):
            break
    q, s, ans = vals
    return Q(4, f"The function f is linear, f({p}) = {num(q)} and f({r}) = {num(s)}. What is the value of f({u})?",
             f"Slope = ({num(s)} - {par(q)}) / ({r} - {par(p)}) = {num(m)}. Then f({u}) = f({p}) + ({num(m)})({u} - {par(p)}) = {num(ans)}.",
             answer=ans, wrong=[ans + m, ans - m, m * u, q + s],
             steps=[f"Slope {num(m)}.", f"f({u}) = {num(q)} + {num(m)} × ({u - p}).", f"= {num(ans)}."])


def sub_exponent(rng: R) -> Q:
    b = pick(rng, [2, 3, 5])
    j = rng.randint(1, 3)
    c = b ** (2 * j)
    opts = [f"{c}m^2", f"{b**j}m^2", f"{c}m", f"m^2 + {c}", f"{c}m^{2 + 2 * j}"]
    return Q(6, f"If {b}^k = m, which of the following is equal to {b * b}^(k + {j})?",
             f"{b * b}^(k + {j}) = {b}^(2k + {2 * j}) = ({b}^k)^2 × {b}^{2 * j} = {c}m^2.",
             kind="text", options=opts,
             steps=[f"{b * b} = {b}^2.", f"{b}^(2k + {2 * j}) = ({b}^k)^2 × {b}^{2 * j}.", f"= {c}m^2."])


# ---------------------------------------------------------------- geometry
TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41)]


def pythagoras(rng: R) -> Q:
    a, b, c = pick(rng, TRIPLES)
    k = rng.randint(1, 4)
    a, b, c = a * k, b * k, c * k
    return Q(2, f"The legs of a right triangle have lengths {a} and {b}. What is the length of the hypotenuse?",
             f"c^2 = {a}^2 + {b}^2 = {a * a + b * b}, so c = {c}.",
             answer=c, wrong=[a + b, c + 1, b + 1, c - 1],
             steps=[f"{a}^2 + {b}^2 = {a * a + b * b}.", f"sqrt = {c}."])


def pi_show(v: Fraction) -> str:
    v = F(v)
    return f"{num(v)}π" if v != 1 else "π"


def circle_area(rng: R) -> Q:
    C = rng.randint(3, 15) * 2
    r = C // 2
    return Q(3, f"A circle has a circumference of {C}π. What is the area of the circle?",
             f"Circumference 2πr = {C}π gives r = {r}, so the area is πr^2 = {r * r}π.",
             answer=r * r, wrong=[C * C, C, r * r * 2, F(C * C, 4) * 2], show=pi_show,
             steps=[f"2πr = {C}π, r = {r}.", f"Area = {r * r}π."])


def sector_area(rng: R) -> Q:
    while True:
        r = rng.randint(2, 12)
        th = pick(rng, [30, 40, 45, 60, 72, 90, 120, 135, 150])
        A = F(th, 360) * r * r
        if A.denominator == 1:
            break
    arc = F(th, 360) * 2 * r
    return Q(4, f"A sector of a circle of radius {r} has a central angle of {th} degrees. What is the area of the sector?",
             f"The sector is {num(F(th, 360))} of the circle, whose area is {r * r}π, so its area is {num(A)}π.",
             answer=A, wrong=[arc, r * r, A * 2, F(th, 180) * r], show=pi_show,
             steps=[f"Fraction of circle: {th}/360 = {num(F(th, 360))}.", f"x {r * r}π = {num(A)}π."])


def triangle_ratio(rng: R) -> Q:
    while True:
        a, b, c = sorted(rng.sample(range(1, 12), 3))
        if 180 % (a + b + c) == 0:
            break
    u = 180 // (a + b + c)
    return Q(3, f"The measures of the three angles of a triangle are in the ratio {a}:{b}:{c}. What is the measure, in degrees, of the largest angle?",
             f"The angles are {a}u, {b}u and {c}u with {a + b + c}u = 180, so u = {u} and the largest angle is {c * u} degrees.",
             answer=c * u, wrong=[a * u, b * u, 180 // 3, c * u + u],
             steps=[f"{a + b + c}u = 180.", f"u = {u}.", f"Largest {c * u}."])


def rectangle_perimeter(rng: R) -> Q:
    w, k = rng.randint(2, 15), rng.randint(2, 5)
    A = k * w * w
    P = 2 * (w + k * w)
    return Q(4, f"A rectangle has an area of {A}, and its length is {k} times its width. What is the perimeter of the rectangle?",
             f"{k}w x w = {A} gives w^2 = {w * w}, so w = {w}, length = {k * w}, and perimeter = 2({w} + {k * w}) = {P}.",
             answer=P, wrong=[w + k * w, A // 2, 4 * w, P + 2 * w],
             steps=[f"{k}w^2 = {A}.", f"w = {w}.", f"P = {P}."])


def polygon_angle(rng: R) -> Q:
    n = pick(rng, [5, 6, 8, 9, 10, 12, 15, 18, 20, 24, 36])
    ans = F((n - 2) * 180, n)
    return Q(3, f"What is the measure, in degrees, of each interior angle of a regular polygon with {n} sides?",
             f"The interior angles add to ({n} - 2) × 180 = {(n - 2) * 180}, and each of the {n} equal angles is {num(ans)} degrees.",
             answer=ans, wrong=[F(360, n), (n - 2) * 180, 180 - ans + F(360, n), ans + 10],
             steps=[f"Sum ({n}-2) × 180 = {(n - 2) * 180}.", f"/ {n} = {num(ans)}."])


def cylinder_volume(rng: R) -> Q:
    r, h = rng.randint(2, 9), rng.randint(2, 12)
    return Q(3, f"A right circular cylinder has a base radius of {r} and a height of {h}. What is the volume of the cylinder?",
             f"V = πr^2h = π × {r * r} × {h} = {r * r * h}π.",
             answer=r * r * h, wrong=[2 * r * h, r * h * h, 2 * r * r * h, r * r * h + 2 * r * h], show=pi_show,
             steps=[f"r^2 = {r * r}.", f"V = {r * r * h}π."])


def cube_surface(rng: R) -> Q:
    s = rng.randint(2, 12)
    return Q(4, f"A cube has a volume of {s**3}. What is the total surface area of the cube?",
             f"The edge is the cube root of {s**3}, which is {s}. Six faces of area {s * s} give {6 * s * s}.",
             answer=6 * s * s, wrong=[s * s, 4 * s * s, 12 * s, s**3 // 6 if s**3 % 6 == 0 else 6 * s],
             steps=[f"Edge = {s}.", f"Surface = 6 × {s * s} = {6 * s * s}."])


def inscribed_square(rng: R) -> Q:
    r = rng.randint(2, 10)
    c = r * r
    opts = [f"{c}π - {2 * c}", f"{c}π - {c}", f"{c}π - {4 * c}", f"{2 * c}π - {2 * c}", f"{c}(π - 1)"]
    return Q(6, f"A square is inscribed in a circle of radius {r}. What is the area of the region inside the circle but outside the square?",
             f"The square's diagonal is the diameter, {2 * r}, so its area is ({2 * r})^2 / 2 = {2 * c}. The circle's area is {c}π. The region has area {c}π - {2 * c}.",
             kind="text", options=opts,
             steps=[f"Diagonal = {2 * r}.", f"Square area = {2 * c}.", f"{c}π - {2 * c}."])


def third_side_qc(rng: R) -> Q:
    a, b = sorted(rng.sample(range(3, 20), 2))
    B = pick(rng, [b - a, b - a - 1, a + b, a + b + 1, b, a, b - a + 1])
    cases = [F(x, 4) for x in range(4 * (b - a) + 1, 4 * (a + b))]
    return Q(5, f"Two sides of a triangle have lengths {a} and {b}. The third side has length x.\n\nQuantity A: x\nQuantity B: {B}",
             f"By the triangle inequality, {b - a} < x < {a + b}. Compare that range with {B}.",
             kind="qc", key=qc_key([(x, B) for x in cases]), check="sampled the allowed range of x")


def thirty_sixty_ninety(rng: R) -> Q:
    s = rng.randint(1, 8) * 2
    c = s * s // 2
    opts = [f"{c}√3", f"{s * s}√3", f"{c}", f"{s * s}", f"{c}√2"]
    return Q(5, f"In a 30-60-90 triangle, the shortest side has length {s}. What is the area of the triangle?",
             f"The legs are {s} and {s}√3, so the area is ({s} × {s}√3) / 2 = {c}√3.",
             kind="text", options=opts, steps=[f"Legs {s} and {s}√3.", f"Area = {c}√3."])


def radius_percent(rng: R) -> Q:
    p = pick(rng, [10, 20, 30, 40, 50, 60, 100])
    ans = (1 + F(p, 100)) ** 2 * 100 - 100
    return Q(6, f"The radius of circle A is {p} percent greater than the radius of circle B. The area of circle A is what percent greater than the area of circle B?",
             f"Area scales with the square of the radius: {dec(1 + F(p, 100), 2)}^2 = {dec((1 + F(p, 100)) ** 2, 4)}, so the area is {dec(ans)} percent greater.",
             answer=ans, wrong=[2 * p, p, ans + 100, p * p // 10], show=lambda x: dec(x, 2),
             steps=[f"Ratio of radii {dec(1 + F(p, 100), 2)}.", f"Ratio of areas {dec((1 + F(p, 100)) ** 2, 4)}.", f"{dec(ans)}% greater."])


# ---------------------------------------------------------------- statistics, counting, probability
def mean_added(rng: R) -> Q:
    n, m = rng.randint(4, 12), rng.randint(10, 60)
    m2 = m + pick(rng, [-3, -2, -1, 1, 2, 3, 4])
    ans = m2 * (n + 1) - n * m
    return Q(2, f"The average (arithmetic mean) of {n} numbers is {m}. When one more number is added to the list, the average becomes {m2}. What number was added?",
             f"The total was {n} × {m} = {n * m}. The new total is {n + 1} × {m2} = {m2 * (n + 1)}. The added number is {ans}.",
             answer=ans, wrong=[m2, m2 - m, m2 * n - n * m, ans + m2 - m],
             steps=[f"Old sum {n * m}.", f"New sum {m2 * (n + 1)}.", f"Difference {ans}."])


def median_even(rng: R) -> Q:
    while True:
        xs = [rng.randint(1, 60) for _ in range(8)]
        s = sorted(xs)
        med = F(s[3] + s[4], 2)
        mean = F(sum(xs), 8)
        if med != mean and len(set(xs)) == 8 and F(xs[3] + xs[4], 2) != med:
            break
    return Q(2, f"What is the median of the following list of numbers?\n\n{', '.join(map(str, xs))}",
             f"In order: {', '.join(map(str, s))}. The middle two are {s[3]} and {s[4]}, so the median is {num(med)}.",
             answer=med, wrong=[mean, F(xs[3] + xs[4], 2), s[3], s[4]], show=lambda x: dec(x, 2),
             steps=["Sort the list.", f"Middle two: {s[3]}, {s[4]}.", f"Median {num(med)}."])


def committee(rng: R) -> Q:
    n, k = rng.randint(6, 14), rng.randint(2, 5)
    ans = math.comb(n, k)
    return Q(3, f"A committee of {k} people is to be chosen from a group of {n} people. How many different committees are possible?",
             f"Order does not matter, so the count is {n}C{k} = {ans}.",
             answer=ans, wrong=[math.perm(n, k), n * k, math.comb(n, k - 1), ans * 2],
             steps=[f"{n}C{k} = {math.perm(n, k)} / {math.factorial(k)}.", f"= {ans}."])


def together(rng: R) -> Q:
    n = rng.randint(4, 8)
    ans = 2 * math.factorial(n - 1)
    assert ans == sum(1 for p in itertools.permutations(range(n)) if abs(p.index(0) - p.index(1)) == 1)
    return Q(5, f"In how many different orders can {n} people stand in a line if two particular people, Ana and Ben, must stand next to each other?",
             f"Treat Ana and Ben as one block: {n - 1} units can be ordered in {math.factorial(n - 1)} ways, and the pair can be ordered 2 ways, giving {ans}.",
             answer=ans, wrong=[math.factorial(n - 1), math.factorial(n), math.factorial(n) - ans, math.factorial(n - 2) * 2],
             steps=[f"Block: {n - 1} units, {math.factorial(n - 1)} orders.", "Inside the block: 2.", f"Total {ans}."], check="checked by listing every order")


def both_red(rng: R) -> Q:
    r, b = rng.randint(3, 9), rng.randint(2, 9)
    t = r + b
    ans = F(r, t) * F(r - 1, t - 1)
    return Q(5, f"A bag contains {r} red marbles and {b} blue marbles. Two marbles are drawn at random without replacement. What is the probability that both are red?",
             f"P = ({r}/{t}) × ({r - 1}/{t - 1}) = {num(ans)}.",
             answer=ans, wrong=[F(r, t) ** 2, F(r, t), F(r - 1, t), F(r * (r - 1), t * t)], lo=F(1, 1000), hi=F(99, 100),
             steps=[f"First red: {r}/{t}.", f"Second red: {r - 1}/{t - 1}.", f"Product {num(ans)}."])


def sd_qc(rng: R) -> Q:
    base = sorted(rng.sample(range(1, 30), 5))
    mode = pick(rng, ["shift", "scale", "spread"])
    if mode == "shift":
        k = rng.randint(3, 20)
        other = [x + k for x in base]
    elif mode == "scale":
        other = [2 * x for x in base]
    else:
        m = F(sum(base), 5)
        other = [m + (x - m) / 2 for x in base]
        other = [num(v) for v in other]  # type: ignore[misc]
        other = [F(v) for v in other]  # type: ignore[misc]
    def var(xs):  # type: ignore[no-untyped-def]
        xs = [F(x) for x in xs]
        mu = sum(xs) / len(xs)
        return sum((x - mu) ** 2 for x in xs) / len(xs)
    show = ", ".join(num(F(x)) for x in other)
    return Q(4, f"Set S: {', '.join(map(str, base))}\nSet T: {show}\n\nQuantity A: The standard deviation of the numbers in set S\nQuantity B: The standard deviation of the numbers in set T",
             {"shift": "Adding the same number to every value moves the set without changing its spread, so the standard deviations are equal.",
              "scale": "Doubling every value doubles every distance from the mean, so set T has twice the standard deviation.",
              "spread": "Every value of T is halfway between the corresponding value of S and the common mean, so T is less spread out."}[mode],
             kind="qc", key=qc_key([(var(base), var(other))]))


def weighted_mean(rng: R) -> Q:
    while True:
        n1, n2 = rng.randint(5, 30), rng.randint(5, 30)
        m1, m2 = rng.randint(50, 95), rng.randint(50, 95)
        v = F(n1 * m1 + n2 * m2, n1 + n2)
        if terminates(v, 1) and m1 != m2 and n1 != n2:
            break
    return Q(3, f"In a class, {n1} students have an average score of {m1}, and the other {n2} students have an average score of {m2}. What is the average score of all {n1 + n2} students?",
             f"Total = {n1} × {m1} + {n2} × {m2} = {n1 * m1 + n2 * m2}. Divide by {n1 + n2}: {dec(v, 1)}.",
             answer=v, wrong=[F(m1 + m2, 2), v + 1, v - 1, F(m1 * n2 + m2 * n1, n1 + n2)], show=lambda x: dec(x, 2) if terminates(x, 2) else num(x),
             steps=["Weight each average by its group size.", f"Sum {n1 * m1 + n2 * m2}.", f"/ {n1 + n2} = {dec(v, 1)}."])


def at_least_one(rng: R) -> Q:
    n = rng.randint(3, 7)
    ans = 1 - F(1, 2**n)
    return Q(4, f"A fair coin is tossed {n} times. What is the probability that at least one toss lands heads?",
             f"The only way to get no heads is all tails, with probability 1/{2**n}. So the answer is 1 - 1/{2**n} = {num(ans)}.",
             answer=ans, wrong=[F(1, 2), F(n, 2**n), F(1, 2**n), F(n, n + 1), 1 - F(1, 2 * n)], lo=F(1, 100), hi=F(99, 100),
             steps=[f"P(all tails) = 1/{2**n}.", f"Complement: {num(ans)}."])


def max_with_mean_median(rng: R) -> Q:
    while True:
        m, d = rng.randint(8, 16), rng.randint(4, 9)
        best = 5 * m - (1 + 2 + d + d + 1)
        if best > d + 1:
            break
    brute = max(xs[4] for xs in itertools.combinations(range(1, 5 * m), 5)
                if sum(xs) == 5 * m and xs[2] == d)
    assert brute == best
    return Q(6, f"A list of 5 different positive integers has an average (arithmetic mean) of {m} and a median of {d}. What is the greatest possible value of the largest integer in the list?",
             f"The sum is {5 * m}. To make the largest as big as possible, make the others as small as possible: 1, 2, {d}, {d + 1}. The largest is {5 * m} - {4 + 2 * d} = {best}.",
             answer=best, wrong=[5 * m - d, 5 * m - 3 * d, best + 1, 5 * m - (d + d + 1)],
             steps=[f"Sum = {5 * m}.", f"Smallest others: 1, 2, {d}, {d + 1}.", f"Largest = {best}."], check="checked against every list")


def codes(rng: R) -> Q:
    k = rng.randint(3, 5)
    ans = 9 * math.perm(9, k - 1)
    assert ans == sum(1 for p in itertools.permutations(range(10), k) if p[0] != 0)
    return Q(6, f"How many {k}-digit codes can be made from the digits 0 to 9 if no digit is repeated and the first digit cannot be 0?",
             f"First digit: 9 choices (not 0). The remaining {k - 1} places use the other 9 digits without repeats: {math.perm(9, k - 1)} ways. Total {ans}.",
             answer=ans, wrong=[math.perm(10, k), 9 * 10 ** (k - 1), math.perm(9, k), ans // 9 * 10],
             steps=["First digit 9 ways.", f"Then 9P{k - 1} = {math.perm(9, k - 1)}.", f"Total {ans}."], check="checked by listing every code")


# ---------------------------------------------------------------- fractions, decimals, estimation
def greatest_fraction(rng: R) -> Q:
    while True:
        fr = [F(rng.randint(1, 11), rng.randint(3, 13)) for _ in range(5)]
        fr = [f for f in fr if f < 1]
        if len(set(fr)) == 5 and sorted(fr)[-1] - sorted(fr)[-2] < F(1, 12):
            break
    best = max(fr)
    opts = [f"{x.numerator}/{x.denominator}" for x in [best] + [f for f in fr if f != best]]
    return Q(3, "Which of the following fractions is greatest?",
             f"Compare by cross-multiplying or as decimals: the greatest is {num(best)} (about {float(best):.3f}).",
             kind="text", options=opts, check="exact comparison")


def fraction_arith(rng: R) -> Q:
    while True:
        a, b, c, d = rng.randint(1, 7), rng.randint(2, 9), rng.randint(1, 7), rng.randint(2, 9)
        e, f = rng.randint(1, 9), rng.randint(2, 9)
        ans = (F(a, b) + F(c, d)) / F(e, f)
        if ans.denominator <= 30 and F(a, b).denominator == b and F(c, d).denominator == d and b != d:
            break
    return Q(3, f"What is the value of ({a}/{b} + {c}/{d}) / ({e}/{f})?",
             f"{a}/{b} + {c}/{d} = {num(F(a, b) + F(c, d))}. Dividing by {e}/{f} means multiplying by {f}/{e}: {num(ans)}.",
             answer=ans, wrong=[(F(a, b) + F(c, d)) * F(e, f), F(a + c, b + d) / F(e, f), ans * 2, F(a, b) + F(c, d) / F(e, f)],
             steps=[f"Sum {num(F(a, b) + F(c, d))}.", f"x {f}/{e}.", f"= {num(ans)}."])


def decimal_to_fraction(rng: R) -> Q:
    den = pick(rng, [8, 16, 20, 25, 40, 125])
    n = rng.randint(1, den - 1)
    v = F(n, den)
    if v.denominator in (1, 2, 4, 5):
        v = F(3, 8)
    opts = [num(v), num(F(v.numerator, v.denominator * 10)) if v.denominator < 100 else num(v + F(1, 100)), num(F(v.denominator, v.numerator)), num(v + F(1, v.denominator)), num(F(v.numerator + 1, v.denominator + 1))]
    seen: list[str] = []
    for o in opts:
        if o not in seen:
            seen.append(o)
    while len(seen) < 5:
        seen.append(num(v + F(len(seen), 1000)))
    return Q(1, f"Which of the following is equal to {dec(v, 4)}?",
             f"{dec(v, 4)} = {num(v * 10**4)}/10000 = {num(v)} in lowest terms.",
             kind="text", options=seen)


def estimate(rng: R) -> Q:
    while True:
        x = F(rng.randint(101, 999), 10)
        y = F(rng.randint(101, 999), 100)
        z = F(rng.randint(11, 99), 10)
        v = x * y / z
        mag = 10 ** (len(str(int(v))) - 1)
        lead = round(float(v) / mag)
        best = lead * mag
        cands = [best, best * 10, best * 100, F(best, 10), best * 2 if lead <= 4 else F(best, 2)]
        # The key must be clearly closest: every other option at least twice as far off.
        if len(set(cands)) == 5 and all(abs(c - v) > 2 * abs(best - v) for c in cands[1:]):
            break
    return Q(3, f"Which of the following is closest to ({dec(x, 2)} × {dec(y, 2)}) / {dec(z, 2)}?",
             f"Round each number: about {round(float(x))} × {round(float(y), 1)} / {round(float(z), 1)}, which is close to {num(best)}. (The exact value is {float(v):.2f}.)",
             answer=best, wrong=cands[1:], show=lambda t: f"{float(t):,.1f}".rstrip("0").rstrip(".") if F(t).denominator != 1 else f"{int(t):,}")


def fractions_between(rng: R) -> Q:
    while True:
        lo = F(rng.randint(1, 5), rng.randint(6, 9))
        hi = lo + F(rng.randint(1, 4), 10)
        fr = list({F(rng.randint(1, 11), rng.randint(2, 13)) for _ in range(8)})
        fr = [f for f in fr if f < 1][:6]
        ok = [i for i, f in enumerate(fr) if lo < f < hi]
        if len(fr) == 6 and 1 <= len(ok) <= 3 and hi < 1:
            break
    return Q(4, f"Which of the following fractions are greater than {num(lo)} and less than {num(hi)}? Indicate all such fractions.",
             f"{num(lo)} is about {float(lo):.3f} and {num(hi)} is about {float(hi):.3f}. " + "; ".join(f"{num(f)} = {float(f):.3f}" for f in fr) + ".",
             kind="ms", options=[f"{f.numerator}/{f.denominator}" for f in fr], correct=ok)


def repeating_digit(rng: R) -> Q:
    d = pick(rng, [7, 13, 27, 37, 41])
    a = rng.randint(1, d - 1)
    if math.gcd(a, d) != 1:
        a = 1
    k = rng.randint(20, 99)
    digits = []
    r = a % d
    for _ in range(k):
        r *= 10
        digits.append(r // d)
        r %= d
    ans = digits[-1]
    period = 1
    while pow(10, period, d) != 1:
        period += 1
    return Q(5, f"What is the {k}th digit to the right of the decimal point in the decimal form of {a}/{d}?",
             f"{a}/{d} repeats with period {period}: 0.{''.join(map(str, digits[:period]))}... Since {k} = {period} × {(k - 1) // period} + {(k - 1) % period + 1}, the digit is position {(k - 1) % period + 1} of the block: {ans}.",
             answer=ans, wrong=[digits[(k - 2) % len(digits)], digits[k % period] if period > 1 else (ans + 1) % 10, (ans + 3) % 10, digits[0]],
             steps=[f"Repeating block of length {period}.", f"{k} mod {period}.", f"Digit {ans}."], check="long division")


def frac_qc(rng: R) -> Q:
    while True:
        a, b, c, d = rng.randint(2, 30), rng.randint(3, 40), rng.randint(2, 30), rng.randint(3, 40)
        A, B = F(a, b), F(c, d)
        if A < 1 and B < 1 and abs(A - B) < F(1, 30) and (a, b) != (c, d) and math.gcd(a, b) == 1:
            break
    return Q(4, f"Quantity A: {a}/{b}\nQuantity B: {c}/{d}",
             f"Cross-multiply: {a} × {d} = {a * d} and {c} × {b} = {c * b}.",
             kind="qc", key=qc_key([(A, B)]))


def reciprocal_sum(rng: R) -> Q:
    while True:
        x, y = rng.randint(2, 30), rng.randint(2, 60)
        z = F(x * y, x + y)
        if z.denominator == 1 and x != y:
            break
    return Q(5, f"If 1/x + 1/y = 1/{num(z)} and x = {x}, what is the value of y?",
             f"1/y = 1/{num(z)} - 1/{x} = {num(F(1) / z - F(1, x))}, so y = {y}.",
             answer=y, wrong=[num_int(z) + x, abs(x - num_int(z)), x * num_int(z), y + 1],
             steps=[f"1/y = 1/{num(z)} - 1/{x}.", f"= 1/{y}."])


# ---------------------------------------------------------------- rates, work, word problems
def drt(rng: R) -> Q:
    while True:
        r, t = rng.randint(6, 24), pick(rng, [20, 30, 40, 45, 50, 75, 90, 100])
        d = F(r * t, 60)
        if terminates(d, 1):
            break
    return Q(2, f"A cyclist rides at a constant {r} miles per hour for {t} minutes. How many miles does the cyclist ride?",
             f"{t} minutes = {num(F(t, 60))} hour. Distance = {r} × {num(F(t, 60))} = {dec(d, 1)} miles.",
             answer=d, wrong=[r * t, F(r, t) * 60, d * 2, F(t, r)], show=lambda x: dec(x, 2) if terminates(x, 2) else num(x),
             steps=[f"Time {num(F(t, 60))} h.", f"d = rt = {dec(d, 1)}."])


def average_speed(rng: R) -> Q:
    while True:
        v1, v2 = rng.randint(30, 90), rng.randint(30, 90)
        s = F(2 * v1 * v2, v1 + v2)
        if s.denominator == 1 and v1 != v2:
            break
    return Q(5, f"A car travels from town P to town Q at {v1} kilometers per hour and returns along the same road at {v2} kilometers per hour. What is the average speed, in kilometers per hour, for the whole trip?",
             f"For a distance D each way, total time = D/{v1} + D/{v2}. Average speed = 2D / total time = 2 × {v1} × {v2} / ({v1} + {v2}) = {num(s)}.",
             answer=s, wrong=[F(v1 + v2, 2), s + 2, max(v1, v2) - 5, F(v1 * v2, v1 + v2)],
             steps=["Average speed = total distance / total time.", f"= 2({v1})({v2})/({v1 + v2}).", f"= {num(s)}."])


def work_together(rng: R) -> Q:
    a, b = rng.sample(range(2, 16), 2)
    t = F(a * b, a + b)
    return Q(4, f"Machine X can complete a job in {a} hours, and machine Y can complete the same job in {b} hours. Working together at these rates, how many hours will the two machines take to complete the job?",
             f"Rates add: 1/{a} + 1/{b} = {num(F(1, a) + F(1, b))} of the job per hour, so the time is {num(t)} hours.",
             answer=t, wrong=[F(a + b, 2), a + b, abs(a - b) or 1, F(a * b, abs(a - b) or 1)],
             steps=[f"1/{a} + 1/{b} = {num(F(1, a) + F(1, b))}.", f"Time = {num(t)}."])


def fill_drain(rng: R) -> Q:
    while True:
        a, b = rng.randint(2, 12), rng.randint(3, 20)
        if b > a:
            break
    t = F(a * b, b - a)
    return Q(6, f"Pipe P can fill an empty tank in {a} hours, and drain D can empty the full tank in {b} hours. If the tank is empty and both are opened at the same time, how many hours will it take to fill the tank?",
             f"Net rate = 1/{a} - 1/{b} = {num(F(1, a) - F(1, b))} tank per hour, so the time is {num(t)} hours.",
             answer=t, wrong=[F(a * b, a + b), b - a, a + b, F(a + b, 2)],
             steps=[f"1/{a} - 1/{b} = {num(F(1, a) - F(1, b))}.", f"Time = {num(t)}."])


def compound(rng: R) -> Q:
    P = rng.randint(2, 40) * 500
    r = pick(rng, [2, 3, 4, 5, 6, 8, 10])
    A = F(P) * (1 + F(r, 100)) ** 2
    return Q(4, f"An account earns {r} percent annual interest, compounded once a year. If ${P:,} is deposited and nothing else is added or withdrawn, how much is in the account after 2 years?",
             f"Each year multiplies the balance by {dec(1 + F(r, 100), 2)}: {P:,} × {dec(1 + F(r, 100), 2)}^2 = {money(A)}.",
             answer=A, wrong=[F(P) * (1 + F(2 * r, 100)), F(P) * (1 + F(r, 100)), F(P) * (1 + F(r * r, 100)), A + r], show=money,
             steps=[f"Factor {dec(1 + F(r, 100), 2)} per year.", f"Two years: {dec((1 + F(r, 100)) ** 2, 4)}.", f"{money(A)}."])


def mixture(rng: R) -> Q:
    while True:
        x, y = rng.randint(2, 20), rng.randint(2, 20)
        p, q = rng.choice(range(5, 60, 5)), rng.choice(range(5, 60, 5))
        v = F(x * p + y * q, x + y)
        if terminates(v, 1) and p != q and x != y:
            break
    return Q(4, f"{x} liters of a {p} percent salt solution are mixed with {y} liters of a {q} percent salt solution. What percent of the mixture is salt?",
             f"Salt: {x} × {dec(F(p, 100), 2)} + {y} × {dec(F(q, 100), 2)} = {dec(F(x * p + y * q, 100), 2)} liters out of {x + y}, which is {dec(v, 1)} percent.",
             answer=v, wrong=[F(p + q, 2), v + 5, F(x * q + y * p, x + y), F(p * q, p + q)], show=lambda t: dec(t, 2) if terminates(t, 2) else num(t),
             steps=["Salt in each part.", f"Total salt / {x + y} liters.", f"{dec(v, 1)}%."])


def ages(rng: R) -> Q:
    while True:
        k, j = rng.randint(3, 7), rng.randint(2, 4)
        n = rng.randint(2, 20)
        if k <= j:
            continue
        s = F(n * (j - 1), k - j)
        if s.denominator == 1 and 2 <= s <= 20:
            break
    return Q(5, f"A woman is {k} times as old as her son. In {n} years she will be {j} times as old as her son will be then. How old is the son now?",
             f"Let the son be s. Then {k}s + {n} = {j}(s + {n}), so {k - j}s = {n * (j - 1)} and s = {num(s)}.",
             answer=s, wrong=[s * k, s + n, F(n, k - j), s + 1],
             steps=[f"{k}s + {n} = {j}(s + {n}).", f"{k - j}s = {n * (j - 1)}.", f"s = {num(s)}."])


def trains_meet(rng: R) -> Q:
    v1, v2 = rng.randint(30, 80), rng.randint(30, 80)
    t = F(rng.randint(2, 12), pick(rng, [1, 2, 4]))
    D = (v1 + v2) * t
    if D.denominator != 1:
        t = F(2)
        D = F((v1 + v2) * 2)  # a plain int here made the wrong options floats (audit 2026-11-11)
    return Q(3, f"Two trains leave at the same time from stations {num(D)} miles apart and travel toward each other on parallel tracks at {v1} and {v2} miles per hour. After how many hours will they meet?",
             f"They close the gap at {v1} + {v2} = {v1 + v2} miles per hour, so they meet after {num(D)} / {v1 + v2} = {num(t)} hours.",
             answer=t, wrong=[D / abs(v1 - v2) if v1 != v2 else t * 2, D / max(v1, v2), t + 1, D / (2 * min(v1, v2))], show=lambda x: dec(x, 2) if terminates(x, 2) else num(x),
             steps=[f"Closing speed {v1 + v2}.", f"Time {num(D)}/{v1 + v2} = {num(t)}."])


def catch_up(rng: R) -> Q:
    while True:
        v1, v2 = rng.randint(6, 12), rng.randint(8, 18)
        m = pick(rng, [10, 15, 20, 30, 40])
        if v2 <= v1:
            continue
        t = F(v1 * m, v2 - v1)  # minutes
        if t.denominator == 1:
            break
    return Q(6, f"A runner starts along a trail at {v1} kilometers per hour. {m} minutes later, a second runner starts from the same point along the same trail at {v2} kilometers per hour. How many minutes after the second runner starts will the second runner catch up?",
             f"In {m} minutes the first runner is {num(F(v1 * m, 60))} km ahead. The gap closes at {v2 - v1} km per hour, so it takes {num(F(v1 * m, 60))} / {v2 - v1} hours = {num(t)} minutes.",
             answer=t, wrong=[t + m, F(v2 * m, v2 - v1), F(v1 * m, v2 + v1), t * 2],
             steps=[f"Head start {num(F(v1 * m, 60))} km.", f"Closing speed {v2 - v1} km/h.", f"Time {num(t)} min."])


def slower_worker(rng: R) -> Q:
    while True:
        b, k = rng.randint(2, 15), rng.randint(1, 10)
        t = F(b * (b + k), 2 * b + k)
        if t.denominator <= 5 and t.denominator > 1:
            break
    sols = [x for x in range(1, 100) if F(x * (x + k), 2 * x + k) == t]
    assert sols == [b]
    return Q(7, f"Working alone, Ana takes {k} hours longer than Ben to paint a fence. Working together, they take {num(t)} hours. How many hours does Ben take working alone?",
             f"If Ben takes b hours, 1/b + 1/(b + {k}) = 1/({num(t)}). Testing or solving the quadratic gives b = {b} (check: {b} × {b + k} / {2 * b + k} = {num(t)}).",
             answer=b, wrong=[b + k, F(2) * t, b - 1 if b > 2 else b + 2, b + 1],
             steps=["Set up 1/b + 1/(b+k) = 1/t.", "Clear fractions to a quadratic.", f"Positive root b = {b}."], check="checked every whole number of hours")


# ---------------------------------------------------------------- quantitative comparison strategy
EXPRS_01 = {"x": lambda x: x, "x^2": lambda x: x * x, "x^3": lambda x: x**3, "1/x": lambda x: 1 / x}
GRID_01 = [F(k, 97) for k in range(1, 97)]
GRID_NEG = [F(-k, 97) for k in range(1, 97)]


def qc_interval(rng: R) -> Q:
    region = pick(rng, ["0 < x < 1", "-1 < x < 0", "x > 1"])
    grid = {"0 < x < 1": GRID_01, "-1 < x < 0": GRID_NEG, "x > 1": [F(k, 7) for k in range(8, 200)]}[region]
    ea, eb = rng.sample(list(EXPRS_01), 2)
    key = qc_key([(EXPRS_01[ea](x), EXPRS_01[eb](x)) for x in grid])
    t = {"0 < x < 1": F(1, 2), "-1 < x < 0": F(-1, 2), "x > 1": F(2)}[region]
    return Q(4 if region != "-1 < x < 0" else 5, f"{region}\n\nQuantity A: {ea}\nQuantity B: {eb}",
             f"Test a value in {region}, for example x = {num(t)}: Quantity A = {num(EXPRS_01[ea](t))}, Quantity B = {num(EXPRS_01[eb](t))}. The same order holds across the whole interval (checked at every point of a fine grid).",
             kind="qc", key=key, check="checked across the interval")


def qc_integer_condition(rng: R) -> Q:
    k = rng.randint(1, 5)
    cond = pick(rng, ["x is a positive integer", f"x is an integer greater than {k}", "x is a negative integer"])
    xs = {"x is a positive integer": range(1, 200), f"x is an integer greater than {k}": range(k + 1, 200),
          "x is a negative integer": range(-200, 0)}[cond]
    key = qc_key([(x * x, k * x) for x in xs])
    return Q(4, f"{cond}.\n\nQuantity A: x^2\nQuantity B: {k}x",
             f"x^2 - {k}x = x(x - {k}). Check its sign for every x allowed: it is " + {"A": "always positive", "B": "always negative", "C": "always zero", "D": "positive for some x and zero or negative for others"}[key] + ".",
             kind="qc", key=key, check="checked every allowed integer up to 200")


def qc_ratio_shift(rng: R) -> Q:
    c = rng.randint(1, 9)
    order = pick(rng, ["a > b", "a < b"])
    cases = [(F(x, 3), F(y, 3)) for x in range(1, 60) for y in range(1, 60) if (x > y if order == "a > b" else x < y)]
    key = qc_key([(a / b, (a + c) / (b + c)) for a, b in cases])
    return Q(5, f"a and b are positive numbers, and {order}.\n\nQuantity A: a/b\nQuantity B: (a + {c})/(b + {c})",
             f"Adding the same positive number to the top and bottom moves a fraction toward 1. With {order}, a/b is {'above' if order == 'a > b' else 'below'} 1, so Quantity A is {'greater' if key == 'A' else 'less'}.",
             kind="qc", key=key, check="checked a grid of positive a and b")


def qc_system(rng: R) -> Q:
    x, y = rng.randint(-5, 15), rng.randint(-5, 15)
    k = rng.randint(1, 4)
    return Q(3, f"x + y = {x + y}\nx - y = {x - y}\n\nQuantity A: x\nQuantity B: {k}y",
             f"Adding the equations gives 2x = {2 * x}, so x = {x} and y = {y}. Quantity B = {k * y}.",
             kind="qc", key=qc_key([(x, k * y)]))


def qc_parity(rng: R) -> Q:
    j = rng.randint(1, 6)
    form = pick(rng, [f"(-1)^(2n + {j})", f"(-1)^(n + {j})"])
    exp = (lambda n: 2 * n + j) if form.startswith("(-1)^(2n") else (lambda n: n + j)
    key = qc_key([((-1) ** (2 * n), (-1) ** exp(n)) for n in range(1, 50)])
    return Q(4, f"n is a positive integer.\n\nQuantity A: (-1)^(2n)\nQuantity B: {form}",
             "Quantity A is always 1 because 2n is even. " + {"A": "The exponent of Quantity B is always odd, so Quantity B is always -1.", "C": "The exponent of Quantity B is always even, so Quantity B is always 1.", "D": "The exponent of Quantity B is even for some n and odd for others, so Quantity B can be 1 or -1."}[key],
             kind="qc", key=key, check="checked n from 1 to 49")


def qc_primes(rng: R) -> Q:
    c = pick(rng, [1, 2, 3, 5])
    B = pick(rng, [0, 1])
    ps = [p for p in PRIMES if p > c]
    key = qc_key([((p + q) % 2, B) for p in ps for q in ps if p != q])
    return Q(4, f"p and q are different prime numbers greater than {c}.\n\nQuantity A: The remainder when p + q is divided by 2\nQuantity B: {B}",
             ("Every prime greater than 2 is odd, so p + q is even and the remainder is 0." if c >= 2 else "If one of the primes is 2, p + q is odd (remainder 1); otherwise it is even (remainder 0)."),
             kind="qc", key=key, check="checked every pair of primes below 200")


def qc_abs(rng: R) -> Q:
    k = rng.randint(1, 9)
    bform = pick(rng, [f"{k * k}", f"{k}x", f"{k}|x|"])
    xs = [F(v, 4) for v in range(-400, 401) if abs(F(v, 4)) > k]
    fn = {f"{k * k}": lambda x: F(k * k), f"{k}x": lambda x: k * x, f"{k}|x|": lambda x: k * abs(x)}[bform]
    key = qc_key([(x * x, fn(x)) for x in xs])
    return Q(5, f"|x| > {k}\n\nQuantity A: x^2\nQuantity B: {bform}",
             f"|x| > {k} means x^2 = |x| x |x| > {k}|x| >= {k}x and x^2 > {k * k}. Test x = {k + 1} and x = -{k + 1} to confirm.",
             kind="qc", key=key, check="checked a grid of x with |x| > k")


def qc_mean_middle(rng: R) -> Q:
    m = rng.randint(5, 40)
    kind = pick(rng, ["x < y < z", "x, y and z are consecutive integers, in that order"])
    if kind == "x < y < z":
        cases = [(y, m) for x in range(m - 30, m + 30) for y in range(x + 1, m + 30) if (z := 3 * m - x - y) > y]
        expl = f"Many orderings are possible: x = {m - 5}, y = {m - 4}, z = {m + 9} gives y < {m}; x = {m - 9}, y = {m + 4}, z = {m + 5} gives y > {m}."
    else:
        cases = [(m, m)]
        expl = f"Consecutive integers average to the middle one, so y = {m}."
    return Q(6 if kind == "x < y < z" else 4, f"The average (arithmetic mean) of x, y and z is {m}, and {kind}.\n\nQuantity A: y\nQuantity B: {m}",
             expl, kind="qc", key=qc_key(cases), check="checked integer cases")


# ---------------------------------------------------------------- data interpretation
def table(head: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def di_percent_change(rng: R) -> Q:
    while True:
        vals = [rng.randint(20, 90) * 100 for _ in range(4)]
        i, j = sorted(rng.sample(range(4), 2))
        ch = F(vals[j] - vals[i], vals[i]) * 100
        r = round(float(ch))
        if abs(float(ch) - r) < 0.3 and r != 0:
            break
    years = [2020, 2021, 2022, 2023]
    st = "Visitors to a museum, by year:\n\n" + table(["Year", "Visitors"], [[str(y), f"{v:,}"] for y, v in zip(years, vals, strict=True)])
    return Q(3, f"By approximately what percent did the number of visitors change from {years[i]} to {years[j]}?",
             f"Change = {vals[j]:,} - {vals[i]:,} = {vals[j] - vals[i]:,}. Divided by the {years[i]} figure: {float(ch):.1f}%, about {r}%.",
             answer=r, wrong=[round(float(F(vals[j] - vals[i], vals[j]) * 100)), -r, r + 10, round(r / 2)],
             show=lambda t: f"{num(t)}%", stimulus=st, sort_options=True)


def di_greatest_increase(rng: R) -> Q:
    names = ["North", "South", "East", "West", "Central"]
    while True:
        a = [rng.randint(10, 90) for _ in names]
        b = [x + rng.randint(-5, 25) for x in a]
        pcts = [F(y - x, x) for x, y in zip(a, b, strict=True)]
        absd = [y - x for x, y in zip(a, b, strict=True)]
        best = max(range(5), key=lambda i: pcts[i])
        if sorted(pcts)[-1] - sorted(pcts)[-2] > F(3, 100) and max(range(5), key=lambda i: absd[i]) != best:
            break
    st = "Revenue of five divisions of a company, in millions of dollars:\n\n" + table(["Division", "2023", "2024"], [[n, str(x), str(y)] for n, x, y in zip(names, a, b, strict=True)])
    opts = [names[best]] + [n for i, n in enumerate(names) if i != best]
    return Q(5, "Which division had the greatest percent increase in revenue from 2023 to 2024?",
             "Percent increases: " + "; ".join(f"{n} {float(p) * 100:.1f}%" for n, p in zip(names, pcts, strict=True)) + f". {names[best]} is greatest, although it is not the largest increase in dollars.",
             kind="text", options=opts, stimulus=st, sort_options=False)


def di_budget(rng: R) -> Q:
    cats = ["Education", "Health", "Transport", "Housing", "Other"]
    while True:
        ps = [rng.randint(5, 40) for _ in cats[:-1]]
        if sum(ps) >= 95:
            continue
        ps.append(100 - sum(ps))
        T = rng.randint(2, 30) * 20
        i, j = rng.sample(range(5), 2)
        if ps[i] < ps[j]:
            i, j = j, i
        ans = F(T * (ps[i] - ps[j]), 100)
        if ps[i] - ps[j] >= 3 and ans.denominator == 1:
            break
    st = f"A city's budget of ${T} million is split as follows:\n\n" + table(["Area", "Share of budget"], [[c, f"{p}%"] for c, p in zip(cats, ps, strict=True)])
    return Q(2, f"How many millions of dollars more were allocated to {cats[i]} than to {cats[j]}?",
             f"The difference in share is {ps[i]} - {ps[j]} = {ps[i] - ps[j]} percent of {T} million: {num(ans)} million.",
             answer=ans, wrong=[ps[i] - ps[j], F(T * ps[i], 100), ans * 2, F(T * ps[j], 100)], stimulus=st)


def di_rain_mean(rng: R) -> Q:
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    while True:
        xs = [rng.randint(10, 140) for _ in months]
        m = F(sum(xs), 6)
        if terminates(m, 1):
            break
    st = "Monthly rainfall at a weather station, in millimeters:\n\n" + table(["Month"] + months, [["Rainfall"] + [str(x) for x in xs]])
    return Q(2, "What was the average (arithmetic mean) monthly rainfall, in millimeters, for the six months shown?",
             f"Total = {sum(xs)} mm. Divided by 6: {dec(m, 1)} mm.",
             answer=m, wrong=[F(sum(xs), 5), F(max(xs) + min(xs), 2), m + 5, F(sorted(xs)[2] + sorted(xs)[3], 2)], stimulus=st,
             show=lambda t: dec(t, 2) if terminates(t, 2) else num(t))


def di_departments_ms(rng: R) -> Q:
    names = ["Sales", "Support", "Research", "Finance", "Legal", "Design"]
    while True:
        xs = [rng.randint(4, 60) for _ in names]
        p = pick(rng, [10, 15, 20, 25])
        tot = sum(xs)
        ok = [i for i, x in enumerate(xs) if F(x, tot) * 100 > p]
        if 1 <= len(ok) <= 4 and all(abs(F(x, tot) * 100 - p) > F(1, 2) for x in xs):
            break
    st = "Employees at a company, by department:\n\n" + table(["Department", "Employees"], [[n, str(x)] for n, x in zip(names, xs, strict=True)])
    return Q(5, f"Which departments each have more than {p} percent of the company's employees? Indicate all such departments.",
             f"Total {tot} employees, so {p} percent is {float(F(tot * p, 100)):.1f}. Departments above that: " + ", ".join(names[i] for i in ok) + ".",
             kind="ms", options=names, correct=ok, stimulus=st)


def di_two_way(rng: R) -> Q:
    courses = ["Biology", "History", "Music", "Art"]
    while True:
        first = [rng.randint(5, 60) for _ in courses]
        second = [rng.randint(5, 60) for _ in courses]
        c = rng.randrange(4)
        ans = F(first[c], first[c] + second[c])
        if ans.denominator > 2:
            break
    st = "Students enrolled in four courses, by year group:\n\n" + table(["Course", "First-year", "Second-year"], [[n, str(a), str(b)] for n, a, b in zip(courses, first, second, strict=True)])
    return Q(4, f"What fraction of the students enrolled in {courses[c]} are first-year students?",
             f"{courses[c]} has {first[c]} + {second[c]} = {first[c] + second[c]} students, of whom {first[c]} are first-years: {num(ans)}.",
             answer=ans, wrong=[F(first[c], sum(first)), F(first[c], second[c]), F(second[c], first[c] + second[c]), F(first[c], sum(first) + sum(second))], stimulus=st,
             sort_options=False)


def di_projection(rng: R) -> Q:
    p = pick(rng, [10, 20, 25, 50])
    base = {10: 1000, 20: 625, 25: 1024, 50: 64}[p] * rng.randint(1, 9)
    y1 = F(base) * (100 + p) / 100
    y3 = y1 * ((100 + F(p)) / 100) ** 2
    assert y3.denominator == 1
    st = "Population of a town:\n\n" + table(["Year", "Population"], [["2022", f"{base:,}"], ["2023", f"{num_int(y1):,}"]])
    return Q(6, "If the population grows by the same percent each year as it did from 2022 to 2023, what will it be in 2025?",
             f"Growth was {p} percent. Two more years: {num_int(y1):,} × {dec(1 + F(p, 100), 2)}^2 = {num_int(y3):,}.",
             answer=y3, wrong=[y1 + 2 * (y1 - base), y1 * (100 + F(p)) / 100, base * (100 + 3 * F(p)) / 100, y3 + (y1 - base)], stimulus=st,
             show=lambda t: f"{num_int(t):,}" if F(t).denominator == 1 else f"{float(t):,.1f}")


# ---------------------------------------------------------------- coordinate geometry
def slope_two_points(rng: R) -> Q:
    while True:
        x1, y1, x2, y2 = (rng.randint(-9, 12) for _ in range(4))
        if x1 != x2 and y1 != y2:
            break
    m = F(y2 - y1, x2 - x1)
    return Q(2, f"What is the slope of the line that passes through the points ({x1}, {y1}) and ({x2}, {y2})?",
             f"Slope = ({y2} - {par(y1)}) / ({x2} - {par(x1)}) = {num(m)}.",
             answer=m, wrong=[1 / m, -m, F(y2 + y1, x2 + x1) if x1 + x2 else m + 1, -1 / m],
             steps=["Rise over run.", f"{y2 - y1}/{x2 - x1} = {num(m)}."])


def intercept(rng: R) -> Q:
    m = F(rng.randint(-6, 6) or 2, pick(rng, [1, 1, 2, 3]))
    x, y = rng.randint(-8, 8), rng.randint(-10, 10)
    b = y - m * x
    return Q(3, f"A line with slope {num(m)} passes through the point ({x}, {y}). What is the y-intercept of the line?",
             f"y = ({num(m)})x + b. Substitute ({x}, {y}): {y} = {num(m * x)} + b, so b = {num(b)}.",
             answer=b, wrong=[y + m * x, y, -b, F(-b, m) if m else b + 1],
             steps=[f"{y} = {num(m)}({x}) + b.", f"b = {num(b)}."])


def distance(rng: R) -> Q:
    a, b, c = pick(rng, TRIPLES[:4])
    x1, y1 = rng.randint(-8, 8), rng.randint(-8, 8)
    sx, sy = pick(rng, [1, -1]), pick(rng, [1, -1])
    x2, y2 = x1 + sx * a, y1 + sy * b
    return Q(3, f"What is the distance between the points ({x1}, {y1}) and ({x2}, {y2})?",
             f"Horizontal change {a}, vertical change {b}: distance = sqrt({a * a} + {b * b}) = {c}.",
             answer=c, wrong=[a + b, c + 1, abs(a - b) + c, a * b],
             steps=[f"dx = {a}, dy = {b}.", f"sqrt({a * a + b * b}) = {c}."])


def perpendicular(rng: R) -> Q:
    while True:
        a, b = rng.randint(-7, 9), rng.randint(1, 9)
        c = rng.randint(-20, 20)
        if a != 0 and abs(a) != b:
            break
    m = F(-a, b)
    perp = -1 / m
    opts = [num(perp), num(m), num(-perp), num(1 / m) if 1 / m != perp else num(m + 1), num(F(a, b)) if F(a, b) not in (perp, m, -perp) else num(perp + 1)]
    seen: list[str] = []
    for o in opts:
        if o not in seen:
            seen.append(o)
    while len(seen) < 5:
        seen.append(num(perp + len(seen)))
    return Q(4, f"Line L has equation {a}x + {b}y = {c}. What is the slope of a line perpendicular to L?",
             f"Solve for y: y = ({num(m)})x {sg(F(c, b))}. L has slope {num(m)}, so a perpendicular line has slope {num(perp)} (the negative reciprocal).",
             kind="text", options=seen)


def intersection(rng: R) -> Q:
    while True:
        m1, m2 = rng.sample([v for v in range(-5, 6) if v], 2)
        x = rng.randint(-6, 6)
        b1 = rng.randint(-10, 10)
        y = m1 * x + b1
        b2 = y - m2 * x
        if m1 != m2:
            break
    def line(m: int, b: int) -> str:
        bs = f"+ {b}" if b >= 0 else f"- {-b}"
        return f"y = {m}x {bs}"
    return Q(4, f"The lines {line(m1, b1)} and {line(m2, b2)} intersect at the point (p, q). What is the value of q?",
             f"Set equal: {m1}x {sg(b1)} = {m2}x {sg(b2)}, so x = {x}. Then q = {m1}{par(x) if x < 0 else '(' + str(x) + ')'} {sg(b1)} = {y}.",
             answer=y, wrong=[x, -y, y + m1, b1 + b2],
             steps=["Set the right-hand sides equal.", f"p = {x}.", f"q = {y}."])


def vertex_y(rng: R) -> Q:
    h, c = rng.randint(-8, 9), rng.randint(-20, 30)
    if h == 0:
        h = 3
    k = c - h * h
    hs = f"- {2 * h}x" if h > 0 else f"+ {-2 * h}x"
    cs = f"+ {c}" if c >= 0 else f"- {-c}"
    return Q(5, f"In the xy-plane, the graph of y = x^2 {hs} {cs} is a parabola. What is the y-coordinate of its vertex?",
             f"Complete the square: y = (x {'-' if h > 0 else '+'} {abs(h)})^2 {sg(k)}, so the vertex is ({h}, {k}).",
             answer=k, wrong=[c, h, c + h * h, -k],
             steps=[f"Vertex x = -b/2a = {h}.", f"Substitute x = {h}: y = {k}."])


def axes_triangle(rng: R) -> Q:
    a, b = rng.randint(1, 9), rng.randint(1, 9)
    c = a * b * rng.randint(1, 4)
    area = F(c, a) * F(c, b) / 2
    return Q(5, f"In the xy-plane, the line {a}x + {b}y = {c} and the two coordinate axes form a triangle. What is the area of the triangle?",
             f"The x-intercept is {c}/{a} = {num(F(c, a))} and the y-intercept is {c}/{b} = {num(F(c, b))}. Area = (1/2)({num(F(c, a))})({num(F(c, b))}) = {num(area)}.",
             answer=area, wrong=[area * 2, F(c, a) + F(c, b), F(c, a) * F(c, b) * 2, area + c],
             steps=[f"x-intercept {num(F(c, a))}.", f"y-intercept {num(F(c, b))}.", f"Area {num(area)}."])


def points_on_line(rng: R) -> Q:
    while True:
        m, b = rng.randint(-4, 5), rng.randint(-9, 9)
        if m == 0:
            continue
        pts = []
        for _ in range(6):
            x = rng.randint(-6, 6)
            y = m * x + b + pick(rng, [0, 0, 1, -1, 2])
            pts.append((x, y))
        if len(set(pts)) == 6:
            ok = [i for i, (x, y) in enumerate(pts) if y == m * x + b]
            if 1 <= len(ok) <= 4:
                break
    bs = f"+ {b}" if b >= 0 else f"- {-b}"
    return Q(3, f"Which of the following points lie on the line y = {m}x {bs}? Indicate all such points.",
             "Substitute each x: " + "; ".join(f"x = {x} gives y = {m * x + b}" for x, _ in pts) + ".",
             kind="ms", options=[f"({x}, {y})" for x, y in pts], correct=ok)


def circle_point_qc(rng: R) -> Q:
    h, k, r = rng.randint(-5, 5), rng.randint(-5, 5), rng.randint(2, 9)
    px, py = h + rng.randint(-r - 2, r + 2), k + rng.randint(-r - 2, r + 2)
    d2 = (px - h) ** 2 + (py - k) ** 2
    return Q(4, f"A circle in the xy-plane has center ({h}, {k}) and radius {r}.\n\nQuantity A: The distance from the point ({px}, {py}) to the center of the circle\nQuantity B: {r}",
             f"The squared distance is ({px - h})^2 + ({py - k})^2 = {d2}, compared with {r}^2 = {r * r}.",
             kind="qc", key=qc_key([(d2, r * r)]))


def square_from_diagonal(rng: R) -> Q:
    x1, y1 = rng.randint(-6, 6), rng.randint(-6, 6)
    dx, dy = rng.randint(1, 9), rng.randint(1, 9)
    d2 = dx * dx + dy * dy
    area = F(d2, 2)
    return Q(6, f"In the xy-plane, the points ({x1}, {y1}) and ({x1 + dx}, {y1 + dy}) are opposite vertices of a square. What is the area of the square?",
             f"The diagonal squared is {dx}^2 + {dy}^2 = {d2}. A square's area is half its diagonal squared: {num(area)}.",
             answer=area, wrong=[F(d2), dx * dy, F(d2, 4), (dx + dy) ** 2],
             steps=[f"d^2 = {d2}.", f"Area = d^2/2 = {num(area)}."])



# ---------------------------------------------------------------- more quantitative comparisons
def qc_percent_swap(rng: R) -> Q:
    p, x = rng.sample(range(5, 95), 2)
    same = rng.random() < 0.5
    if same:
        A, B, bt = F(p * x, 100), F(x * p, 100), f"{x} percent of {p}"
    else:
        q = p + pick(rng, [-3, -1, 1, 2, 4])
        A, B, bt = F(p * x, 100), F(q * x, 100), f"{x} percent of {q}"
    return Q(3, f"Quantity A: {p} percent of {x}\nQuantity B: {bt}",
             f"p percent of x is px/100, and so is x percent of p. Quantity A = {dec(A)}, Quantity B = {dec(B)}.",
             kind="qc", key=qc_key([(A, B)]))


def qc_fraction_powers(rng: R) -> Q:
    a, b = sorted(rng.sample(range(1, 10), 2))
    m, n = rng.sample(range(1, 6), 2)
    neg = rng.random() < 0.4
    base = F(-a, b) if neg else F(a, b)
    sa = f"(-{a}/{b})" if neg else f"({a}/{b})"
    return Q(5 if neg else 4, f"Quantity A: {sa}^{m}\nQuantity B: {sa}^{n}",
             f"Quantity A = {num(base ** m)} and Quantity B = {num(base ** n)}. For a base between -1 and 1, higher powers shrink in size, and odd powers of a negative base are negative.",
             kind="qc", key=qc_key([(base**m, base**n)]))


def qc_avg_speed(rng: R) -> Q:
    v1, v2 = rng.sample(range(20, 90, 5), 2)
    A = F(2 * v1 * v2, v1 + v2)
    return Q(5, f"A bus travels a route at {v1} miles per hour and returns along the same route at {v2} miles per hour.\n\nQuantity A: The average speed of the bus for the round trip, in miles per hour\nQuantity B: {num(F(v1 + v2, 2))}",
             f"The bus spends more time at the slower speed, so the average speed is 2 × {v1} × {v2} / {v1 + v2} = {float(A):.2f}, less than the simple average {num(F(v1 + v2, 2))}.",
             kind="qc", key=qc_key([(A, F(v1 + v2, 2))]))


def qc_combinations(rng: R) -> Q:
    n = rng.randint(6, 15)
    k = rng.randint(2, n - 2)
    j = pick(rng, [n - k, k + 1, k - 1])
    A, B = math.comb(n, k), math.comb(n, j)
    return Q(4, f"Quantity A: The number of ways to choose {k} books from {n} different books\nQuantity B: The number of ways to choose {j} books from {n} different books",
             f"Quantity A = {n}C{k} = {A}; Quantity B = {n}C{j} = {B}." + (" Choosing k items is the same as choosing the n - k to leave out." if j == n - k else ""),
             kind="qc", key=qc_key([(A, B)]))


def qc_circle_square(rng: R) -> Q:
    while True:
        r, sq = rng.randint(2, 12), rng.randint(3, 22)
        lo, hi = F(314159, 100000) * r * r, F(31416, 10000) * r * r
        if not lo <= sq * sq <= hi and abs(float(lo) - sq * sq) > 1:
            break
    return Q(4, f"Quantity A: The area of a circle with radius {r}\nQuantity B: The area of a square with side {sq}",
             f"Quantity A = {r * r}π, about {float(lo):.1f}. Quantity B = {sq * sq}.",
             kind="qc", key=qc_key([(lo, sq * sq), (hi, sq * sq)]), check="bounds 3.14159 < π < 3.1416")


def qc_divisible_remainder(rng: R) -> Q:
    a = pick(rng, [4, 6, 8, 9, 10, 12, 15])
    d = pick(rng, [3, 4, 5, 6, 7])
    if a == d:
        d += 1
    B = rng.randint(0, 2)
    cases = [(n % d, B) for n in range(a, 2000, a)]
    return Q(5, f"n is a positive integer divisible by {a}.\n\nQuantity A: The remainder when n is divided by {d}\nQuantity B: {B}",
             f"List multiples of {a}: {a}, {2 * a}, {3 * a}, {4 * a}, ... Their remainders on division by {d} are {', '.join(str(m * a % d) for m in range(1, 6))}, ...",
             kind="qc", key=qc_key(cases), check="checked multiples up to 2000")


def qc_signs(rng: R) -> Q:
    cond = pick(rng, ["xy > 0 and x < 0", "xy < 0 and x > 0", "x/y < 0 and y < 0", "x^2 y > 0"])
    vals = [v for v in range(-9, 10) if v]
    tests = {"xy > 0 and x < 0": lambda x, y: x * y > 0 and x < 0, "xy < 0 and x > 0": lambda x, y: x * y < 0 and x > 0,
             "x/y < 0 and y < 0": lambda x, y: F(x, y) < 0 and y < 0, "x^2 y > 0": lambda x, y: x * x * y > 0}
    cases = [(y, 0) for x in vals for y in vals if tests[cond](x, y)]
    return Q(4, f"{cond}\n\nQuantity A: y\nQuantity B: 0",
             "Work out the sign of y from the condition: " + {"A": "y must be positive.", "B": "y must be negative.", "C": "y must be 0.", "D": "y can take either sign."}[qc_key(cases)],
             kind="qc", key=qc_key(cases), check="checked every sign combination")


def qc_mean_median(rng: R) -> Q:
    base = sorted(rng.sample(range(1, 30), 4))
    lo = base[-1]
    cases = []
    for x in range(lo + 1, lo + 200):
        xs = sorted(base + [x])
        cases.append((F(sum(xs), 5), xs[2]))
    return Q(6, f"The list {', '.join(map(str, base))}, x has five numbers, and x > {lo}.\n\nQuantity A: The average (arithmetic mean) of the five numbers\nQuantity B: The median of the five numbers",
             f"The median is always {base[2]} because x is the largest. The mean is ({sum(base)} + x)/5, which grows with x; compare it with {base[2]} as x runs above {lo}.",
             kind="qc", key=qc_key(cases), check="checked x up to 200 above the list")


def qc_isosceles(rng: R) -> Q:
    a = pick(rng, [20, 30, 36, 40, 44, 50, 70, 80, 100, 110, 120])
    angle_b = F(180 - a, 2)
    B = angle_b + pick(rng, [-5, 0, 5])
    return Q(3, f"In triangle ABC, AB = AC and angle A measures {a} degrees.\n\nQuantity A: The measure of angle B, in degrees\nQuantity B: {num(B)}",
             f"Angles B and C are equal and add to 180 - {a} = {180 - a}, so angle B = {num(angle_b)} degrees.",
             kind="qc", key=qc_key([(angle_b, B)]))


def qc_intercept_slope(rng: R) -> Q:
    a, b = rng.randint(1, 12), rng.randint(1, 12)
    m = F(-b, a)
    B = pick(rng, [-1, F(-1, 2), -2, 0])
    return Q(4, f"A line in the xy-plane crosses the x-axis at ({a}, 0) and the y-axis at (0, {b}).\n\nQuantity A: The slope of the line\nQuantity B: {num(B)}",
             f"Slope = ({b} - 0)/(0 - {a}) = {num(m)}.",
             kind="qc", key=qc_key([(m, B)]))


# ---------------------------------------------------------------- registry
REGISTRY = [
    # id, GRE skill, GRE format, GMAT skill
    ("divisors_qc", "GRE-QR-01", "qc", None),
    ("remainder_multiple", "GRE-QR-01", "mc", "GM-QR-01"),
    ("lcm_three", "GRE-QR-01", "ne", "GM-QR-01"),
    ("units_digit", "GRE-QR-01", "mc", "GM-QR-01"),
    ("multiples_between", "GRE-QR-01", "ne", "GM-QR-01"),
    ("prime_factor_sum", "GRE-QR-01", "ne", "GM-QR-01"),
    ("consecutive_sum", "GRE-QR-01", "ne", "GM-QR-01"),
    ("or_not_both", "GRE-QR-01", "mc", "GM-QR-01"),
    ("remainder_square_qc", "GRE-QR-01", "qc", None),
    ("legendre_two", "GRE-QR-01", "ne", "GM-QR-01"),
    ("successive_percent", "GRE-QR-02", "ne", "GM-QR-02"),
    ("reverse_percent", "GRE-QR-02", "ne", "GM-QR-02"),
    ("ratio_split", "GRE-QR-02", "mc", "GM-QR-02"),
    ("combined_ratio", "GRE-QR-02", "mc", "GM-QR-02"),
    ("percent_of_percent", "GRE-QR-02", "ne", "GM-QR-02"),
    ("updown_qc", "GRE-QR-02", "qc", None),
    ("ratio_change", "GRE-QR-02", "ne", "GM-QR-02"),
    ("unit_rate", "GRE-QR-02", "ne", "GM-QR-02"),
    ("markup_discount", "GRE-QR-02", "mc", "GM-QR-02"),
    ("linear_solve", "GRE-QR-03", "ne", "GM-QR-03"),
    ("abs_count", "GRE-QR-03", "ne", "GM-QR-03"),
    ("ineq_multiselect", "GRE-QR-03", "ms", None),
    ("system_sum", "GRE-QR-03", "mc", "GM-QR-03"),
    ("square_root_qc", "GRE-QR-03", "qc", None),
    ("abs_sum_solutions", "GRE-QR-03", "ne", "GM-QR-03"),
    ("greatest_integer_neg", "GRE-QR-03", "ne", "GM-QR-03"),
    ("roots_square_sum", "GRE-QR-03", "mc", "GM-QR-03"),
    ("diff_squares", "GRE-QR-03", "ne", "GM-QR-03"),
    ("exp_combine", "GRE-QR-04", "ne", "GM-QR-03"),
    ("func_eval", "GRE-QR-04", "mc", "GM-QR-03"),
    ("composite", "GRE-QR-04", "mc", "GM-QR-03"),
    ("exp_equation", "GRE-QR-04", "ne", "GM-QR-03"),
    ("power_qc", "GRE-QR-04", "qc", None),
    ("frac_exponent", "GRE-QR-04", "ne", "GM-QR-06"),
    ("linear_function", "GRE-QR-04", "ne", "GM-QR-03"),
    ("sub_exponent", "GRE-QR-04", "mc", "GM-QR-03"),
    ("pythagoras", "GRE-QR-05", "ne", None),
    ("circle_area", "GRE-QR-05", "mc", None),
    ("sector_area", "GRE-QR-05", "mc", None),
    ("triangle_ratio", "GRE-QR-05", "ne", None),
    ("rectangle_perimeter", "GRE-QR-05", "ne", None),
    ("polygon_angle", "GRE-QR-05", "ne", None),
    ("cylinder_volume", "GRE-QR-05", "mc", None),
    ("cube_surface", "GRE-QR-05", "ne", None),
    ("inscribed_square", "GRE-QR-05", "mc", None),
    ("third_side_qc", "GRE-QR-05", "qc", None),
    ("thirty_sixty_ninety", "GRE-QR-05", "mc", None),
    ("radius_percent", "GRE-QR-05", "ne", None),
    ("mean_added", "GRE-QR-06", "ne", "GM-QR-05"),
    ("median_even", "GRE-QR-06", "mc", "GM-QR-05"),
    ("committee", "GRE-QR-06", "ne", "GM-QR-05"),
    ("together", "GRE-QR-06", "ne", "GM-QR-05"),
    ("both_red", "GRE-QR-06", "ne", "GM-QR-05"),
    ("sd_qc", "GRE-QR-06", "qc", None),
    ("weighted_mean", "GRE-QR-06", "ne", "GM-QR-05"),
    ("at_least_one", "GRE-QR-06", "mc", "GM-QR-05"),
    ("max_with_mean_median", "GRE-QR-06", "ne", "GM-QR-05"),
    ("codes", "GRE-QR-06", "ne", "GM-QR-05"),
    ("greatest_fraction", "GRE-QR-07", "mc", "GM-QR-06"),
    ("fraction_arith", "GRE-QR-07", "ne", "GM-QR-06"),
    ("decimal_to_fraction", "GRE-QR-07", "mc", "GM-QR-06"),
    ("estimate", "GRE-QR-07", "mc", "GM-QR-06"),
    ("fractions_between", "GRE-QR-07", "ms", None),
    ("repeating_digit", "GRE-QR-07", "ne", "GM-QR-06"),
    ("frac_qc", "GRE-QR-07", "qc", None),
    ("reciprocal_sum", "GRE-QR-07", "ne", "GM-QR-06"),
    ("drt", "GRE-QR-08", "ne", "GM-QR-04"),
    ("average_speed", "GRE-QR-08", "ne", "GM-QR-04"),
    ("work_together", "GRE-QR-08", "ne", "GM-QR-04"),
    ("fill_drain", "GRE-QR-08", "ne", "GM-QR-04"),
    ("compound", "GRE-QR-08", "mc", "GM-QR-04"),
    ("mixture", "GRE-QR-08", "ne", "GM-QR-04"),
    ("ages", "GRE-QR-08", "ne", "GM-QR-04"),
    ("trains_meet", "GRE-QR-08", "ne", "GM-QR-04"),
    ("catch_up", "GRE-QR-08", "ne", "GM-QR-04"),
    ("slower_worker", "GRE-QR-08", "ne", "GM-QR-04"),
    ("qc_interval", "GRE-QR-09", "qc", None),
    ("qc_integer_condition", "GRE-QR-09", "qc", None),
    ("qc_ratio_shift", "GRE-QR-09", "qc", None),
    ("qc_system", "GRE-QR-09", "qc", None),
    ("qc_parity", "GRE-QR-09", "qc", None),
    ("qc_primes", "GRE-QR-09", "qc", None),
    ("qc_abs", "GRE-QR-09", "qc", None),
    ("qc_mean_middle", "GRE-QR-09", "qc", None),
    ("di_percent_change", "GRE-QR-10", "mc", None),
    ("di_greatest_increase", "GRE-QR-10", "mc", None),
    ("di_budget", "GRE-QR-10", "ne", None),
    ("di_rain_mean", "GRE-QR-10", "ne", None),
    ("di_departments_ms", "GRE-QR-10", "ms", None),
    ("di_two_way", "GRE-QR-10", "ne", None),
    ("di_projection", "GRE-QR-10", "mc", None),
    ("slope_two_points", "GRE-QR-11", "ne", None),
    ("intercept", "GRE-QR-11", "ne", None),
    ("distance", "GRE-QR-11", "ne", None),
    ("perpendicular", "GRE-QR-11", "mc", None),
    ("intersection", "GRE-QR-11", "ne", "GM-QR-03"),
    ("vertex_y", "GRE-QR-11", "ne", None),
    ("axes_triangle", "GRE-QR-11", "ne", None),
    ("points_on_line", "GRE-QR-11", "ms", None),
    ("circle_point_qc", "GRE-QR-11", "qc", None),
    ("square_from_diagonal", "GRE-QR-11", "ne", None),
    ("qc_percent_swap", "GRE-QR-02", "qc", None),
    ("qc_fraction_powers", "GRE-QR-07", "qc", None),
    ("qc_avg_speed", "GRE-QR-08", "qc", None),
    ("qc_combinations", "GRE-QR-06", "qc", None),
    ("qc_circle_square", "GRE-QR-05", "qc", None),
    ("qc_divisible_remainder", "GRE-QR-01", "qc", None),
    ("qc_signs", "GRE-QR-09", "qc", None),
    ("qc_mean_median", "GRE-QR-09", "qc", None),
    ("qc_isosceles", "GRE-QR-05", "qc", None),
    ("qc_intercept_slope", "GRE-QR-11", "qc", None),
]
TEMPLATES = {name: globals()[name] for name, *_ in REGISTRY}

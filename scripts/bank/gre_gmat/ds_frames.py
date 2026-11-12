"""Data sufficiency story templates with several wordings each (GM-DI-01).

Each template draws a hidden true case, builds a pool of statements that are all true of it,
and picks two. The key is found by enumerating every case in the template's domain
(common.ds_key), so the statements can never conflict and the key is never guessed.
"""
from __future__ import annotations

import math
import random
from typing import Any
from collections.abc import Callable

from common import F, Q, ds_key, money
from di import ds

R = random.Random
Frame = dict[str, Any]
Stmt = tuple[str, Callable[[Any], bool]]


def pick_two(rng: R, pool: list[Stmt]) -> tuple[Stmt, Stmt]:
    a, b = rng.sample(pool, 2)
    return a, b


def finish(rng: R, diff: int, stem: str, cases: list[Any], question: Callable[[Any], Any],
           pool: list[Stmt], why: str, big: list[Any] | None = None) -> Q:
    """Pick two statements and key them. With `big`, the key must be the same over a much
    larger domain, so no answer depends on where the enumeration happens to stop."""
    s1, s2 = pick_two(rng, pool)
    key = ds_key(cases, question, s1[1], s2[1])
    if big is not None and ds_key(big, question, s1[1], s2[1]) != key:
        raise ValueError("key depends on the domain bound")
    return ds(diff + (1 if key in "CE" else 0), stem, s1[0], s2[0], key, why)


# ------------------------------------------------------------------ two kinds of item
KINDS = [
    dict(x="adult tickets", y="child tickets", where="A theatre sold only adult and child tickets on Saturday.", px=15, py=9, unit="$", verb="sold", all="tickets"),
    dict(x="large boxes", y="small boxes", where="A warehouse shipped only large and small boxes yesterday.", px=12, py=5, unit="kg", verb="shipped", all="boxes"),
    dict(x="hardbacks", y="paperbacks", where="A bookshop sold only hardbacks and paperbacks at a fair.", px=24, py=10, unit="$", verb="sold", all="books"),
    dict(x="day passes", y="week passes", where="A ski resort sold only day passes and week passes on Monday.", px=60, py=250, unit="$", verb="sold", all="passes"),
]


def ds_kinds(rng: R, fr: Frame) -> Q:
    x0, y0 = rng.randint(4, 40), rng.randint(4, 40)
    cases = [(x, y) for x in range(0, 81) for y in range(0, 81)]
    px, py = fr["px"], fr["py"]
    amount = (lambda v: money(v)) if fr["unit"] == "$" else (lambda v: f"{v} kg")
    k = rng.choice([2, 3, 4])
    pool: list[Stmt] = [
        (f"{x0 + y0} {fr['all']} were {fr['verb']} in all.", lambda c: c[0] + c[1] == x0 + y0),
        (f"The {fr['x']} came to {amount(px * x0)} in total, at {amount(px)} each.", lambda c: c[0] * px == px * x0),
        (f"All the {fr['all']} together came to {amount(px * x0 + py * y0)}, at {amount(px)} for each of the {fr['x']} and {amount(py)} for each of the {fr['y']}.",
         lambda c: c[0] * px + c[1] * py == px * x0 + py * y0),
        (f"There were {abs(x0 - y0)} more {fr['x'] if x0 > y0 else fr['y']} than {fr['y'] if x0 > y0 else fr['x']}." if x0 != y0 else f"There were as many {fr['x']} as {fr['y']}.",
         lambda c: c[0] - c[1] == x0 - y0),
    ]
    if x0 % k == 0:
        pool.append((f"The number of {fr['x']} was a multiple of {k}.", lambda c: c[0] % k == 0))
    big = [(x, y) for x in range(0, 201) for y in range(0, 201)]
    return finish(rng, 4, f"{fr['where']} How many {fr['x']} were {fr['verb']}?", cases, lambda c: c[0], pool,
                  "Two unknowns need two independent facts, unless one fact pins the count by itself or whole-number limits leave one answer.", big)


# ------------------------------------------------------------------ percent change
CHANGE = [
    dict(what="a company's revenue", unit="thousand dollars"),
    dict(what="the population of a village", unit="people"),
    dict(what="the membership of a sports club", unit="members"),
    dict(what="monthly visits to a website", unit="thousand visits"),
]


def ds_change(rng: R, fr: Frame) -> Q:
    v1 = rng.randint(2, 40) * 10
    v2 = v1 + rng.choice([-1, 1]) * rng.randint(1, 10) * 10
    cases = [(a, b) for a in range(10, 501, 10) for b in range(10, 501, 10)]
    pct_ = F(v2 - v1, v1) * 100
    other = rng.randint(2, 40) * 10
    pool: list[Stmt] = [
        (f"In Year 1, {fr['what']} was {v1} {fr['unit']}.", lambda c: c[0] == v1),
        (f"In Year 2, {fr['what']} was {v2} {fr['unit']}.", lambda c: c[1] == v2),
        (f"From Year 1 to Year 2, {fr['what']} {'rose' if v2 > v1 else 'fell'} by {abs(v2 - v1)} {fr['unit']}.", lambda c: c[1] - c[0] == v2 - v1),
        (f"The ratio of the Year 2 figure to the Year 1 figure was {F(v2, v1).numerator}:{F(v2, v1).denominator}.", lambda c: F(c[1], c[0]) == F(v2, v1)),
        (f"Year 1 and Year 2 together came to {v1 + v2} {fr['unit']}.", lambda c: c[0] + c[1] == v1 + v2),
    ]
    if other != v1:
        pool.append((f"In Year 1 a rival had {other} {fr['unit']}, which was {'more' if other > v1 else 'less'} than this one.",
                     lambda c: (other > c[0]) == (other > v1)))
    return finish(rng, 4, f"By what percent did {fr['what']} change from Year 1 to Year 2?", cases,
                  lambda c: F(c[1] - c[0], c[0]), pool,
                  f"Percent change needs the ratio of Year 2 to Year 1 (here {float(pct_):g}%); a difference alone does not fix it, but a difference with either year does.",
                  [(a, b) for a in range(10, 1501, 10) for b in range(10, 1501, 10)])


# ------------------------------------------------------------------ averages
MEANS = [
    dict(group="the players in a squad", what="age, in years"),
    dict(group="the employees in a department", what="salary, in thousands of dollars"),
    dict(group="the parcels in a delivery", what="weight, in kilograms"),
    dict(group="the runners in a race", what="finishing time, in minutes"),
]


def ds_mean(rng: R, fr: Frame) -> Q:
    n0 = rng.randint(4, 20)
    m0 = rng.randint(20, 60)
    S0 = n0 * m0
    cases = [(n, S) for n in range(2, 31) for S in range(20, 1801)]
    extra = rng.randint(10, 90)
    noun = fr["what"].split(",")[0]
    noun_pl = noun[:-1] + "ies" if noun.endswith("y") and noun[-2] not in "aeiou" else noun + "s"
    pool: list[Stmt] = [
        (f"There are {n0} of them.", lambda c: c[0] == n0),
        (f"The {noun_pl} add up to {S0}.", lambda c: c[1] == S0),
        (f"The total is {S0 - n0 * 10} more than 10 times the number of them.", lambda c: c[1] - 10 * c[0] == S0 - 10 * n0),
    ]
    new_mean = F(S0 + extra, n0 + 1)
    if new_mean.denominator in (1, 2, 4, 5, 10):
        pool.append((f"If one more value of {extra} were included, the mean would be {float(new_mean):g}.",
                     lambda c: F(c[1] + extra, c[0] + 1) == new_mean))
    big = [(n, S) for n in range(2, 61) for S in range(1, 4001)]
    return finish(rng, 5, f"What is the mean {fr['what']}, of {fr['group']}?", cases, lambda c: F(c[1], c[0]), pool,
                  "The mean is total ÷ count; each statement must be tested for whether it fixes that ratio.", big)


# ------------------------------------------------------------------ distance, speed, time
TRIPS = [
    dict(who="A train", what="journey"), dict(who="A cyclist", what="ride"),
    dict(who="A delivery drone", what="flight"), dict(who="A ferry", what="crossing"),
]


def ds_trip(rng: R, fr: Frame) -> Q:
    while True:
        s0, t0 = rng.randint(4, 30) * 5, rng.randint(1, 8)
        d0 = s0 * t0
        k = rng.choice([5, 10, 20])
        t_fast = F(d0, s0 + k)
        if t_fast.denominator in (1, 2, 4, 5):
            break
    # Speeds in half km/h and times in tenths of an hour (scaled to integers), so a statement
    # is never "sufficient" only because speeds or times were assumed to be whole numbers.
    cases = [(s2, t10) for s2 in range(2, 301) for t10 in range(1, 121)]
    S0, T0 = 2 * s0, 10 * t0
    D20 = S0 * T0  # 20 × distance
    TF10 = t_fast * 10
    pool: list[Stmt] = [
        (f"The {fr['what']} covered {d0} km.", lambda c: c[0] * c[1] == D20),
        (f"The average speed was {s0} km/h.", lambda c: c[0] == S0),
        (f"At {k} km/h faster, the same distance would have taken {float(t_fast):g} hours.",
         lambda c: c[0] * c[1] == TF10 * (c[0] + 2 * k)),
        (f"The {fr['what']} took less than {t0 + 1} hours.", lambda c: c[1] < 10 * (t0 + 1)),
    ]
    return finish(rng, 5, f"{fr['who']} travelled at a constant speed. How many hours did the {fr['what']} take?", cases,
                  lambda c: c[1], pool, "Time = distance ÷ speed. One fact about speed or distance alone is not enough unless it fixes both.",
                  [(s2, t10) for s2 in range(1, 601) for t10 in range(1, 241)])


# ------------------------------------------------------------------ ages
PEOPLE = [
    dict(a="Ravi", b="his sister Mina"), dict(a="Ms Chen", b="her daughter"),
    dict(a="The older of two oak trees", b="the younger one"), dict(a="Carlos", b="his nephew"),
]


def ds_ages(rng: R, fr: Frame) -> Q:
    while True:
        b0 = rng.randint(2, 30)
        k = rng.randint(2, 4)
        a0 = k * b0
        n = rng.randint(2, 15)
        m = F(a0 + n, b0 + n)
        if m.denominator == 1 and a0 <= 90:
            break
    cases = [(a, b) for a in range(1, 91) for b in range(1, 91)]
    pool: list[Stmt] = [
        (f"{fr['a']} is {k} times as old as {fr['b']}.", lambda c: c[0] == k * c[1]),
        (f"Their ages add up to {a0 + b0}.", lambda c: c[0] + c[1] == a0 + b0),
        (f"In {n} years, {fr['a'][0].lower() + fr['a'][1:] if fr['a'].startswith('The') else fr['a']} will be {m} times as old as {fr['b']}.",
         lambda c: c[0] + n == m * (c[1] + n)),
        (f"{fr['a']} is {a0 - b0} years older than {fr['b']}.", lambda c: c[0] - c[1] == a0 - b0),
    ]
    return finish(rng, 4, f"How old is {fr['a'][0].lower() + fr['a'][1:] if fr['a'].startswith('The') else fr['a']}, in years?", cases,
                  lambda c: c[0], pool, "Each relation is one equation in two ages; two different relations fix both, one does not.",
                  [(a, b) for a in range(1, 201) for b in range(1, 201)])


# ------------------------------------------------------------------ divisibility (yes or no)
NUMBERS = [
    dict(n="the number of students in a year group", sym="n"), dict(n="the number of pages in a manual", sym="p"),
    dict(n="a positive integer code", sym="k"), dict(n="the number of seats in a hall", sym="s"),
]


def ds_divisible(rng: R, fr: Frame) -> Q:
    d = rng.choice([6, 12, 15, 10, 20])
    a, b = {6: (2, 3), 12: (4, 3), 15: (3, 5), 10: (2, 5), 20: (4, 5)}[d]
    true_n = rng.choice([d * rng.randint(2, 20), a * rng.randint(2, 40), b * rng.randint(2, 30)])
    cases = list(range(1, 601))
    s = fr["sym"]
    pool: list[Stmt] = []
    if true_n % a == 0:
        pool.append((f"{s} is divisible by {a}.", lambda c: c % a == 0))
    if true_n % b == 0:
        pool.append((f"{s} is divisible by {b}.", lambda c: c % b == 0))
    if true_n % (a * a) == 0 or (true_n * true_n) % (d * d) == 0:
        pool.append((f"{s}^2 is divisible by {d * d}.", lambda c: (c * c) % (d * d) == 0))
    if true_n % 2 == 0:
        pool.append((f"{s} is even.", lambda c: c % 2 == 0))
    g = true_n - rng.randint(1, 9)
    pool.append((f"{s} is greater than {g}.", lambda c: c > g))
    pool.append((f"{s} + {d} is divisible by {d}." if true_n % d == 0 else f"{s} leaves a remainder of {true_n % d} when divided by {d}.",
                 lambda c: c % d == true_n % d))
    if len(pool) < 2:
        raise ValueError("pool")
    return finish(rng, 4, f"Let {s} be {fr['n']}. Is {s} divisible by {d}?", cases, lambda c: c % d == 0, pool,
                  f"{d} = {a} × {b} with no common factor, so {s} is divisible by {d} exactly when it is divisible by both {a} and {b}.",
                  list(range(1, 3001)))


# ------------------------------------------------------------------ rectangles
RECTS = [
    dict(thing="a rectangular garden", unit="m"), dict(thing="a rectangular room", unit="m"),
    dict(thing="a rectangular screen", unit="cm"), dict(thing="a rectangular field", unit="m"),
]


def ds_rect(rng: R, fr: Frame) -> Q:
    l0, w0 = rng.choice([(4, 3), (8, 6), (12, 5), (15, 8), (12, 9), (24, 7), (16, 12), (20, 15), (10, 4), (9, 6), (14, 6)])
    cases = [(lv, wv) for lv in range(1, 41) for wv in range(1, 41) if lv >= wv]
    u = fr["unit"]
    pool: list[Stmt] = [
        (f"Its perimeter is {2 * (l0 + w0)} {u}.", lambda c: c[0] + c[1] == l0 + w0),
        (f"Its length is {l0 - w0} {u} more than its width.", lambda c: c[0] - c[1] == l0 - w0),
        (f"Its length is {F(l0, w0)} times its width." if F(l0, w0).denominator == 1 else f"The ratio of its length to its width is {F(l0, w0).numerator}:{F(l0, w0).denominator}.",
         lambda c: F(c[0], c[1]) == F(l0, w0)),
    ]
    dg = math.isqrt(l0 * l0 + w0 * w0)
    if dg * dg == l0 * l0 + w0 * w0:
        pool.append((f"Its diagonal is {dg} {u}.", lambda c: c[0] ** 2 + c[1] ** 2 == dg * dg))
    pool.append((f"Its width is {w0} {u}.", lambda c: c[1] == w0))
    return finish(rng, 4, f"What is the area of {fr['thing']}, in square {u}? (Its sides are whole numbers of {u}.)", cases,
                  lambda c: c[0] * c[1], pool, "Area needs both sides. Check whether the facts, with whole-number sides, leave one pair.",
                  [(lv, wv) for lv in range(1, 151) for wv in range(1, 151) if lv >= wv])


# ------------------------------------------------------------------ overlapping groups
OVERLAP = [
    dict(n="members of a club", a="play tennis", b="play golf"),
    dict(n="students in a class", a="speak French", b="speak Spanish"),
    dict(n="households on a street", a="own a cat", b="own a dog"),
    dict(n="employees at a firm", a="cycle to work", b="take the train some days"),
]


def ds_overlap(rng: R, fr: Frame) -> Q:
    N = rng.randint(3, 8) * 10
    while True:
        A, B = rng.randint(5, N - 5), rng.randint(5, N - 5)
        both = rng.randint(max(0, A + B - N), min(A, B))
        if both > 0:
            break
    nei = N - A - B + both
    cases = [(a, b, x) for a in range(0, N + 1) for b in range(0, N + 1) for x in range(0, min(a, b) + 1) if a + b - x <= N]
    pool: list[Stmt] = [
        (f"{A} of them {fr['a']}.", lambda c: c[0] == A),
        (f"{B} of them {fr['b']}.", lambda c: c[1] == B),
        (f"{nei} of them do neither." if nei else "Every one of them does at least one of the two.", lambda c: N - c[0] - c[1] + c[2] == nei),
        (f"{A + B} is the sum of the number who {fr['a']} and the number who {fr['b']}.", lambda c: c[0] + c[1] == A + B),
        (f"{A - both} of them {fr['a']} but do not {fr['b'].split(' ', 1)[0]} {fr['b'].split(' ', 1)[1]}.", lambda c: c[0] - c[2] == A - both),
    ]
    return finish(rng, 5, f"Of the {N} {fr['n']}, how many both {fr['a']} and {fr['b']}?", cases, lambda c: c[2], pool,
                  f"Use total = (first) + (second) - (both) + (neither), with total {N}.")


TEMPLATES: list[tuple[Callable[[R, Frame], Q], list[Frame]]] = [
    (ds_kinds, KINDS), (ds_change, CHANGE), (ds_mean, MEANS), (ds_trip, TRIPS), (ds_ages, PEOPLE),
    (ds_divisible, NUMBERS), (ds_rect, RECTS), (ds_overlap, OVERLAP),
]
_ = random

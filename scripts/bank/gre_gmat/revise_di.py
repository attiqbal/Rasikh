"""Data Insights revisions of 2026-12-04 (GMAT content audit S6, F6 and F7).

Re-draws the generated Data Sufficiency and Two-Part families whose answer keys piled up on one
letter, and rewrites the six `ds_compare` items whose two statements said the same thing. Every
draw is keyed by enumeration (`ds_key`) or by trying every option pair, never by hand.

A published question is immutable (invariant 4), so each result is a new version of an existing
question id; `revise.py` stamps it draft. Nothing here imports the old generators' random streams,
so the committed v1 items still rebuild byte for byte.
"""
from __future__ import annotations

import hashlib
import math
import random
from collections.abc import Callable
from fractions import Fraction
from typing import Any

from common import F, LETTERS, Q, ds_key, num
from di import DS_EXPL, ds
from ds_frames import OVERLAP, PEOPLE, TRIPS

R = random.Random
Stmt = tuple[str, Callable[[Any], bool]]


def rng_for(label: str) -> R:
    return random.Random(int(hashlib.sha256(label.encode()).hexdigest()[:12], 16))


def lower_first(s: str) -> str:
    return s[0].lower() + s[1:] if s.startswith("The") else s


# ------------------------------------------------------------------ ds_compare: six distinct items
# (stem, statement 1, statement 2, key). Statements differ in what they say; the key is verified
# by enumeration over halves in verify_compare().
COMPARE = [
    ("Is x > y?", "x - y = 4", "x + y = 10", "A"),
    ("Is x > y?", "x + y = 10", "x = 3y", "C"),
    ("Is x > y?", "x + y > 0", "y > -3", "E"),
    ("Is x > y?", "x^2 = y^2 + 9", "y - x = 3", "B"),
    ("Is x > y?", "x - y = 5", "3x = 3y + 15", "D"),
    ("Is x > y?", "x > 3", "y < 3", "C"),
]
_PRED: dict[str, Callable[[Fraction, Fraction], bool]] = {
    "x - y = 4": lambda x, y: x - y == 4, "x + y = 10": lambda x, y: x + y == 10,
    "x = 3y": lambda x, y: x == 3 * y, "x + y > 0": lambda x, y: x + y > 0, "y > -3": lambda x, y: y > -3,
    "x^2 = y^2 + 9": lambda x, y: x * x == y * y + 9, "y - x = 3": lambda x, y: y - x == 3,
    "x - y = 5": lambda x, y: x - y == 5, "3x = 3y + 15": lambda x, y: 3 * x == 3 * y + 15,
    "x > 3": lambda x, y: x > 3, "y < 3": lambda x, y: y < 3,
}
_WHY = {
    "A": "Statement (1) fixes x - y, so it fixes the order; statement (2) is a sum, which does not.",
    "B": "Statement (2) gives y - x = 3, so x < y, a definite No. Statement (1) allows x = 5, y = 4 and x = -5, y = 4.",
    "C": "Each statement alone allows both orders. Together they pin x and y down to one side of each other.",
    "D": "Statement (1) says x is 5 more than y, and statement (2) says the same thing after dividing by 3; each alone gives a definite Yes.",
    "E": "Both statements allow x = 5, y = 1 (Yes) and x = -1, y = 2 (No), so even together the order is not fixed.",
}


def verify_compare() -> None:
    cases = [(Fraction(a, 2), Fraction(b, 2)) for a in range(-80, 81) for b in range(-80, 81)]
    for _stem, t1, t2, key in COMPARE:
        got = ds_key(cases, lambda c: c[0] > c[1], lambda c: _PRED[t1](*c), lambda c: _PRED[t2](*c))
        assert got == key, (t1, t2, got, key)


# ------------------------------------------------------------------ re-drawn DS families
def _finish(rng: R, diff: int, stem: str, cases: list[Any], question: Callable[[Any], Any],
            pool: list[Stmt], why: str, want: str, big: list[Any] | None = None) -> Q | None:
    s1, s2 = rng.sample(pool, 2)
    key = ds_key(cases, question, s1[1], s2[1])
    if key != want:
        return None
    if big is not None and ds_key(big, question, s1[1], s2[1]) != key:
        return None
    return ds(diff + (1 if key in "CE" else 0), stem, s1[0], s2[0], key, why)


def ds_ages(rng: R, fr: dict[str, Any], want: str) -> Q:
    for _ in range(4000):
        b0 = rng.randint(2, 30)
        k = rng.randint(2, 4)
        a0 = k * b0
        n = rng.randint(2, 15)
        m = F(a0 + n, b0 + n)
        if m.denominator != 1 or a0 > 90:
            continue
        a = lower_first(fr["a"])
        a_cap, b = fr["a"], fr["b"]
        cases = [(x, y) for x in range(1, 91) for y in range(1, 91)]
        young = b0 + rng.randint(3, 12)
        pool: list[Stmt] = [
            (f"{a_cap} is {k} times as old as {b}.", lambda c: c[0] == k * c[1]),
            (f"Their ages add up to {a0 + b0}.", lambda c: c[0] + c[1] == a0 + b0),
            (f"In {n} years, {a} will be {m} times as old as {b}.", lambda c: c[0] + n == m * (c[1] + n)),
            (f"{a_cap} is {a0 - b0} years older than {b}.", lambda c: c[0] - c[1] == a0 - b0),
            (f"{a_cap} is {k} times as old as {b}, and {b} is {b0}.", lambda c: c[0] == k * c[1] and c[1] == b0),
            (f"The square of {a}'s age is {a0 * a0}.", lambda c: c[0] * c[0] == a0 * a0),
            (f"{a_cap} is more than {b0} years older than {b}.", lambda c: c[0] - c[1] > b0),
            (f"{b[0].upper() + b[1:]} is younger than {young}.", lambda c: c[1] < young),
        ]
        q = _finish(rng, 4, f"How old is {a}, in years?", cases, lambda c: c[0], pool,
                    "Each relation is one equation in two ages; two different relations fix both, one does not.",
                    want, [(x, y) for x in range(1, 201) for y in range(1, 201)])
        if q is not None:
            return q
    raise RuntimeError("ds_ages")


def ds_overlap(rng: R, fr: dict[str, Any], want: str) -> Q:
    for _ in range(4000):
        N = rng.randint(3, 8) * 10
        A, B = rng.randint(5, N - 5), rng.randint(5, N - 5)
        both = rng.randint(max(0, A + B - N), min(A, B))
        if both <= 0:
            continue
        nei = N - A - B + both
        cases = [(x, y, z) for x in range(0, N + 1) for y in range(0, N + 1)
                 for z in range(0, min(x, y) + 1) if x + y - z <= N]
        extra = rng.randint(2, 6)
        pool: list[Stmt] = [
            (f"{A} of them {fr['a']}.", lambda c: c[0] == A),
            (f"{B} of them {fr['b']}.", lambda c: c[1] == B),
            (f"{nei} of them do neither." if nei else "Every one of them does at least one of the two.",
             lambda c: N - c[0] - c[1] + c[2] == nei),
            (f"{A + B} is the sum of the number who {fr['a']} and the number who {fr['b']}.", lambda c: c[0] + c[1] == A + B),
            (f"{A - both} of them {fr['a']} but do not {fr['b'].split(' ', 1)[0]} {fr['b'].split(' ', 1)[1]}.",
             lambda c: c[0] - c[2] == A - both),
            (f"Twice the number who do both is {2 * both}.", lambda c: 2 * c[2] == 2 * both),
            (f"The number who do both, increased by {extra}, is {both + extra}.", lambda c: c[2] + extra == both + extra),
            (f"At least {max(1, both - 1)} of them do both.", lambda c: c[2] >= max(1, both - 1)),
            (f"No more than {both + 2} of them do both.", lambda c: c[2] <= both + 2),
        ]
        q = _finish(rng, 5, f"Of the {N} {fr['n']}, how many both {fr['a']} and {fr['b']}?", cases,
                    lambda c: c[2], pool, f"Use total = (first) + (second) - (both) + (neither), with total {N}.", want)
        if q is not None:
            return q
    raise RuntimeError("ds_overlap")


def ds_trip(rng: R, fr: dict[str, Any], want: str) -> Q:
    cases = [(s2, t10) for s2 in range(2, 301) for t10 in range(1, 121)]
    for _ in range(4000):
        s0, t0 = rng.randint(4, 30) * 5, rng.randint(1, 8)
        d0 = s0 * t0
        k = rng.choice([5, 10, 20])
        t_fast = F(d0, s0 + k)
        if t_fast.denominator not in (1, 2, 4, 5):
            continue
        S0, T0 = 2 * s0, 10 * t0
        D20 = S0 * T0
        TF10 = t_fast * 10
        pool: list[Stmt] = [
            (f"The {fr['what']} covered {d0} km.", lambda c: c[0] * c[1] == D20),
            (f"The average speed was {s0} km/h.", lambda c: c[0] == S0),
            (f"At {k} km/h faster, the same distance would have taken {float(t_fast):g} hours.",
             lambda c: c[0] * c[1] == TF10 * (c[0] + 2 * k)),
            (f"The {fr['what']} took less than {t0 + 1} hours.", lambda c: c[1] < 10 * (t0 + 1)),
            (f"The {fr['what']} took {t0 * 60} minutes.", lambda c: c[1] == T0),
            (f"Twice the time taken, plus 1 hour, is {2 * t0 + 1} hours.", lambda c: 2 * c[1] + 10 == 2 * T0 + 10),
            (f"The distance covered was {d0 * 1000} meters.", lambda c: c[0] * c[1] == D20),
            (f"The {fr['what']} took more than {t0 - 1 if t0 > 1 else '0.5'} hours.",
             lambda c: c[1] > (10 * (t0 - 1) if t0 > 1 else 5)),
            (f"The average speed was more than {s0 - 5} km/h.", lambda c: c[0] > 2 * (s0 - 5)),
        ]
        q = _finish(rng, 5, f"{fr['who']} travelled at a constant speed. How many hours did the {fr['what']} take?", cases,
                    lambda c: c[1], pool,
                    "Time = distance ÷ speed. One fact about speed or distance alone is not enough unless it fixes both.",
                    want, [(s2, t10) for s2 in range(1, 601) for t10 in range(1, 241)])
        if q is not None:
            return q
    raise RuntimeError("ds_trip")


# ------------------------------------------------------------------ re-drawn two-part families
def _two_part(rng: R, diff: int, stem: str, cols: list[str], true: tuple[Fraction, Fraction],
              wrongs: list[Fraction], cond: Callable[[Fraction, Fraction], bool], expl: str,
              want_pairs: set[str] | None = None) -> Q | None:
    """Six options that contain both true values and four wrong ones chosen at random, so the
    correct pair sits in a different place each time. Exactly one pair of options must satisfy cond."""
    pool = sorted({w for w in wrongs if w > 0 and w not in true})
    if len(pool) < 4:
        return None
    opts = sorted({*true, *rng.sample(pool, 4)})
    if len(opts) != 6:
        return None
    pairs = [(i, j) for i in range(6) for j in range(6) if cond(opts[i], opts[j])]
    if len(pairs) != 1:
        return None
    i, j = pairs[0]
    key = f"{LETTERS[i]}|{LETTERS[j]}"
    if want_pairs is not None and key in want_pairs:
        return None
    return Q(diff, stem, expl, kind="seq", key=key, options=[num(o) for o in opts],
             extra={"answer_type": "two_part_analysis", "columns": cols}, check="tried every pair of options")


def tp_profit(rng: R, avoid: set[str]) -> Q:
    for _ in range(4000):
        cost = rng.randint(2, 20) * 10
        m = rng.choice([20, 25, 40, 50])
        price = F(cost * (100 + m), 100)
        if price.denominator != 1:
            continue
        profit = price - cost
        wrongs = [F(cost), price, profit, price + profit, F(cost * m, 50), F(cost) - 10, F(cost) + 10,
                  profit + 10, profit * 2, F(cost, 2), price - 10, price + 20, profit + 5, F(cost) - 20]
        q = _two_part(rng, 3, f"A retailer sells a jacket for {m}% more than it paid for it. Select the amount the retailer paid and the amount of its profit on the sale, if the selling price was ${num(price)}.",
                      ["Amount paid ($)", "Profit ($)"], (F(cost), profit), wrongs,
                      lambda u, v: u * (100 + m) == price * 100 and v == price - u,
                      f"Cost × {1 + m / 100} = {num(price)}, so the cost is {cost} and the profit is {num(profit)}.", avoid)
        if q is not None:
            return q
    raise RuntimeError("tp_profit")


def tp_rates(rng: R, avoid: set[str]) -> Q:
    for _ in range(4000):
        a, b = rng.randint(2, 15), rng.randint(2, 15)
        t = F(a * b, a + b)
        if not (a < b and t.denominator <= 4):
            continue
        k = b - a
        wrongs = [t, F(a + 1), F(b + 1), F(a + b), F(a - 1), F(b - 1), F(b + 2), F(a + 2), F(2 * a), F(b * 2), F(a * b), F(a + b, 2)]
        q = _two_part(rng, 6, f"Working alone, printer P takes {k} hours less than printer Q to print a report. Working together, they take {num(t)} hours. Select the time, in hours, that P takes alone and the time that Q takes alone.",
                      ["P alone", "Q alone"], (F(a), F(b)), wrongs,
                      lambda u, v: u > 0 and v > 0 and v - u == k and u * v == t * (u + v),
                      f"1/{a} + 1/{b} = {num(1 / t)}, and {b} - {a} = {k}.", avoid)
        if q is not None:
            return q
    raise RuntimeError("tp_rates")


FAMILIES: dict[str, tuple[Callable[..., Q], list[dict[str, Any]]]] = {
    "ds_ages": (ds_ages, PEOPLE), "ds_overlap": (ds_overlap, OVERLAP), "ds_trip": (ds_trip, TRIPS),
}

# Keys wanted for the twelve items of a family, in id order: D and A are the least used in the
# generated Data Sufficiency bank, so they come first.
KEY_PLAN = {
    "ds_ages": "DAEBCDEABDCE", "ds_overlap": "ADBECDAEBDEC", "ds_trip": "EDABDCAEBDCE",
}
_ = (math, DS_EXPL)

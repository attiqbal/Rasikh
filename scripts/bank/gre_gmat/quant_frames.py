"""Story templates with several wordings ("frames") each, for wording variety.

The first templates (quant.py) keep one wording per template, so their variants are near
clones. Here each template has several frames: different situations, names and question
wording around the same mathematics. Each frame is its own clone group, so one practice test
can hold one item from every frame. Keys are computed exactly, by Fractions or by search.

REGISTRY rows: (template, GRE skill or None, GRE format, GMAT skill or None).
"""
from __future__ import annotations

import math
import random
from fractions import Fraction
from itertools import combinations, permutations
from typing import Any

from common import F, Q, dec, money, num, terminates
from quant import pct, pick, table

R = random.Random
Frame = dict[str, Any]


def pc(v: Any) -> str:
    return pct(F(v))


def hours(v: Any) -> str:
    v = F(v)
    return num(v) if v.denominator == 1 or not terminates(v, 2) else dec(v, 2)


# ------------------------------------------------------------------ percents, ratios, money
DISCOUNT_TAX = [
    dict(item="jacket", where="A clothing shop marks a jacket at {p}", act="takes {d}% off"),
    dict(item="laptop", where="An online store lists a laptop at {p}", act="offers a {d}% discount"),
    dict(item="concert ticket", where="A concert ticket has a face price of {p}", act="gives members {d}% off"),
    dict(item="bicycle", where="A bike shop prices a bicycle at {p}", act="reduces the price by {d}%"),
    dict(item="sofa", where="A furniture store tags a sofa at {p}", act="cuts the tag price by {d}%"),
]


def discount_tax(rng: R, fr: Frame) -> Q:
    p = rng.randint(4, 40) * 25
    d = pick(rng, [10, 15, 20, 25, 30, 40])
    t = pick(rng, [5, 8, 10, 6])
    ans = F(p) * (100 - d) / 100 * (100 + t) / 100
    where = fr["where"].format(p=money(p))
    act = fr["act"].format(d=d)
    return Q(4, f"{where} and {act}. A sales tax of {t}% is then added to the reduced price. "
             f"What does a customer pay in total for the {fr['item']}?"
             + ("" if (ans * 100).denominator == 1 else " Round to the nearest cent."),
             f"Reduced price: {money(p)} × {100 - d}/100 = {money(F(p) * (100 - d) / 100)}. "
             f"With tax: × {100 + t}/100 = {money(ans)}.",
             answer=ans, show=money,
             wrong=[F(p) * (100 - d + t) / 100, F(p) * (100 - d) / 100, F(p) * (100 + t) / 100,
                    F(p) * (100 - d) / 100 + t, F(p) - d + t],
             steps=[f"{money(p)} × {(100 - d) / 100:g} = {money(F(p) * (100 - d) / 100)}.",
                    f"× {(100 + t) / 100:g} = {money(ans)}."])


TWO_CHANGES = [
    dict(what="The population of a town", unit="year", a="grew", b="grew"),
    dict(what="The number of subscribers to an app", unit="month", a="rose", b="rose"),
    dict(what="A company's annual revenue", unit="year", a="increased", b="increased"),
    dict(what="The number of visitors to a museum", unit="season", a="went up", b="went up"),
    dict(what="The price of a share", unit="week", a="climbed", b="climbed"),
]


def two_changes(rng: R, fr: Frame) -> Q:
    a = pick(rng, [10, 20, 25, 30, 40, 50])
    b = pick(rng, [-20, -10, 10, 20, 25, -25])
    total = (F(100 + a) * (100 + b) / 100) - 100
    bw = (fr["b"] if b > 0 else "fell") + f" by {abs(b)}%"
    return Q(5 if b < 0 else 4,
             f"{fr['what']} {fr['a']} by {a}% in one {fr['unit']} and then {bw} in the next {fr['unit']}. "
             f"By what percent did it change over the two {fr['unit']}s? (A negative answer is a decrease.)",
             f"Multiply the factors: {(100 + a) / 100:g} × {(100 + b) / 100:g} = {float((100 + total) / 100):g}, "
             f"a change of {pc(total)}.",
             answer=total, show=pc, wrong=[a + b, a - b, a * b / F(100), total + 5, -total],
             lo=-100, steps=[f"{(100 + a) / 100:g} × {(100 + b) / 100:g} = {float((100 + total) / 100):g}.",
                             f"Change: {pc(total)}."])


SHARES = [
    dict(lead="Three friends, Ana, Ben and Cara, split a prize of {T} in the ratio {r}.", ask="How much does Cara get?", money=True),
    dict(lead="A charity divides a budget of {T} among its food, housing and education programmes in the ratio {r}.", ask="How much goes to education?", money=True),
    dict(lead="A gardener plants {T} seeds in three beds in the ratio {r}.", ask="How many seeds go in the third bed?", money=False),
    dict(lead="{T} volunteers are assigned to morning, afternoon and evening shifts in the ratio {r}.", ask="How many work the evening shift?", money=False),
    dict(lead="A school orders {T} books for three year groups in the ratio {r}.", ask="How many books does the third year group get?", money=False),
]


def ratio_shares(rng: R, fr: Frame) -> Q:
    a, b, c = rng.sample(range(1, 9), 3)
    k = rng.randint(3, 40) * (10 if fr["money"] else 1)
    T = (a + b + c) * k
    ans = c * k
    show = money if fr["money"] else num
    return Q(3 if k < 20 else 4, fr["lead"].format(T=show(T), r=f"{a}:{b}:{c}") + " " + fr["ask"],
             f"There are {a} + {b} + {c} = {a + b + c} parts, each worth {show(T)}/{a + b + c} = {show(k)}. "
             f"The third share is {c} parts: {show(ans)}.",
             answer=ans, show=show, wrong=[a * k, b * k, F(T, c), T // 3, (a + b) * k],
             steps=[f"Parts: {a + b + c}.", f"One part: {show(k)}.", f"{c} parts: {show(ans)}."])


RATIO_CHANGE = [
    dict(a="boys", b="girls", where="in a chess club", add="{k} more boys join"),
    dict(a="red marbles", b="blue marbles", where="in a jar", add="{k} red marbles are added"),
    dict(a="cats", b="dogs", where="at an animal shelter", add="{k} more cats arrive"),
    dict(a="novels", b="textbooks", where="on a shelf", add="{k} novels are added"),
    dict(a="vans", b="cars", where="in a car park", add="{k} more vans park"),
]


def ratio_change(rng: R, fr: Frame) -> Q:
    while True:
        a, b = rng.randint(1, 7), rng.randint(2, 9)
        if math.gcd(a, b) != 1 or a == b:
            continue
        m, k = rng.randint(2, 9), rng.randint(2, 20)
        A, B = a * m, b * m
        new = F(A + k, B)
        if new.denominator != 1 and new != F(a, b) and new.numerator < 40 and new.denominator < 40:
            break
    c, d = new.numerator, new.denominator
    return Q(5, f"The ratio of {fr['a']} to {fr['b']} {fr['where']} is {a}:{b}. After {fr['add'].format(k=k)}, "
             f"the ratio is {c}:{d}. How many {fr['b']} are there?",
             f"Let there be {a}m {fr['a']} and {b}m {fr['b']}. Then ({a}m + {k})/({b}m) = {c}/{d}, so "
             f"{d}({a}m + {k}) = {c}({b}m), giving m = {m} and {B} {fr['b']}.",
             answer=B, wrong=[A, A + k, B + k, m, b * (m + 1), c * m],
             steps=[f"{fr['a']}: {a}m, {fr['b']}: {b}m.", f"{d}({a}m + {k}) = {c} × {b}m.", f"m = {m}, so {B}."])


NESTED = [
    dict(n="{N} employees at a firm", a="work remotely", b="are managers", who="remote managers"),
    dict(n="{N} students at a college", a="study a science", b="are in their final year", who="final-year science students"),
    dict(n="{N} people who answered a survey", a="own a car", b="drive to work every day", who="people who drive to work every day"),
    dict(n="{N} trees in an orchard", a="are apple trees", b="are certified organic", who="organic apple trees"),
    dict(n="{N} members of a gym", a="take classes", b="take more than two classes a week", who="members who take more than two classes a week"),
]


def nested_percent(rng: R, fr: Frame) -> Q:
    while True:
        N = rng.randint(4, 30) * 100
        x, y = pick(rng, [20, 25, 30, 40, 45, 60, 75]), pick(rng, [10, 20, 25, 30, 40, 50, 60])
        ans = F(N) * x * y / 10000
        if ans.denominator == 1:
            break
    return Q(4, f"Of the {fr['n'].format(N=f'{N:,}')}, {x}% {fr['a']}. Of those, {y}% {fr['b']}. "
             f"How many are {fr['who']}?",
             f"{x}% of {N:,} is {N * x // 100:,}; {y}% of that is {num(ans)}.",
             answer=ans, wrong=[F(N) * (x + y) / 100, F(N) * y / 100, F(N) * x / 100, F(N) * abs(x - y) / 100, ans * 10],
             steps=[f"{N:,} × {x / 100:g} = {N * x // 100:,}.", f"× {y / 100:g} = {num(ans)}."])


REVERSE = [
    dict(lead="After a rise of {p}%, the monthly rent of a flat is {V}.", ask="What was the rent before the rise?", up=True),
    dict(lead="In a sale, a camera costs {V}, which is {p}% less than its usual price.", ask="What is the usual price?", up=False),
    dict(lead="After a {p}% pay rise, Dev earns {V} a month.", ask="What did Dev earn a month before the rise?", up=True),
    dict(lead="A club cut its membership fee by {p}% to {V}.", ask="What was the fee before the cut?", up=False),
    dict(lead="A used car sold for {V}, which was {p}% less than its owner paid for it.", ask="What did the owner pay?", up=False),
]


def reverse_percent_story(rng: R, fr: Frame) -> Q:
    p = pick(rng, [10, 20, 25, 40, 50, 15, 30])
    while True:
        orig = rng.randint(4, 80) * 50
        V = F(orig) * (100 + p if fr["up"] else 100 - p) / 100
        if V.denominator == 1:
            break
    sign = 1 if fr["up"] else -1
    return Q(5, fr["lead"].format(p=p, V=money(V)) + " " + fr["ask"],
             f"{money(V)} is {100 + sign * p}% of the original, so the original is {money(V)} ÷ {(100 + sign * p) / 100:g} = {money(orig)}.",
             answer=orig, show=money,
             wrong=[V - sign * V * p / 100, V * (100 - sign * p) / 100, V - sign * p, V + sign * F(orig) * p / 50],
             steps=[f"{money(V)} = {(100 + sign * p) / 100:g} × original.", f"Original = {money(orig)}."])


MARKUP = [
    dict(who="A shop buys a lamp for {C}", how="marks it up by {m}%", then="later sells it at {d}% off the marked price"),
    dict(who="A baker makes a wedding cake that costs {C} to produce", how="sets the price {m}% above cost", then="gives a {d}% discount to a regular customer"),
    dict(who="A dealer pays {C} for a painting", how="lists it at {m}% above that", then="accepts an offer {d}% below the list price"),
    dict(who="A printer spends {C} producing a batch of posters", how="prices the batch {m}% above cost", then="sells it for {d}% less than that price"),
]


def markup_profit(rng: R, fr: Frame) -> Q:
    while True:
        C = rng.randint(4, 60) * 20
        m, d = pick(rng, [20, 25, 40, 50, 60, 80]), pick(rng, [10, 20, 25])
        sale = F(C) * (100 + m) / 100 * (100 - d) / 100
        if sale.denominator == 1 and sale != C:
            break
    prof = sale - C
    return Q(5, f"{fr['who'].format(C=money(C))}, {fr['how'].format(m=m)} and {fr['then'].format(d=d)}. "
             f"What is the profit? (A negative answer is a loss.)",
             f"Marked price: {money(F(C) * (100 + m) / 100)}. Sale price: {money(sale)}. Profit: {money(sale)} - {money(C)} = {money(prof)}.",
             answer=prof, show=lambda v: money(v) if F(v) >= 0 else "-" + money(-F(v)),
             wrong=[F(C) * (m - d) / 100, F(C) * m / 100, sale, prof + F(C) * d / 100, -prof],
             lo=-C, steps=[f"{money(C)} × {(100 + m) / 100:g} = {money(F(C) * (100 + m) / 100)}.",
                           f"× {(100 - d) / 100:g} = {money(sale)}.", f"Profit = {money(prof)}."])


MIXTURE = [
    dict(a="a juice that is {p}% sugar", b="a juice that is {q}% sugar", mix="a blend that is {r}% sugar", unit="litres"),
    dict(a="an alloy that is {p}% copper", b="an alloy that is {q}% copper", mix="an alloy that is {r}% copper", unit="kilograms"),
    dict(a="a salt solution of {p}% strength", b="a salt solution of {q}% strength", mix="a solution of {r}% strength", unit="litres"),
    dict(a="a fertiliser that is {p}% nitrogen", b="a fertiliser that is {q}% nitrogen", mix="a fertiliser that is {r}% nitrogen", unit="kilograms"),
]


def mixture_story(rng: R, fr: Frame) -> Q:
    while True:
        p, q = sorted(rng.sample([5, 10, 15, 20, 25, 30, 40, 50, 60], 2))
        T = rng.randint(2, 12) * 10
        x = rng.randint(1, T - 1)
        r = F(p * x + q * (T - x), T)
        if r.denominator == 1 and p < r < q:
            break
    u = fr["unit"]
    return Q(6, f"How many {u} of {fr['a'].format(p=p)} must be mixed with {fr['b'].format(q=q)} "
             f"to make {T} {u} of {fr['mix'].format(r=r)}?",
             f"Let x be the {u} of the {p}% kind. {p}x + {q}({T} - x) = {r} × {T}, so {q - p}x = {q * T - r * T}, x = {x}.",
             answer=x, wrong=[T - x, F(T, 2), F(T * (r - p), q - p), x + 5, abs(x - 5)],
             lo=1, hi=T - 1,
             steps=[f"{p}x + {q}({T} - x) = {r * T}.", f"{q - p}x = {(q - r) * T}.", f"x = {x}."])


# ------------------------------------------------------------------ rates and work
WORK = [
    dict(a="One painter", b="a second painter", job="paint a hall", verb="painting"),
    dict(a="An old printer", b="a new printer", job="print a report run", verb="printing"),
    dict(a="Pump A", b="pump B", job="empty a flooded basement", verb="pumping"),
    dict(a="One harvester", b="a second harvester", job="harvest a field", verb="working"),
    dict(a="One server", b="a second server", job="process a batch of files", verb="running"),
]


def combined_work_story(rng: R, fr: Frame) -> Q:
    while True:
        a, b = sorted(rng.sample(range(2, 21), 2))
        t = F(a * b, a + b)
        if t.denominator <= 12:
            break
    return Q(4 if t.denominator == 1 else 5,
             f"{fr['a']} can {fr['job']} in {a} hours, and {fr['b']} can do it in {b} hours. "
             f"Both {fr['verb']} together at those rates, how many hours does the job take?",
             f"Rates add: 1/{a} + 1/{b} = {num(F(1, a) + F(1, b))} of the job per hour, so the time is {num(t)} hours.",
             answer=t, wrong=[F(a + b, 2), b - a, F(a + b, 4), a, F(b, 2)],
             steps=[f"1/{a} + 1/{b} = {num(F(1, a) + F(1, b))}.", f"Time = {num(t)} hours."])


MEET = [
    dict(a="Two trains", start="leave stations {D} km apart at the same time and travel toward each other",
         sp="at {u} km/h and {v} km/h"),
    dict(a="Two cyclists", start="start {D} km apart at the same moment and ride toward each other",
         sp="at {u} km/h and {v} km/h"),
    dict(a="Two ferries", start="leave opposite shores of a lake {D} km across at noon, heading toward each other",
         sp="at {u} km/h and {v} km/h"),
    dict(a="Two hikers", start="set off at 8 a.m. from the two ends of a {D} km trail, walking toward each other",
         sp="at {u} km/h and {v} km/h"),
]


def meet_story(rng: R, fr: Frame) -> Q:
    big = fr["a"] in ("Two trains",)
    while True:
        u, v = (rng.sample(range(40, 130, 5), 2) if big else rng.sample(range(3, 31), 2))
        t = F(rng.randint(1, 8), pick(rng, [1, 2, 4]))
        D = (u + v) * t
        if D.denominator == 1:
            break
    ask_dist = rng.random() < 0.5
    if ask_dist:
        ans, stem_end = u * t, "How far has the first one travelled when they meet, in km?"
    else:
        ans, stem_end = t, "After how many hours do they meet?"
    return Q(4, f"{fr['a']} {fr['start'].format(D=num(D))}, {fr['sp'].format(u=u, v=v)}. {stem_end}",
             f"The gap closes at {u} + {v} = {u + v} km/h, so they meet after {num(D)}/{u + v} = {hours(t)} hours"
             + (f"; the first has gone {u} × {hours(t)} = {num(ans)} km." if ask_dist else "."),
             answer=ans, show=hours if not ask_dist else num,
             wrong=([v * t, D / 2, D - v * t + u, u * t * 2] if ask_dist else [D / abs(u - v) if u != v else t * 2, D / u, D / v, t * 2]),
             steps=[f"Closing speed {u + v} km/h.", f"Time {hours(t)} h."] + ([f"Distance {u} × {hours(t)} = {num(ans)} km."] if ask_dist else []))


CATCH = [
    dict(a="A delivery van", b="a courier on a motorbike", place="the depot"),
    dict(a="Maya", b="her brother", place="home on the same road by bicycle"),
    dict(a="A cargo ship", b="a patrol boat", place="the same port on the same course"),
    dict(a="A fishing boat", b="a rescue boat", place="the harbour"),
]


def catch_up_story(rng: R, fr: Frame) -> Q:
    while True:
        u = rng.randint(4, 60)
        v = u + rng.randint(2, 30)
        h = F(rng.randint(1, 6), pick(rng, [1, 2]))
        t = F(u) * h / (v - u)
        if t.denominator in (1, 2, 4) and t <= 12:
            break
    return Q(5, f"{fr['a']} leaves {fr['place']} travelling at {u} km/h. {num(h) if h.denominator == 1 else dec(h, 1)} hours later, "
             f"{fr['b']} leaves from the same point along the same route at {v} km/h. "
             "How many hours after the second one sets off does it catch up?",
             f"The head start is {u} × {hours(h)} = {num(u * h)} km. The gap closes at {v} - {u} = {v - u} km/h, "
             f"so it takes {num(u * h)}/{v - u} = {hours(t)} hours.",
             answer=t, show=hours, wrong=[t + h, F(u * h, v), F(v * h, v - u), F(u * h, u + v), h],
             steps=[f"Head start: {num(u * h)} km.", f"Closing speed: {v - u} km/h.", f"Time: {hours(t)} h."])


AVG_SPEED = [
    dict(trip="drives to a city", back="drives back along the same road"),
    dict(trip="takes a coach to a mountain village", back="takes the coach back along the same road"),
    dict(trip="pilots a motorboat across a bay to a jetty", back="pilots it back along the same route"),
    dict(trip="takes a regional train to a coastal town", back="returns by a different service along the same line"),
]


def avg_speed_story(rng: R, fr: Frame) -> Q:
    while True:
        u, v = rng.sample(range(3, 91), 2)
        s = F(2 * u * v, u + v)
        if s.denominator == 1 and abs(u - v) > 2:
            break
    return Q(5, f"A traveller {fr['trip']} at an average of {u} km/h and {fr['back']} at {v} km/h. "
             f"What is the average speed for the whole round trip, in km/h?",
             f"For distance d each way, time = d/{u} + d/{v}. Average speed = 2d / (d/{u} + d/{v}) = 2 × {u} × {v} / ({u} + {v}) = {num(s)} km/h.",
             answer=s, wrong=[F(u + v, 2), max(u, v) - min(u, v), F(u * v, u + v), s + 2],
             steps=["Use total distance ÷ total time.", f"2 × {u} × {v} / {u + v} = {num(s)}."])


AGES = [
    dict(a="A mother", a2="the mother", b="her son"),
    dict(a="A bakery", a2="the bakery", b="the café next door", b2="the café"),
    dict(a="A vintage clock", a2="the vintage clock", b="a newer clock in the same shop", b2="the newer clock"),
    dict(a="Leo", a2="Leo", b="his younger cousin Kim", b2="Kim"),
    dict(a="An oak tree in a park", a2="the older oak", b="a younger oak beside it", b2="the younger oak"),
]


def ages_story(rng: R, fr: Frame) -> Q:
    while True:
        B = rng.randint(3, 20)
        k = rng.randint(2, 6)
        n = rng.randint(2, 25)
        m = F(k * B + n, B + n)
        if m.denominator == 1 and m > 1 and m != k:
            break
    word = {2: "twice", 3: "three times", 4: "four times", 5: "five times"}.get(int(m), f"{m} times")
    now = {2: "twice", 3: "three times", 4: "four times", 5: "five times", 6: "six times"}[k]
    return Q(5, f"{fr['a']} is {now} as old as {fr['b']}. In {n} years, {fr['a2']} "
             f"will be {word} as old as {fr.get('b2', fr['b'])}. How old is {fr.get('b2', fr['b'])} now, in years?",
             f"Let the younger age be x. Then {k}x + {n} = {m}(x + {n}), so "
             + (f"x = {B}." if k - m == 1 else f"{k - m}x = {(m - 1) * n} and x = {B}."),
             answer=B, wrong=[k * B, B + n, n, k * B + n, B * 2],
             steps=[f"{k}x + {n} = {m}(x + {n}).", f"{k - m}x = {(m - 1) * n}.", f"x = {B}."])


TWO_KINDS = [
    dict(lead="A jar holds {N} coins, all 20-cent and 50-cent coins, worth {V} in total.", ask="How many 50-cent coins are there?", a=20, b=50, cents=True),
    dict(lead="A theatre sold {N} tickets: adult tickets at $14 and child tickets at $8. Takings were {V}.", ask="How many adult tickets were sold?", a=8, b=14, cents=False),
    dict(lead="A nursery sold {N} plants: shrubs at $12 each and trees at $30 each, for {V} in all.", ask="How many trees were sold?", a=12, b=30, cents=False),
    dict(lead="A café sold {N} drinks: teas at $3 and smoothies at $7, taking {V}.", ask="How many smoothies were sold?", a=3, b=7, cents=False),
    dict(lead="A post office sold {N} stamps, some at 65 cents and the rest at 85 cents, for {V} in total.", ask="How many 85-cent stamps were sold?", a=65, b=85, cents=True),
]


def two_kinds_story(rng: R, fr: Frame) -> Q:
    N = rng.randint(20, 120)
    nb = rng.randint(3, N - 3)
    total = fr["a"] * (N - nb) + fr["b"] * nb
    V = money(F(total, 100)) if fr["cents"] else money(total)
    return Q(4, fr["lead"].format(N=N, V=V) + " " + fr["ask"],
             f"Let y be the dearer kind. {fr['a']}({N} - y) + {fr['b']}y = {total}, so {fr['b'] - fr['a']}y = {total - fr['a'] * N}, y = {nb}.",
             answer=nb, wrong=[N - nb, nb + 2, nb - 3, F(N, 2), F(total, fr["b"])],
             lo=0, hi=N, steps=[f"{fr['a']}({N} - y) + {fr['b']}y = {total}.", f"y = {nb}."])


INTEREST = [
    dict(lead="Sara deposits {P} in a savings account"),
    dict(lead="A small business puts {P} into a savings account"),
    dict(lead="A family invests {P} in a bond fund"),
    dict(lead="A student places {P} in a fixed deposit"),
]


def interest_story(rng: R, fr: Frame) -> Q:
    P = rng.randint(2, 50) * 1000
    r = pick(rng, [2, 4, 5, 6, 8, 10])
    simple = F(P) * r * 2 / 100
    comp = F(P) * (100 + r) ** 2 / 10000 - P
    ans = comp - simple
    return Q(5, f"{fr['lead'].format(P=money(P))} at {r}% annual interest for 2 years. How much more interest is earned "
             f"if the interest is compounded annually than if it is simple interest?",
             f"Simple: 2 × {r}% of {money(P)} = {money(simple)}. Compound: {money(P)} × {(100 + r) / 100:g}^2 - {money(P)} = {money(comp)}. "
             f"Difference: {money(ans)} ({r}% of the first year's interest).",
             answer=ans, show=money, wrong=[ans * 2, simple, F(P) * r / 100, ans / 2, comp],
             steps=[f"Simple: {money(simple)}.", f"Compound: {money(comp)}.", f"Difference: {money(ans)}."])


OVERTIME = [
    dict(who="A nurse", unit="hour"),
    dict(who="A mechanic", unit="hour"),
    dict(who="A warehouse worker", unit="hour"),
    dict(who="A security guard", unit="hour"),
]


def overtime_story(rng: R, fr: Frame) -> Q:
    w = rng.randint(12, 40)
    base = pick(rng, [35, 38, 40])
    h = base + rng.randint(2, 15)
    pay = F(w * base) + F(3, 2) * w * (h - base)
    find_hours = rng.random() < 0.5
    if find_hours:
        return Q(5, f"{fr['who']} earns ${w} an {fr['unit']} for the first {base} hours in a week and 1.5 times that rate for "
                 f"every extra hour. One week the pay was {money(pay)}. How many hours were worked that week?",
                 f"The first {base} hours pay {money(w * base)}. The rest, {money(pay - w * base)}, at {money(F(3, 2) * w)} an hour, is {h - base} hours. Total {h}.",
                 answer=h, wrong=[h - base, F(pay, w), h + 2, base, h - 1],
                 steps=[f"{base} × {w} = {w * base}.", f"Extra: {num(pay - w * base)} ÷ {num(F(3, 2) * w)} = {h - base}.", f"Total {h} hours."])
    return Q(4, f"{fr['who']} earns ${w} an {fr['unit']} for the first {base} hours in a week and 1.5 times that rate for "
             f"every extra hour. How much is earned in a week of {h} hours?",
             f"{base} × ${w} = {money(w * base)}, plus {h - base} × {money(F(3, 2) * w)} = {money(F(3, 2) * w * (h - base))}. Total {money(pay)}.",
             answer=pay, show=money, wrong=[w * h, F(3, 2) * w * h, w * base + w * (h - base) * 2, pay - w],
             steps=[f"Regular: {money(w * base)}.", f"Overtime: {money(F(3, 2) * w * (h - base))}.", f"Total: {money(pay)}."])


# ------------------------------------------------------------------ number properties
PACK = [
    dict(thing="eggs", act="packed in boxes of {a}", act2="in boxes of {b}"),
    dict(thing="chairs", act="set out in rows of {a}", act2="in rows of {b}"),
    dict(thing="students", act="split into teams of {a}", act2="into teams of {b}"),
    dict(thing="marbles", act="put into bags of {a}", act2="into bags of {b}"),
    dict(thing="books", act="stacked in piles of {a}", act2="in piles of {b}"),
]


def remainder_story(rng: R, fr: Frame) -> Q:
    while True:
        a, b = rng.sample(range(3, 13), 2)
        r, s = rng.randint(1, a - 1), rng.randint(1, b - 1)
        X = rng.randint(30, 150)
        cands = [n for n in range(X + 1, X + a * b * 2 + 2) if n % a == r and n % b == s]
        if cands:
            break
    ans = cands[0]
    step = a * b // math.gcd(a, b)
    return Q(5, f"When some {fr['thing']} are {fr['act'].format(a=a)}, {r} {'is' if r == 1 else 'are'} left over; {fr['act2'].format(b=b)}, {s} {'is' if s == 1 else 'are'} left over. "
             f"There are more than {X}. What is the least possible number of {fr['thing']}?",
             f"List numbers more than {X} that leave {r} when divided by {a} and check the remainder on division by {b}. "
             f"The first that works is {ans}; solutions repeat every {step}.",
             answer=ans, wrong=[ans + step, ans - 1, ans + a, ans + b, X + r],
             steps=[f"n = {a}k + {r}.", f"Check remainders on division by {b}.", f"Least n above {X}: {ans}."])


CYCLES = [
    dict(lead="Three buses leave a terminal every {a}, {b} and {c} minutes. All three leave together at 9:00 a.m.",
         ask="After how many minutes do all three next leave together?"),
    dict(lead="Three lighthouses flash every {a}, {b} and {c} seconds. They flash together at midnight.",
         ask="After how many seconds do they next flash together?"),
    dict(lead="Three machines are serviced every {a}, {b} and {c} days. All three were serviced today.",
         ask="In how many days will all three next be serviced on the same day?"),
    dict(lead="Three runners lap a track in {a}, {b} and {c} seconds. They start together at the line.",
         ask="After how many seconds are they next all at the start line together?"),
]


def cycles_story(rng: R, fr: Frame) -> Q:
    while True:
        a, b, c = sorted(rng.sample(range(4, 31), 3))
        L = math.lcm(a, b, c)
        if L <= 600 and L not in (a * b * c, c):
            break
    return Q(4, fr["lead"].format(a=a, b=b, c=c) + " " + fr["ask"],
             f"They coincide at common multiples of {a}, {b} and {c}; the least is {L}.",
             answer=L, wrong=[a * b * c, a + b + c, math.lcm(a, b), L * 2, b * c],
             steps=[f"LCM({a}, {b}, {c}).", f"= {L}."])


TILES = [
    dict(lead="A rectangular floor {x} cm by {y} cm is to be covered with identical square tiles, with no cutting.",
         ask="What is the least number of tiles needed?"),
    dict(lead="A rectangular field {x} m by {y} m is divided into identical square plots, as large as possible.",
         ask="How many plots are there?"),
    dict(lead="A sheet of card {x} mm by {y} mm is cut into identical squares with no waste, as large as possible.",
         ask="How many squares are cut?"),
    dict(lead="A tailor cuts a piece of fabric {x} cm by {y} cm into the largest equal squares that use all of it.",
         ask="How many squares does the tailor get?"),
]


def tiles_story(rng: R, fr: Frame) -> Q:
    while True:
        g = rng.randint(3, 30)
        p, q = rng.sample(range(2, 15), 2)
        if math.gcd(p, q) == 1:
            break
    x, y = g * p, g * q
    ans = p * q
    return Q(5, fr["lead"].format(x=x, y=y) + " " + fr["ask"],
             f"The largest square side is gcd({x}, {y}) = {g}. That gives {p} × {q} = {ans} squares.",
             answer=ans, wrong=[x * y // (g * g * 2), p + q, g, x * y // g, ans * 2],
             steps=[f"gcd({x}, {y}) = {g}.", f"{x}/{g} × {y}/{g} = {p} × {q}.", f"{ans}."])


NUMBERED = [
    dict(lead="Lockers in a school are numbered {A} to {B}.", ask="How many locker numbers are divisible by {p} or by {q}?"),
    dict(lead="The pages of a report are numbered {A} to {B}.", ask="How many page numbers are multiples of {p} or of {q}?"),
    dict(lead="Raffle tickets are numbered {A} to {B}.", ask="A prize goes to every ticket whose number is divisible by {p} or {q}. How many tickets win?"),
    dict(lead="The houses on a long road are numbered {A} to {B}.", ask="How many house numbers are divisible by {p} or by {q}?"),
]


def numbered_story(rng: R, fr: Frame) -> Q:
    p, q = rng.sample([3, 4, 5, 6, 7, 8, 9, 10, 12, 15], 2)
    A = rng.randint(1, 60)
    B = A + rng.randint(80, 400)
    ans = sum(1 for n in range(A, B + 1) if n % p == 0 or n % q == 0)
    only_p = sum(1 for n in range(A, B + 1) if n % p == 0)
    only_q = sum(1 for n in range(A, B + 1) if n % q == 0)
    both = only_p + only_q - ans
    return Q(5, fr["lead"].format(A=A, B=B) + " " + fr["ask"].format(p=p, q=q),
             f"Multiples of {p}: {only_p}. Of {q}: {only_q}. Of both (multiples of {math.lcm(p, q)}): {both}. Total {only_p} + {only_q} - {both} = {ans}.",
             answer=ans, wrong=[only_p + only_q, ans - 1, only_p, ans + both, (B - A) // p + (B - A) // q],
             steps=[f"{p}: {only_p}, {q}: {only_q}.", f"Both: {both}.", f"{ans}."])


DIGITS = [
    dict(what="a two-digit locker code"), dict(what="a footballer's two-digit shirt number"),
    dict(what="a two-digit house number"), dict(what="the two-digit age of a building"),
]


def digits_story(rng: R, fr: Frame) -> Q:
    while True:
        t, u = rng.randint(1, 9), rng.randint(1, 9)
        if u > t:
            break
    n, rev = 10 * t + u, 10 * u + t
    s = t + u
    sols = [10 * a + b for a in range(1, 10) for b in range(10) if a + b == s and 10 * b + a - (10 * a + b) == rev - n]
    assert sols == [n]
    return Q(5, f"The digits of {fr['what']} add up to {s}. Reversing the digits gives a number {rev - n} greater. What is the number?",
             f"With digits t and u: t + u = {s} and (10u + t) - (10t + u) = 9(u - t) = {rev - n}, so u - t = {u - t}. Then t = {t}, u = {u}: {n}.",
             answer=n, wrong=[rev, n + 9, n - 9 if n > 18 else n + 18, 10 * (s - t) + t if s - t < 10 else n + 1],
             steps=[f"t + u = {s}.", f"9(u - t) = {rev - n}.", f"Number {n}."])


CONSEC = [
    dict(lead="A reader reads a book over {n} days, reading one more page each day than the day before, {S} pages in all.", ask="How many pages are read on the last day?", step=1),
    dict(lead="{n} seats in a row have consecutive even numbers that add up to {S}.", ask="What is the largest seat number?", step=2),
    dict(lead="The ages of {n} siblings are consecutive odd numbers that add up to {S}.", ask="How old is the oldest?", step=2, odd=True),
    dict(lead="A savings plan adds $1 more each week than the week before. Over {n} weeks it adds {S} dollars in all.", ask="How many dollars are added in the last week?", step=1),
]


def consec_story(rng: R, fr: Frame) -> Q:
    n = rng.randint(4, 9)
    st = fr["step"]
    while True:
        first = rng.randint(3, 40)
        if st == 2 and (first % 2 == 0) == bool(fr.get("odd")):
            continue
        break
    terms = [first + st * i for i in range(n)]
    S = sum(terms)
    return Q(4, fr["lead"].format(n=n, S=S) + " " + fr["ask"],
             f"The middle (average) term is {S}/{n} = {num(F(S, n))}. The terms go up by {st}, so the last is {terms[-1]}.",
             answer=terms[-1], wrong=[first, F(S, n), terms[-1] + st, terms[-2], S // n + n],
             steps=[f"Mean = {num(F(S, n))}.", f"Last = {terms[-1]}."])


ARRANGE = [
    dict(thing="chairs", how="in a rectangular array"), dict(thing="trees", how="in a rectangular grid of rows and columns"),
    dict(thing="tiles", how="in a rectangle of equal rows"), dict(thing="band members", how="in equal rows for a parade"),
]


def arrange_story(rng: R, fr: Frame) -> Q:
    N = pick(rng, [24, 36, 48, 60, 72, 84, 90, 96, 100, 120, 144, 180])
    ans = sum(1 for r in range(2, N) if N % r == 0 and N // r >= 2)
    d = sum(1 for k in range(1, N + 1) if N % k == 0)
    return Q(5, f"{N} {fr['thing']} are to be set out {fr['how']}, with at least 2 rows and at least 2 in each row. "
             f"A layout is the number of rows. How many layouts are possible?",
             f"The number of rows must be a divisor of {N} other than 1 and {N}. {N} has {d} divisors, so there are {d} - 2 = {ans}.",
             answer=ans, wrong=[d, d - 1, ans // 2, ans + 1],
             steps=[f"{N} has {d} divisors.", f"Exclude 1 and {N}: {ans}."])


# ------------------------------------------------------------------ equations from stories
PAIRS = [
    dict(a="pen", b="notebook", place="a stationery shop"), dict(a="coffee", b="muffin", place="a café"),
    dict(a="apple", b="mango", place="a market stall"), dict(a="shirt", b="hat", place="a team shop"),
    dict(a="hammer", b="saw", place="a hardware store"),
]


def system_story(rng: R, fr: Frame) -> Q:
    while True:
        x, y = rng.randint(1, 30), rng.randint(1, 30)
        a, b, c, d = (rng.randint(1, 6) for _ in range(4))
        if a * d - b * c != 0 and x != y:
            break
    P, S = a * x + b * y, c * x + d * y
    return Q(4, f"At {fr['place']}, {a} {fr['a']}{'s' if a > 1 else ''} and {b} {fr['b']}{'s' if b > 1 else ''} cost ${P}, "
             f"while {c} {fr['a']}{'s' if c > 1 else ''} and {d} {fr['b']}{'s' if d > 1 else ''} cost ${S}. What is the price of one {fr['a']}, in dollars?",
             f"Solve {a}x + {b}y = {P} and {c}x + {d}y = {S}: x = {x}, y = {y}.",
             answer=x, wrong=[y, x + y, abs(x - y), P // (a + b), S // (c + d), x + 1],
             steps=[f"{a}x + {b}y = {P}.", f"{c}x + {d}y = {S}.", f"x = {x}."])


BREAK_EVEN = [
    dict(who="A bakery", item="cupcake", plural="cupcakes", fixed="weekly costs of {F} for rent and equipment"),
    dict(who="A T-shirt printer", item="shirt", plural="shirts", fixed="a set-up cost of {F} for an order"),
    dict(who="A food truck", item="meal", plural="meals", fixed="fixed daily costs of {F}"),
    dict(who="A lemonade stand", item="cup", plural="cups", fixed="start-up costs of {F}"),
    dict(who="A small publisher", item="copy", plural="copies", fixed="a printing set-up fee of {F}"),
]


def break_even_story(rng: R, fr: Frame) -> Q:
    while True:
        c = F(rng.randint(2, 40), pick(rng, [1, 2, 4]))
        p = c + F(rng.randint(1, 20), pick(rng, [1, 2, 4]))
        Fx = rng.randint(4, 80) * 25
        n = math.floor(Fx / (p - c)) + 1
        if n < 3000:
            break
    return Q(4, f"{fr['who']} has {fr['fixed'].format(F=money(Fx))}. Each {fr['item']} costs {money(c)} to make and sells for {money(p)}. "
             f"What is the least number of {fr['plural']} it must sell to make a profit?",
             f"Profit when {money(p)}n > {money(Fx)} + {money(c)}n, that is n > {money(Fx)}/{money(p - c)} = {float(Fx / (p - c)):g}. The least whole number is {n}.",
             answer=n, wrong=[n - 1, math.ceil(Fx / p), math.ceil(Fx / c) if c else n + 5, n + 10],
             lo=1, steps=[f"Margin per {fr['item']}: {money(p - c)}.", f"{money(Fx)} ÷ {money(p - c)} = {float(Fx / (p - c)):g}.", f"Least n: {n}."])


AREA_Q = [
    dict(thing="garden", unit="m"), dict(thing="rug", unit="feet"), dict(thing="poster", unit="cm"),
    dict(thing="car park", unit="m"), dict(thing="window", unit="inches"),
]


def area_quadratic(rng: R, fr: Frame) -> Q:
    w = rng.randint(3, 40)
    k = rng.randint(1, 15)
    A = w * (w + k)
    u = fr["unit"]
    return Q(5, f"A rectangular {fr['thing']} is {k} {u} longer than it is wide, and its area is {A} square {u}. How wide is it, in {u}?",
             f"w(w + {k}) = {A}, so w^2 + {k}w - {A} = 0 = (w - {w})(w + {w + k}). The positive root is {w}.",
             answer=w, wrong=[w + k, F(A, k) if A % k == 0 else w - 1, w + 1, math.isqrt(A)],
             steps=[f"w(w + {k}) = {A}.", f"(w - {w})(w + {w + k}) = 0.", f"w = {w}."])


TOLERANCE = [
    dict(lead="A machine makes bolts with a target length of {T} mm. A bolt is accepted if its length differs from the target by at most {e} mm."),
    dict(lead="A thermostat holds a room at {T} degrees, allowing the temperature to drift at most {e} degrees either way."),
    dict(lead="A bakery's loaves should weigh {T} g; a loaf passes inspection if its weight differs from that by at most {e} g."),
    dict(lead="A pharmacy's tablets should contain {T} mg of a drug, with an allowed error of {e} mg either way."),
]


def tolerance_story(rng: R, fr: Frame) -> Q:
    T = rng.randint(20, 500)
    e = rng.randint(2, 12)
    strict = rng.random() < 0.4
    ans = 2 * e - 1 if strict else 2 * e + 1
    lead = fr["lead"].format(T=T, e=e)
    if strict:
        lead = lead.replace("at most", "less than").replace("within", "less than").replace("allowed error of", "error of less than")
    cnt = sum(1 for x in range(T - 50, T + 50) if (abs(x - T) < e if strict else abs(x - T) <= e))
    assert cnt == ans
    return Q(4, lead + " How many whole-number values meet the requirement?",
             f"The condition is |x - {T}| {'<' if strict else '≤'} {e}, so x runs from {T - e + strict} to {T + e - strict}: {ans} whole numbers.",
             answer=ans, wrong=[2 * e, e, ans + 2, ans - 2 if ans > 2 else ans + 4],
             steps=[f"|x - {T}| {'<' if strict else '≤'} {e}.", f"{T - e + strict} to {T + e - strict}.", f"{ans} values."])


LINEAR_COST = [
    dict(lead="A taxi charges a fixed fee plus a rate per km. A {a} km ride costs {Ca} and a {b} km ride costs {Cb}.", ask="What is the fixed fee?"),
    dict(lead="A plumber charges a call-out fee plus an hourly rate. A {a}-hour job costs {Ca} and a {b}-hour job costs {Cb}.", ask="What is the call-out fee?"),
    dict(lead="A gym charges a joining fee plus a monthly fee. {a} months cost {Ca} in total and {b} months cost {Cb}.", ask="What is the joining fee?"),
    dict(lead="A phone plan charges a fixed monthly amount plus a price per gigabyte. Using {a} GB costs {Ca} and using {b} GB costs {Cb}.", ask="What is the fixed monthly amount?"),
]


def linear_cost_story(rng: R, fr: Frame) -> Q:
    f0 = rng.randint(2, 60)
    r = F(rng.randint(1, 40), pick(rng, [1, 2, 4]))
    a, b = sorted(rng.sample(range(2, 30), 2))
    Ca, Cb = f0 + r * a, f0 + r * b
    return Q(4, fr["lead"].format(a=a, b=b, Ca=money(Ca), Cb=money(Cb)) + " " + fr["ask"],
             f"The rate is ({money(Cb)} - {money(Ca)})/({b} - {a}) = {money(r)}. Fixed part: {money(Ca)} - {a} × {money(r)} = {money(f0)}.",
             answer=f0, show=money, wrong=[r, Ca - r, Cb - Ca, f0 + r, f0 + 2 * r],
             steps=[f"Rate {money(r)}.", f"{money(Ca)} - {a} × {money(r)} = {money(f0)}."])


# ------------------------------------------------------------------ counting, probability, statistics
OUTFITS = [
    dict(lead="A wardrobe has {a} shirts, {b} pairs of trousers and {c} ties.", one="an outfit of one shirt, one pair of trousers and one tie",
         ban="The {x} patterned shirts are never worn with the {y} patterned ties."),
    dict(lead="A menu offers {a} starters, {b} main courses and {c} desserts.", one="a meal of one starter, one main and one dessert",
         ban="The {x} spicy starters are not served with the {y} rich desserts."),
    dict(lead="A laptop comes in {a} colours, with {b} screen sizes and {c} keyboard layouts.", one="a laptop configuration of one colour, one screen size and one layout",
         ban="The {x} metallic colours are not available with the {y} special layouts."),
    dict(lead="A travel package has {a} hotels, {b} flights and {c} car options.", one="a package of one hotel, one flight and one car",
         ban="The {x} budget hotels cannot be combined with the {y} luxury cars."),
]


def outfits_story(rng: R, fr: Frame) -> Q:
    a, b, c = rng.randint(3, 9), rng.randint(2, 6), rng.randint(3, 8)
    x, y = rng.randint(2, a - 1), rng.randint(2, c - 1)
    ans = a * b * c - x * b * y
    brute = sum(1 for i in range(a) for j in range(b) for k in range(c) if not (i < x and k < y))
    assert brute == ans
    return Q(5, fr["lead"].format(a=a, b=b, c=c) + " " + fr["ban"].format(x=x, y=y) + f" How many choices of {fr['one']} are possible?",
             f"All choices: {a} × {b} × {c} = {a * b * c}. Not allowed: {x} × {b} × {y} = {x * b * y}. Allowed: {ans}.",
             answer=ans, wrong=[a * b * c, a * b * c - x * y, a + b + c, (a - x) * b * (c - y)],
             steps=[f"Total {a * b * c}.", f"Excluded {x * b * y}.", f"{ans}."])


COMMITTEE = [
    dict(lead="A committee of {k} is chosen from {n} club members.", pair="Two of the members, Ruth and Sam, refuse to serve together."),
    dict(lead="A coach picks {k} players for a relay squad from {n} runners.", pair="Two runners, Ali and Bea, cannot both be picked because they run the same leg."),
    dict(lead="An editor picks {k} essays to publish from {n} entries.", pair="Two of the entries are by the same author, and only one of them may be picked."),
    dict(lead="A panel of {k} judges is drawn from {n} volunteers.", pair="Two volunteers are related and may not sit on the panel together."),
]


def committee_story(rng: R, fr: Frame) -> Q:
    n = rng.randint(6, 12)
    k = rng.randint(2, min(5, n - 2))
    ans = math.comb(n, k) - math.comb(n - 2, k - 2)
    assert ans == sum(1 for c in combinations(range(n), k) if not (0 in c and 1 in c))
    return Q(6, fr["lead"].format(k=k, n=n) + " " + fr["pair"] + " How many different selections are possible?",
             f"All selections: C({n},{k}) = {math.comb(n, k)}. Those containing both: C({n - 2},{k - 2}) = {math.comb(n - 2, k - 2)}. Allowed: {ans}.",
             answer=ans, wrong=[math.comb(n, k), math.comb(n - 2, k), math.comb(n, k) - 1, math.comb(n - 1, k)],
             steps=[f"C({n},{k}) = {math.comb(n, k)}.", f"Both chosen: {math.comb(n - 2, k - 2)}.", f"{ans}."])


DRAWS = [
    dict(lead="A bag holds {r} red and {b} blue marbles.", act="Two marbles are drawn at random without replacement.", ask="the same colour"),
    dict(lead="A drawer holds {r} black socks and {b} grey socks.", act="Two socks are taken out at random in the dark.", ask="a matching pair"),
    dict(lead="A raffle box holds {r} tickets from Class A and {b} from Class B.", act="Two winning tickets are drawn at random, one after the other.", ask="from the same class"),
    dict(lead="A tray holds {r} lemon and {b} cherry sweets.", act="A child takes two at random, one after the other, without putting any back.", ask="the same flavour"),
]


def draws_story(rng: R, fr: Frame) -> Q:
    r, b = rng.randint(2, 9), rng.randint(2, 9)
    n = r + b
    p = F(r * (r - 1) + b * (b - 1), n * (n - 1))
    brute = F(sum(1 for i, j in permutations(range(n), 2) if (i < r) == (j < r)), n * (n - 1))
    assert brute == p
    return Q(5, fr["lead"].format(r=r, b=b) + " " + fr["act"] + f" What is the probability that the two are {fr['ask']}?",
             f"P = ({r}/{n})({r - 1}/{n - 1}) + ({b}/{n})({b - 1}/{n - 1}) = {num(p)}.",
             answer=p, wrong=[F(r * r + b * b, n * n), F(r * b * 2, n * (n - 1)), F(1, 2), F(r * (r - 1), n * (n - 1))],
             lo=0, hi=1, sort_options=True,
             steps=[f"Both of first kind: {num(F(r * (r - 1), n * (n - 1)))}.", f"Both of second kind: {num(F(b * (b - 1), n * (n - 1)))}.", f"Sum: {num(p)}."])


MEAN_CHANGE = [
    dict(lead="The average score of {n} students on a test is {m}.", act="When one student's score is removed, the average of the rest is {m2}.", ask="What was the removed score?", add=False),
    dict(lead="A basketball team of {n} players has an average height of {m} cm.", act="A new player joins and the average becomes {m2} cm.", ask="How tall is the new player, in cm?", add=True),
    dict(lead="Over {n} days the average daily sales of a shop were ${m}.", act="Including one more day, the average became ${m2}.", ask="What were the sales on the extra day, in dollars?", add=True),
    dict(lead="The average weight of {n} parcels is {m} kg.", act="After one parcel is taken away, the average of the rest is {m2} kg.", ask="How heavy was the parcel taken away, in kg?", add=False),
]


def mean_change_story(rng: R, fr: Frame) -> Q:
    while True:
        n = rng.randint(5, 25)
        m = rng.randint(40, 180)
        delta = rng.choice([-3, -2, -1, 1, 2, 3])
        m2 = m + delta
        x = (n + 1) * m2 - n * m if fr["add"] else n * m - (n - 1) * m2
        if 0 < x < 400:
            break
    if fr["add"]:
        expl = f"New total: {n + 1} × {m2} = {(n + 1) * m2}. Old total: {n} × {m} = {n * m}. Difference: {x}."
    else:
        expl = f"Old total: {n} × {m} = {n * m}. New total: {n - 1} × {m2} = {(n - 1) * m2}. Difference: {x}."
    return Q(4, fr["lead"].format(n=n, m=m) + " " + fr["act"].format(m2=m2) + " " + fr["ask"],
             expl, answer=x, wrong=[m2, m + n * delta, abs(x - 2 * delta), m - delta, x + n],
             steps=[expl.split(". ")[0] + ".", expl.split(". ")[1] + ".", f"{x}."])


FREQ = [
    dict(title="Books read last month by members of a reading group", col="Books"),
    dict(title="Number of siblings of pupils in a class", col="Siblings"),
    dict(title="Goals scored per match by a team over a season", col="Goals"),
    dict(title="Pets per household on one street", col="Pets"),
]


def freq_median_story(rng: R, fr: Frame) -> Q:
    vals = list(range(0, 5))
    counts = [rng.randint(1, 9) for _ in vals]
    data = [v for v, c in zip(vals, counts, strict=True) for _ in range(c)]
    N = len(data)
    med = F(data[(N - 1) // 2] + data[N // 2], 2)
    mean = F(sum(data), N)
    stim = f"{fr['title']}\n\n" + table([fr["col"], "Frequency"], [[str(v), str(c)] for v, c in zip(vals, counts, strict=True)])
    return Q(5, "What is the median of the data in the table?",
             f"There are {N} values. In order, the median is the {'middle value' if N % 2 else 'mean of the two middle values'}: {num(med)}.",
             answer=med, wrong=[F(2), mean, F(counts.index(max(counts))), F(N, 2), med + 1],
             show=lambda v: dec(v, 1) if terminates(v, 1) else num(v), lo=0, hi=4, stimulus=stim,
             steps=[f"N = {N}.", f"Position(s): {(N + 1) / 2:g}.", f"Median {num(med)}."])


GROUPS = [
    dict(a="morning class", b="evening class", what="exam score"),
    dict(a="city branch", b="suburban branch", what="monthly salary (in hundreds of dollars)"),
    dict(a="junior squad", b="senior squad", what="fitness test score"),
    dict(a="first batch of bulbs", b="second batch", what="lifetime (in hundreds of hours)", n="bulbs"),
]


def weighted_mean_story(rng: R, fr: Frame) -> Q:
    while True:
        n1, n2 = rng.randint(5, 40), rng.randint(5, 40)
        m1, m2 = rng.randint(40, 95), rng.randint(40, 95)
        w = F(n1 * m1 + n2 * m2, n1 + n2)
        if terminates(w, 1) and m1 != m2:
            break
    return Q(4, f"The {fr['a']} has {n1} {fr.get('n', 'people')} with a mean {fr['what']} of {m1}. The {fr['b']} has {n2} {fr.get('n', 'people')} with a mean of {m2}. "
             f"What is the mean {fr['what']} of all {n1 + n2} {fr.get('n', 'people')}?",
             f"Total: {n1} × {m1} + {n2} × {m2} = {n1 * m1 + n2 * m2}. Divide by {n1 + n2}: {dec(w, 1)}.",
             answer=w, show=lambda v: dec(v, 1) if terminates(v, 1) else num(v), wrong=[F(m1 + m2, 2), w + 1, w - 1, F(m1 * n2 + m2 * n1, n1 + n2)],
             steps=[f"Sum {n1 * m1 + n2 * m2}.", f"÷ {n1 + n2} = {dec(w, 1)}."])


ADJACENT = [
    dict(who="friends", where="in a row of seats at a cinema", two="Two of them, a couple, insist on sitting next to each other"),
    dict(who="books", where="on a shelf", two="Two volumes of one set must stand side by side"),
    dict(who="speakers", where="in a sequence at a conference", two="Two co-authors must speak one straight after the other, in either order"),
    dict(who="cars", where="in a line for a parade", two="Two vintage cars must be next to each other"),
]


def adjacent_story(rng: R, fr: Frame) -> Q:
    n = rng.randint(4, 7)
    together = 2 * math.factorial(n - 1)
    assert together == sum(1 for p in permutations(range(n)) if abs(p.index(0) - p.index(1)) == 1)
    if rng.random() < 0.5:
        ans = math.factorial(n) - together
        two = fr["two"].replace("insist on sitting next to", "refuse to sit next to").replace(
            "must stand side by side", "must not stand side by side").replace(
            "must speak one straight after the other, in either order", "must not speak one straight after the other").replace(
            "must be next to each other", "must not be next to each other")
        assert two != fr["two"]
        return Q(6, f"{n} {fr['who']} are arranged {fr['where']}. {two}. How many arrangements are possible?",
                 f"All orders: {n}! = {math.factorial(n)}. With the two together: 2 × {n - 1}! = {together}. So {ans} keep them apart.",
                 answer=ans, wrong=[math.factorial(n), together, math.factorial(n) - math.factorial(n - 1), math.factorial(n - 1)],
                 steps=[f"{n}! = {math.factorial(n)}.", f"Together: {together}.", f"Apart: {ans}."])
    ans = together
    return Q(5, f"{n} {fr['who']} are arranged {fr['where']}. {fr['two']}. How many arrangements are possible?",
             f"Treat the two as one block: {n - 1}! = {math.factorial(n - 1)} orders, times 2 for the order inside the block: {ans}.",
             answer=ans, wrong=[math.factorial(n), math.factorial(n - 1), math.factorial(n) - ans, math.factorial(n - 2) * 2],
             steps=[f"Block: {n - 1}! = {math.factorial(n - 1)}.", f"× 2 = {ans}."])


ATLEAST = [
    dict(a="An alarm clock", b="a phone alarm", fail="fails to ring", ok="rings", event="at least one of them rings"),
    dict(a="Machine A", b="machine B", fail="breaks down on a given day", ok="works", event="at least one machine works that day"),
    dict(a="One archer", b="a second archer", fail="misses the target", ok="hits", event="at least one hits the target"),
    dict(a="One weather station", b="a second station", fail="loses its signal in a storm", ok="keeps its signal", event="at least one keeps its signal"),
]


def at_least_story(rng: R, fr: Frame) -> Q:
    p, q = pick(rng, [5, 10, 15, 20, 25, 30, 40]), pick(rng, [5, 10, 20, 25, 30, 50])
    ans = 1 - F(p, 100) * F(q, 100)
    return Q(5, f"{fr['a']} {fr['fail']} with probability {p / 100:g}, and {fr['b']} {fr['fail']} with probability {q / 100:g}, independently. "
             f"What is the probability that {fr['event']}?",
             f"The only way to fail is for both to fail: {p / 100:g} × {q / 100:g} = {float(F(p * q, 10000)):g}. So the probability is 1 - {float(F(p * q, 10000)):g} = {float(ans):g}.",
             answer=ans, show=lambda v: f"{float(v):g}", wrong=[(1 - F(p, 100)) * (1 - F(q, 100)), 1 - F(p + q, 100), F(p + q, 100), 1 - F(p, 100)],
             lo=0, hi=1, steps=["P(fail, fail) = product.", f"1 - {float(F(p * q, 10000)):g} = {float(ans):g}."])


# ------------------------------------------------------------------ estimation, fractions
SPENT = [
    dict(who="Nadia", a="spent {a} of her money on a coat", b="then {b} of what was left on shoes", left="She had {L} left"),
    dict(who="A council", a="used {a} of its grant on roads", b="then {b} of the remainder on parks", left="It had {L} left"),
    dict(who="A traveller", a="spent {a} of a budget on flights", b="{b} of the rest on hotels", left="{L} was left"),
    dict(who="A club", a="spent {a} of its funds on new kit", b="then {b} of what remained on travel", left="It had {L} remaining"),
]


def spent_story(rng: R, fr: Frame) -> Q:
    a = F(1, rng.randint(2, 6)) * rng.choice([1, 1, 2])
    b = F(1, rng.randint(2, 5))
    if a >= 1:
        a = F(1, 3)
    while True:
        T = rng.randint(4, 60) * 60
        L = T * (1 - a) * (1 - b)
        if L.denominator == 1:
            break
    return Q(5, f"{fr['who']} {fr['a'].format(a=num(a))} and {fr['b'].format(b=num(b))}. {fr['left'].format(L=money(L))}. How much was there at the start?",
             f"After both, {num(1 - a)} × {num(1 - b)} = {num((1 - a) * (1 - b))} of the start is left, so the start was {money(L)} ÷ {num((1 - a) * (1 - b))} = {money(T)}.",
             answer=T, show=money, wrong=[L / (1 - a - b) if a + b < 1 else L * 2, L * 2, L / (1 - a), L / (1 - b), T + L],
             steps=[f"Left fraction {num((1 - a) * (1 - b))}.", f"{money(L)} ÷ {num((1 - a) * (1 - b))} = {money(T)}."])


CONVERT = [
    dict(lead="A tap drips {r} millilitres every {s} seconds.", ask="How many litres does it drip in {h} hours?", unit=1000),
    dict(lead="A printer prints {r} pages every {s} seconds.", ask="How many pages, in thousands, does it print in {h} hours?", unit=1000),
    dict(lead="A conveyor moves {r} boxes every {s} seconds.", ask="How many thousand boxes does it move in {h} hours?", unit=1000),
    dict(lead="A spring delivers {r} millilitres of water every {s} seconds.", ask="How many litres does it deliver in {h} hours?", unit=1000),
]


def convert_story(rng: R, fr: Frame) -> Q:
    while True:
        r, s, h = rng.randint(2, 30), pick(rng, [2, 3, 4, 5, 6, 10, 12, 15]), rng.randint(1, 12)
        ans = F(r * 3600 * h, s * fr["unit"])
        if terminates(ans, 2):
            break
    return Q(4, fr["lead"].format(r=r, s=s) + " " + fr["ask"].format(h=h),
             f"In one hour: {r} × 3600/{s} = {num(F(r * 3600, s))}. In {h} hours: {num(F(r * 3600 * h, s))}. Divide by {fr['unit']}: {dec(ans, 2)}.",
             answer=ans, show=lambda v: f"{float(v):,.2f}".rstrip("0").rstrip("."),
             wrong=[ans * 60, ans / 60, ans * 10, F(r * 60 * h, s * fr["unit"]), ans * s],
             steps=[f"Per hour: {num(F(r * 3600, s))}.", f"× {h}.", f"÷ {fr['unit']} = {dec(ans, 2)}."])


CLOSEST = [
    dict(lead="A stadium has {a} sections with {b} seats each.", ask="Which of the following is closest to the total number of seats?", op="mul"),
    dict(lead="A warehouse ships {a} crates, each holding {b} items.", ask="Which is closest to the number of items shipped?", op="mul"),
    dict(lead="A charity raised ${a} from {b} donors.", ask="Which is closest to the average donation, in dollars?", op="div"),
    dict(lead="A car used {b} litres of fuel to travel {a} km.", ask="Which is closest to its distance per litre, in km?", op="div"),
]


def closest_story(rng: R, fr: Frame) -> Q:
    if fr["op"] == "mul":
        a, b = rng.randint(11, 99) * 10 - rng.randint(1, 3), rng.randint(11, 99) * 10 + rng.randint(1, 3)
        val = a * b
    else:
        b = rng.randint(12, 99)
        a = b * rng.randint(11, 99) + rng.randint(-5, 5)
        val = F(a, b)
    mag = 10 ** (len(str(int(val))) - 1)
    lead = round(float(val) / mag)
    opts_vals = sorted({lead * mag, lead * mag // 10 or 1, lead * mag * 10, (lead + 3) * mag, max(1, lead - 3) * mag})
    key = min(opts_vals, key=lambda v: abs(v - float(val)))
    opts = [f"{key:,}"] + [f"{v:,}" for v in opts_vals if v != key]
    if len(opts) < 5:
        opts.append(f"{key * 100:,}")
    return Q(3, fr["lead"].format(a=f"{a:,}", b=f"{b:,}") + " " + fr["ask"],
             f"Round: the exact value is about {float(val):,.0f}, closest to {key:,}.",
             kind="text", options=opts[:5],
             steps=["Round each number to one or two significant figures.", f"Estimate ≈ {key:,}."])


# ------------------------------------------------------------------ geometry and coordinates (GRE)
FENCE = [
    dict(thing="a rectangular garden", by="fence"), dict(thing="a rectangular paddock", by="rail"),
    dict(thing="a rectangular play area", by="safety barrier"), dict(thing="a rectangular vegetable plot", by="netting"),
]


def fence_story(rng: R, fr: Frame) -> Q:
    w = rng.randint(3, 30)
    k = rng.randint(1, 4)
    L = k * w + rng.randint(0, 10)
    P = 2 * (L + w)
    return Q(4, f"{num(P)} m of {fr['by']} goes exactly once around {fr['thing']}. The length is {L - w} m more than the width. What is the area, in square metres?",
             f"2(L + w) = {P} gives L + w = {P // 2}, and L - w = {L - w}, so w = {w} and L = {L}. Area {L * w}.",
             answer=L * w, wrong=[P * 2, (P // 4) ** 2, L * w + w, L + w, (L + 1) * w],
             steps=[f"L + w = {P // 2}.", f"L - w = {L - w}.", f"Area {L} × {w} = {L * w}."])


SHADOW = [
    dict(a="A 2-metre pole", b="a tree"), dict(a="A garden gate {h} m high", b="a building"),
    dict(a="A road sign {h} m high", b="a radio tower"), dict(a="A fence post {h} m high", b="a flagpole"),
]


def shadow_story(rng: R, fr: Frame) -> Q:
    tb = fr["b"].replace("a ", "the ", 1)
    h = F(rng.randint(12, 25), 10) if "{h}" in fr["a"] else F(2)
    s = F(rng.randint(5, 40), 10)
    S = s * rng.randint(3, 20)
    H = h * S / s
    return Q(4, f"{fr['a'].format(h=dec(h, 1))} casts a shadow {dec(s, 1)} m long. At the same moment {fr['b']} casts a shadow {dec(S, 1)} m long. How tall is {tb}, in metres?",
             f"Similar triangles: height/shadow is the same, so {tb} is {dec(h, 1)} × {dec(S, 1)}/{dec(s, 1)} = {hours(H)} m.",
             answer=H, show=lambda v: dec(v, 2) if terminates(v, 2) else num(v), wrong=[S - s + h, S * s / h, S, H * 2],
             steps=[f"Ratio {dec(S, 1)}/{dec(s, 1)} = {num(S / s)}.", f"× {dec(h, 1)} = {hours(H)}."])


TANK = [
    dict(thing="A cylindrical water tank", fill="A hose fills it at {q}π cubic metres per hour."),
    dict(thing="A cylindrical grain silo", fill="Grain is loaded at {q}π cubic metres per hour."),
    dict(thing="A circular storage reservoir with vertical sides", fill="It is filled at {q}π cubic metres per hour."),
]


def tank_story(rng: R, fr: Frame) -> Q:
    while True:
        r, h = rng.randint(1, 6), rng.randint(2, 10)
        q = rng.randint(1, 12)
        t = F(r * r * h, q)
        if t.denominator in (1, 2, 4):
            break
    return Q(5, f"{fr['thing']} has radius {r} m and height {h} m. {fr['fill'].format(q='' if q == 1 else q)} How many hours does it take to fill it from empty?",
             f"Volume = π × {r}^2 × {h} = {r * r * h}π. Time = {r * r * h}π ÷ {'' if q == 1 else q}π = {hours(t)} hours.",
             answer=t, show=hours, wrong=[F(2 * r * h, q), F(r * h, q), F(4 * r * r * h, q), t * 2],
             steps=[f"V = {r * r * h}π.", f"÷ {'' if q == 1 else q}π = {hours(t)}."])


TRENDS = [
    dict(title="Units sold by product line", rows=["Phones", "Tablets", "Watches", "Speakers"]),
    dict(title="Students enrolled by faculty", rows=["Arts", "Science", "Law", "Medicine"]),
    dict(title="Electricity generated by source, in gigawatt-hours", rows=["Wind", "Solar", "Hydro", "Gas"]),
    dict(title="Visitors to a park by season, in hundreds", rows=["Spring", "Summer", "Autumn", "Winter"]),
]


def trend_table(rng: R, fr: Frame) -> Q:
    while True:
        a = [rng.randint(8, 60) * 10 for _ in range(4)]
        b = [x + rng.choice([-1, 1]) * rng.randint(1, 8) * 10 for x in a]
        changes = [F(y - x, x) * 100 for x, y in zip(a, b, strict=True)]
        best = max(range(4), key=lambda i: changes[i])
        if sorted(changes)[-1] != sorted(changes)[-2] and all(x > 0 for x in b):
            break
    stim = f"{fr['title']}\n\n" + table(["Category", "Year 1", "Year 2"], [[r, str(x), str(y)] for r, x, y in zip(fr["rows"], a, b, strict=True)])
    if rng.random() < 0.5:
        return Q(5, "Which category had the greatest percent increase from Year 1 to Year 2?",
                 "Percent changes: " + ", ".join(f"{r} {float(c):.1f}%" for r, c in zip(fr["rows"], changes, strict=True)) + f". The greatest is {fr['rows'][best]}.",
                 kind="text", options=[fr["rows"][best]] + [r for i, r in enumerate(fr["rows"]) if i != best] + ["It cannot be determined"],
                 stimulus=stim, steps=["Change ÷ Year 1 for each row.", f"Largest: {fr['rows'][best]}."])
    i = rng.randrange(4)
    share = F(b[i], sum(b)) * 100
    return Q(5, f"In Year 2, what percent of the total did {fr['rows'][i]} account for, to the nearest whole percent?",
             f"{b[i]} ÷ {sum(b)} = {float(share):.1f}%, which rounds to {round(float(share))}%.",
             answer=round(float(share)), show=lambda v: f"{num(v)}%",
             wrong=[round(float(F(a[i], sum(a)) * 100)), 25, round(float(share)) + 5, round(float(share)) - 4],
             lo=1, hi=99, stimulus=stim, steps=[f"Total {sum(b)}.", f"{b[i]}/{sum(b)} ≈ {float(share):.1f}%."])


LINE_STORY = [
    dict(lead="The water level in a draining tank falls at a steady rate. It stands {y1} cm high after {x1} hours and {y2} cm high after {x2} hours.", ask="How high was the level at the start, in cm?"),
    dict(lead="A water tank drains at a steady rate. It holds {y1} litres after {x1} minutes and {y2} litres after {x2} minutes.", ask="How many litres did it hold at the start?"),
    dict(lead="A phone's battery drains steadily. It shows {y1}% after {x1} hours of use and {y2}% after {x2} hours.", ask="What did it show at the start of use, in percent?"),
]


def line_story(rng: R, fr: Frame) -> Q:
    while True:
        m = rng.randint(1, 12)
        b0 = rng.randint(30, 100)
        x1, x2 = sorted(rng.sample(range(1, 8), 2))
        y1, y2 = b0 - m * x1, b0 - m * x2
        if y2 > 0 and (fr["lead"].count("%") == 0 or b0 <= 100):
            break
    return Q(4, fr["lead"].format(x1=x1, x2=x2, y1=y1, y2=y2) + " " + fr["ask"],
             f"Slope: ({y2} - {y1})/({x2} - {x1}) = -{m} per unit time. Start: {y1} + {m} × {x1} = {b0}.",
             answer=b0, wrong=[y1 + m, y1 + y2, b0 - m, y1 * 2 - y2 + m],
             steps=[f"Rate {m} per unit.", f"Start = {y1} + {m} × {x1} = {b0}."])


FRAMES: dict[str, list[Frame]] = {
    "discount_tax": DISCOUNT_TAX, "two_changes": TWO_CHANGES, "ratio_shares": SHARES, "ratio_change": RATIO_CHANGE,
    "nested_percent": NESTED, "reverse_percent_story": REVERSE, "markup_profit": MARKUP, "mixture_story": MIXTURE,
    "combined_work_story": WORK, "meet_story": MEET, "catch_up_story": CATCH, "avg_speed_story": AVG_SPEED,
    "ages_story": AGES, "two_kinds_story": TWO_KINDS, "interest_story": INTEREST, "overtime_story": OVERTIME,
    "remainder_story": PACK, "cycles_story": CYCLES, "tiles_story": TILES, "numbered_story": NUMBERED,
    "digits_story": DIGITS, "consec_story": CONSEC, "arrange_story": ARRANGE, "system_story": PAIRS,
    "break_even_story": BREAK_EVEN, "area_quadratic": AREA_Q, "tolerance_story": TOLERANCE,
    "linear_cost_story": LINEAR_COST, "outfits_story": OUTFITS, "committee_story": COMMITTEE,
    "draws_story": DRAWS, "mean_change_story": MEAN_CHANGE, "freq_median_story": FREQ,
    "weighted_mean_story": GROUPS, "adjacent_story": ADJACENT, "at_least_story": ATLEAST,
    "spent_story": SPENT, "convert_story": CONVERT, "closest_story": CLOSEST, "fence_story": FENCE,
    "shadow_story": SHADOW, "tank_story": TANK, "trend_table": TRENDS, "line_story": LINE_STORY,
}

REGISTRY = [
    ("discount_tax", "GRE-QR-02", "mc", "GM-QR-02"),
    ("two_changes", "GRE-QR-02", "mc", "GM-QR-02"),
    ("ratio_shares", "GRE-QR-02", "ne", "GM-QR-02"),
    ("ratio_change", "GRE-QR-02", "mc", "GM-QR-02"),
    ("nested_percent", "GRE-QR-02", "ne", "GM-QR-02"),
    ("reverse_percent_story", "GRE-QR-02", "mc", "GM-QR-02"),
    ("markup_profit", "GRE-QR-02", "mc", "GM-QR-02"),
    ("mixture_story", "GRE-QR-08", "ne", "GM-QR-04"),
    ("combined_work_story", "GRE-QR-08", "mc", "GM-QR-04"),
    ("meet_story", "GRE-QR-08", "mc", "GM-QR-04"),
    ("catch_up_story", "GRE-QR-08", "mc", "GM-QR-04"),
    ("avg_speed_story", "GRE-QR-08", "ne", "GM-QR-04"),
    ("ages_story", "GRE-QR-08", "ne", "GM-QR-04"),
    ("two_kinds_story", "GRE-QR-03", "ne", "GM-QR-04"),
    ("interest_story", "GRE-QR-02", "mc", "GM-QR-02"),
    ("overtime_story", "GRE-QR-08", "mc", "GM-QR-04"),
    ("remainder_story", "GRE-QR-01", "ne", "GM-QR-01"),
    ("cycles_story", "GRE-QR-01", "ne", "GM-QR-01"),
    ("tiles_story", "GRE-QR-01", "mc", "GM-QR-01"),
    ("numbered_story", "GRE-QR-01", "mc", "GM-QR-01"),
    ("digits_story", "GRE-QR-01", "mc", "GM-QR-01"),
    ("consec_story", "GRE-QR-01", "ne", "GM-QR-01"),
    ("arrange_story", "GRE-QR-01", "mc", "GM-QR-01"),
    ("system_story", "GRE-QR-03", "mc", "GM-QR-03"),
    ("break_even_story", "GRE-QR-03", "ne", "GM-QR-03"),
    ("area_quadratic", "GRE-QR-03", "mc", "GM-QR-03"),
    ("tolerance_story", "GRE-QR-03", "mc", "GM-QR-03"),
    ("linear_cost_story", "GRE-QR-04", "mc", "GM-QR-03"),
    ("outfits_story", "GRE-QR-06", "mc", "GM-QR-05"),
    ("committee_story", "GRE-QR-06", "mc", "GM-QR-05"),
    ("draws_story", "GRE-QR-06", "mc", "GM-QR-05"),
    ("mean_change_story", "GRE-QR-06", "ne", "GM-QR-05"),
    ("freq_median_story", "GRE-QR-10", "mc", "GM-QR-05"),
    ("weighted_mean_story", "GRE-QR-06", "mc", "GM-QR-05"),
    ("adjacent_story", "GRE-QR-06", "mc", "GM-QR-05"),
    ("at_least_story", "GRE-QR-06", "mc", "GM-QR-05"),
    ("spent_story", "GRE-QR-07", "mc", "GM-QR-06"),
    ("convert_story", "GRE-QR-07", "mc", "GM-QR-06"),
    ("closest_story", "GRE-QR-07", "mc", "GM-QR-06"),
    ("fence_story", "GRE-QR-05", "mc", None),
    ("shadow_story", "GRE-QR-05", "mc", None),
    ("tank_story", "GRE-QR-05", "mc", None),
    ("trend_table", "GRE-QR-10", "mc", None),
    ("line_story", "GRE-QR-11", "mc", "GM-QR-03"),
]

TEMPLATES = {name: globals()[name] for name, *_ in REGISTRY}
_ = (Fraction, random)  # re-exported names used in type positions

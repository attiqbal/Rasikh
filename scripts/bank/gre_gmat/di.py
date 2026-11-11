"""GMAT Data Insights drafts.

Generated with computed keys:
* Data Sufficiency (GM-DI-01): every key comes from `ds_key`, which enumerates the cases each
  statement allows and checks whether the question then has exactly one answer.
* Table Analysis (GM-DI-02): random tables; each Yes/No statement is evaluated in code.
* Graphics Interpretation (GM-DI-03): an SVG chart drawn from the data; each drop-down is
  computed from the same numbers.
* Two-Part Analysis (GM-DI-04, quantitative): every pair of options is tried and exactly one pair
  must satisfy the conditions.

Hand-written (author keys, need a blind solve): Multi-Source Reasoning sets (GM-DI-05) and verbal
Two-Part items, in di_written.py.
"""
from __future__ import annotations

import itertools
import math
import random
from fractions import Fraction

from common import LETTERS, Bank, F, Q, dec, ds_key, lettered, num
from di_written import MSR_SETS, TWO_PART_VERBAL

R = random.Random


def pick(rng: R, xs):  # type: ignore[no-untyped-def]
    return xs[rng.randrange(len(xs))]


DS_EXPL = {
    "A": "Statement (1) alone settles the question; statement (2) alone does not.",
    "B": "Statement (2) alone settles the question; statement (1) alone does not.",
    "C": "Neither statement alone settles the question, but together they do.",
    "D": "Each statement alone settles the question.",
    "E": "Even together the statements leave more than one possible answer.",
}


def ds(diff: int, stem: str, s1: str, s2: str, key: str, why: str) -> Q:
    return Q(diff, f"{stem}\n\n(1) {s1}\n(2) {s2}", f"{why} {DS_EXPL[key]}", kind="ds", key=key,
             check="enumerated every case the statements allow")


INTS = range(-60, 61)
POS = range(1, 400)


def ds_value_square(rng: R) -> Q:
    k = rng.randint(2, 9)
    first = pick(rng, [(f"x^2 = {k * k}", lambda x: x * x == k * k), (f"|x| = {k}", lambda x: abs(x) == k),
                       (f"x^3 = {k ** 3}", lambda x: x**3 == k**3)])
    form = pick(rng, ["x > 0", f"x < {k}", f"x > -{k}", "x^3 < 0", "x is even" if k % 2 == 0 else "x is odd"])
    tests = {"x > 0": lambda x: x > 0, f"x < {k}": lambda x: x < k, f"x > -{k}": lambda x: x > -k,
             "x^3 < 0": lambda x: x**3 < 0, "x is even": lambda x: x % 2 == 0, "x is odd": lambda x: x % 2 == 1}
    key = ds_key(INTS, lambda x: x, first[1], tests[form])
    return ds(2 if key == "C" else 3, "What is the value of the integer x?", first[0], form, key,
              f"Statement (1) leaves {'one value' if first[0].startswith('x^3') else f'x = {k} or x = -{k}'}. Statement (2) says {form}.")


def ds_compare(rng: R) -> Q:
    d, s = rng.randint(1, 9), rng.randint(-10, 20)
    pool = [(f"x - y = {d}", lambda x, y: x - y == d), (f"x + y = {s}", lambda x, y: x + y == s),
            (f"x = {d} + y", lambda x, y: x == d + y), (f"y - x = {d}", lambda x, y: y - x == d),
            (f"2x > 2y + {d}", lambda x, y: 2 * x > 2 * y + d), (f"x > {s}", lambda x, y: x > s)]
    (t1, f1), (t2, f2) = rng.sample(pool, 2)
    cases = [(x, y) for x in range(-40, 41) for y in range(-40, 41)]
    key = ds_key(cases, lambda c: c[0] > c[1], lambda c: f1(*c), lambda c: f2(*c))
    return ds(3, "Is x > y?", t1, t2, key, "Test whether each statement fixes the order of x and y.")


def ds_sum(rng: R) -> Q:
    a, b = rng.sample(range(2, 8), 2)
    x, y = rng.randint(-6, 12), rng.randint(-6, 12)
    pool = [(f"{a}x + {a}y = {a * (x + y)}", lambda p, q: a * p + a * q == a * (x + y)),
            (f"x - y = {x - y}", lambda p, q: p - q == x - y),
            (f"{a}x + {b}y = {a * x + b * y}", lambda p, q: a * p + b * q == a * x + b * y),
            (f"{b}x + {a}y = {b * x + a * y}", lambda p, q: b * p + a * q == b * x + a * y),
            (f"x = {x}", lambda p, q: p == x)]
    (t1, f1), (t2, f2) = rng.sample(pool, 2)
    cases = [(p, q) for p in range(-40, 41) for q in range(-40, 41)]
    key = ds_key(cases, lambda c: c[0] + c[1], lambda c: f1(*c), lambda c: f2(*c))
    return ds(4, "What is the value of x + y?", t1, t2, key,
              "A single equation in x and y fixes x + y only if it is a multiple of x + y; two independent equations fix both unknowns.")


PARITY = [
    ("3n is even", lambda n: (3 * n) % 2 == 0), ("n + 1 is odd", lambda n: (n + 1) % 2 == 1),
    ("n^2 + n is even", lambda n: (n * n + n) % 2 == 0), ("n is a multiple of 3", lambda n: n % 3 == 0),
    ("n/2 is an integer", lambda n: n % 2 == 0), ("2n is even", lambda n: True),
    ("n + 3 is even", lambda n: (n + 3) % 2 == 0), ("n^2 is odd", lambda n: n * n % 2 == 1),
    ("n is a multiple of 4", lambda n: n % 4 == 0), ("5n is a multiple of 10", lambda n: (5 * n) % 10 == 0),
]


def ds_parity(rng: R) -> Q:
    (t1, f1), (t2, f2) = rng.sample(PARITY, 2)
    key = ds_key(POS, lambda n: n % 2 == 0, f1, f2)
    return ds(4, "If n is a positive integer, is n even?", t1, t2, key,
              "A statement is sufficient if it forces n to be always even or always odd; one that is true for every n tells us nothing.")


def ds_remainder(rng: R) -> Q:
    d = pick(rng, [3, 4, 5, 6])
    k = pick(rng, [2, 3])
    r1 = rng.randint(0, d * k - 1)
    d2 = pick(rng, [x for x in (2, 3, 4, 5, 7, 9) if x != d])
    r2 = rng.randint(0, d2 - 1)
    t1 = f"When n is divided by {d * k}, the remainder is {r1}."
    t2 = f"When n is divided by {d2}, the remainder is {r2}."
    cases = [n for n in range(1, 3000)]
    try:
        key = ds_key(cases, lambda n: n % d, lambda n: n % (d * k) == r1, lambda n: n % d2 == r2)
    except ValueError:
        return ds_remainder(rng)
    if rng.random() < 0.5:
        t1, t2 = t2, t1
        key = {"A": "B", "B": "A"}.get(key, key)
    return ds(5, f"If n is a positive integer, what is the remainder when n is divided by {d}?", t1, t2, key,
              f"Knowing n modulo a multiple of {d} fixes n modulo {d}; knowing it modulo an unrelated number does not, and two moduli together fix n modulo their least common multiple.")


SIGNS = [
    ("x > 0", lambda x, y: x > 0), ("y > 0", lambda x, y: y > 0), ("x/y > 0", lambda x, y: x * y > 0),
    ("x + y > 0", lambda x, y: x + y > 0), ("x^2 y > 0", lambda x, y: x * x * y > 0),
    ("x y^2 > 0", lambda x, y: x * y * y > 0), ("y < 0", lambda x, y: y < 0), ("x - y > 0", lambda x, y: x - y > 0),
]


def ds_signs(rng: R) -> Q:
    (t1, f1), (t2, f2) = rng.sample(SIGNS, 2)
    vals = [v for v in range(-12, 13) if v]
    cases = [(x, y) for x in vals for y in vals]
    try:
        key = ds_key(cases, lambda c: c[0] * c[1] > 0, lambda c: f1(*c), lambda c: f2(*c))
    except ValueError:
        return ds_signs(rng)
    return ds(4, "If x and y are nonzero numbers, is xy > 0?", t1, t2, key,
              "xy > 0 exactly when x and y have the same sign; check whether each statement fixes that.")


def ds_coins(rng: R) -> Q:
    want_unique = rng.random() < 0.5
    cases = [(x, y) for x in range(0, 60) for y in range(0, 60)]
    while True:
        p, q = rng.sample([25, 30, 40, 45, 50, 60, 70, 75, 80, 90], 2)
        a, b = rng.randint(1, 15), rng.randint(1, 15)
        R_ = a * p + b * q
        sols2 = [c for c in cases if c[0] * p + c[1] * q == R_]
        if (len(sols2) == 1) == want_unique:
            break
    key = ds_key(cases, lambda c: c[0], lambda c: c[0] + c[1] == a + b, lambda c: c[0] * p + c[1] * q == R_)
    return ds(6, f"A shop sold only pens, at {p} cents each, and pencils, at {q} cents each. How many pens did it sell?",
              f"The shop sold {a + b} items in all.", f"The shop's total sales were {R_} cents.", key,
              f"Statement (2) is one equation, but the numbers of pens and pencils must be whole numbers, so count its solutions: it has {len(sols2)} in whole numbers.")


def ds_average(rng: R) -> Q:
    s1, s2, m = rng.randint(5, 40), rng.randint(5, 40), rng.randint(5, 30)
    pool = [(f"a + b = {s1}", lambda a, b, c: a + b == s1), (f"c = {s2}", lambda a, b, c: c == s2),
            (f"a + b + c = {3 * m}", lambda a, b, c: a + b + c == 3 * m),
            (f"a + b + 2c = {s1 + 2 * s2}", lambda a, b, c: a + b + 2 * c == s1 + 2 * s2),
            (f"a - b = {s1 % 7}", lambda a, b, c: a - b == s1 % 7)]
    (t1, f1), (t2, f2) = rng.sample(pool, 2)
    cases = [(a, b, c) for a in range(-5, 46) for b in range(-5, 46) for c in range(-5, 46)]
    try:
        key = ds_key(cases, lambda t: F(sum(t), 3), lambda t: f1(*t), lambda t: f2(*t))
    except ValueError:
        return ds_average(rng)
    return ds(5, "What is the average (arithmetic mean) of a, b and c?", t1, t2, key,
              "The average is fixed exactly when a + b + c is fixed.")


REAL_GRID = [F(k, 4) for k in range(-24, 25) if k]
REAL_PREDS = [
    ("x^3 > x", lambda x: x**3 > x), ("x^2 > x", lambda x: x * x > x), ("x > -1", lambda x: x > -1),
    ("1/x < 1", lambda x: 1 / x < 1), ("x^2 < 1", lambda x: x * x < 1), ("|x| > x", lambda x: abs(x) > x),
    ("x^2 > 1", lambda x: x * x > 1), ("x < 1", lambda x: x < 1),
]


def ds_real_sign(rng: R) -> Q:
    (t1, f1), (t2, f2) = rng.sample(REAL_PREDS, 2)
    try:
        key = ds_key(REAL_GRID, lambda x: x > 0, f1, f2)
    except ValueError:
        return ds_real_sign(rng)
    return ds(6, "If x is a nonzero number, is x > 0?", t1, t2, key,
              "Solve each inequality as a set of intervals (the boundaries are -1, 0 and 1) and check whether it lies entirely on one side of 0.")


def ds_range_multiple(rng: R) -> Q:
    m = rng.randint(3, 9)
    lo = rng.randint(0, 40)
    hi = lo + rng.randint(3, 2 * m + 1)
    t1, t2 = f"{lo} < k < {hi}", f"k is a multiple of {m}"
    try:
        key = ds_key(range(-100, 200), lambda k: k, lambda k: lo < k < hi, lambda k: k % m == 0)
    except ValueError:
        return ds_range_multiple(rng)
    return ds(3, "What is the value of the integer k?", t1, t2, key,
              f"Count the multiples of {m} strictly between {lo} and {hi}.")


def ds_percent_path(rng: R) -> Q:
    p, q = rng.choice(range(5, 40, 5)), rng.choice(range(5, 40, 5))
    grid = [(F(a, 100), F(b, 100)) for a in range(-50, 55, 5) for b in range(-50, 55, 5)]
    s1 = (f"From Monday to Tuesday the price rose {p} percent.", lambda c: c[0] == F(p, 100))
    s2 = (f"From Tuesday to Wednesday the price fell {q} percent.", lambda c: c[1] == F(-q, 100))
    whole = (1 + F(p, 100)) * (1 - F(q, 100))
    if rng.random() < 0.4:
        s2 = (f"Wednesday's price was {dec(whole * 100, 2)} percent of Monday's price.", lambda c: (1 + c[0]) * (1 + c[1]) == whole)
    first, second = (s1, s2) if rng.random() < 0.5 else (s2, s1)
    key = ds_key(grid, lambda c: (1 + c[0]) * (1 + c[1]), lambda c: first[1](c), lambda c: second[1](c))
    return ds(3, "By what percent did the price of a share change from Monday to Wednesday?", first[0], second[0], key,
              "The overall change is the product of the two daily factors (or is given directly).")


def ds_club(rng: R) -> Q:
    a, b = rng.sample(range(1, 8), 2)
    if math.gcd(a, b) != 1:
        a, b = 2, 3
    t = rng.randint(2, 12)
    men, women = a * t, b * t
    s1 = (f"The ratio of men to women in the club is {a}:{b}.", lambda m, w: m * b == w * a)
    roll = rng.random()
    if roll < 0.35:
        s2 = (f"There are {abs(women - men)} more {'women' if women > men else 'men'} than {'men' if women > men else 'women'}.",
              lambda m, w: abs(w - m) == abs(women - men) and (w > m) == (women > men))
    elif roll < 0.7:
        s2 = (f"The club has {men + women} members.", lambda m, w: m + w == men + women)
    else:
        s2 = (f"Of the club's {men + women} members, {men} are men.", lambda m, w: m + w == men + women and m == men)
    first, second = (s1, s2) if rng.random() < 0.5 else (s2, s1)
    cases = [(m, w) for m in range(1, 200) for w in range(1, 200)]
    key = ds_key(cases, lambda c: c[1], lambda c: first[1](*c), lambda c: second[1](*c))
    return ds(3, "How many women are members of the club?", first[0], second[0], key,
              "A ratio fixes only the proportion; a count of members turns it into actual numbers.")


def ds_work(rng: R) -> Q:
    while True:
        a, b = rng.randint(2, 30), rng.randint(2, 30)
        t = F(a * b, a + b)
        if t.denominator == 1 and a != b:
            break
    cases = [(x, y) for x in range(1, 121) for y in range(1, 121)]
    s1 = (f"Working together, A and B take {num(t)} hours to fill the order.", lambda c: F(c[0] * c[1], c[0] + c[1]) == t)
    s2 = (f"Machine B alone takes {b} hours to fill the order.", lambda c: c[1] == b)
    if rng.random() < 0.35:
        k = rng.randint(2, 4)
        s2 = (f"Working alone, machine A fills {k} such orders in {k * a} hours.", lambda c: c[0] == a)
    first, second = (s1, s2) if rng.random() < 0.5 else (s2, s1)
    key = ds_key(cases, lambda c: c[0], lambda c: first[1](c), lambda c: second[1](c))
    return ds(5, "Machines A and B each work at a constant rate. How many hours does machine A, working alone, take to fill an order?",
              first[0], second[0], key,
              "Rates add: 1/A + 1/B = 1/(time together). One equation with two unknowns is not enough; a second fact about A or B fixes A.")


def consistent(t):  # type: ignore[no-untyped-def]
    """Redraw until the two statements can both be true (real DS statements never conflict)."""
    def make(rng: R) -> Q:
        for _ in range(200):
            try:
                return t(rng)  # type: ignore[no-any-return]
            except ValueError:
                continue
        raise RuntimeError(t.__name__)
    return make


def spread_keys(make, used: dict[str, int]):  # type: ignore[no-untyped-def]
    """Draw a few variants and keep the one whose key has been used least, so the five DS
    answers are spread across the bank instead of piling up on C."""
    def pick_one(rng: R) -> Q:
        best = None
        for _ in range(12):
            q = make(rng)
            if best is None or used[q.key] < used[best.key]:
                best = q
        used[best.key] += 1
        return best  # type: ignore[return-value]
    return pick_one


DS_TEMPLATES = [ds_value_square, ds_compare, ds_sum, ds_parity, ds_remainder, ds_signs, ds_coins,
                ds_average, ds_real_sign, ds_range_multiple, ds_percent_path, ds_club, ds_work]


# ---------------------------------------------------------------- table analysis
def yes_no(rng: R, intro: str, head: list[str], rows: list[list[str]], statements: list[tuple[str, bool]], diff: int) -> Q:
    rng.shuffle(statements)
    statements = statements[:3]
    key = "|".join("Y" if v else "N" for _t, v in statements)
    expl = " ".join(f"{t}: {'Yes' if v else 'No'}." for t, v in statements)
    return Q(diff, f"{intro}\n\nFor each statement, select Yes if it is true based on the information in the table. Otherwise select No.",
             expl, kind="seq", key=key,
             extra={"answer_type": "table_analysis", "table": [head, *rows],
                    "statements": [t for t, _v in statements], "statement_options": ["Yes", "No"]},
             check="statements evaluated in code")


def ta_stores(rng: R) -> Q:
    names = ["Avon", "Brook", "Cedar", "Dale", "Elm", "Fern"]
    rev = [rng.randint(20, 90) * 10 for _ in names]
    emp = [rng.randint(4, 30) for _ in names]
    per = [F(r, e) for r, e in zip(rev, emp, strict=True)]
    best = max(range(6), key=lambda i: per[i])
    med = F(sorted(rev)[2] + sorted(rev)[3], 2)
    thr = rng.choice([v for v in range(200, 900, 50) if abs(v - med) >= 20])
    e_thr = rng.randint(8, 20)
    i = rng.randrange(6)
    st = [(f"{names[i]} has the highest revenue per employee of the six stores", i == best),
          (f"The median revenue of the six stores is greater than ${thr} thousand", med > thr),
          (f"More than half of the stores have more than {e_thr} employees", sum(e > e_thr for e in emp) > 3),
          (f"Total revenue of the six stores is more than ${sum(rev) // 100 * 100 if rng.random() < 0.5 else sum(rev) // 100 * 100 + 100} thousand", None)]
    tot_thr = int(st[3][0].split("$")[1].split(" ")[0])
    st[3] = (st[3][0], sum(rev) > tot_thr)
    return yes_no(rng, "The table shows last year's revenue, in thousands of dollars, and the number of employees at six stores of a retail chain.",
                  ["Store", "Revenue ($ thousands)", "Employees"], [[n, str(r), str(e)] for n, r, e in zip(names, rev, emp, strict=True)],
                  st, 4)


def ta_exports(rng: R) -> Q:
    names = ["Arland", "Belmora", "Corvia", "Denmar", "Estova"]
    a = [rng.randint(30, 150) for _ in names]
    b = [x + rng.randint(-20, 40) for x in a]
    pct = [F(y - x, x) * 100 for x, y in zip(a, b, strict=True)]
    i, j = rng.sample(range(5), 2)
    p = rng.choice(range(5, 35, 5))
    st = [(f"{names[i]}'s exports grew by a greater percent than {names[j]}'s", pct[i] > pct[j]),
          ("At least two countries had lower exports in 2024 than in 2023", sum(y < x for x, y in zip(a, b, strict=True)) >= 2),
          (f"Total exports of the five countries rose by more than {p} percent", F(sum(b) - sum(a), sum(a)) * 100 > p),
          ("The country with the largest exports in 2023 also had the largest exports in 2024", max(range(5), key=lambda k: a[k]) == max(range(5), key=lambda k: b[k]))]
    return yes_no(rng, "The table shows the value of goods exported by five countries, in billions of dollars, in 2023 and 2024.",
                  ["Country", "2023", "2024"], [[n, str(x), str(y)] for n, x, y in zip(names, a, b, strict=True)], st, 5)


def ta_products(rng: R) -> Q:
    names = ["Kettle", "Toaster", "Blender", "Mixer", "Grill"]
    price = [rng.randint(15, 120) for _ in names]
    units = [rng.randint(50, 900) for _ in names]
    rev = [p * u for p, u in zip(price, units, strict=True)]
    i, j = rng.sample(range(5), 2)
    top = max(range(5), key=lambda k: rev[k])
    k = rng.randrange(5)
    st = [(f"The {names[i].lower()} brought in more revenue than the {names[j].lower()}", rev[i] > rev[j]),
          (f"The {names[k].lower()} brought in the most revenue of the five products", k == top),
          ("The product with the highest price sold the fewest units", max(range(5), key=lambda q: price[q]) == min(range(5), key=lambda q: units[q])),
          (f"The {names[i].lower()} accounted for more than 20 percent of total revenue", F(rev[i], sum(rev)) > F(1, 5))]
    return yes_no(rng, "The table shows the price and the number of units sold last month for five kitchen products made by one company.",
                  ["Product", "Price ($)", "Units sold"], [[n, str(p), str(u)] for n, p, u in zip(names, price, units, strict=True)], st, 4)


def ta_survey(rng: R) -> Q:
    names = ["North", "South", "East", "West"]
    n = [rng.randint(10, 80) * 10 for _ in names]
    s = [rng.randint(30, 95) for _ in names]
    sat = [F(a * b, 100) for a, b in zip(n, s, strict=True)]
    i, j = rng.sample(range(4), 2)
    overall = F(sum(sat), sum(n)) * 100
    thr = rng.choice([v for v in range(35, 95, 5) if abs(v - overall) > 1])
    st = [(f"More respondents were satisfied in {names[i]} than in {names[j]}", sat[i] > sat[j]),
          (f"Across all four regions, more than {thr} percent of respondents were satisfied", overall > thr),
          ("The region with the highest percent satisfied also had the most satisfied respondents", max(range(4), key=lambda k: s[k]) == max(range(4), key=lambda k: sat[k])),
          (f"{names[i]} had more than twice as many respondents as {names[j]}", n[i] > 2 * n[j])]
    return yes_no(rng, "The table shows the number of people surveyed in four regions and the percent of them who said they were satisfied with local bus services.",
                  ["Region", "Respondents", "Percent satisfied"], [[a, str(b), f"{c}%"] for a, b, c in zip(names, n, s, strict=True)], st, 5)


def ta_flights(rng: R) -> Q:
    names = ["Skyway", "Polar", "Coastal", "Summit", "Harbor"]
    fl = [rng.randint(40, 300) * 10 for _ in names]
    dl = [rng.randint(f // 20, f // 4) for f in fl]
    rate = [F(d, f) for d, f in zip(dl, fl, strict=True)]
    i = rng.randrange(5)
    p = rng.choice([5, 10, 15, 20])
    st = [(f"{names[i]} had the lowest share of delayed flights", i == min(range(5), key=lambda k: rate[k])),
          (f"More than {p} percent of all flights were delayed", F(sum(dl), sum(fl)) * 100 > p),
          ("The airline with the most flights also had the most delayed flights", max(range(5), key=lambda k: fl[k]) == max(range(5), key=lambda k: dl[k])),
          (f"Fewer than half of the airlines delayed more than {p} percent of their flights", sum(r * 100 > p for r in rate) < 2.5)]
    return yes_no(rng, "The table shows the number of flights and the number of delayed flights last quarter for five airlines at one airport.",
                  ["Airline", "Flights", "Delayed flights"], [[a, str(b), str(c)] for a, b, c in zip(names, fl, dl, strict=True)], st, 5)


def ta_payroll(rng: R) -> Q:
    names = ["Sales", "Support", "Research", "Finance", "Legal"]
    staff = [rng.randint(3, 40) for _ in names]
    sal = [rng.randint(40, 140) for _ in names]
    pay = [a * b for a, b in zip(staff, sal, strict=True)]
    i, j = rng.sample(range(5), 2)
    avg = F(sum(pay), sum(staff))
    thr = rng.choice([v for v in range(50, 130, 5) if abs(v - avg) > 1])
    st = [(f"The total payroll of {names[i]} is greater than that of {names[j]}", pay[i] > pay[j]),
          (f"The average salary across all five departments is more than ${thr} thousand", avg > thr),
          ("The department with the highest average salary has the largest total payroll", max(range(5), key=lambda k: sal[k]) == max(range(5), key=lambda k: pay[k])),
          (f"{names[i]} has more employees than {names[j]} and {names[(j + 1) % 5 if (j + 1) % 5 != i else (j + 2) % 5]} combined", staff[i] > staff[j] + staff[(j + 1) % 5 if (j + 1) % 5 != i else (j + 2) % 5])]
    return yes_no(rng, "The table shows the number of employees and the average annual salary, in thousands of dollars, in five departments of a firm.",
                  ["Department", "Employees", "Average salary ($ thousands)"], [[a, str(b), str(c)] for a, b, c in zip(names, staff, sal, strict=True)], st, 6)


def ta_schools(rng: R) -> Q:
    names = ["Ashford", "Birch Hill", "Carlow", "Dunmore", "Eastgate", "Fairview"]
    a = [rng.randint(200, 1200) for _ in names]
    b = [x + rng.randint(-120, 160) for x in a]
    ch = [y - x for x, y in zip(a, b, strict=True)]
    i = rng.randrange(6)
    st = [(f"{names[i]} had the largest increase in enrollment, in number of students", i == max(range(6), key=lambda k: ch[k])),
          ("The median enrollment rose from 2023 to 2024", sorted(b)[2] + sorted(b)[3] > sorted(a)[2] + sorted(a)[3]),
          ("Exactly two schools had lower enrollment in 2024 than in 2023", sum(c < 0 for c in ch) == 2),
          (f"{names[i]}'s enrollment changed by more than 10 percent", abs(F(ch[i], a[i])) > F(1, 10))]
    return yes_no(rng, "The table shows student enrollment at six schools in a district in 2023 and 2024.",
                  ["School", "2023", "2024"], [[n, str(x), str(y)] for n, x, y in zip(names, a, b, strict=True)], st, 4)


TA_TEMPLATES = [ta_stores, ta_exports, ta_products, ta_survey, ta_flights, ta_payroll, ta_schools]


# ---------------------------------------------------------------- graphics interpretation
def bar_svg(title: str, cats: list[str], vals: list[int], unit: str) -> str:
    w, h, left, bottom, top = 480, 300, 56, 40, 36
    top_val = max(vals)
    step = next(s for s in (5, 10, 20, 25, 50, 100, 200, 250, 500, 1000) if top_val / s <= 8)
    vmax = math.ceil(top_val / step) * step
    plot_h = h - bottom - top
    bw = (w - left - 20) / len(cats)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" font-family="sans-serif" font-size="12">',
             f'<text x="{w / 2:.0f}" y="20" text-anchor="middle" font-size="14">{title}</text>']
    for v in range(0, vmax + 1, step):
        y = top + plot_h - plot_h * v / vmax
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{w - 20}" y2="{y:.1f}" stroke="#bbb" stroke-width="0.5"/>')
        parts.append(f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end">{v}</text>')
    for k, (c, v) in enumerate(zip(cats, vals, strict=True)):
        x = left + k * bw + bw * 0.15
        bh = plot_h * v / vmax
        parts.append(f'<rect x="{x:.1f}" y="{top + plot_h - bh:.1f}" width="{bw * 0.7:.1f}" height="{bh:.1f}" fill="#4a6fa5"/>')
        parts.append(f'<text x="{x + bw * 0.35:.1f}" y="{h - bottom + 16}" text-anchor="middle">{c}</text>')
    parts.append(f'<text x="14" y="{top + plot_h / 2:.0f}" transform="rotate(-90 14 {top + plot_h / 2:.0f})" text-anchor="middle">{unit}</text>')
    parts.append(f'<line x1="{left}" y1="{top + plot_h}" x2="{w - 20}" y2="{top + plot_h}" stroke="#333"/></svg>')
    return "".join(parts)


def line_svg(title: str, xs: list[str], vals: list[int], unit: str) -> str:
    w, h, left, bottom, top = 480, 300, 56, 40, 36
    step = next(s for s in (5, 10, 20, 25, 50, 100, 200, 250, 500, 1000) if max(vals) / s <= 8)
    vmax = math.ceil(max(vals) / step) * step
    plot_h, plot_w = h - bottom - top, w - left - 30
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img" font-family="sans-serif" font-size="12">',
             f'<text x="{w / 2:.0f}" y="20" text-anchor="middle" font-size="14">{title}</text>']
    for v in range(0, vmax + 1, step):
        y = top + plot_h - plot_h * v / vmax
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left + plot_w}" y2="{y:.1f}" stroke="#bbb" stroke-width="0.5"/>')
        parts.append(f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end">{v}</text>')
    pts = []
    for k, (x, v) in enumerate(zip(xs, vals, strict=True)):
        px = left + plot_w * k / (len(xs) - 1)
        py = top + plot_h - plot_h * v / vmax
        pts.append(f"{px:.1f},{py:.1f}")
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="#a5544a"/>')
        parts.append(f'<text x="{px:.1f}" y="{h - bottom + 16}" text-anchor="middle">{x}</text>')
    parts.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="#a5544a" stroke-width="2"/>')
    parts.append(f'<text x="14" y="{top + plot_h / 2:.0f}" transform="rotate(-90 14 {top + plot_h / 2:.0f})" text-anchor="middle">{unit}</text></svg>')
    return "".join(parts)


def gi(rng: R, diff: int, intro: str, stem: str, blanks: list[tuple[str, list[str]]], svg: str, alt: str, expl: str) -> Q:
    out, letters = [], []
    for label, (key, opts) in zip(("i", "ii"), blanks, strict=True):
        assert key in opts and len(set(opts)) == len(opts)
        letters.append(LETTERS[opts.index(key)])
        out.append({"label": label, "options": opts, "correct": key, "correct_letter": letters[-1]})
    return Q(diff, f"{intro}\n\n{stem}", expl, kind="seq", key="|".join(letters),
             extra={"answer_type": "graphics_interpretation", "blanks": out,
                    "figure": {"asset": "inline-svg", "svg": svg, "alt_text": alt}},
             check="drop-downs computed from the plotted data")


def gi_bars_ratio(rng: R) -> Q:
    cats = ["Q1", "Q2", "Q3", "Q4"]
    while True:
        vals = [rng.randint(4, 40) * 5 for _ in cats]
        hi, lo = max(vals), min(vals)
        ratio = F(hi, lo)
        bands = [("less than 1.5 times", lambda r: r < F(3, 2)), ("between 1.5 and 2 times", lambda r: F(3, 2) <= r < 2),
                 ("between 2 and 3 times", lambda r: 2 <= r < 3), ("at least 3 times", lambda r: r >= 3)]
        if all(abs(ratio - b) > F(1, 20) for b in (F(3, 2), 2, 3)) and len(set(vals)) == 4:
            break
    band = next(t for t, f in bands if f(ratio))
    tot = sum(vals)
    share_q = rng.randrange(4)
    sh = F(vals[share_q], tot) * 100
    opts2 = ["less than 20%", "between 20% and 30%", "between 30% and 40%", "more than 40%"]
    if any(abs(sh - b) < 1 for b in (20, 30, 40)):
        return gi_bars_ratio(rng)
    k2 = opts2[0 if sh < 20 else 1 if sh < 30 else 2 if sh < 40 else 3]
    svg = bar_svg("Units sold by quarter", cats, vals, "Units")
    return gi(rng, 4, "The bar graph shows the number of units of a product sold in each quarter of last year.",
              f"The highest quarterly figure was (i)______ the lowest. {cats[share_q]} accounted for (ii)______ of the year's units.",
              [(band, [t for t, _ in bands]), (k2, opts2)], svg,
              "Bar graph of units sold by quarter: " + ", ".join(f"{c} {v}" for c, v in zip(cats, vals, strict=True)) + ".",
              f"Highest {hi}, lowest {lo}: ratio {float(ratio):.2f}. {cats[share_q]} sold {vals[share_q]} of {tot} units, {float(sh):.1f}%.")


def gi_line_change(rng: R) -> Q:
    years = ["2019", "2020", "2021", "2022", "2023", "2024"]
    while True:
        vals = [rng.randint(10, 60) * 10 for _ in years]
        diffs = [b - a for a, b in zip(vals, vals[1:], strict=False)]
        big = max(range(5), key=lambda k: abs(diffs[k]))
        if sorted(abs(d) for d in diffs)[-1] - sorted(abs(d) for d in diffs)[-2] >= 30 and diffs[big] != 0:
            break
    pairs = [f"{years[k]} to {years[k + 1]}" for k in range(5)]
    ch = F(vals[-1] - vals[0], vals[0]) * 100
    opts2 = ["decreased by more than 25%", "decreased by up to 25%", "increased by up to 25%", "increased by more than 25%"]
    if abs(ch) < 1 or abs(abs(ch) - 25) < 1:
        return gi_line_change(rng)
    k2 = opts2[0 if ch < -25 else 1 if ch < 0 else 2 if ch <= 25 else 3]
    svg = line_svg("Annual visitors (thousands)", years, vals, "Visitors (thousands)")
    return gi(rng, 5, "The line graph shows the number of visitors, in thousands, to a regional park each year from 2019 to 2024.",
              "The largest change from one year to the next occurred from (i)______. From 2019 to 2024, the number of visitors (ii)______.",
              [(pairs[big], pairs), (k2, opts2)], svg,
              "Line graph of visitors in thousands: " + ", ".join(f"{y} {v}" for y, v in zip(years, vals, strict=True)) + ".",
              f"Year-to-year changes: {', '.join(f'{p}: {d:+d}' for p, d in zip(pairs, diffs, strict=True))}. From 2019 to 2024 the change was {float(ch):+.1f}%.")


def gi_bars_mean(rng: R) -> Q:
    cats = ["Mon", "Tue", "Wed", "Thu", "Fri"]
    while True:
        vals = [rng.randint(5, 30) * 4 for _ in cats]
        m = F(sum(vals), 5)
        above = sum(v > m for v in vals)
        if all(v != m for v in vals):
            break
    opts1 = ["1", "2", "3", "4"]
    if str(above) not in opts1:
        return gi_bars_mean(rng)
    med = sorted(vals)[2]
    rel = "greater than" if m > med else "less than" if m < med else "equal to"
    svg = bar_svg("Orders received by day", cats, vals, "Orders")
    return gi(rng, 5, "The bar graph shows the number of online orders a small business received on each weekday of one week.",
              "On (i)______ of the five days, the number of orders was above the average for the week. The average number of orders per day was (ii)______ the median.",
              [(str(above), opts1), (rel, ["greater than", "equal to", "less than"])], svg,
              "Bar graph of orders: " + ", ".join(f"{c} {v}" for c, v in zip(cats, vals, strict=True)) + ".",
              f"The average is {sum(vals)}/5 = {dec(m, 1)}; {above} days are above it. The median is {med}.")


def gi_two_series(rng: R) -> Q:
    cats = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
    while True:
        vals = [rng.randint(20, 90) for _ in cats]
        target = rng.randint(40, 70)
        months_over = [c for c, v in zip(cats, vals, strict=True) if v > target]
        if 1 <= len(months_over) <= 5 and all(v != target for v in vals):
            break
    first = months_over[0]
    cnt = len(months_over)
    svg = bar_svg(f"Monthly sales (target {target})", cats, vals, "Sales ($ thousands)")
    return gi(rng, 3, f"The bar graph shows a store's monthly sales, in thousands of dollars, for the first half of the year. The store's monthly target was ${target} thousand.",
              "The first month in which sales exceeded the target was (i)______, and sales exceeded the target in (ii)______ of the six months.",
              [(first, cats), (str(cnt), ["1", "2", "3", "4", "5"])], svg,
              "Bar graph of monthly sales in thousands of dollars: " + ", ".join(f"{c} {v}" for c, v in zip(cats, vals, strict=True)) + ".",
              f"Months above {target}: {', '.join(months_over)}.")


def gi_growth(rng: R) -> Q:
    years = ["2020", "2021", "2022", "2023"]
    while True:
        base = rng.randint(20, 60) * 10
        g = [rng.choice([-10, 5, 10, 15, 20, 25]) for _ in range(3)]
        vals = [base]
        for p in g:
            vals.append(vals[-1] * (100 + p) // 100)
        rates = [F(b - a, a) * 100 for a, b in zip(vals, vals[1:], strict=False)]
        best = max(range(3), key=lambda k: rates[k])
        # The question says "grew" and asks for the greatest increase: both must be real growth
        # (a 15% fall was keyed "grew by less than 10%" before the 2026-11-11 audit).
        if sorted(rates)[-1] - sorted(rates)[-2] >= 3 and rates[best] > 0 and vals[-1] > vals[0]:
            break
    pairs = [f"{years[k]} to {years[k + 1]}" for k in range(3)]
    tot = F(vals[-1] - vals[0], vals[0]) * 100
    opts2 = ["less than 10%", "between 10% and 30%", "between 30% and 50%", "more than 50%"]
    if any(abs(tot - b) < 1 for b in (10, 30, 50)):
        return gi_growth(rng)
    k2 = opts2[0 if tot < 10 else 1 if tot < 30 else 2 if tot < 50 else 3]
    svg = line_svg("Subscribers", years, vals, "Subscribers")
    return gi(rng, 6, "The line graph shows the number of subscribers to a newsletter at the start of each year from 2020 to 2023.",
              "The greatest percent increase from one year to the next was from (i)______. Over the whole period, the number of subscribers grew by (ii)______.",
              [(pairs[best], pairs), (k2, opts2)], svg,
              "Line graph of subscribers: " + ", ".join(f"{y} {v}" for y, v in zip(years, vals, strict=True)) + ".",
              f"Year-to-year changes: {', '.join(f'{p}: {float(r):.1f}%' for p, r in zip(pairs, rates, strict=True))}. Overall {float(tot):.1f}%.")


GI_TEMPLATES = [gi_bars_ratio, gi_line_change, gi_bars_mean, gi_two_series, gi_growth]


# ---------------------------------------------------------------- two-part analysis (quantitative)
def two_part(diff: int, stem: str, cols: list[str], opts: list[Fraction], cond, expl: str, show=num) -> Q:  # type: ignore[no-untyped-def]
    opts = sorted({F(o) for o in opts if F(o) > 0})
    k = 1
    while len(opts) < 5:  # pad with nearby values that break the conditions
        for cand in (max(opts) + 5 * k, max(1, min(opts) - k), opts[len(opts) // 2] + k):
            cand = F(cand)
            if cand not in opts and len(opts) < 5:
                trial = sorted([*opts, cand])
                if sum(1 for i in trial for j in trial if cond(i, j)) == 1:
                    opts = trial
        k += 1
    pairs = [(i, j) for i in range(len(opts)) for j in range(len(opts)) if cond(opts[i], opts[j])]
    assert len(pairs) == 1, (stem, pairs)
    i, j = pairs[0]
    return Q(diff, stem, expl, kind="seq", key=f"{LETTERS[i]}|{LETTERS[j]}", options=[show(o) for o in opts],
             extra={"answer_type": "two_part_analysis", "columns": cols}, check="tried every pair of options")


def tp_system(rng: R) -> Q:
    while True:
        a, b, c, d = rng.randint(1, 6), rng.randint(1, 6), rng.randint(1, 6), rng.randint(1, 6)
        x, y = rng.randint(1, 12), rng.randint(1, 12)
        if a * d - b * c != 0 and x != y:
            break
    p, q = a * x + b * y, c * x - d * y
    opts = sorted({F(x), F(y), F(x + 1), F(y + 2), F(abs(x - y)), F(x + y)})[:6]
    while len(opts) < 6:
        opts.append(max(opts) + 1)
    opts = sorted(set(opts))
    return two_part(4, f"Select a value for x and a value for y that together satisfy both {a}x + {b}y = {p} and {c}x - {d}y = {q}. Make only one selection in each column.",
                    ["x", "y"], opts, lambda u, v: a * u + b * v == p and c * u - d * v == q,
                    f"Solving the two equations gives x = {x} and y = {y}.")


def tp_mixture(rng: R) -> Q:
    while True:
        p1, p2 = rng.choice([10, 20, 25]), rng.choice([40, 50, 60])
        target = rng.choice(range(p1 + 5, p2, 5))
        total = rng.choice([20, 30, 40, 60])
        a = F(total * (p2 - target), p2 - p1)
        if a.denominator == 1 and 0 < a < total:
            break
    b = total - a
    cand = sorted({a, b, a + 5, b - 5 if b > 5 else b + 10, F(total, 2), a - 5 if a > 5 else a + 15})
    return two_part(5, f"A chemist mixes a {p1}% acid solution with a {p2}% acid solution to make {total} liters of a {target}% acid solution. Select the number of liters of the {p1}% solution and the number of liters of the {p2}% solution she uses.",
                    [f"{p1}% solution", f"{p2}% solution"], cand,
                    lambda u, v: u + v == total and u * p1 + v * p2 == total * target,
                    f"x + y = {total} and {p1}x + {p2}y = {total * target}, so x = {a} and y = {b}.")


def tp_percent(rng: R) -> Q:
    while True:
        y = rng.randint(4, 40) * 5
        p = rng.choice([20, 25, 40, 50, 60, 75])
        x = F(p * y, 100)
        if x.denominator == 1:
            break
    d = y - x
    cand = sorted({x, F(y), d, x + 5, F(y) + 5, F(y, 2)})
    return two_part(4, f"For two positive numbers x and y, x is {p}% of y and y - x = {num(d)}. Select the value of x and the value of y.",
                    ["x", "y"], cand, lambda u, v: u * 100 == p * v and v - u == d,
                    f"x = {p / 100}y, so y - {p / 100}y = {num(d)}, giving y = {y} and x = {num(x)}.")


def tp_rates(rng: R) -> Q:
    while True:
        a, b = rng.randint(2, 15), rng.randint(2, 15)
        t = F(a * b, a + b)
        if a < b and t.denominator <= 4:
            break
    k = b - a
    cand = sorted({F(a), F(b), F(a + 1), F(b + 1), t, F(a + b)})
    return two_part(6, f"Working alone, printer P takes {k} hours less than printer Q to print a report. Working together, they take {num(t)} hours. Select the time, in hours, that P takes alone and the time that Q takes alone.",
                    ["P alone", "Q alone"], cand, lambda u, v: u > 0 and v > 0 and v - u == k and u * v == t * (u + v),
                    f"1/{a} + 1/{b} = {num(1 / t)}, and {b} - {a} = {k}.")


def tp_profit(rng: R) -> Q:
    while True:
        cost = rng.randint(2, 20) * 10
        m = rng.choice([20, 25, 40, 50])
        price = F(cost * (100 + m), 100)
        if price.denominator == 1:
            break
    profit = price - cost
    cand = sorted({F(cost), price, profit, price + profit, F(cost * m, 50), F(cost) - 10})
    cand = [c for c in cand if c > 0]
    return two_part(3, f"A retailer sells a jacket for {m}% more than it paid for it. Select the amount the retailer paid and the amount of its profit on the sale, if the selling price was ${num(price)}.",
                    ["Amount paid ($)", "Profit ($)"], cand, lambda u, v: u * (100 + m) == price * 100 and v == price - u,
                    f"Cost × {1 + m / 100} = {num(price)}, so the cost is {cost} and the profit is {num(profit)}.")


def tp_sum_product(rng: R) -> Q:
    while True:
        a, b = rng.randint(1, 15), rng.randint(1, 15)
        if a < b:
            break
    s, p = a + b, a * b
    cand = sorted({F(a), F(b), F(a + 1), F(b - 1), F(s), F(b + 2)})
    return two_part(3, f"Two positive integers have a sum of {s} and a product of {p}. Select the smaller integer and the larger integer.",
                    ["Smaller", "Larger"], cand, lambda u, v: u < v and u + v == s and u * v == p,
                    f"{a} + {b} = {s} and {a} × {b} = {p}.")


TP_TEMPLATES = [tp_system, tp_mixture, tp_percent, tp_rates, tp_profit, tp_sum_product]


def build() -> Bank:
    bank = Bank("gmat", seed=2026_11_11)
    used: dict[str, int] = {k: 0 for k in "ABCDE"}
    for t in DS_TEMPLATES:
        bank.run("GM-DI-01", f"GM-DI-01:{t.__name__}", spread_keys(consistent(t), used), "ds", 3)
    for t in TA_TEMPLATES:
        bank.run("GM-DI-02", f"GM-DI-02:{t.__name__}", t, "seq", 3)
    for t in GI_TEMPLATES:
        bank.run("GM-DI-03", f"GM-DI-03:{t.__name__}", t, "seq", 3)
    for t in TP_TEMPLATES:
        bank.run("GM-DI-04", f"GM-DI-04:{t.__name__}", t, "seq", 3)
    rng = bank.rng
    for diff, stem, cols, opts, key_pair, expl in TWO_PART_VERBAL:
        bank.written("GM-DI-04", diff, "two_part_analysis", stem,
                     f"{LETTERS[key_pair[0]]}|{LETTERS[key_pair[1]]}", expl, options=lettered(opts),
                     columns=cols, calculator_allowed=True)
    for set_id, tabs, questions in MSR_SETS:
        stim = "\n\n".join(f"Tab {k + 1} ({title}): {text}" for k, (title, text) in enumerate(tabs))
        for diff, stem, key, wrong, expl in questions:
            opts = [key, *wrong]
            rng.shuffle(opts)
            bank.written("GM-DI-05", diff, "multiple_choice", stem, LETTERS[opts.index(key)], expl,
                         options=lettered(opts), stimulus=stim, tabs=len(tabs), passage_id=set_id,
                         calculator_allowed=True)
    for it in bank.items:
        it.setdefault("calculator_allowed", True)
    return bank


__all__ = ["build", "itertools"]

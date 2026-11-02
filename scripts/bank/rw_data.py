"""Quantitative-evidence items (RW-IAI-03) generated from small data tables, with every key checked by code.

Each item states four claims about one table. A claim is a sentence plus a predicate over the table's numbers. The
item is kept only if the predicate is true for the key and false for each of the three wrong options, so the key
does not rest on the author's reading. Wrong options are all the same mistake: a statement the figures do not support.
"""
from __future__ import annotations

import random
import sys
from collections.abc import Callable

from rw_build import Entries

STEM = "Which choice most effectively uses data from the table to complete the statement?"
LEAD = "The data show that _______"

Claim = tuple[str, bool]  # (text of the option, whether the table supports it)

# (intro, column heading, singular measure, unit text, rows, low, high, step)
CATEGORY = [
    ("A city parks department recorded the average daily attendance at four parks.", "Park", "average daily attendance", " visitors",
     ["Cedar Park", "Lakeview Park", "Hill Park", "Mill Park", "Harbor Park"], 120, 900, 5),
    ("A teacher compared the average quiz score of four classes.", "Class", "average quiz score", " points",
     ["Period 1", "Period 2", "Period 3", "Period 4", "Period 5"], 58, 96, 1),
    ("A botanist weighed seeds from four plant species.", "Species", "average seed mass", " mg",
     ["Sorrel", "Yarrow", "Mallow", "Vetch", "Fennel"], 12, 95, 1),
    ("A café tracked how many orders each of four drinks received in an average week.", "Drink", "average weekly order count", " orders",
     ["Latte", "Mocha", "Chai", "Cider", "Cocoa"], 40, 380, 5),
    ("A lab measured the average battery life of four phone models, in hours.", "Model", "average battery life", " hours",
     ["Model A", "Model B", "Model C", "Model D", "Model E"], 9, 34, 1),
]
# (intro, measure, unit, year words, low, high)
SERIES = [
    ("A public library recorded its membership at four points in time.", "membership", " members", 300, 1900),
    ("A town measured the average depth of a reservoir at the end of four dry seasons.", "average reservoir depth", " feet", 20, 95),
    ("A school tracked the number of students in its robotics club in four years.", "robotics club enrollment", " students", 12, 70),
    ("A farm recorded its annual honey harvest in four years.", "annual honey harvest", " kilograms", 80, 640),
]
YEARS = [[2016, 2018, 2020, 2022], [2015, 2017, 2019, 2021], [2018, 2020, 2022, 2024], [2014, 2016, 2018, 2020]]
# (intro, (column 1, phrase), (column 2, phrase), row word, measure, rows, low, high)
PAIRS = [
    ("A designer asked 100 test users to rate two versions of an app on a 1 to 10 scale. The table shows the average rating for each feature.",
     ("Old design", "the old design"), ("New design", "the new design"), "feature", "average rating", ["Search", "Checkout", "Profile", "Help"], 3, 9),
    ("A coach recorded the average number of laps swimmers completed in two kinds of practice sets.",
     ("Morning set", "the morning set"), ("Evening set", "the evening set"), "stroke", "average number of laps", ["Freestyle", "Backstroke", "Breaststroke", "Butterfly"], 14, 40),
    ("A gardener compared the average number of tomatoes per plant under two watering schedules.",
     ("Daily watering", "daily watering"), ("Weekly watering", "weekly watering"), "variety", "average tomato count", ["Roma", "Cherry", "Beefsteak", "Plum"], 8, 36),
]
SHARES = [
    ("A school surveyed {n} students about their favorite lunch.", "Lunch", ["Pasta", "Salad", "Pizza", "Wrap"], "lunch responses"),
    ("A town asked {n} residents how they usually travel downtown.", "Travel mode", ["Walk", "Bike", "Bus", "Car"], "residents"),
    ("A club polled {n} members about the activity they want next.", "Activity", ["Hiking", "Film night", "Bake sale", "Trivia"], "members"),
]
CROSS = [
    ("Two clinics recorded the number of patients they saw each year.", "Eastside clinic", "Westside clinic", "number of patients", [2015, 2017, 2019, 2021, 2023]),
    ("Two towns recorded the number of residents who ride public transit each year.", "Ashford", "Brookdale", "number of transit riders", [2014, 2016, 2018, 2020, 2022]),
    ("Two bakeries recorded their yearly sales of loaves, in thousands.", "Corner Bakery", "Daily Bread", "yearly sales", [2016, 2018, 2020, 2022, 2024]),
]


def table(rows: list[list[str]]) -> str:
    return "\n".join("| " + " | ".join(r) + " |" for r in rows)


def exactly_one(claims: list[Claim]) -> bool:
    return sum(truth for _, truth in claims) == 1


def distinct_values(rng: random.Random, n: int, lo: int, hi: int, step: int, gap: int) -> list[int]:
    """n values from lo to hi that differ pairwise by at least gap."""
    for _ in range(200):
        vals = rng.sample(range(lo, hi + 1, step), n)
        if all(abs(a - b) >= gap for i, a in enumerate(vals) for b in vals[i + 1:]):
            return vals
    raise RuntimeError("no spread found")


def add(e: Entries, band: int, intro: str, rows: list[list[str]], claims: list[Claim], expl: str) -> bool:
    if not exactly_one(claims):
        return False
    correct = next(t for t, truth in claims if truth)
    wrongs = [(t, "misread") for t, truth in claims if not truth]
    stimulus = intro + "\n\n" + table(rows) + "\n\n" + LEAD
    if any(it["stimulus"] == stimulus for it in e.items):
        return False
    e.add(band, STEM, correct, wrongs, expl, stimulus=stimulus)
    # Same-template tables share wording: a form should not draw two of them.
    e.items[-1]["clone_group"] = f"RW-IAI-03:{sys._getframe(1).f_code.co_name}"
    return True


# ---- A: highest value
def highest(e: Entries) -> bool:
    intro, head, measure, unit, names, lo, hi, step = e.rng.choice(CATEGORY)
    cats = e.rng.sample(names, 4)
    v = distinct_values(e.rng, 4, lo, hi, step, 3 * step)
    hi_i = max(range(4), key=lambda i: v[i])
    lo_i = min(range(4), key=lambda i: v[i])
    other = [i for i in range(4) if i not in (hi_i, lo_i)]
    second = sorted(range(4), key=lambda i: -v[i])[1]
    a, b = other
    claims: list[Claim] = [
        (f"{cats[hi_i]} had the highest {measure}, at {v[hi_i]}{unit}.", v[hi_i] == max(v)),
        (f"{cats[second]} had the highest {measure}, at {v[second]}{unit}.", v[second] == max(v)),
        (f"{cats[hi_i]} had the lowest {measure}, at {v[hi_i]}{unit}.", v[hi_i] == min(v)),
        (f"{cats[a]} and {cats[b]} had the same {measure}, at {v[a]}{unit}.", v[a] == v[b]),
    ]
    rows = [[head, measure[0].upper() + measure[1:]]] + [[c, str(x)] for c, x in zip(cats, v)]
    return add(e, 2, intro, rows, claims, f"The largest figure is {max(v)} for {cats[hi_i]}. The other claims name a lower figure as the highest, call the highest the lowest, or treat two different figures as equal.")


# ---- B: a stated difference
def difference(e: Entries) -> bool:
    intro, head, measure, unit, names, lo, hi, step = e.rng.choice(CATEGORY)
    cats = e.rng.sample(names, 4)
    v = distinct_values(e.rng, 4, lo, hi, step, 3 * step)
    a, b, c = 0, 1, 2
    if v[a] < v[b]:
        v[a], v[b] = v[b], v[a]
    d = v[a] - v[b]
    wrong_d = d + e.rng.choice([step * 2, step * 3, -step * 2]) if d > 3 * step else d + step * 3
    claims: list[Claim] = [
        (f"the {measure} for {cats[a]} was {d}{unit} higher than for {cats[b]}.", v[a] - v[b] == d),
        (f"the {measure} for {cats[b]} was {d}{unit} higher than for {cats[a]}.", v[b] - v[a] == d),
        (f"the {measure} for {cats[a]} was {wrong_d}{unit} higher than for {cats[b]}.", v[a] - v[b] == wrong_d),
        (f"the {measure} for {cats[a]} was {d}{unit} higher than for {cats[c]}.", v[a] - v[c] == d),
    ]
    rows = [[head, measure[0].upper() + measure[1:]]] + [[x, str(y)] for x, y in zip(cats, v)]
    return add(e, 3, intro, rows, claims, f"{v[a]} - {v[b]} = {d}, so {cats[a]} was {d} higher than {cats[b]}. The other options reverse the comparison, change the difference, or use a different pair.")


# ---- C: change over time
def over_time(e: Entries) -> bool:
    intro, measure, unit, lo, hi = e.rng.choice(SERIES)
    years = e.rng.choice(YEARS)
    mode = e.rng.choice(["rise", "dip"])
    for _ in range(100):
        if mode == "rise":
            v = sorted(e.rng.sample(range(lo, hi, 5), 4))
        else:
            v = e.rng.sample(range(lo, hi, 5), 4)
        diffs = [v[i + 1] - v[i] for i in range(3)]
        if mode == "rise" and diffs.count(max(diffs)) == 1 and min(diffs) >= 10:
            break
        if mode == "dip" and sum(d < 0 for d in diffs) == 1 and min(abs(d) for d in diffs) >= 10:
            break
    else:
        return False
    iv = [f"between {years[i]} and {years[i + 1]}" for i in range(3)]
    rows = [["Year", measure[0].upper() + measure[1:]]] + [[str(y), str(x)] for y, x in zip(years, v)]
    if mode == "rise":
        big = diffs.index(max(diffs))
        claims = [(f"the {measure} rose in every period shown, with the largest increase {iv[i]}.", all(d > 0 for d in diffs) and i == big) for i in range(3)]
        claims.append((f"the {measure} fell {iv[big]} and rose in the other periods.", diffs[big] < 0 and sum(d > 0 for d in diffs) == 2))
        expl = f"The values rise every period, and the biggest jump is {v[big + 1] - v[big]}{unit} {iv[big]}. The other options name a smaller jump or a fall that did not happen."
        band = 4
    else:
        dip = next(i for i, d in enumerate(diffs) if d < 0)
        claims = [(f"the {measure} fell {iv[i]} and rose in the other periods.", diffs[i] < 0 and sum(d > 0 for d in diffs) == 2) for i in range(3)]
        claims.append((f"the {measure} rose in every period shown.", all(d > 0 for d in diffs)))
        expl = f"Only one change is negative: from {v[dip]} to {v[dip + 1]} {iv[dip]}. The other options put the fall elsewhere or deny that any fall happened."
        band = 4
    return add(e, band, intro, rows, claims, expl)


# ---- D: one exception between two columns
def exception(e: Entries) -> bool:
    intro, c1, c2, word, measure, names, lo, hi = e.rng.choice(PAIRS)
    cats = names[:]
    e.rng.shuffle(cats)
    odd = e.rng.randrange(4)
    a, b = [], []
    for i in range(4):
        x = e.rng.randint(lo, hi - 2)
        gap = e.rng.randint(1, 3)
        a.append(x)
        b.append(x - gap if i == odd else x + gap)
    exc = [i for i in range(4) if b[i] <= a[i]]
    others = [i for i in range(4) if i != odd]
    n1, n2 = c1[1], c2[1]

    def higher(first: str, second: str, who: int) -> str:
        return f"the {measure} was higher for {first} than for {second} for every {word} except {cats[who]}."

    claims: list[Claim] = [
        (higher(n2, n1, odd), exc == [odd]),
        (higher(n2, n1, others[0]), exc == [others[0]]),
        (higher(n2, n1, others[1]), exc == [others[1]]),
        (higher(n1, n2, odd), all(a[i] > b[i] for i in range(4) if i != odd) and b[odd] > a[odd]),
    ]
    rows = [[word[0].upper() + word[1:], c1[0], c2[0]]] + [[cats[i], str(a[i]), str(b[i])] for i in range(4)]
    return add(e, 4, intro, rows, claims, f"The second column is higher in every row except {cats[odd]} ({a[odd]} against {b[odd]}). The other options name a different exception or reverse the columns.")


# ---- E: a share of a total
def share(e: Entries) -> bool:
    intro, head, names, thing = e.rng.choice(SHARES)
    n = e.rng.choice([40, 50, 80, 120, 200, 250])
    cats = names[:]
    e.rng.shuffle(cats)
    for _ in range(100):
        cuts = sorted(e.rng.sample(range(1, n), 3))
        counts = [cuts[0], cuts[1] - cuts[0], cuts[2] - cuts[1], n - cuts[2]]
        if all((c * 100) % n == 0 for c in counts) and len(set(counts)) == 4 and min(counts) >= n // 10:
            break
    else:
        return False
    i = e.rng.randrange(4)
    j = (i + 1 + e.rng.randrange(3)) % 4
    pct = counts[i] * 100 // n

    def pc(c: int) -> int:
        return c * 100 // n

    claims: list[Claim] = [
        (f"{cats[i]} accounted for {pct} percent of the {n} {thing}.", pc(counts[i]) == pct),
        (f"{cats[i]} accounted for {counts[i]} percent of the {n} {thing}.", pc(counts[i]) == counts[i]),
        (f"{cats[j]} accounted for {pct} percent of the {n} {thing}.", pc(counts[j]) == pct),
        (f"{cats[i]} accounted for {100 - pct} percent of the {n} {thing}.", pc(counts[i]) == 100 - pct),
    ]
    rows = [[head, "Number"]] + [[c, str(x)] for c, x in zip(cats, counts)]
    return add(e, 5, intro.format(n=n), rows, claims, f"{counts[i]} out of {n} is {pct} percent. The other options use the count as a percent, give the wrong category, or give the complement.")


# ---- F: when one series first passes another
def first_pass(e: Entries) -> bool:
    intro, a_name, b_name, measure, years = e.rng.choice(CROSS)
    for _ in range(200):
        a0 = e.rng.randrange(40, 120, 5)
        b0 = a0 + e.rng.randrange(15, 60, 5)
        sa, sb = e.rng.randrange(15, 40, 5), e.rng.randrange(0, 12, 3)
        a = [a0 + sa * k for k in range(5)]
        b = [b0 + sb * k for k in range(5)]
        first = next((k for k in range(5) if a[k] > b[k]), None)
        if first is not None and 2 <= first <= 4 and all(a[k] != b[k] for k in range(5)):
            break
    else:
        return False

    def first_year(k: int) -> bool:
        return next((j for j in range(5) if a[j] > b[j]), None) == k

    claims: list[Claim] = [
        (f"the {measure} for {a_name} first exceeded the {measure} for {b_name} in {years[k]}.", first_year(k))
        for k in {first, max(first - 1, 1) if first > 1 else first + 1, first + 1 if first < 4 else first - 2}
    ]
    claims.append((f"the {measure} for {a_name} exceeded the {measure} for {b_name} in {years[0]} and stayed above it.", a[0] > b[0]))
    if len(claims) != 4:
        return False
    rows = [["Year", a_name, b_name]] + [[str(y), str(x), str(z)] for y, x, z in zip(years, a, b)]
    return add(e, 5, intro, rows, claims, f"{a_name} is below {b_name} until {years[first - 1]} and above it in {years[first]} ({a[first]} against {b[first]}). The other options name a different year or deny that {a_name} started lower.")


MAKERS: list[Callable[[Entries], bool]] = [highest, difference, over_time, exception, share, first_pass]
COUNTS = [5, 5, 6, 4, 5, 5]


def build() -> list[dict]:
    e = Entries("RW-IAI-03", "RW-IAI3", 4417, start=100)
    for maker, want in zip(MAKERS, COUNTS):
        made, tries = 0, 0
        while made < want:
            tries += 1
            if tries > 400:
                raise RuntimeError(f"{maker.__name__}: only {made}/{want} items")
            made += maker(e)
    return e.items

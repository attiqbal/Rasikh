"""Coverage top-up batch 5: harder quantitative-evidence items (RW-IAI-03), every key checked by code.

The older generator (rw_data.py) asks students to read one figure from a table. These ask what the real test's harder
items ask: which data support or weaken a stated claim, which row is the exception a writer needs as an example, and
which group has the largest share rather than the largest count. Each option is a sentence plus a predicate over the
table. An item is kept only if the predicates give exactly the intended pattern: the key true and on point, and each
wrong option either false or true but beside the claim. Contexts are invented; names are fictional.
"""
from __future__ import annotations

from rw_build import Entries

SUPPORT = "Which choice most effectively uses data from the table to support {who}'s hypothesis?"
WEAKEN = "Which choice most effectively uses data from the table to weaken {who}'s claim?"
EXAMPLE = "Which choice most effectively uses data from the table to complete the example?"
STATEMENT = "Which choice most effectively uses data from the table to complete the statement?"


def table(rows: list[list[str]]) -> str:
    return "\n".join("| " + " | ".join(r) + " |" for r in rows)


def cap(s: str) -> str:
    return s[0].upper() + s[1:]


def tag(e: Entries, group: str) -> None:
    e.items[-1]["clone_group"] = f"RW-IAI-03:topup5:{group}"


# ---------------------------------------------------------------- support: a larger rise for one group than another
# (who, short name, setup, treatment, measure, row heading, before heading, after heading, rows, lo, hi, step)
RISE = [
    ("agronomist Tomas Aldana", "Aldana", "tested a compost additive on three crops", "the additive", "yield",
     "Crop", "Yield without additive (kg)", "Yield with additive (kg)", ["barley", "lentils", "oats", "rye", "chickpeas"], 40, 160, 1),
    ("teacher Imani Okafor", "Okafor", "gave three classes a weekly vocabulary game and tested them before and after the term",
     "the game", "average test score", "Class", "Score before term", "Score after term", ["Class A", "Class B", "Class C", "Class D"], 50, 80, 1),
    ("ecologist Petra Haldane", "Haldane", "added nest boxes to three woodlands and counted breeding pairs of songbirds",
     "the nest boxes", "number of breeding pairs", "Woodland", "Pairs before boxes", "Pairs after boxes",
     ["Ashby Wood", "Fern Hollow", "Kettle Copse", "Linden Wood"], 12, 60, 1),
    ("engineer Ravi Menon", "Menon", "fitted three kinds of delivery vans with a new tire design and measured fuel economy",
     "the new tires", "fuel economy", "Van type", "Miles per gallon, old tires", "Miles per gallon, new tires",
     ["small van", "panel van", "box van", "cargo van"], 12, 34, 1),
    ("librarian Sofia Brandt", "Brandt", "extended evening hours at three branch libraries and counted weekly visitors",
     "the longer hours", "number of weekly visitors", "Branch", "Visitors before change", "Visitors after change",
     ["North branch", "Riverside branch", "Hilltop branch", "Market branch"], 300, 900, 10),
]


def rise(e: Entries, k: int) -> bool:
    who, short, setup, treat, measure, head, h0, h1, names, lo, hi, step = RISE[k % len(RISE)]
    a_name, b_name, c_name = e.rng.sample(names, 3)
    for _ in range(500):
        a0 = e.rng.randrange(lo, hi, step)
        b0 = e.rng.randrange(lo, hi, step)
        c0 = e.rng.randrange(lo, hi, step)
        ra, rb, rc = (e.rng.randrange(step, (hi - lo) // 3, step) for _ in range(3))
        a1, b1, c1 = a0 + ra, b0 + rb, c0 + rc
        if (ra - rb >= 3 * step and b0 > a0 and b1 > a1 and rc > ra + 2 * step and rb >= 2 * step
                and len({a0, b0, c0, a1, b1, c1}) == 6):
            break
    else:
        return False
    stim = (f"{cap(who)} {setup}. {short} hypothesized that {treat} would increase the {measure} more for {a_name} "
            f"than for {b_name}.\n\n" + table([[head, h0, h1], [cap(a_name), str(a0), str(a1)], [cap(b_name), str(b0), str(b1)],
                                              [cap(c_name), str(c0), str(c1)]]))
    key = f"The {measure} for {a_name} rose from {a0} to {a1}, while for {b_name} it rose from {b0} to {b1}."
    wrongs = [
        (f"The {measure} for {b_name} rose by more than the {measure} for {a_name} did, going from {b0} to {b1}.", "rev"),
        (f"The {measure} for {b_name} was higher than the {measure} for {a_name}, both with and without {treat}.", "data"),
        (f"The {measure} for {c_name} rose by more than the {measure} for either {a_name} or {b_name}, from {c0} to {c1}.", "data"),
    ]
    truths = [a1 - a0 > b1 - b0 > 0, (b1 - b0) > (a1 - a0), b0 > a0 and b1 > a1, rc > max(ra, rb)]
    assert truths == [True, False, True, True], truths
    e.add(6, SUPPORT.format(who=short), key, wrongs,
          f"The hypothesis is about the size of the increase. {cap(a_name)} rose by {ra} and {b_name} by {rb}, so the "
          f"rise was larger for {a_name}. That {b_name} stayed higher overall, or that {c_name} rose most, does not compare the two rises.",
          stimulus=stim)
    tag(e, "rise")
    return True


# ---------------------------------------------------------------- weaken: one row breaks an "every row" claim
# (who, short, claim measure, row word, rows, year 1, year 2, lo, hi, step)
EVERY = [
    ("A student", "the student", "number of nesting sea turtles", "beach", ["Coral Bay", "Long Strand", "Palm Point", "Sand Cove", "Turtle Reef"],
     2015, 2023, 30, 240, 1),
    ("A city council member", "the council member", "number of bus riders per weekday", "route", ["Route 4", "Route 9", "Route 12", "Route 17", "Route 21"],
     2019, 2024, 800, 4000, 10),
    ("A journalist", "the journalist", "average price of a loaf of bread (in cents)", "store", ["Grove Market", "Penny Grocer", "Fresh Fields", "Corner Shop", "Main Street Foods"],
     2020, 2024, 180, 420, 1),
    ("A park ranger", "the ranger", "number of trail visitors in July", "trail", ["Ridge Trail", "Creek Trail", "Pine Loop", "Summit Path", "Lake Walk"],
     2018, 2023, 400, 2600, 10),
    ("A student researcher", "the researcher", "average spring water level (in centimeters)", "well", ["Well 1", "Well 2", "Well 3", "Well 4", "Well 5"],
     2012, 2022, 90, 400, 1),
]


def every(e: Entries, k: int) -> bool:
    who, short, measure, word, names, y1, y2, lo, hi, step = EVERY[k % len(EVERY)]
    rows = e.rng.sample(names, 4)
    for _ in range(500):
        v1 = [e.rng.randrange(lo, hi, step) for _ in range(4)]
        ch = [e.rng.randrange(4 * step, (hi - lo) // 3, step) for _ in range(4)]
        odd = e.rng.randrange(4)
        v2 = [v1[i] - ch[i] if i == odd else v1[i] + ch[i] for i in range(4)]
        ups = [i for i in range(4) if i != odd]
        big = max(ups, key=lambda i: v2[i] - v1[i])
        if (min(v2) >= lo // 2 and sorted(v2[i] - v1[i] for i in ups)[-1] - sorted(v2[i] - v1[i] for i in ups)[-2] >= 2 * step
                and len(set(v1 + v2)) == 8):
            break
    else:
        return False
    other = e.rng.choice([i for i in ups if i != big])
    stim = (f"{who} claimed that at every {word} shown in the table, the {measure} was higher in {y2} than in {y1}.\n\n"
            + table([[cap(word), str(y1), str(y2)]] + [[rows[i], str(v1[i]), str(v2[i])] for i in range(4)]))
    key = f"At {rows[odd]}, the {measure} was {v1[odd]} in {y1} and {v2[odd]} in {y2}."
    wrongs = [
        (f"At {rows[other]}, the {measure} was {v1[other]} in {y1} and {v2[other]} in {y2}.", "opp"),
        (f"At {rows[odd]}, the {measure} was {v2[odd]} in {y1} and {v1[odd]} in {y2}.", "misread"),
        (f"{rows[big]} had the largest increase of any {word}, from {v1[big]} to {v2[big]}.", "data"),
    ]
    assert v2[odd] < v1[odd] and v2[other] > v1[other] and v2[big] - v1[big] == max(v2[i] - v1[i] for i in range(4))
    e.add(5, WEAKEN.format(who=short), key, wrongs,
          f"The claim says the figure rose everywhere. {rows[odd]} fell from {v1[odd]} to {v2[odd]}, which contradicts it. "
          f"The other true statements show rises, which fit the claim; the remaining option swaps the {rows[odd]} figures.",
          stimulus=stim)
    tag(e, "every")
    return True


# ---------------------------------------------------------------- share: largest proportion is not the largest count
# (setup, items, count column, proportion phrase, count phrase, row word, rows, total range)
SHARE = [
    ("A wildlife survey counted birds at four wetlands and noted how many were migrants passing through.", "birds", "Migrants",
     "of birds that were migrants", "migrants", "wetland", ["Reed Marsh", "Heron Flats", "Willow Fen", "Otter Pool", "Swan Lake"], (120, 600)),
    ("A school district recorded how many students at four high schools took at least one advanced course.", "students",
     "Students in an advanced course", "of students who took an advanced course", "students who took an advanced course",
     "school", ["Central High", "Eastview High", "Lincoln High", "Parkside High", "Valley High"], (400, 1600)),
    ("A forester measured trees in four plots and counted how many showed signs of beetle damage.", "trees", "Damaged trees",
     "of trees that were damaged", "damaged trees", "plot", ["Plot A", "Plot B", "Plot C", "Plot D", "Plot E"], (80, 400)),
    ("A bakery chain recorded how many of each shop's weekly orders were placed online.", "orders", "Online orders",
     "of orders that were placed online", "online orders", "shop", ["Harbor shop", "Station shop", "College shop", "Square shop", "Mill shop"], (200, 900)),
    ("A museum counted visitors in four galleries and noted how many used the audio guide.", "visitors", "Audio guide users",
     "of visitors who used the audio guide", "audio guide users", "gallery", ["Gallery 1", "Gallery 2", "Gallery 3", "Gallery 4", "Gallery 5"], (150, 700)),
]


def share(e: Entries, k: int) -> bool:
    setup, items, col, prop_ph, count_ph, word, names, (lo, hi) = SHARE[k % len(SHARE)]
    rows = e.rng.sample(names, 4)
    for _ in range(2000):
        tot = [e.rng.randrange(lo, hi, 10) for _ in range(4)]
        pct = [e.rng.randrange(15, 70) for _ in range(4)]
        cnt = [t * p // 100 for t, p in zip(tot, pct)]
        r = [c / t for c, t in zip(cnt, tot)]
        ri = max(range(4), key=lambda i: r[i])
        ci = max(range(4), key=lambda i: cnt[i])
        rs = sorted(r)
        if ri != ci and rs[-1] - rs[-2] >= 0.05 and len(set(cnt)) == 4 and len(set(tot)) == 4:
            break
    else:
        return False
    ti = next(i for i in sorted(range(4), key=lambda i: -tot[i]) if i not in (ri, ci))
    stim = (setup + "\n\n" + table([[cap(word), f"Total {items}", col]] + [[rows[i], str(tot[i]), str(cnt[i])] for i in range(4)])
            + "\n\nAccording to the table, _______")

    def prop_text(i: int) -> str:
        return f"{rows[i]} had the highest proportion {prop_ph}."

    key = prop_text(ri)
    wrongs = [(prop_text(ci), "misread"), (f"{rows[ri]} had the greatest number of {count_ph}.", "misread"), (prop_text(ti), "misread")]
    assert r[ri] == max(r) and cnt[ci] == max(cnt) and r[ci] < r[ri] and cnt[ri] < cnt[ci] and r[ti] < r[ri]
    e.add(7, STATEMENT, key, wrongs,
          f"Divide each count by its total: {rows[ri]} has {cnt[ri]} out of {tot[ri]}, about {round(100 * r[ri])} percent, the highest share. "
          f"{rows[ci]} has the most {count_ph} ({cnt[ci]}) but a smaller share, about {round(100 * r[ci])} percent, "
          f"and {rows[ti]} has a large total but a smaller share still.",
          stimulus=stim)
    tag(e, "share")
    return True


# ---------------------------------------------------------------- example: the one row that is an exception
# (who, setup, A label, B label, measure, row word, rows, lo, hi, step)
EXCEPT = [
    ("Plant scientist Leila Moradi", "grew five pepper varieties in two kinds of soil and recorded the average number of peppers per plant",
     "clay soil", "sandy soil", "average number of peppers per plant", "variety", ["Ancho", "Cayenne", "Fresno", "Poblano", "Serrano", "Jalapeño"], 8, 40, 1),
    ("Sports researcher Dmitri Volkov", "timed five runners on a 400-meter track in old and new shoes",
     "old shoes", "new shoes", "lap time, in seconds", "runner", ["Runner 1", "Runner 2", "Runner 3", "Runner 4", "Runner 5", "Runner 6"], 52, 80, 1),
    ("Materials scientist Aiko Tanaka", "measured how many hours five paints lasted in a weathering test with and without a sealant",
     "no sealant", "sealant", "hours before cracking", "paint", ["Paint P", "Paint Q", "Paint R", "Paint S", "Paint T", "Paint U"], 200, 900, 10),
    ("Economist Nadia Haddad", "compared average monthly sales, in thousands of dollars, at five stores before and after a loyalty program began",
     "before the program", "after the program", "average monthly sales, in thousands of dollars", "store",
     ["Store 1", "Store 2", "Store 3", "Store 4", "Store 5", "Store 6"], 20, 90, 1),
    ("Biologist Hugo Ferrante", "raised tadpoles of five frog species in warm and cool water and recorded days until they grew legs",
     "cool water", "warm water", "days until legs appeared", "species", ["Species A", "Species B", "Species C", "Species D", "Species E", "Species F"], 20, 70, 1),
]
EXCEPT_CLAIM = {
    "average number of peppers per plant": "sandy soil produced more peppers per plant than clay soil for most of the varieties, but not for all of them",
    "lap time, in seconds": "the new shoes produced faster (lower) lap times than the old shoes for most of the runners, but not for all of them",
    "hours before cracking": "the sealant made most of the paints last longer, but not all of them",
    "average monthly sales, in thousands of dollars": "average monthly sales rose after the program began at most of the stores, but not at all of them",
    "days until legs appeared": "the tadpoles grew legs sooner in warm water than in cool water for most of the species, but not for all of them",
}
SAY = {
    "average number of peppers per plant": "{r} averaged {x} peppers per plant in clay soil and {y} in sandy soil.",
    "lap time, in seconds": "{r} ran a lap in {x} seconds in the old shoes and in {y} seconds in the new shoes.",
    "hours before cracking": "{r} lasted {x} hours without the sealant and {y} hours with the sealant.",
    "average monthly sales, in thousands of dollars": "{r} averaged {x} thousand dollars a month before the program and {y} thousand after it.",
    "days until legs appeared": "{r} took {x} days to grow legs in cool water and {y} days in warm water.",
}
LOWER_BETTER = {"lap time, in seconds", "days until legs appeared"}


def exception(e: Entries, k: int) -> bool:
    who, setup, a_lab, b_lab, measure, word, names, lo, hi, step = EXCEPT[k % len(EXCEPT)]
    rows = e.rng.sample(names, 5)
    lower_better = measure in LOWER_BETTER
    for _ in range(500):
        a = [e.rng.randrange(lo, hi, step) for _ in range(5)]
        gaps = [e.rng.randrange(2 * step, max(3 * step, (hi - lo) // 5), step) for _ in range(5)]
        odd = e.rng.randrange(5)
        # "better" under B for every row but odd
        better = [(-g if lower_better else g) for g in gaps]
        b = [a[i] - better[i] if i == odd else a[i] + better[i] for i in range(5)]
        if min(b) > 0 and len(set(a + b)) == 10:
            break
    else:
        return False

    def b_better(i: int) -> bool:
        return b[i] < a[i] if lower_better else b[i] > a[i]

    claim = EXCEPT_CLAIM[measure]
    stim = (f"{who} {setup}. The results show that {claim}. For example, _______\n\n"
            + table([[cap(word), cap(a_lab), cap(b_lab)]] + [[rows[i], str(a[i]), str(b[i])] for i in range(5)]))
    others = [i for i in range(5) if i != odd]
    y, z = e.rng.sample(others, 2)
    def say(i: int, first: int, second: int) -> str:
        return SAY[measure].format(r=rows[i], x=first, y=second)

    key = say(odd, a[odd], b[odd])
    wrongs = [(say(y, a[y], b[y]), "data"), (say(odd, b[odd], a[odd]), "misread"), (say(z, b[z], a[z]), "misread")]
    assert not b_better(odd) and all(b_better(i) for i in others)
    e.add(6, EXAMPLE, key, wrongs,
          f"The example must show a {word} that breaks the pattern. {rows[odd]} is the only one that did not do better under the second condition "
          f"({a[odd]} against {b[odd]}). The {rows[y]} figures are accurate but follow the pattern; the other two options swap the figures.",
          stimulus=stim)
    tag(e, "exception")
    return True


def build() -> list[dict]:
    e = Entries("RW-IAI-03", "RW-IAI3", 5941, start=200)
    for maker in (rise, every, share, exception):
        made, k = 0, 0
        while made < 10:
            made += maker(e, k)
            k += 1
            if k > 200:
                raise RuntimeError(maker.__name__)
    return e.items

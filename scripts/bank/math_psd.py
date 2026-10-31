"""Problem-Solving and Data Analysis templates."""
from __future__ import annotations

from fractions import Fraction
from statistics import mean, median

from common import NAMES, Maker, fmt, money


def R(m: Maker, a, b):
    return m.rng.randint(a, b)


# ---------------- PSD-01 ratios, rates, units
def psd01_unit_rate(m: Maker):
    d, t = R(m, 2, 9) * R(m, 8, 30), R(m, 2, 9)
    g = R(m, 2, 6)
    miles = g * R(m, 20, 45)
    gallons = g
    price = R(m, 3, 5)
    cost = Fraction(miles, miles // gallons) * price if False else None
    mpg = Fraction(miles, gallons)
    trip = R(m, 120, 480)
    need = Fraction(trip) / mpg
    if need.denominator != 1:
        return
    m.spr(3, f"A car travels {miles} miles on {gallons} gallons of fuel. At this rate, how many gallons of fuel are needed to travel {trip} miles?", int(need),
          f"The car uses {miles}/{gallons} = {fmt(mpg)} miles per gallon. {trip} / {fmt(mpg)} = {int(need)} gallons.")


def psd01_scale(m: Maker):
    cm = R(m, 2, 12)
    km = R(m, 5, 40)
    dist_cm = R(m, 3, 20)
    ans = Fraction(km * dist_cm, cm)
    if ans.denominator != 1:
        return
    m.spr(3, f"On a map, {cm} centimeters represent {km} kilometers. Two towns are {dist_cm} centimeters apart on the map. What is the actual distance, in kilometers, between the towns?", int(ans),
          f"Each centimeter is {fmt(Fraction(km, cm))} km, so {dist_cm} cm is {int(ans)} km.")


def psd01_ratio(m: Maker):
    a, b = R(m, 2, 7), R(m, 2, 7)
    if a == b:
        return
    k = R(m, 2, 9)
    total = (a + b) * k
    item = m.rng.choice([("juice concentrate", "water", "ounces of the mixture"), ("red paint", "white paint", "liters of paint"), ("flour", "sugar", "cups of dry mix")])
    m.spr(3, f"A recipe mixes {item[0]} and {item[1]} in the ratio {a} to {b}. How many of the {total} {item[2]} are {item[0]}?", a * k,
          f"There are {a + b} parts in all, so each part is {total}/{a + b} = {k}. {item[0].capitalize()} is {a} parts: {a * k}.")


def psd01_convert(m: Maker):
    speed = R(m, 2, 9) * 6
    mins = R(m, 2, 6) * 5
    # speed km/h -> distance in meters over minutes
    dist_m = Fraction(speed * 1000 * mins, 60)
    if dist_m.denominator != 1:
        return
    m.mc(4, f"A cyclist rides at a constant speed of {speed} kilometers per hour. How many meters does the cyclist travel in {mins} minutes?", int(dist_m),
         [(int(dist_m) // 1000 if dist_m >= 1000 else int(dist_m) * 10, "unit conversion error"), (speed * mins, "multiplied speed by minutes without converting units"),
          (Fraction(speed * 1000, mins), "divided instead of multiplying by time"), (int(dist_m) * 60, "converted minutes to seconds by mistake")],
         f"{speed} km/h is {speed * 1000} m per 60 minutes. In {mins} minutes: {speed * 1000} * {mins}/60 = {int(dist_m)} m.", vf=lambda v: fmt(int(v) if Fraction(v).denominator == 1 else v))


def psd01_work(m: Maker):
    r1, r2 = R(m, 2, 6) * 5, R(m, 2, 6) * 5
    h = R(m, 2, 6)
    total = (r1 + r2) * h
    m.spr(4, f"Machine A makes {r1} parts per hour and machine B makes {r2} parts per hour. Working together at these rates, how many hours will it take them to make {total} parts?", h,
          f"Together they make {r1 + r2} parts per hour. {total} / {r1 + r2} = {h} hours.")


# ---------------- PSD-02 percentages
def psd02_of(m: Maker):
    p = m.rng.choice([5, 10, 15, 20, 25, 30, 40, 60, 75])
    base = R(m, 2, 40) * 20
    m.spr(1, f"What is {p}% of {base}?", Fraction(p * base, 100) if (p * base) % 100 else (p * base) // 100,
          f"{p}% of {base} is {p}/100 * {base} = {fmt(Fraction(p * base, 100))}.")


def psd02_change(m: Maker):
    old = R(m, 4, 40) * 10
    p = m.rng.choice([10, 20, 25, 30, 40, 50])
    new = old * (100 + p) // 100
    if old * (100 + p) % 100:
        return
    m.mc(3, f"The price of an item rose from ${old} to ${new}. By what percent did the price increase?", p,
         [(100 + p, "gave the new price as a percent of the old price"), (Fraction(new - old, new) * 100, "used the new price as the base"), (new - old, "gave the dollar change as a percent"), (p // 2, "halved the percent")],
         f"The increase is ${new - old}. Divided by the original price: {new - old}/{old} = {p}%.", vf=lambda v: fmt(float(v)) + "%")


def psd02_successive(m: Maker):
    base = R(m, 4, 30) * 10
    up = m.rng.choice([10, 20, 25, 50])
    down = m.rng.choice([10, 20, 25, 40])
    final = Fraction(base * (100 + up) * (100 - down), 10000)
    if final.denominator != 1:
        return
    m.mc(4, f"A store raised the price of a ${base} item by {up}%. Later it discounted the new price by {down}%. What is the final price?", int(final),
         [(Fraction(base * (100 + up - down), 100), "combined the percents by simple subtraction"), (Fraction(base * (100 - down), 100), "ignored the increase"), (Fraction(base * (100 + up), 100), "ignored the discount"),
          (base, "assumed the changes cancel")],
         f"{base} * {fmt(Fraction(100 + up, 100))} * {fmt(Fraction(100 - down, 100))} = {int(final)}.", vf=lambda v: money(v))


def psd02_reverse(m: Maker):
    orig = R(m, 4, 30) * 10
    disc = m.rng.choice([10, 20, 25, 30, 40])
    sale = Fraction(orig * (100 - disc), 100)
    if sale.denominator != 1:
        return
    m.spr(4, f"After a {disc}% discount, a jacket sells for ${int(sale)}. What was the original price of the jacket, in dollars?", orig,
          f"The sale price is {100 - disc}% of the original: 0.{100 - disc:02d} * P = {int(sale)}, so P = {orig}.")


def psd02_table(m: Maker):
    a, b = R(m, 4, 30) * 5, R(m, 4, 30) * 5
    tot = a + b
    pa = Fraction(a * 100, tot)
    if pa.denominator != 1:
        return
    m.spr(2, f"Of {tot} students surveyed, {a} said they prefer morning classes. What percent of the students surveyed prefer morning classes?", int(pa),
          f"{a}/{tot} = {int(pa)}%.")


# ---------------- PSD-03 center and spread
def psd03_stats(m: Maker):
    n_ = R(m, 5, 7)
    data = sorted(R(m, 2, 40) for _ in range(n_))
    which = m.rng.choice(["mean", "median", "range"])
    val = {"mean": Fraction(sum(data), n_), "median": Fraction(median(data)).limit_denominator(), "range": data[-1] - data[0]}[which]
    if which == "mean" and val.denominator != 1:
        # adjust last value to make integer mean
        data[-1] += (n_ - sum(data) % n_) % n_
        val = Fraction(sum(data), n_)
    if which == "median" and Fraction(val).denominator != 1:
        return
    shuffled = data[:]
    m.rng.shuffle(shuffled)
    work = {"mean": f"The sum is {' + '.join(map(str, shuffled))} = {sum(data)}. Divided by {n_} values: {int(val)}.",
            "median": f"Ordered: {', '.join(map(str, data))}. The median is {int(val)}.",
            "range": f"Ordered: {', '.join(map(str, data))}. The range is {data[-1]} - {data[0]} = {int(val)}."}[which]
    m.spr(2, f"What is the {which} of the data set {', '.join(map(str, shuffled))}?", int(val), work)


def psd03_add_value(m: Maker):
    n_ = R(m, 4, 8)
    avg = R(m, 10, 40)
    new = R(m, 3, 9) * n_ + avg if False else avg + (n_ + 1) * R(m, 1, 6)
    newavg = Fraction(avg * n_ + new, n_ + 1)
    if newavg.denominator != 1:
        return
    m.spr(4, f"The mean of {n_} test scores is {avg}. A new score of {new} is added to the data. What is the mean of all {n_ + 1} scores?", int(newavg),
          f"The original sum is {avg} * {n_} = {avg * n_}. Adding {new} gives {avg * n_ + new}. Divided by {n_ + 1}: {int(newavg)}.")


def psd03_missing(m: Maker):
    n_ = R(m, 4, 7)
    data = [R(m, 60, 100) for _ in range(n_ - 1)]
    target = R(m, 75, 90)
    need = target * n_ - sum(data)
    if not 0 <= need <= 100:
        return
    nm = m.rng.choice(NAMES)
    m.spr(3, f"{nm} scored {', '.join(map(str, data))} on {n_ - 1} quizzes. What score on the next quiz would give {nm} a mean score of exactly {target} on all {n_} quizzes?", need,
          f"The total needed is {target} * {n_} = {target * n_}. The current total is {sum(data)}, so the next score must be {need}.")


def psd03_outlier(m: Maker):
    base = sorted(R(m, 10, 30) for _ in range(5))
    big = base[-1] + R(m, 30, 80)
    both = sorted(base + [big])
    if Fraction(sum(both), 6) - Fraction(sum(base), 5) <= median(both) - median(base) + 1:
        return
    m.mc(4, f"A data set contains the values {', '.join(map(str, base))}. A value of {big} is added to the data set. Which statement is true about the effect on the mean and median?",
         "The mean increases more than the median does",
         [("The median increases more than the mean does", "reversed the effect of a high outlier"), ("The mean and the median increase by the same amount", "treated both measures as equally sensitive to an outlier"),
          ("The median increases but the mean does not change", "forgot that adding a value always changes the mean"), ("The mean increases and the median decreases", "wrong direction for the median")],
         f"The mean is pulled up by the high value ({fmt(float(Fraction(sum(base), 5)))} to {fmt(float(Fraction(sum(both), 6)))}); the median moves little ({fmt(float(median(base)))} to {fmt(float(median(both)))}).", vf=str, verified="computed")


# ---------------- PSD-04 models / tables
def psd04_line(m: Maker):
    sl, ic = R(m, 2, 9), R(m, 5, 60)
    x0 = R(m, 5, 25)
    thing = m.rng.choice([("study hours", "test score", "students", 100), ("hours of sunlight per day", "plant height in centimeters", "plants", 150),
                          ("minutes of practice", "free throws made", "students", 80)])
    # Keep the prediction realistic for the context (a score cannot pass 100) without drawing more random numbers.
    if thing[1] == "free throws made":
        sl, ic = (sl - 1) % 3 + 1, 5 + ic % 20
    while sl * x0 + ic > thing[3] and x0 > 1:
        x0 -= 1
    if thing[0].startswith("hours of sunlight"):
        x0 = min(x0, 12)
    m.spr(3, f"A scatterplot shows {thing[0]} (x) and {thing[1]} (y) for several {thing[2]}. The line of best fit is y = {sl}x + {ic}. According to the line of best fit, what is the predicted {thing[1]} for x = {x0}?", sl * x0 + ic,
          f"Substitute x = {x0}: {sl}({x0}) + {ic} = {sl * x0 + ic}.")


def psd04_slope_meaning(m: Maker):
    sl, ic = R(m, 2, 9), R(m, 5, 60)
    m.mc(3, f"The line of best fit for a data set relating the number of hours a plant receives sunlight per day (x) to its height in centimeters (y) is y = {sl}x + {ic}. Which statement is the best interpretation of the slope?",
         f"Each extra hour of sunlight adds {sl} centimeters to the predicted height",
         [(f"The predicted height of a plant with no sunlight is {sl} centimeters", "described the intercept"), (f"Each extra centimeter of height adds {sl} hours to the sunlight a plant gets", "reversed x and y"),
          (f"The predicted height of a plant after one day is {sl} centimeters", "read the slope as a value of y"), (f"A plant is predicted to get {ic} hours of sunlight each day", "confused the intercept with x")],
         f"The slope is the change in predicted y for a 1-unit increase in x.", vf=str)


def psd04_rate(m: Maker):
    t1, t2 = R(m, 0, 3), R(m, 6, 12)
    r = R(m, 3, 15)
    v1 = R(m, 10, 60)
    v2 = v1 + r * (t2 - t1)
    m.spr(3, f"The water level in a tank is {v1} cm at hour {t1} and {v2} cm at hour {t2}. What is the average rate of change of the water level, in centimeters per hour, from hour {t1} to hour {t2}?", r,
          f"({v2} - {v1}) / ({t2} - {t1}) = {v2 - v1}/{t2 - t1} = {r}.")


def psd04_twoway(m: Maker):
    a, b, c, d = R(m, 10, 60), R(m, 10, 60), R(m, 10, 60), R(m, 10, 60)
    a += a == b  # equal cells would make the key 1/2, the only tidy option
    c += c == d
    row = m.rng.choice(["Seniors", "Juniors"])
    num = a if row == "Seniors" else c
    den = a + b if row == "Seniors" else c + d
    tbl = f"| | Bus | Walk |\n| --- | --- | --- |\n| Seniors | {a} | {b} |\n| Juniors | {c} | {d} |"
    f = Fraction(num, den)
    m.mc(3, f"The table shows how {a + b + c + d} students travel to school. What fraction of the {row.lower()} take the bus?", f,
         [(Fraction(num, a + b + c + d), "used all students as the denominator"), (Fraction(num, a + c), "used all bus riders as the denominator"), (Fraction(den - num, den), "gave the fraction who walk"), (Fraction(a + c, a + b + c + d), "gave the share of all students who take the bus")],
         f"The {row.lower()} total {den}, and {num} take the bus: {num}/{den}.", stimulus=tbl, vf=fmt)


# ---------------- PSD-05 probability
def psd05_simple(m: Maker):
    r, b, g = R(m, 2, 12), R(m, 2, 12), R(m, 2, 12)
    pick = m.rng.choice(["red", "blue", "green"])
    n_ = {"red": r, "blue": b, "green": g}[pick]
    f = Fraction(n_, r + b + g)
    m.mc(2, f"A bag contains {r} red marbles, {b} blue marbles, and {g} green marbles. One marble is chosen at random. What is the probability that it is {pick}?", f,
         [(Fraction(n_, r + b + g - n_), "compared favourable to unfavourable"), (Fraction(1, 3), "assumed each colour is equally likely"), (Fraction(r + b + g - n_, r + b + g), "gave the complement"), (Fraction(n_, max(r, b, g)), "used the largest group as the denominator")],
         f"{n_} of the {r + b + g} marbles are {pick}, so the probability is {fmt(f)}.", vf=fmt)


def psd05_cond(m: Maker):
    a, b, c, d = R(m, 10, 50), R(m, 10, 50), R(m, 10, 50), R(m, 10, 50)
    who = m.rng.choice([("chose the online option", a, c), ("chose the in-person option", b, d)])
    tbl = f"| | Online | In person |\n| --- | --- | --- |\n| Under 25 | {a} | {b} |\n| 25 or older | {c} | {d} |"
    num = who[1]
    den = who[1] + who[2]
    f = Fraction(num, den)
    m.mc(4, f"The table shows the choices of {a + b + c + d} people attending a workshop. A person who {who[0]} is chosen at random. What is the probability that this person is under 25?", f,
         [(Fraction(num, a + b + c + d), "used the whole group as the denominator"), (Fraction(a + b, a + b + c + d), "ignored the condition"), (Fraction(who[2], den), "gave the other age group"), (Fraction(num, a + b), "conditioned on age instead of choice")],
         f"Among the {den} who {who[0]}, {num} are under 25: {num}/{den}.", stimulus=tbl, vf=fmt)


def psd05_percent(m: Maker):
    p = m.rng.choice([10, 20, 25, 30, 40, 60])
    n_ = R(m, 3, 12) * 20
    own = p * n_ // 100
    prob = Fraction(own, n_)
    dec = f"{p / 100:g}"
    m.spr(3, f"{own} of the {n_} households in a neighborhood own a pet. If one household is chosen at random, what is the probability that it owns a pet?",
          prob, f"The probability is the number of households that own a pet divided by the total: {own}/{n_} = {fmt(prob)}.",
          extra=(dec, dec.lstrip("0"), f"{own}/{n_}"))


# ---------------- PSD-06 inference
def psd06_estimate(m: Maker):
    pop = R(m, 4, 40) * 500
    n_ = m.rng.choice([100, 200, 250, 400, 500])
    k = R(m, 2, n_ // 10) * (n_ // 100) if n_ >= 100 else 10
    est = Fraction(pop * k, n_)
    if est.denominator != 1:
        return
    m.spr(3, f"A random sample of {n_} residents of a city of {pop} people were asked if they support a new bike lane. {k} of the sampled residents said yes. Based on the sample, about how many residents of the city support the bike lane?", int(est),
          f"The sample proportion is {k}/{n_}. Applied to the population: {pop} * {k}/{n_} = {int(est)}.")


def psd06_moe(m: Maker):
    p = R(m, 30, 70)
    moe = R(m, 2, 6)
    lo, hi = p - moe, p + moe
    if moe == 4:
        return  # kept from the earlier distractor set so item numbering matches the bank reviewers saw
    m.mc(4, f"A poll of a random sample of voters found that {p}% support a ballot measure, with a margin of error of {moe} percentage points. Which of the following is the most plausible value for the percent of all voters who support the measure?", f"{hi - 1}%",
         [(f"{hi + 2}%", "just above the interval"), (f"{lo - 2}%", "just below the interval"), (f"{p + 2 * moe}%", "added the margin of error twice"), (f"{hi + 1}%", "one point above the interval")],
         f"The plausible range is {p} +/- {moe}, from {lo}% to {hi}%. Only {hi - 1}% is inside that range; the others fall just outside it.", vf=str, verified="computed")


# ---------------- PSD-07 study design
DESIGNS = [
    ("random sample", "{n} students were selected at random from all {pop} students at a school and surveyed about lunch.", "The results can reasonably be generalized to all {pop} students at the school", ["The results can likely be generalized to all students in the country", "The results probably show that the cafeteria menu causes students' preferences", "The results likely apply only to the {n} students who were surveyed"]),
    ("volunteers", "A website invited visitors to take a poll about online privacy, and {n} visitors chose to respond.", "The results may not represent all internet users because respondents chose themselves", ["The results likely represent all internet users because the sample is large", "The results likely show that most internet users care about privacy", "The sample is probably random because anyone could respond"]),
    ("random assignment", "{n} volunteers with trouble sleeping were randomly assigned to follow a new bedtime routine or to keep their usual routine. The routine group reported better sleep.", "The routine likely caused better sleep among volunteers like these", ["The routine likely improves sleep for all adults everywhere", "Random assignment cannot support any conclusion about cause", "The result likely applies to people who sleep well"]),
    ("observational", "A study of {n} adults found that those who drank more coffee also reported more headaches. Participants were not assigned to any treatment.", "The study shows an association but cannot show that coffee causes headaches", ["The study likely shows that coffee causes headaches", "The study likely shows that headaches cause people to drink coffee", "The study shows that coffee and headaches are unrelated"]),
]


def psd07_design(m: Maker):
    kind, text, correct, wrongs = m.rng.choice(DESIGNS)
    n_ = R(m, 4, 30) * 10
    pop = R(m, 5, 30) * 100
    fm = lambda s: s.format(n=n_, pop=pop)
    m.mc(5, f"{fm(text)}\n\nWhich conclusion is best supported by the study design?", fm(correct), [(fm(w), "overreaches what the design supports") for w in wrongs],
         f"Consider how the sample was chosen (for generalizing) and whether participants were randomly assigned (for cause).", vf=str, verified="logic-template")


PSD01 = [psd01_unit_rate, psd01_scale, psd01_ratio, psd01_convert, psd01_work]
PSD02 = [psd02_of, psd02_change, psd02_successive, psd02_reverse, psd02_table]
PSD03 = [psd03_stats, psd03_add_value, psd03_missing, psd03_outlier]
PSD04 = [psd04_line, psd04_slope_meaning, psd04_rate, psd04_twoway]
PSD05 = [psd05_simple, psd05_cond, psd05_percent]
PSD06 = [psd06_estimate, psd06_moe]
PSD07 = [psd07_design]

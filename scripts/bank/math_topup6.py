"""Coverage top-up batch 6 (2026-11-03): Math skills short for the Mastery plan, at bands 5 to 7.

Skills: PSD-06 inference from samples, PSD-07 evaluating statistical claims, ALG-05 linear inequalities, ALG-04 systems
of two linear equations, GEO-04 circles, PSD-04 two-variable data. Every numeric key is recomputed (by brute force or
SymPy) before the item is kept. Wrong-answer rationales reuse wording already in the reviewed Math trap sheet, so every
multiple-choice item is tagged with a reviewed trap code. Contexts are invented.
"""
from __future__ import annotations

from fractions import Fraction

import sympy as sp
from common import Maker, fmt
from psd07_data import BEST_METHOD, SCOPE

x, y = sp.symbols("x y")


def R(m: Maker, a: int, b: int) -> int:
    return m.rng.randint(a, b)


def signed(c: int) -> str:
    return f"- {abs(c)}" if c < 0 else f"+ {c}"


def cx(c: int) -> str:
    """A leading x term: 3x, x, -x."""
    return "x" if c == 1 else "-x" if c == -1 else f"{c}x"


# ================================================================ PSD-06 inference from samples
def t6_quarter_moe(m: Maker):
    """Cut the margin of error in half: the sample size must be about four times as large."""
    n = R(m, 3, 30) * 50
    what = m.rng.choice(["voters in a county", "customers of a grocery chain", "students in a school district", "residents of a city"])
    key = n * 4
    m.mc(6, f"A survey of a random sample of {n} {what} produced an estimate with a margin of error of about 6 percentage points. "
            f"The researchers want a new estimate whose margin of error is about half as large. About how many people should the new random sample include?",
         key, [(n * 2, "Half the correct value: divided one time too many."), (n * 8, "Double the correct value: skipped a division by 2."),
               (n // 2, "wrong direction"), (n * 16, "Squared the answer instead of stopping.")],
         f"The margin of error shrinks with the square root of the sample size. To halve it, multiply the sample size by 2^2 = 4: {n} * 4 = {key}.", verified="formula")



def t6_greatest_plausible(m: Maker):
    """Greatest plausible number in the population from a percent and a margin of error."""
    pop = R(m, 4, 60) * 500
    p = R(m, 20, 70)
    moe = R(m, 2, 5)
    hi = Fraction(pop * (p + moe), 100)
    if hi.denominator != 1 or int(hi) > 99999:
        return
    m.spr(6, f"A town has {pop} households. In a random sample of the town's households, {p}% reported owning a bicycle, with a margin of error of {moe} percentage points. "
             f"Based on this result, what is the greatest plausible number of households in the town that own a bicycle?",
          int(hi), f"The plausible percents run from {p - moe}% to {p + moe}%. The greatest is {p + moe}% of {pop}: {pop} * {p + moe}/100 = {int(hi)}.", verified="computed")


def t6_remaining_estimate(m: Maker):
    """Estimate for the part of the population that was not sampled."""
    n = m.rng.choice([40, 50, 80, 100, 120, 150, 200])
    d = R(m, 2, n // 8)
    total = n * R(m, 8, 60)
    rest = Fraction((total - n) * d, n)
    if rest.denominator != 1:
        return
    thing = m.rng.choice([("crates of apples", "contained a bruised apple"), ("phone cases", "had a scratch"), ("library books", "had a torn page"),
                          ("light bulbs", "failed a brightness test")])
    m.spr(6, f"An inspector selected {n} of the {total} {thing[0]} in a warehouse at random and found that {d} of them {thing[1]}. "
             f"Based on this sample, about how many of the {thing[0]} that were not inspected would be expected to be among those that {thing[1]}?",
          int(rest), f"The sample rate is {d}/{n}. {total - n} items were not inspected, so expect {total - n} * {d}/{n} = {int(rest)}.", verified="computed")


def t6_overlap(m: Maker):
    """Two estimates with margins of error: is one group plausibly higher?"""
    p1, m1 = R(m, 30, 70), R(m, 2, 5)
    p2, m2 = R(m, 30, 70), R(m, 2, 5)
    if p1 <= p2:
        return
    apart = p1 - m1 > p2 + m2
    a, b = m.rng.sample(["Ashford", "Brookline", "Cedarville", "Dunmore", "Eastport", "Fairview"], 2)
    stem = (f"Separate random samples of adults in two towns were asked whether they use the town library. In {a}, {p1}% said yes, with a margin of error of {m1} percentage points. "
            f"In {b}, {p2}% said yes, with a margin of error of {m2} percentage points. Which conclusion is best supported?")
    higher = f"The percent of all adults in {a} who use the library is plausibly higher than in {b}."
    unclear = f"The data do not show clearly which town has the higher percent of adults who use the library."
    exact = f"Exactly {p1 - p2} percentage points more adults use the library in {a} than in {b}."
    every = f"Every adult in {a} is more likely to use the library than every adult in {b}."
    key, other = (higher, unclear) if apart else (unclear, higher)
    m.mc(7, stem, key, [(other, "overreaches what the design supports"), (exact, "overreaches what the design supports"),
                        (every, "overreaches what the design supports")],
         f"The plausible range for {a} is {p1 - m1}% to {p1 + m1}%, and for {b} it is {p2 - m2}% to {p2 + m2}%. "
         + ("The ranges do not overlap, so the percent in " + a + " is plausibly higher." if apart else
            "The ranges overlap, so either town could have the higher true percent."), vf=str, verified="computed")


# ================================================================ PSD-07 evaluating statistical claims
def t7_scope(m: Maker):
    text, key, wrongs, expl = m.rng.choice(SCOPE)
    n = R(m, 4, 60) * 10
    f = lambda s: s.format(n=n)  # noqa: E731
    m.mc(6, f"{f(text)}\n\nWhich conclusion is best supported by the design of the study?", f(key),
         [(f(w), why) for w, why in wrongs], f(expl),
         vf=str, verified="logic-template")


def t7_method(m: Maker):
    goal, key, wrongs, expl = m.rng.choice(BEST_METHOD)
    budget = R(m, 3, 30) * 10
    m.mc(6, f"A researcher wants to estimate {goal} and has time to collect data from {budget} people. Which method is most likely to give an unbiased estimate?",
         key, wrongs, expl, vf=str, verified="logic-template")


# ================================================================ ALG-05 linear inequalities
def t5_budget(m: Maker):
    """Greatest whole number of items under a budget with a fixed fee (the division is not exact)."""
    fee, each, budget = R(m, 15, 90), R(m, 6, 28), R(m, 150, 600)
    q = Fraction(budget - fee, each)
    if q <= 2 or q.denominator == 1:
        return
    ans = int(q)
    assert fee + each * ans <= budget < fee + each * (ans + 1)
    shop, unit, units, fee_name = m.rng.choice([("a printing shop", "poster", "posters", "a setup fee"),
                                                 ("a bike rental company", "hour of rental", "hours of rental", "a membership fee"),
                                                 ("a caterer", "boxed lunch", "boxed lunches", "a delivery charge"),
                                                 ("a climbing gym", "climbing session", "climbing sessions", "a one-time joining fee")])
    m.spr(6, f"{shop[0].upper() + shop[1:]} charges {fee_name} of ${fee} plus ${each} for each {unit}. A customer can spend at most ${budget}. "
             f"What is the greatest number of {units} the customer can buy?",
          ans, f"Solve {fee} + {each}n <= {budget}: n <= ({budget} - {fee})/{each} = {fmt(q)}. The greatest whole number is {ans}.", verified="brute force")


def t5_count_integers(m: Maker):
    """How many integers satisfy a <= px + q < b."""
    p, q = R(m, 2, 7), R(m, -15, 15)
    if q == 0:
        return
    lo, hi = R(m, -20, 10), R(m, 15, 60)
    sols = [k for k in range(-200, 200) if lo <= p * k + q < hi]
    if not 3 <= len(sols) <= 30:
        return
    m.spr(6, f"How many integers x satisfy {lo} <= {p}x {signed(q)} < {hi}?", len(sols),
          f"{'Subtract ' + str(q) if q > 0 else 'Add ' + str(-q)} on all three sides, then divide by {p}: {fmt(Fraction(lo - q, p))} <= x < {fmt(Fraction(hi - q, p))}. The integers from {sols[0]} to {sols[-1]} work, which is {len(sols)} integers.",
          verified="brute force")


def t5_point_region(m: Maker):
    """Greatest integer b such that (a, b) lies in the region y < mx + c and y > nx + d."""
    a = R(m, -6, 8)
    m1, c1 = R(m, -4, 4), R(m, -10, 12)
    n1, d1 = R(m, -4, 4), R(m, -10, 12)
    if m1 == 0 or n1 == 0 or m1 == n1:
        return
    top, bot = m1 * a + c1, n1 * a + d1
    if top - bot < 3:
        return
    ans = top - 1
    assert ans < top and ans > bot
    m.spr(7, f"The point ({a}, b) lies in the solution region of the system y < {cx(m1)} {signed(c1)} and y > {cx(n1)} {signed(d1)}. What is the greatest possible integer value of b?",
          ans, f"At x = {a}, the first inequality gives b < {top} and the second gives b > {bot}. The greatest integer below {top} is {ans}, and it is greater than {bot}.",
          verified="brute force")


# ================================================================ ALG-04 systems
def t4_infinite(m: Maker):
    """A system with infinitely many solutions: find the missing constant."""
    a, b, c = R(m, 2, 9), R(m, 2, 9), R(m, 3, 30)
    k = R(m, 2, 6)
    if sp.gcd(sp.gcd(a, b), c) != 1:
        return
    m.spr(6, f"In the system of equations {a}x + {b}y = {c} and {a * k}x + {b * k}y = d, d is a constant. If the system has infinitely many solutions, what is the value of d?",
          c * k, f"The second equation's x and y coefficients are {k} times the first's. For the equations to describe the same line, d must also be {k} times {c}: d = {c * k}.",
          verified="sympy")


def t4_no_solution(m: Maker):
    """A system with no solution: find the coefficient that makes the lines parallel."""
    a, b, c, d = R(m, 2, 9), R(m, 2, 9), R(m, 1, 20), R(m, 1, 20)
    k = R(m, 2, 5)
    if (c * k) == d:
        return
    ans = b * k
    s = sp.solve([a * k * x + ans * y - d, a * x + b * y - c], [x, y])
    assert s == [] or s == {}
    m.spr(6, f"In the system of equations {a}x + {b}y = {c} and {a * k}x + ky = {d}, k is a constant. If the system has no solution, what is the value of k?",
          ans, f"No solution means parallel lines: the coefficients must be in the same ratio but the constants not. {a * k}/{a} = {k}, so k = {k} * {b} = {ans}. "
          f"Then {c} * {k} = {c * k}, which is not {d}, so the lines are parallel and distinct.", verified="sympy")


def t4_tickets(m: Maker):
    """Two-price word problem: how many of the cheaper item were sold."""
    p1, p2 = R(m, 4, 12), R(m, 13, 25)
    n1, n2 = R(m, 20, 200), R(m, 20, 200)
    tot_n, tot_v = n1 + n2, p1 * n1 + p2 * n2
    s = sp.solve([x + y - tot_n, p1 * x + p2 * y - tot_v], [x, y])
    assert s[x] == n1
    thing = m.rng.choice([("student tickets", "adult tickets", "a school play"), ("small plants", "large plants", "a plant sale"),
                          ("paperback books", "hardcover books", "a book fair")])
    m.spr(6, f"At {thing[2]}, {thing[0]} cost ${p1} each and {thing[1]} cost ${p2} each. A total of {tot_n} were sold for ${tot_v}. How many {thing[0]} were sold?",
          n1, f"Let s and a be the numbers sold: s + a = {tot_n} and {p1}s + {p2}a = {tot_v}. Substitute a = {tot_n} - s: {p1}s + {p2}({tot_n} - s) = {tot_v}, "
              f"so {p2 - p1}s = {p2 * tot_n - tot_v} and s = {n1}.", verified="sympy")


# ================================================================ GEO-04 circles
def g4_complete_square(m: Maker):
    """Radius of a circle written in general form."""
    h, k, r = R(m, -9, 9), R(m, -9, 9), R(m, 2, 12)
    D, E, F = -2 * h, -2 * k, h * h + k * k - r * r
    if h == 0 or k == 0 or F == 0:
        return
    eq = x**2 + y**2 + D * x + E * y + F
    cx, cy = sp.solve([sp.diff(eq, x), sp.diff(eq, y)], [x, y]).values()
    assert sp.sqrt(-(eq.subs({x: cx, y: cy}))) == r
    m.spr(6, f"In the xy-plane, the graph of x^2 + y^2 {signed(D)}x {signed(E)}y {signed(F)} = 0 is a circle. What is the radius of the circle?",
          r, f"Complete the square: (x {signed(-h)})^2 + (y {signed(-k)})^2 = {h * h} + {k * k} - ({F}) = {r * r}. The radius is sqrt({r * r}) = {r}.", verified="sympy")


def g4_inscribed_arc(m: Maker):
    """Arc length from an inscribed angle, as a multiple of pi."""
    ang = m.rng.choice([10, 15, 18, 20, 24, 30, 36, 40, 45, 60, 72])
    r = R(m, 3, 30)
    central = 2 * ang
    k = Fraction(central * r, 180)
    if k.denominator != 1:
        return
    m.spr(6, f"Points A, B and C lie on a circle with radius {r}. Inscribed angle ABC measures {ang} degrees. The length of minor arc AC is k*pi. What is the value of k?",
          int(k), f"The central angle is twice the inscribed angle: {central} degrees. The arc is ({central}/360)(2*pi*{r}) = {fmt(k)}*pi, so k = {fmt(k)}.", verified="computed")


# ================================================================ PSD-04 two-variable data
def p4_residual(m: Maker):
    """Residual from a line of best fit."""
    a = R(m, 10, 80)
    b = Fraction(R(m, 2, 30), m.rng.choice([1, 2, 5]))
    xv = R(m, 2, 20)
    pred = a + b * xv
    if pred.denominator != 1:
        return
    res = R(m, -12, 12)
    if res == 0:
        return
    actual = int(pred) + res
    ctx = m.rng.choice([("hours of study", "test score"), ("days after planting", "plant height, in centimeters"), ("weeks of training", "push-ups completed")])
    m.spr(6, f"A scatterplot shows {ctx[1]} y against {ctx[0]} x for a group of people. The line of best fit is y = {a} + {fmt(b)}x. "
             f"One data point is ({xv}, {actual}). What is the residual for this point (actual value minus predicted value)?",
          res, f"The predicted value at x = {xv} is {a} + {fmt(b)}({xv}) = {int(pred)}. The residual is {actual} - {int(pred)} = {res}.", verified="computed")


def p4_exponential_table(m: Maker):
    """A quantity that is multiplied by the same factor each step: predict a later value."""
    start = R(m, 2, 40) * 10
    f = m.rng.choice([Fraction(3, 2), Fraction(2), Fraction(5, 4), Fraction(1, 2), Fraction(3, 4)])
    vals = [start * f**i for i in range(6)]
    if any(v.denominator != 1 for v in vals) or vals[5] > 99999:
        return
    rows = " | ".join(f"x = {i}: {int(vals[i])}" for i in range(4))
    m.spr(6, f"The values of a quantity y at four values of x are shown: {rows}. The values follow an exponential model. What is the value of y when x = 5?",
          int(vals[5]), f"Each value is {fmt(f)} times the previous one. Continue: x = 4 gives {int(vals[4])}, and x = 5 gives {int(vals[5])}.", verified="computed")


TOPUP6 = {
    "MATH-PSD-06": [t6_quarter_moe, t6_greatest_plausible, t6_remaining_estimate, t6_overlap],
    "MATH-PSD-07": [t7_scope, t7_method],
    "MATH-ALG-05": [t5_budget, t5_count_integers, t5_point_region],
    "MATH-ALG-04": [t4_infinite, t4_no_solution, t4_tickets],
    "MATH-GEO-04": [g4_complete_square, g4_inscribed_arc],
    "MATH-PSD-04": [p4_residual, p4_exponential_table],
}

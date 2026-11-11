"""Hand-written hard GMAT Focus Data Insights drafts (difficulty 6-7, a few 5s).

The DI section had only a handful of items at the hard end. Every item here is hand-written,
but every key that rests on arithmetic or logic is recomputed in this module at build time:

* Data Sufficiency (GM-DI-01): each item carries an explicit, generous enumeration domain and
  the key comes from `common.ds_key`; `build()` asserts it equals the intended key.
* Table Analysis (GM-DI-02) and Graphics Interpretation (GM-DI-03): every Yes/No statement and
  every drop-down is evaluated from the same numbers that are shown.
* Two-Part Analysis (GM-DI-04): quantitative and logic items try every pair of options and
  require exactly one pair to fit; argument items carry author keys.
* Multi-Source Reasoning (GM-DI-05): each numeric answer is recomputed from the tab data.

Everything is a draft with `difficulty_basis: author`; nothing here is reviewed.
"""
from __future__ import annotations

import itertools
import math
from collections.abc import Callable, Iterable
from fractions import Fraction as Fr
from typing import Any

from common import DS_OPTIONS, LETTERS, Bank, ds_key, lettered

CHECKED = "computed in di_hard.py; needs an independent blind solve and subject review"
AUTHOR = "author key; needs an independent blind solve and subject review"

# ====================================================================== data sufficiency
# (diff, question stem, statement 1, statement 2, domain factory, question, s1, s2, key, explanation)
DS: list[tuple[int, str, str, str, Callable[[], Iterable[Any]], Callable[[Any], Any],
               Callable[[Any], bool], Callable[[Any], bool], str, str]] = []


def _ds(diff: int, stem: str, t1: str, t2: str, domain: Callable[[], Iterable[Any]],
        q: Callable[[Any], Any], f1: Callable[[Any], bool], f2: Callable[[Any], bool],
        key: str, expl: str) -> None:
    DS.append((diff, stem, t1, t2, domain, q, f1, f2, key, expl))


def _ndiv(n: int) -> int:
    count = 0
    for d in range(1, math.isqrt(n) + 1):
        if n % d == 0:
            count += 1 if d * d == n else 2
    return count


def _is_prime(n: int) -> bool:
    return n > 1 and all(n % p for p in range(2, math.isqrt(n) + 1))


def _median(xs: list[Any]) -> Fr:
    s = sorted(xs)
    m = len(s) // 2
    return Fr(s[m]) if len(s) % 2 else Fr(s[m - 1] + s[m], 2)


_EIGHTHS = [Fr(k, 8) for k in range(-48, 49)]

# ---- key A
_ds(6, "If n is a positive integer, is n divisible by 12?",
    "n^2 is divisible by 72.", "n^3 is divisible by 24.",
    lambda: range(1, 5001), lambda n: n % 12 == 0,
    lambda n: n * n % 72 == 0, lambda n: n**3 % 24 == 0, "A",
    "72 = 2^3 × 3^2. For n^2 to contain 2^3 it must contain 2^4, so n contains 2^2; n^2 containing 3^2 means n "
    "contains 3. So n is a multiple of 12: sufficient. 24 = 2^3 × 3, and n^3 has it whenever n is a multiple of 6, "
    "so n = 6 (No) and n = 12 (Yes) both fit statement (2).")
_ds(6, "Mara bought only pens, at $3 each, and notebooks, at $7 each. How many notebooks did she buy?",
    "She spent exactly $23 in all.", "She bought 5 items in all.",
    lambda: [(p, k) for p in range(0, 101) for k in range(0, 101)], lambda c: c[1],
    lambda c: 3 * c[0] + 7 * c[1] == 23, lambda c: c[0] + c[1] == 5, "A",
    "Statement (1) is one equation in two unknowns, but the counts are whole numbers: 23 - 7k must be a "
    "non-negative multiple of 3, which happens only for k = 2 (the other $9 buys 3 pens). Sufficient. "
    "Statement (2) allows any split of 5 items.")
_ds(7, "The price of a coat was reduced by p percent, and the reduced price was later increased by p percent, "
    "where 0 < p < 100. What is the value of p?",
    "The final price was 4 percent lower than the original price.",
    "The original price was $250, and the final price was $40 more than the reduced price.",
    lambda: range(1, 100), lambda p: p,
    lambda p: (100 - p) * (100 + p) == 9600, lambda p: 250 * (100 - p) * p == 40 * 10000, "A",
    "The final price is (1 - p/100)(1 + p/100) = 1 - (p/100)^2 times the original, so (1) gives (p/100)^2 = 0.04 "
    "and p = 20. In (2) the rise is p percent of the reduced price: 250(1 - u)u = 40 with u = p/100, so "
    "u^2 - u + 0.16 = 0, giving u = 0.2 or u = 0.8. Two values of p fit.")
_ds(5, "Dana drove from Fenwick to Arlow and made no stops. What was her average speed for the whole trip?",
    "She drove the first half of the distance at 40 miles per hour and the second half at 60 miles per hour.",
    "The trip took 5 hours.",
    lambda: [(d1, d2, v1, v2) for d1 in range(20, 401, 20) for d2 in range(20, 401, 20)
             for v1 in (30, 40, 45, 50, 60, 75) for v2 in (30, 40, 45, 50, 60, 75)],
    lambda c: Fr(c[0] + c[1]) / (Fr(c[0], c[2]) + Fr(c[1], c[3])),
    lambda c: c[0] == c[1] and c[2] == 40 and c[3] == 60,
    lambda c: Fr(c[0], c[2]) + Fr(c[1], c[3]) == 5, "A",
    "With equal distances d at 40 and 60, the time is d/40 + d/60 = d/24, so the average speed is 2d ÷ (d/24) = 48 "
    "miles per hour whatever d is. Statement (1) is sufficient on its own; the total time in (2) is not needed and "
    "is not enough without the distance.")
_ds(7, "If x is a nonzero number, is x^2 > x?",
    "x^3 > x", "x < 1/2",
    lambda: [v for v in _EIGHTHS if v != 0], lambda x: x * x > x,
    lambda x: x**3 > x, lambda x: x < Fr(1, 2), "A",
    "x^2 > x holds exactly when x > 1 or x < 0. Statement (1) holds when x > 1 or -1 < x < 0, and both of those "
    "intervals lie inside the Yes region, so the answer is always Yes. Statement (2) allows x = -1 (Yes) and "
    "x = 1/4 (No).")

# ---- key B
_ds(6, "If a and b are integers, is a + b even?",
    "ab + a + b is odd.", "a^3 + b is even.",
    lambda: [(a, b) for a in range(-25, 26) for b in range(-25, 26)], lambda c: (c[0] + c[1]) % 2 == 0,
    lambda c: (c[0] * c[1] + c[0] + c[1]) % 2 == 1, lambda c: (c[0] ** 3 + c[1]) % 2 == 0, "B",
    "ab + a + b = (a + 1)(b + 1) - 1, so (1) says (a + 1)(b + 1) is even: at least one of a and b is odd. "
    "a = 1, b = 2 gives an odd sum and a = 1, b = 1 an even one. a^3 has the same parity as a, so (2) says "
    "a + b is even: sufficient.")
_ds(6, "If x is a nonzero number, is |x| < 1?",
    "x^3 < x", "x^2 < |x|",
    lambda: _EIGHTHS, lambda x: abs(x) < 1,
    lambda x: x**3 < x, lambda x: x * x < abs(x), "B",
    "x^3 < x holds for x < -1 and for 0 < x < 1, so (1) allows x = -2 (No) and x = 1/2 (Yes). Dividing "
    "x^2 < |x| by the positive |x| gives |x| < 1, so (2) answers Yes.")
_ds(6, "S is a set of consecutive integers. Is the sum of the integers in S even?",
    "The least integer in S is odd.", "S contains exactly 6 integers.",
    lambda: [(a, k) for a in range(-40, 41) for k in range(1, 21)],
    lambda c: (c[1] * c[0] + c[1] * (c[1] - 1) // 2) % 2 == 0,
    lambda c: c[0] % 2 == 1, lambda c: c[1] == 6, "B",
    "Six consecutive integers a, ..., a + 5 sum to 6a + 15, which is always odd, so (2) answers No. Statement (1) "
    "alone allows {1} (odd sum) and {1, 2, 3, 4} (sum 10, even).")
_ds(6, "A company's profit is its revenue minus its costs. Was the company's profit greater this year than it was "
    "last year?",
    "Both the company's revenue and its costs were 10 percent higher this year than last year.",
    "The company's revenue rose by $50,000 and its costs rose by $30,000 from last year to this year.",
    lambda: [(r, c, dr, dc) for r in range(100, 1001, 100) for c in range(100, 1001, 100)
             for dr in range(-100, 101, 10) for dc in range(-100, 101, 10)],
    lambda t: t[2] - t[3] > 0,
    lambda t: t[2] * 10 == t[0] and t[3] * 10 == t[1], lambda t: t[2] == 50 and t[3] == 30, "B",
    "The change in profit is the change in revenue minus the change in costs. Under (1) it is 10 percent of last "
    "year's profit, which rises only if last year's profit was positive; that is not given. Under (2) it is "
    "$50,000 - $30,000 = $20,000 > 0.")
_ds(6, "If n is a positive integer, what is the remainder when n is divided by 4?",
    "When n^2 is divided by 8, the remainder is 1.", "When n + 1 is divided by 12, the remainder is 8.",
    lambda: range(1, 3001), lambda n: n % 4,
    lambda n: n * n % 8 == 1, lambda n: (n + 1) % 12 == 8, "B",
    "Every odd square leaves remainder 1 on division by 8, so (1) says only that n is odd: n = 1 and n = 3 give "
    "different remainders. Statement (2) gives n = 12k + 7, and 12k + 7 leaves remainder 3 on division by 4.")

# ---- key C
_ds(5, "If x and y are integers, what is the value of |x - y|?",
    "x^2 + y^2 = 169", "xy = 60",
    lambda: [(x, y) for x in range(-100, 101) for y in range(-100, 101)], lambda c: abs(c[0] - c[1]),
    lambda c: c[0] ** 2 + c[1] ** 2 == 169, lambda c: c[0] * c[1] == 60, "C",
    "(1) allows (5, 12) with |x - y| = 7 and (0, 13) with 13. (2) allows (1, 60) and (6, 10). Together "
    "(x - y)^2 = x^2 + y^2 - 2xy = 169 - 120 = 49, so |x - y| = 7.")
_ds(5, "A jar contains only red and blue marbles. How many red marbles does it contain?",
    "If 4 red marbles were removed, the jar would contain twice as many blue marbles as red marbles.",
    "Red marbles make up 40 percent of the marbles in the jar.",
    lambda: [(r, b) for r in range(0, 301) for b in range(0, 301)], lambda c: c[0],
    lambda c: c[1] == 2 * (c[0] - 4), lambda c: 5 * c[0] == 2 * (c[0] + c[1]) and c[0] + c[1] > 0, "C",
    "(1) gives b = 2(r - 4) and (2) gives 3r = 2b; each alone has many solutions. Together 3r = 4r - 16, so "
    "r = 16 (and b = 24).")
_ds(6, "A stall sold only mugs, at $4 each, and lamps, at $9 each. How many lamps did it sell?",
    "The stall took $79 in all.", "The stall sold more mugs than lamps.",
    lambda: [(m, k) for m in range(0, 101) for k in range(0, 101)], lambda c: c[1],
    lambda c: 4 * c[0] + 9 * c[1] == 79, lambda c: c[0] > c[1], "C",
    "In whole numbers, 4m + 9k = 79 has two solutions: 13 mugs and 3 lamps, or 4 mugs and 7 lamps. Statement (2) "
    "alone says nothing about the totals, but together only 13 mugs and 3 lamps fits.")
_ds(6, "S is the list 4, 7, 10, x, where x is an integer. Is the mean of S greater than the median of S?",
    "x ≥ 7", "x ≤ 13",
    lambda: range(-60, 61), lambda x: Fr(21 + x, 4) > _median([4, 7, 10, x]),
    lambda x: x >= 7, lambda x: x <= 13, "C",
    "For 7 ≤ x ≤ 10 the median is (7 + x)/2, which is at least the mean (21 + x)/4. For x ≥ 10 the median is 8.5 "
    "and the mean exceeds it only when x > 13. So (1) allows x = 7 (No) and x = 20 (Yes); (2) allows x = 5 (Yes, "
    "mean 6.5 against median 6) and x = 8 (No). Together 7 ≤ x ≤ 13 always gives No.")
_ds(6, "If x and y are integers greater than 1, what is the value of x + y?",
    "x^y = 64", "y is odd.",
    lambda: [(x, y) for x in range(2, 101) for y in range(2, 13)], lambda c: c[0] + c[1],
    lambda c: c[0] ** c[1] == 64, lambda c: c[1] % 2 == 1, "C",
    "64 = 2^6 = 4^3 = 8^2, so (1) allows sums 8, 7 and 10. (2) alone is clearly not enough. Together y = 3, "
    "x = 4 and x + y = 7.")

# ---- key D
_ds(6, "If n is a positive integer, what is the units digit of n^4?",
    "n is divisible by neither 2 nor 5.", "The units digit of n^2 is 9.",
    lambda: range(1, 2001), lambda n: n**4 % 10,
    lambda n: n % 2 != 0 and n % 5 != 0, lambda n: n * n % 10 == 9, "D",
    "Under (1) the units digit of n is 1, 3, 7 or 9, and 1^4, 3^4 = 81, 7^4 = 2,401 and 9^4 = 6,561 all end in 1. "
    "Under (2) n^4 = (n^2)^2 ends in the same digit as 9^2 = 81, so again 1.")
_ds(5, "Working together at their constant rates, machines P and Q fill an order in 6 hours. How many hours would "
    "P take to fill the order working alone?",
    "Q alone would take 15 hours.", "P works 1.5 times as fast as Q.",
    lambda: [(p, q) for p in range(1, 1001) for q in range(1, 1001) if Fr(1, p) + Fr(1, q) == Fr(1, 6)],
    lambda c: c[0], lambda c: c[1] == 15, lambda c: 2 * c[1] == 3 * c[0], "D",
    "(1): 1/P = 1/6 - 1/15 = 1/10, so P = 10. (2): if Q's rate is r, then r + 1.5r = 1/6, r = 1/15 and P's rate is "
    "1/10. Each statement gives P = 10.")
_ds(6, "If x, y and z are nonzero integers, is xyz > 0?",
    "xyz^3 > 0", "x^3 y z^5 > 0",
    lambda: [(x, y, z) for x in range(-6, 7) for y in range(-6, 7) for z in range(-6, 7) if x and y and z],
    lambda c: c[0] * c[1] * c[2] > 0,
    lambda c: c[0] * c[1] * c[2] ** 3 > 0, lambda c: c[0] ** 3 * c[1] * c[2] ** 5 > 0, "D",
    "xyz^3 = (xyz)(z^2) and z^2 > 0, so (1) says xyz > 0. Likewise x^3 y z^5 = (xyz)(x^2 z^4), so (2) also says "
    "xyz > 0. Neither statement fixes any single sign, but neither needs to.")
_ds(6, "If n is a positive integer, how many positive divisors does n have?",
    "n is the square of a prime number.",
    "Exactly one positive divisor of n is greater than 1 and less than n.",
    lambda: range(1, 3001), _ndiv,
    lambda n: _is_prime(math.isqrt(n)) and math.isqrt(n) ** 2 == n, lambda n: _ndiv(n) == 3, "D",
    "If n = p^2 its divisors are 1, p and p^2: three. Statement (2) says the divisors are 1, one middle divisor "
    "and n: also three. (Each statement in fact forces n to be a prime squared.)")
_ds(5, "If x is an integer, what is the value of x?",
    "2^x × 4^(x + 1) = 2^11", "3^(2x) - 3^(2x - 1) = 486",
    lambda: range(-30, 31), lambda x: x,
    lambda x: Fr(2) ** x * Fr(4) ** (x + 1) == 2**11, lambda x: Fr(3) ** (2 * x) - Fr(3) ** (2 * x - 1) == 486, "D",
    "(1): 2^x × 2^(2x + 2) = 2^(3x + 2) = 2^11, so x = 3. (2): 3^(2x - 1)(3 - 1) = 486, so 3^(2x - 1) = 243 = 3^5 "
    "and x = 3.")

# ---- key E
_ds(6, "If x and y are integers, what is the value of x + y?",
    "x^2 + y^2 = 25", "xy = 12",
    lambda: [(x, y) for x in range(-40, 41) for y in range(-40, 41)], lambda c: c[0] + c[1],
    lambda c: c[0] ** 2 + c[1] ** 2 == 25, lambda c: c[0] * c[1] == 12, "E",
    "Together (x + y)^2 = 25 + 24 = 49, but that gives x + y = 7 or x + y = -7: (3, 4) and (-3, -4) both fit "
    "both statements.")
_ds(6, "Each of the 120 staff at an office speaks French, German, both or neither. How many speak both "
    "languages?",
    "70 of the staff speak French and 50 speak German.",
    "The number of staff who speak neither language equals the number who speak both.",
    lambda: [(f, g, b, 120 - f - g - b) for f in range(0, 121) for g in range(0, 121 - f) for b in range(0, 121 - f - g)],
    lambda c: c[2],
    lambda c: c[0] + c[2] == 70 and c[1] + c[2] == 50, lambda c: c[3] == c[2], "E",
    "From (1), 120 = 70 + 50 - both + neither, so neither = both. Statement (2) says exactly the same thing, so "
    "together they still allow both = 0, 10, 30 and so on.")
_ds(6, "If n is a positive integer, what is the remainder when n is divided by 12?",
    "When n is divided by 6, the remainder is 5.", "When n is divided by 9, the remainder is 8.",
    lambda: range(1, 3001), lambda n: n % 12,
    lambda n: n % 6 == 5, lambda n: n % 9 == 8, "E",
    "Together n + 1 is a multiple of both 6 and 9, so of 18: n = 17, 35, 53, ... But 17 leaves remainder 5 on "
    "division by 12 and 35 leaves 11.")
_ds(6, "A team is made up only of men and women. What is the average (arithmetic mean) age of the team's "
    "members?",
    "There are 12 more women than men on the team.",
    "The average age of the men is 40 and the average age of the women is 30.",
    lambda: [(m, w, am, aw) for m in range(1, 61) for w in range(1, 61)
             for am in range(20, 61, 5) for aw in range(20, 61, 5)],
    lambda c: Fr(c[0] * c[2] + c[1] * c[3], c[0] + c[1]),
    lambda c: c[1] == c[0] + 12, lambda c: c[2] == 40 and c[3] == 30, "E",
    "A weighted average needs the ratio of the group sizes, and a fixed difference does not fix the ratio: 1 man "
    "and 13 women give an average of about 30.7, while 12 men and 24 women give about 33.3.")


# ====================================================================== table analysis
# Each table: (diff, intro, header, rows, [(statement, value computed from rows)]).
TA: list[tuple[int, str, list[str], list[list[Any]], list[tuple[str, bool]]]] = []

_WH = [("Halden", 84, Fr("5.0"), Fr("3.20")), ("Irwick", 120, Fr("4.5"), Fr("2.90")),
       ("Jessop", 66, Fr("9.0"), Fr("3.60")), ("Kelso", 95, Fr("6.0"), Fr("3.10")),
       ("Lorne", 40, Fr("12.5"), Fr("4.05")), ("Marley", 110, Fr("5.5"), Fr("2.75")),
       ("Norbury", 58, Fr("7.5"), Fr("3.40"))]
_late = {n: o * p / 100 for n, o, p, _c in _WH}
_cost = {n: o * c for n, o, _p, c in _WH}
TA.append((6, "The table shows, for each of seven warehouses run by a parcel company last month, the number of "
           "orders shipped (in thousands), the percentage of those orders that were shipped late, and the average "
           "shipping cost per order.",
           ["Warehouse", "Orders (thousands)", "Shipped late (%)", "Cost per order ($)"],
           [[n, str(o), f"{float(p):.1f}", f"{float(c):.2f}"] for n, o, p, c in _WH],
           [("The warehouse that shipped the most orders also shipped the greatest number of late orders",
             max(_WH, key=lambda r: r[1])[0] == max(_late, key=_late.__getitem__)),
            ("More than 6.5 percent of all orders shipped by the seven warehouses were shipped late",
             sum(_late.values()) / sum(r[1] for r in _WH) > Fr(65, 1000)),
            ("The warehouse with the highest cost per order had the lowest total shipping cost of the seven",
             max(_WH, key=lambda r: r[3])[0] == min(_cost, key=_cost.__getitem__))]))

_PR = [("Alto", 4200, 35, 8), ("Brisa", 2600, 60, 3), ("Corsa", 6500, 22, 5), ("Delta", 1900, 85, 2),
       ("Ember", 3300, 48, 10)]
_rev = {n: u * p for n, u, p, _r in _PR}
_ret = {n: Fr(u * r, 100) for n, u, _p, r in _PR}
_net = {n: _rev[n] - _ret[n] * p for n, _u, p, _r in _PR}
TA.append((6, "The table shows last year's unit sales, the price per unit, and the percentage of units sold that "
           "were later returned for five products made by a small appliance firm. Returned units were refunded "
           "in full.",
           ["Product", "Units sold", "Price per unit ($)", "Units returned (%)"],
           [[n, f"{u:,}", str(p), str(r)] for n, u, p, r in _PR],
           [("The product with the greatest sales revenue before refunds also had the greatest number of units "
             "returned", max(_rev, key=_rev.__getitem__) == max(_ret, key=_ret.__getitem__)),
            ("After refunds, Ember brought in more revenue than Alto", _net["Ember"] > _net["Alto"]),
            ("More than 1,100 units in total were returned across the five products", sum(_ret.values()) > 1100)]))

_DEP = [("Operations", 140, 60, 15), ("Sales", 80, 45, 30), ("Finance", 40, 75, 10), ("IT", 60, 55, 20),
        ("HR", 25, 80, 8), ("Legal", 30, 70, 10)]
_leave = {n: Fr(s * lv, 100) for n, s, _sat, lv in _DEP}
TA.append((6, "A staff survey at a firm asked every employee two questions. The table shows the number of staff in "
           "each department, the percentage who said they were satisfied, and the percentage who said they "
           "intended to leave within a year.",
           ["Department", "Staff", "Satisfied (%)", "Intend to leave (%)"],
           [[n, str(s), str(a), str(lv)] for n, s, a, lv in _DEP],
           [("More than 60 percent of the firm's staff in these six departments said they were satisfied",
             sum(Fr(s * a, 100) for _n, s, a, _l in _DEP) / sum(r[1] for r in _DEP) > Fr(60, 100)),
            ("The department with the highest percentage of staff intending to leave also has the largest number "
             "of staff intending to leave", max(_DEP, key=lambda r: r[3])[0] == max(_leave, key=_leave.__getitem__)),
            ("In every department, the percentage satisfied is at least three times the percentage intending to "
             "leave", all(a >= 3 * lv for _n, _s, a, lv in _DEP))]))

_SC = [("Ashby", 820, 902), ("Brent", 450, 513), ("Carden", 1240, 1327), ("Dorr", 375, 435),
       ("Easton", 610, 683), ("Fulton", 980, 931)]
TA.append((6, "The table shows enrolment at six secondary schools in a district in 2023 and in 2025.",
           ["School", "Enrolment 2023", "Enrolment 2025"],
           [[n, f"{a:,}", f"{b:,}"] for n, a, b in _SC],
           [("The school with the greatest percentage increase in enrolment from 2023 to 2025 also had the "
             "greatest numerical increase",
             max(_SC, key=lambda r: Fr(r[2], r[1]))[0] == max(_SC, key=lambda r: r[2] - r[1])[0]),
            ("Total enrolment at the six schools rose by more than 7 percent from 2023 to 2025",
             Fr(sum(r[2] for r in _SC), sum(r[1] for r in _SC)) > Fr(107, 100)),
            ("The median enrolment in 2025 was more than 70 students higher than the median enrolment in 2023",
             _median([r[2] for r in _SC]) - _median([r[1] for r in _SC]) > 70)]))

_FD = [("P", 20, -10, 5), ("Q", 8, 8, 8), ("R", 30, -20, 10), ("S", -15, 25, 12), ("T", 40, -30, 15)]
_cum = {n: (1 + Fr(a, 100)) * (1 + Fr(b, 100)) * (1 + Fr(c, 100)) for n, a, b, c in _FD}
TA.append((7, "The table shows the annual percentage return of five investment funds in each of three years. "
           "Each year's return is applied to the fund's value at the start of that year.",
           ["Fund", "2023 return (%)", "2024 return (%)", "2025 return (%)"],
           [[n, f"{a:+d}", f"{b:+d}", f"{c:+d}"] for n, a, b, c in _FD],
           [("The fund with the highest average (arithmetic mean) annual return over the three years also had the "
             "highest total return over the three years",
             max(_FD, key=lambda r: sum(r[1:]))[0] == max(_cum, key=_cum.__getitem__)),
            ("$10,000 invested in Fund R at the start of 2023 was worth more than $11,500 at the end of 2025",
             10000 * _cum["R"] > 11500),
            ("Fund S's total return over the three years was more than 18 percent", _cum["S"] > Fr(118, 100))]))

_RT = [("Arnhal-Belcastro", 14, 180, 153), ("Arnhal-Cordova Bay", 21, 150, 117), ("Belcastro-Dunmere", 7, 220, 198),
       ("Cordova Bay-Esk", 28, 120, 84), ("Dunmere-Fallow", 10, 200, 164)]
_pax = {n: f * p for n, f, _s, p in _RT}
_lf = {n: Fr(p, s) for n, _f, s, p in _RT}
_empty = {n: f * (s - p) for n, f, s, p in _RT}
TA.append((6, "The table shows, for five routes flown by a regional airline in a typical week, the number of "
           "flights, the number of seats on each flight, and the average number of passengers per flight. The load "
           "factor of a route is its passengers divided by its seats.",
           ["Route", "Flights per week", "Seats per flight", "Average passengers per flight"],
           [[n, str(f), str(s), str(p)] for n, f, s, p in _RT],
           [("The route that carries the most passengers per week has the lowest load factor of the five routes",
             max(_pax, key=_pax.__getitem__) == min(_lf, key=_lf.__getitem__)),
            ("Across all five routes together, more than 80 percent of the seats are filled",
             Fr(sum(_pax.values()), sum(f * s for _n, f, s, _p in _RT)) > Fr(80, 100)),
            ("Each week, more seats fly empty on the Cordova Bay-Esk route than on the Arnhal-Belcastro and "
             "Belcastro-Dunmere routes combined",
             _empty["Cordova Bay-Esk"] > _empty["Arnhal-Belcastro"] + _empty["Belcastro-Dunmere"])]))

_CR = [("Wheat", 120, Fr("7.5"), 210), ("Barley", 80, Fr("6.0"), 190), ("Canola", 45, Fr("3.2"), 520),
       ("Oats", 30, Fr("4.5"), 230), ("Beans", 25, Fr("3.8"), 480)]
_crev = {n: a * y * p for n, a, y, p in _CR}
_per_ha = {n: y * p for n, _a, y, p in _CR}
TA.append((6, "The table shows the area planted, the yield and the selling price for each crop grown on a farm "
           "last season. All of the harvest was sold.",
           ["Crop", "Area (hectares)", "Yield (tonnes per hectare)", "Price ($ per tonne)"],
           [[n, str(a), f"{float(y):.1f}", str(p)] for n, a, y, p in _CR],
           [("Canola earned more revenue per hectare than any other crop", max(_per_ha, key=_per_ha.__getitem__) == "Canola"),
            ("Wheat accounted for more than half of the farm's crop revenue", _crev["Wheat"] * 2 > sum(_crev.values())),
            ("Had the barley area been planted with canola instead, at canola's yield and price, the farm's crop "
             "revenue would have been more than $40,000 higher",
             80 * (_per_ha["Canola"] - _per_ha["Barley"]) > 40000)]))

_RP = [("Ito", [42, 48, 51, 60]), ("Joshi", [55, 50, 58, 62]), ("Kerr", [38, 44, 47, 45]),
       ("Lund", [60, 58, 55, 70]), ("Moss", [35, 40, 46, 52]), ("Ng", [50, 52, 49, 61])]
TA.append((5, "The table shows the sales, in thousands of dollars, made by each of six sales representatives in "
           "each quarter of last year.",
           ["Representative", "Q1", "Q2", "Q3", "Q4"],
           [[n, *map(str, v)] for n, v in _RP],
           [("Exactly two representatives had higher sales in each quarter than in the quarter before",
             sum(all(a < b for a, b in itertools.pairwise(v)) for _n, v in _RP) == 2),
            ("The representative with the highest total sales for the year also had the highest Q4 sales",
             max(_RP, key=lambda r: sum(r[1]))[0] == max(_RP, key=lambda r: r[1][3])[0]),
            ("Moss's Q4 sales were more than 50 percent higher than his Q1 sales",
             Fr(_RP[4][1][3], _RP[4][1][0]) > Fr(3, 2))]))


# ====================================================================== graphics interpretation
_COL = ["#4a6fa5", "#d08c3a"]
_W, _H, _L, _B, _T = 480, 300, 56, 44, 44


def _scale(top: float) -> tuple[float, float]:
    step = next(s for s in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000) if top / s <= 8)
    return step, math.ceil(top / step) * step


def _frame(title: str, unit: str, vmax: float, step: float, x0: float, x1: float) -> list[str]:
    plot_h = _H - _B - _T
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_W} {_H}" role="img" font-family="sans-serif" font-size="12">',
           f'<text x="{_W / 2:.0f}" y="20" text-anchor="middle" font-size="14">{title}</text>']
    v = 0.0
    while v <= vmax + 1e-9:
        y = _T + plot_h - plot_h * v / vmax
        out.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="#bbb" stroke-width="0.5"/>')
        out.append(f'<text x="{x0 - 6}" y="{y + 4:.1f}" text-anchor="end">{v:g}</text>')
        v += step
    out.append(f'<text x="14" y="{_T + plot_h / 2:.0f}" transform="rotate(-90 14 {_T + plot_h / 2:.0f})" text-anchor="middle">{unit}</text>')
    return out


def _legend(names: list[str]) -> list[str]:
    out = []
    for k, n in enumerate(names):
        x = _L + 10 + k * 130
        out.append(f'<rect x="{x}" y="28" width="10" height="10" fill="{_COL[k]}"/>')
        out.append(f'<text x="{x + 14}" y="37">{n}</text>')
    return out


def bars(title: str, cats: list[str], series: list[tuple[str, list[Any]]], unit: str) -> str:
    """Bar chart (one or two series) with every bar's value printed above it."""
    step, vmax = _scale(max(float(v) for _n, vs in series for v in vs))
    plot_h = _H - _B - _T
    parts = _frame(title, unit, vmax, step, _L, _W - 20)
    if len(series) > 1:
        parts += _legend([n for n, _v in series])
    gw = (_W - _L - 20) / len(cats)
    bw = gw * 0.7 / len(series)
    for i, c in enumerate(cats):
        for k, (_n, vs) in enumerate(series):
            v = float(vs[i])
            x = _L + i * gw + gw * 0.15 + k * bw
            bh = plot_h * v / vmax
            parts.append(f'<rect x="{x:.1f}" y="{_T + plot_h - bh:.1f}" width="{bw:.1f}" height="{bh:.1f}" fill="{_COL[k]}"/>')
            parts.append(f'<text x="{x + bw / 2:.1f}" y="{_T + plot_h - bh - 3:.1f}" text-anchor="middle" font-size="10">{vs[i]}</text>')
        parts.append(f'<text x="{_L + i * gw + gw / 2:.1f}" y="{_H - _B + 16}" text-anchor="middle">{c}</text>')
    parts.append(f'<line x1="{_L}" y1="{_T + plot_h}" x2="{_W - 20}" y2="{_T + plot_h}" stroke="#333"/></svg>')
    return "".join(parts)


def lines(title: str, xs: list[str], series: list[tuple[str, list[Any]]], unit: str, lo: float = 0) -> str:
    """Line graph (one or two series) with each point's value printed beside it. `lo` is the
    value at the bottom of the axis."""
    step, top = _scale(max(float(v) for _n, vs in series for v in vs) - lo)
    plot_h, plot_w = _H - _B - _T, _W - _L - 30
    parts = _frame(title, unit, top, step, _L, _L + plot_w)
    # relabel the axis ticks from lo upwards
    fixed, v = [], 0.0
    for p in parts:
        if 'text-anchor="end"' in p:
            p = p.rsplit(">", 2)[0] + f">{v + lo:g}</text>"
            v += step
        fixed.append(p)
    parts = fixed
    if len(series) > 1:
        parts += _legend([n for n, _v in series])
    for k, (_n, vs) in enumerate(series):
        pts = []
        for i, val in enumerate(vs):
            px = _L + plot_w * i / (len(xs) - 1)
            py = _T + plot_h - plot_h * (float(val) - lo) / top
            pts.append(f"{px:.1f},{py:.1f}")
            parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3" fill="{_COL[k]}"/>')
            dy = -7 if k == 0 else 15
            parts.append(f'<text x="{px:.1f}" y="{py + dy:.1f}" text-anchor="middle" font-size="10" fill="{_COL[k]}">{val}</text>')
        parts.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{_COL[k]}" stroke-width="2"/>')
    for i, x in enumerate(xs):
        parts.append(f'<text x="{_L + plot_w * i / (len(xs) - 1):.1f}" y="{_H - _B + 16}" text-anchor="middle">{x}</text>')
    parts.append("</svg>")
    return "".join(parts)


def scatter(title: str, pts: list[tuple[Any, Any]], xlab: str, ylab: str) -> str:
    xs, ys = [float(p[0]) for p in pts], [float(p[1]) for p in pts]
    step, vmax = _scale(max(ys))
    plot_h, plot_w = _H - _B - _T, _W - _L - 30
    x_lo, x_hi = math.floor(min(xs)) - 0.5, math.ceil(max(xs)) + 0.5
    parts = _frame(title, ylab, vmax, step, _L, _L + plot_w)
    for x, y, (a, b) in zip(xs, ys, pts, strict=True):
        px = _L + plot_w * (x - x_lo) / (x_hi - x_lo)
        py = _T + plot_h - plot_h * y / vmax
        parts.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4" fill="{_COL[0]}"/>')
        parts.append(f'<text x="{px:.1f}" y="{py - 8:.1f}" text-anchor="middle" font-size="10">({a}, {b})</text>')
    t = x_lo
    while t <= x_hi + 1e-9:
        px = _L + plot_w * (t - x_lo) / (x_hi - x_lo)
        parts.append(f'<text x="{px:.1f}" y="{_H - _B + 16}" text-anchor="middle">{t:g}</text>')
        t += 1
    parts.append(f'<text x="{_L + plot_w / 2:.0f}" y="{_H - 6}" text-anchor="middle">{xlab}</text></svg>')
    return "".join(parts)


def _choose(opts: list[str], tests: list[bool]) -> str:
    """The one option whose test is true (exactly one must be)."""
    assert len(opts) == len(tests) and sum(tests) == 1, (opts, tests)
    return opts[tests.index(True)]


def _band(v: Fr, edges: list[Fr], labels: list[str]) -> str:
    """labels[i] covers edges[i-1] <= v < edges[i]; values on an edge are refused."""
    assert v not in edges, v
    return labels[sum(v > e for e in edges)]


def _closest(v: Fr, opts: list[tuple[str, Fr]]) -> str:
    gaps = sorted((abs(v - x), s) for s, x in opts)
    assert gaps[0][0] < gaps[1][0], v
    return gaps[0][1]


# (diff, intro, stem, svg, alt text, [(options, correct option)], explanation)
GI: list[tuple[int, str, str, str, str, list[tuple[list[str], str]], str]] = []

_REG = ["North", "South", "East", "West", "Central"]
_S24, _S25 = [48, 30, 62, 20, 40], [54, 36, 65, 26, 38]
_g = [Fr(b, a) for a, b in zip(_S24, _S25, strict=True)]
_tot = Fr(sum(_S25), sum(_S24)) - 1
GI.append((6, "The graph shows a retailer's sales, in millions of dollars, in each of five regions in 2024 and 2025.",
           "The region with the greatest percentage increase in sales from 2024 to 2025 was (i)______. The "
           "retailer's total sales across the five regions rose by (ii)______.",
           bars("Sales by region ($ millions)", _REG, [("2024", _S24), ("2025", _S25)], "Sales ($ millions)"),
           "Grouped bar graph of sales in $ millions, 2024 then 2025: " +
           ", ".join(f"{r} {a} and {b}" for r, a, b in zip(_REG, _S24, _S25, strict=True)) + ".",
           [(_REG, _REG[_g.index(max(_g))]),
            (["less than 5%", "between 5% and 8%", "between 8% and 11%", "more than 11%"],
             _band(_tot, [Fr(5, 100), Fr(8, 100), Fr(11, 100)],
                   ["less than 5%", "between 5% and 8%", "between 8% and 11%", "more than 11%"]))],
           "North, South and West each rose by $6 million, but West rose from the smallest base: 6/20 = 30%. "
           "Totals went from 200 to 219, a rise of 9.5%."))

_MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
_FA, _FB = [140, 146, 151, 149, 158, 162], [155, 153, 150, 152, 156, 157]
_first = next(m for m, a, b in zip(_MON, _FA, _FB, strict=True) if a > b)
_ratio = (Fr(_FA[-1], _FA[0]) - 1) / (Fr(_FB[-1], _FB[0]) - 1)
_R_OPTS = ["less than 5 times", "between 5 and 10 times", "more than 10 times"]
GI.append((6, "The graph shows the average monthly retail price, in cents per litre, of two fuels, A and B, over six "
           "months.",
           "The first month in which fuel A cost more than fuel B was (i)______. From January to June, the "
           "percentage increase in the price of fuel A was (ii)______ the percentage increase in the price of fuel B.",
           lines("Average price (cents per litre)", _MON, [("Fuel A", _FA), ("Fuel B", _FB)], "Cents per litre", lo=130),
           "Line graph of monthly prices. Fuel A: " + ", ".join(f"{m} {v}" for m, v in zip(_MON, _FA, strict=True)) +
           ". Fuel B: " + ", ".join(f"{m} {v}" for m, v in zip(_MON, _FB, strict=True)) + ".",
           [(_MON[1:], _first), (_R_OPTS, _band(_ratio, [Fr(5), Fr(10)], _R_OPTS))],
           "A first exceeds B in March (151 against 150). A rose 22/140, about 15.7%; B rose 2/155, about 1.3%: "
           "roughly 12 times as much."))

_FIRMS, _SH = ["Vexa", "Ombril", "Taluk", "Brisk", "Others"], [28, 22, 18, 12, 20]
_UNITS = 450_000
_U_OPTS = ["81,000", "90,000", "99,000", "118,800"]
_V26 = Fr(28, 100) / Fr(6, 5) * 100
_S_OPTS = [("20%", Fr(20)), ("22%", Fr(22)), ("23%", Fr(23)), ("25%", Fr(25)), ("28%", Fr(28))]
GI.append((6, "The graph shows each firm's percentage share of the units sold in a national market for electric "
           "bicycles in 2025. In all, 450,000 units were sold in that market in 2025.",
           "Ombril sold (i)______ units in 2025. If the market's total unit sales grow by 20 percent in 2026 and "
           "Vexa sells the same number of units as in 2025, Vexa's 2026 share would be closest to (ii)______.",
           bars("Share of units sold, 2025 (%)", _FIRMS, [("Share", _SH)], "Share (%)"),
           "Bar graph of 2025 market shares: " + ", ".join(f"{f} {s}%" for f, s in zip(_FIRMS, _SH, strict=True)) + ".",
           [(_U_OPTS, f"{_UNITS * 22 // 100:,}"), ([s for s, _v in _S_OPTS], _closest(_V26, _S_OPTS))],
           "Ombril: 22% of 450,000 = 99,000. Vexa's units are unchanged while the market is 1.2 times as large, so "
           "its share becomes 28% / 1.2, about 23.3%."))

_PTS = [(Fr("2.0"), 520), (Fr("2.5"), 470), (Fr("3.0"), 450), (Fr("3.5"), 380), (Fr("4.0"), 360),
        (Fr("4.5"), 300), (Fr("5.0"), 290), (Fr("5.5"), 240)]
_rv = [p * u for p, u in _PTS]
_mx = sum(float(p) for p, _u in _PTS) / 8
_my = sum(u for _p, u in _PTS) / 8
_r = sum((float(p) - _mx) * (u - _my) for p, u in _PTS) / math.sqrt(
    sum((float(p) - _mx) ** 2 for p, _u in _PTS) * sum((u - _my) ** 2 for _p, u in _PTS))
_REL = ["strongly negative", "weakly negative", "close to zero", "positive"]
GI.append((6, "Each point on the graph shows the price, in dollars, that one of eight cafés charged for a pastry and "
           "the number of pastries the café sold last week.",
           "The number of cafés whose pastry revenue last week was more than $1,340 is (i)______. Across the eight "
           "cafés, the relationship between price and number sold is (ii)______.",
           scatter("Pastry price and weekly sales", [(f"{float(p):.2f}", u) for p, u in _PTS], "Price ($)", "Pastries sold"),
           "Scatter plot of price and pastries sold: " + "; ".join(f"${float(p):.2f}, {u}" for p, u in _PTS) + ".",
           [(["2", "3", "4", "5", "6"], str(sum(v > 1340 for v in _rv))),
            (_REL, _choose(_REL, [_r < -0.8, -0.8 <= _r < -0.2, -0.2 <= _r <= 0.2, _r > 0.2]))],
           "Revenues are " + ", ".join(f"${float(v):,.0f}" for v in _rv) + "; four exceed $1,340 ($1,350, $1,440, "
           "$1,350 and $1,450). The points fall almost on a straight downward line, so the relationship is "
           "strongly negative even though revenue itself barely changes."))

_YRS = ["2018", "2019", "2020", "2021", "2022", "2023", "2024"]
_IDX = [100, 108, 104, 117, 130, 126, 135]
_rise = (Fr(_IDX[6], _IDX[3]) - 1) * 100
_drops = {f"{_YRS[i]} to {_YRS[i + 1]}": Fr(_IDX[i + 1], _IDX[i]) for i in range(6) if _IDX[i + 1] < _IDX[i]}
_D_OPTS = ["2019 to 2020", "2022 to 2023", "the two declines were equal in percentage terms"]
GI.append((6, "The graph shows a regional house-price index from 2018 to 2024 (2018 = 100).",
           "From 2021 to 2024 house prices rose by closest to (i)______ percent. The larger one-year percentage "
           "decline shown on the graph was from (ii)______.",
           lines("House-price index (2018 = 100)", _YRS, [("Index", _IDX)], "Index", lo=90),
           "Line graph of the index: " + ", ".join(f"{y} {v}" for y, v in zip(_YRS, _IDX, strict=True)) + ".",
           [(["12", "15", "18", "35"], _closest(_rise, [("12", Fr(12)), ("15", Fr(15)), ("18", Fr(18)), ("35", Fr(35))])),
            (_D_OPTS, _choose(_D_OPTS, [min(_drops.values()) == _drops["2019 to 2020"] and len(set(_drops.values())) > 1,
                                        min(_drops.values()) == _drops["2022 to 2023"] and len(set(_drops.values())) > 1,
                                        len(set(_drops.values())) == 1]))],
           "135/117 is about 1.154, a rise of about 15% (the 18-point rise is not 18%). Both declines are 4 points, "
           "but 4/108 (3.7%) is larger than 4/130 (3.1%)."))

_BANDS = ["0-9", "10-19", "20-29", "30-39", "40-49", "50-59"]
_CNT = [12, 28, 35, 22, 15, 8]
_n = sum(_CNT)
_cum_c = list(itertools.accumulate(_CNT))
_med_band = _BANDS[next(i for i, c in enumerate(_cum_c) if c >= _n // 2 + 1)]
assert _cum_c[_BANDS.index(_med_band)] >= _n // 2 + 1 and (_BANDS.index(_med_band) == 0 or _cum_c[_BANDS.index(_med_band) - 1] < _n // 2)
_P_OPTS = ["less than 15%", "between 15% and 20%", "between 20% and 25%", "more than 25%"]
GI.append((5, "The graph shows how many of a firm's employees have a one-way commute in each range of minutes.",
           "The median commute falls in the (i)______ minute range. Employees whose commute is 40 minutes or more "
           "make up (ii)______ of the firm's employees.",
           bars("Employees by one-way commute time", [f"{b} min" for b in _BANDS], [("Employees", _CNT)], "Employees"),
           "Bar graph of employees by commute: " + ", ".join(f"{b} minutes {c}" for b, c in zip(_BANDS, _CNT, strict=True)) + ".",
           [(_BANDS[:5], _med_band),
            (_P_OPTS, _band(Fr(_CNT[4] + _CNT[5], _n), [Fr(15, 100), Fr(20, 100), Fr(25, 100)], _P_OPTS))],
           "There are 120 employees, so the median lies between the 60th and 61st. The running totals are 12, 40, "
           "75, so both are in 20-29. 15 + 8 = 23 of 120 is about 19.2%."))

_CUM = [12, 30, 41, 65, 80, 102]
_monthly = [_CUM[0]] + [b - a for a, b in itertools.pairwise(_CUM)]
_q_ratio = Fr(_CUM[5] - _CUM[2], _CUM[2])
_QR = [("1.2 times", Fr(6, 5)), ("1.5 times", Fr(3, 2)), ("2 times", Fr(2)), ("2.5 times", Fr(5, 2))]
GI.append((6, "The graph shows the cumulative number of units of a new phone sold, in thousands, from its launch "
           "at the start of January to the end of each month.",
           "The single month with the highest sales was (i)______. Sales in April to June were closest to "
           "(ii)______ sales in January to March.",
           lines("Cumulative units sold (thousands)", _MON, [("Cumulative", _CUM)], "Units (thousands)"),
           "Line graph of cumulative sales in thousands: " + ", ".join(f"{m} {v}" for m, v in zip(_MON, _CUM, strict=True)) + ".",
           [(_MON, _MON[_monthly.index(max(_monthly))]), ([s for s, _v in _QR], _closest(_q_ratio, _QR))],
           "Monthly sales are the differences: " + ", ".join(map(str, _monthly)) + ", so April (24) is highest, not "
           "June. April to June: 102 - 41 = 61 against 41, about 1.5 times (2.5 times is the June total over March's)."))

_QS = ["Q1", "Q2", "Q3", "Q4"]
_REVQ, _COSTQ = [400, 480, 360, 520], [340, 400, 288, 450]
_mg = [Fr(r - c, r) for r, c in zip(_REVQ, _COSTQ, strict=True)]
_ymg = Fr(sum(_REVQ) - sum(_COSTQ), sum(_REVQ))
_M_OPTS = ["less than 15%", "between 15% and 16%", "between 16% and 17%", "more than 17%"]
GI.append((6, "The graph shows a small manufacturer's revenue and costs, in thousands of dollars, in each quarter of "
           "last year. Profit is revenue minus costs, and profit margin is profit as a percentage of revenue.",
           "The quarter with the highest profit margin was (i)______. For the year as a whole, the profit margin "
           "was (ii)______.",
           bars("Revenue and costs by quarter ($ thousands)", _QS, [("Revenue", _REVQ), ("Costs", _COSTQ)], "$ thousands"),
           "Grouped bar graph, revenue then costs in $ thousands: " +
           ", ".join(f"{q} {r} and {c}" for q, r, c in zip(_QS, _REVQ, _COSTQ, strict=True)) + ".",
           [(_QS, _QS[_mg.index(max(_mg))]),
            (_M_OPTS, _band(_ymg, [Fr(15, 100), Fr(16, 100), Fr(17, 100)], _M_OPTS))],
           "Profits are 60, 80, 72 and 70, so Q2 has the largest profit, but margins are 15%, 16.7%, 20% and 13.5%: "
           "Q3 is highest. For the year, 282/1,760 is about 16.0%."))


# ====================================================================== two-part analysis
# Quantitative and logic items: (diff, stem, columns, options in display order, test(col, option)
# or pair test, explanation). The key is the one pair of options that passes.
TPQ: list[tuple[int, str, list[str], list[str], Callable[[str, str], bool], str]] = []

TPQ.append((6, "Select a value for m and a value for n such that m and n are positive integers, m/n = 0.375, and the "
            "least common multiple of m and n is 96. Make only one selection in each column.",
            ["m", "n"], ["3", "8", "12", "24", "32", "48"],
            lambda u, v: Fr(int(u), int(v)) == Fr(3, 8) and math.lcm(int(u), int(v)) == 96,
            "m/n = 3/8 means m = 3k and n = 8k, and lcm(3k, 8k) = 24k. So 24k = 96, k = 4, m = 12 and n = 32."))
TPQ.append((6, "Working together at their constant rates, pumps A and B fill a tank in 12 hours. On one occasion, A "
            "worked alone for 6 hours and then B worked alone for 16 hours, and the tank was then exactly full. "
            "Select the number of hours A would take to fill the tank alone and the number of hours B would take "
            "alone. Make only one selection in each column.",
            ["A alone (hours)", "B alone (hours)"], ["12", "18", "20", "24", "30", "36"],
            lambda u, v: Fr(1, int(u)) + Fr(1, int(v)) == Fr(1, 12) and Fr(6, int(u)) + Fr(16, int(v)) == 1,
            "With rates a and b: a + b = 1/12 and 6a + 16b = 1. Then 6(1/12 - b) + 16b = 1 gives 10b = 1/2, b = 1/20 "
            "and a = 1/30. A alone takes 30 hours and B alone 20."))
TPQ.append((6, "A roaster blends beans costing $12 per kilogram with beans costing $18 per kilogram to make 30 "
            "kilograms of a blend. She sells the blend for $20 per kilogram, which is 25 percent above its cost "
            "per kilogram. Select the number of kilograms of the $12 beans and the number of kilograms of the $18 "
            "beans in the blend. Make only one selection in each column.",
            ["$12 beans (kg)", "$18 beans (kg)"], ["10", "12", "15", "18", "20", "24"],
            lambda u, v: int(u) + int(v) == 30 and 12 * int(u) + 18 * int(v) == 30 * 16,
            "The cost is 20/1.25 = $16 per kilogram, so the blend costs 30 × 16 = $480. x + y = 30 and "
            "12x + 18y = 480 give 6y = 120, so y = 20 and x = 10."))


def _five_lists() -> list[tuple[int, ...]]:
    out = []
    for lst in itertools.combinations_with_replacement(range(1, 51), 5):
        if sum(lst) != 50 or lst[2] != 10:
            continue
        counts = {v: lst.count(v) for v in lst}
        top = max(counts.values())
        if counts.get(13, 0) == top and top > 1 and sum(c == top for c in counts.values()) == 1:
            out.append(lst)
    return out


_FL = _five_lists()
TPQ.append((6, "A list of five positive integers has an average (arithmetic mean) of 10, a median of 10, and a "
            "unique mode of 13. Select the least possible value of the smallest integer in the list and the "
            "greatest possible value of the second-smallest integer in the list. Make only one selection in each "
            "column.",
            ["Least possible smallest", "Greatest possible second-smallest"], ["5", "6", "7", "8", "9", "10"],
            lambda u, v: int(u) == min(t[0] for t in _FL) and int(v) == max(t[1] for t in _FL),
            "Only the two largest places are above the median, so 13 must fill both: the list is a, b, 10, 13, 13 "
            "with a + b = 14. A tie for the mode is not allowed, so a < b < 10, leaving 5, 9 or 6, 8. The smallest "
            "can be as low as 5 and the second-smallest as high as 9."))
_M24 = Fr(100)
_U24, _O24 = _M24 * Fr(40, 100), _M24 * Fr(60, 100)
_M25 = _M24 * Fr(120, 100)
_U25, _O25 = _M25 * Fr(30, 100), _M25 * Fr(70, 100)
_PCT = {"-20%": Fr(-20), "-12.5%": Fr(-25, 2), "-10%": Fr(-10), "10%": Fr(10), "40%": Fr(40), "50%": Fr(50)}
TPQ.append((6, "From 2024 to 2025 the membership of a rowing club rose by 20 percent. Over the same period, the share "
            "of members aged under 30 fell from 40 percent to 30 percent of the membership. Select the percentage "
            "change in the number of members aged under 30 and the percentage change in the number of members aged "
            "30 or over. Make only one selection in each column.",
            ["Under 30", "30 or over"], list(_PCT),
            lambda u, v: _PCT[u] == (_U25 / _U24 - 1) * 100 and _PCT[v] == (_O25 / _O24 - 1) * 100,
            "Take 100 members in 2024: 40 under 30 and 60 aged 30 or over. In 2025 there are 120 members: 36 under "
            "30 (a 10 percent fall) and 84 aged 30 or over (a 40 percent rise)."))
TPQ.append((6, "Select a value for x and a value for y such that x and y are positive integers, x^2 - y^2 = 45, and "
            "x - y > 3. Make only one selection in each column.",
            ["x", "y"], ["2", "6", "7", "9", "22", "23"],
            lambda u, v: int(u) ** 2 - int(v) ** 2 == 45 and int(u) - int(v) > 3,
            "(x - y)(x + y) = 45 with x - y the smaller factor: 1 × 45 gives (23, 22), 3 × 15 gives (9, 6) and "
            "5 × 9 gives (7, 2). Only 7 and 2 differ by more than 3."))

_SLOTS = list(itertools.permutations("FGHJKL"))


def _sched_ok(order: tuple[str, ...]) -> bool:
    s = {p: i + 1 for i, p in enumerate(order)}
    return (s["H"] == s["F"] + 1 and s["J"] < s["G"] and s["J"] < s["L"] and s["K"] in (2, 5)
            and s["G"] in (2, 4) and s["L"] != 3)


_SCHED = [o for o in _SLOTS if _sched_ok(o)]
assert len(_SCHED) > 1  # the order is not fully fixed, only the two slots asked about
TPQ.append((6, "Six analysts, F, G, H, J, K and L, will each give one presentation, one after another, in six slots "
            "numbered 1 to 6. H presents immediately after F. J presents earlier than both G and L. K presents in "
            "slot 2 or slot 5. G presents in slot 2 or slot 4. L does not present in slot 3.\n\nSelect the analyst "
            "who must present in slot 5 and the analyst who must present in slot 6. Make only one selection in each "
            "column.",
            ["Must be in slot 5", "Must be in slot 6"], list("FGHJKL"),
            lambda u, v: all(o[4] == u for o in _SCHED) and all(o[5] == v for o in _SCHED),
            "F and H need two adjacent slots, and J must come before G and L. If K took slot 2, G would be in 4 and "
            "J in 1, leaving 3, 5 and 6 for F, H and L with F-H adjacent and L not in 3: impossible. So K is in "
            "slot 5, F-H must take 1-2 or 2-3 or 3-4, and L, which cannot be in 3 and must follow J, ends up in "
            "slot 6 in every valid order (for example J G F H K L or F H J G K L)."))
_COMS = [set(c) for c in itertools.combinations("PQRSTU", 3)
         if not {"P", "Q"} <= set(c) and ("R" not in c or "S" in c) and (("T" in c) != ("U" in c))
         and ("P" in c or "R" in c)]
_NAMES = {"P": "Pell", "Q": "Quan", "R": "Reyes", "S": "Sato", "T": "Tull", "U": "Ueda"}
TPQ.append((6, "A committee of exactly three people will be chosen from six candidates: Pell, Quan, Reyes, Sato, "
            "Tull and Ueda. If Pell is chosen, Quan is not. Reyes is chosen only if Sato is chosen. Exactly one of "
            "Tull and Ueda is chosen. At least one of Pell and Reyes is chosen.\n\nSelect the candidate who must be "
            "on the committee and the candidate who cannot be on the committee. Make only one selection in each "
            "column.",
            ["Must be chosen", "Cannot be chosen"], list(_NAMES.values()),
            lambda u, v: all(k in c for c in _COMS for k, n in _NAMES.items() if n == u)
            and all(k not in c for c in _COMS for k, n in _NAMES.items() if n == v),
            "One seat goes to Tull or Ueda, so two seats remain for Pell, Quan, Reyes and Sato, and Pell or Reyes "
            "must take one. Pell with Quan is banned, and Reyes needs Sato, so the only possible pairs are Pell and "
            "Sato or Reyes and Sato. Sato is always chosen; Quan never is."))

# Argument items: (diff, stem, columns, options with the two keys first, (key col 1, key col 2), explanation)
TPV: list[tuple[int, str, list[str], list[str], tuple[int, int], str]] = [
    (6, "Hospital administrator: After Westbrook Hospital introduced a checklist that surgical teams complete before "
        "every operation, its rate of post-surgical infection fell by a third within a year. Other hospitals in "
        "the region should therefore adopt the checklist to cut their own infection rates.\n\nSelect the finding "
        "that would most strengthen the administrator's argument and the finding that would most weaken it. Make "
        "only one selection in each column.",
     ["Strengthens", "Weakens"],
     ["Infection rates at nearby hospitals without the checklist stayed level over the same year.",
      "That same year, Westbrook also installed new air filters in all of its operating rooms.",
      "Surgical teams at Westbrook said the checklist added about four minutes to each operation.",
      "Several hospitals in the region already have lower infection rates than Westbrook had.",
      "Westbrook's senior surgeons helped to design the checklist before it was introduced there."],
     (0, 1),
     "Flat rates elsewhere make a regional cause less likely and point to the checklist. New air filters "
     "offer another cause for the fall. Lower rates elsewhere do not show the checklist would fail to cut them "
     "further."),
    (6, "Over the past decade the number of licensed fishing boats in Corran Bay has fallen by 30 percent, yet the "
        "total weight of fish landed from the bay each year has risen.\n\nSelect the finding that would most help "
        "to explain this and the finding that would make it hardest to explain. Make only one selection in each "
        "column.",
     ["Helps explain", "Hardest to explain"],
     ["Most boats that left were small, and the boats that remain spend more days at sea.",
      "Surveys show that the stock of fish in Corran Bay has shrunk steadily over the same decade.",
      "Prices paid for fish landed in Corran Bay have risen faster than prices in general.",
      "Several other bays along the same stretch of coast have also lost many of their licensed boats.",
      "The fee for a fishing licence in Corran Bay was raised twice during the decade."],
     (0, 1),
     "Bigger, busier boats can land more fish with fewer hulls. A shrinking stock makes a larger catch from fewer "
     "boats even more surprising. Higher prices would explain higher revenue, not a heavier catch."),
    (5, "The city of Marrow plans to cut rush-hour congestion on its main bridge by charging a toll on the bridge "
        "during peak hours only.\n\nSelect the finding that most supports the plan's chance of success and the "
        "finding that most suggests the plan will fail. Make only one selection in each column.",
     ["Supports success", "Suggests failure"],
     ["Most peak-hour trips over the bridge are errands that could easily be made at other times.",
      "Most peak-hour drivers on the bridge are commuters whose employers pay their travel costs.",
      "The money raised by the toll would pay for resurfacing the bridge's road deck.",
      "Off-peak traffic on the bridge has grown slowly but steadily in each of the past ten years.",
      "A city nearby recently began charging a toll on a road tunnel at all hours."],
     (0, 1),
     "A toll shifts trips only if drivers can and will change their timing: flexible errands can move, but drivers "
     "who do not bear the cost have little reason to change. The other findings do not bear on whether peak traffic "
     "falls."),
    (7, "Every member of the Ridgeway orchestra who plays a string instrument also teaches at the city "
        "conservatory. No one who teaches at the conservatory may perform with a commercial ensemble. Some members "
        "of the Ridgeway orchestra perform with commercial ensembles.\n\nSelect the statement that must be true "
        "and the statement that cannot be true, given the information above. Make only one selection in each "
        "column.",
     ["Must be true", "Cannot be true"],
     ["Some members of the orchestra do not play a string instrument.",
      "A string player in the orchestra performs with a commercial ensemble.",
      "Some teachers at the conservatory are not members of the orchestra.",
      "No member of the orchestra teaches at the conservatory at all.",
      "Every wind player in the orchestra performs with a commercial ensemble."],
     (0, 1),
     "Members who perform commercially cannot teach, so they cannot be string players: some members are not string "
     "players. A string player must teach, so cannot perform commercially. 'No member teaches' is possible if the "
     "orchestra has no string players, so it is not ruled out."),
]


# ====================================================================== multi-source reasoning
def _usd(v: Fr) -> str:
    v = Fr(v)
    return f"${v.numerator:,}" if v.denominator == 1 else f"${float(v):,.2f}"


# ---- set H1: clinic staffing
_ARR_WD, _ARR_SAT, _ARR_SAT_NEW, _RATE, _PAY = 9, 14, 12, 4, 62


def _staff(arrivals: int) -> int:
    return -(-arrivals // _RATE)


_HOURS_NOW = _staff(_ARR_WD) * 10 * 5 + _staff(_ARR_SAT) * 10
_HOURS_NEW = _staff(_ARR_WD) * 10 * 5 + _staff(_ARR_SAT_NEW) * 12
_PAY_NOW = _HOURS_NOW * _PAY
_DELTA = (_HOURS_NEW - _HOURS_NOW) * _PAY
_FOURTH = min(r for r in range(1, 100) if _staff(r) >= 4)
assert (_PAY_NOW, _DELTA, _FOURTH) == (11780, -248, 13)

# ---- set H2: warehouse sites
_SITES = {"North": (40000, Fr("9.50"), 12), "South": (32000, Fr("11.00"), 4), "West": (48000, Fr("8.25"), 20)}
_KM, _TRIPS, _DAYS, _NEED = Fr("1.80"), 30, 250, 35000


def _site_total(area: int, rent: Fr, dist: int, trips: int = _TRIPS) -> Fr:
    return area * rent + trips * 2 * dist * _KM * _DAYS


_ELIG = {n: _site_total(*v) for n, v in _SITES.items() if v[0] >= _NEED}
_PICK = min(_ELIG, key=_ELIG.__getitem__)
_SOUTH_BIG = _site_total(35000, _SITES["South"][1], _SITES["South"][2])
_GAP10 = _site_total(*_SITES["West"][:3], trips=10) - _site_total(*_SITES["North"][:3], trips=10)
assert (_PICK, _ELIG[_PICK], _ELIG[_PICK] - _SOUTH_BIG, _GAP10) == ("North", 704000, 211000, 88000)

# ---- set H3: subscription campaigns
_EM_SUBS = Fr(40000) * Fr(6, 100) * Fr(15, 100) * Fr(20, 100)
_SO_SUBS = Fr(25000) * Fr(32, 1000) * Fr(25, 100)
_EM_COST, _SO_COST, _SUB_REV, _BUDGET = Fr(1800), Fr(25000) * Fr(8, 100), 96, 4000
_CPS = {"Email": _EM_COST / _EM_SUBS, "Social": _SO_COST / _SO_SUBS}
_BEST = min(_CPS, key=_CPS.__getitem__)
_EM_NET = _EM_SUBS * _SUB_REV - _EM_COST
_SCALED = {k: _BUDGET / v for k, v in _CPS.items()}
_EXTRA = max(_SCALED.values()) - min(_SCALED.values())
assert (_BEST, _CPS[_BEST], _EM_NET, _EXTRA) == ("Social", 10, 5112, 240)

# (set id, [(tab title, text)], [(diff, stem, key, four wrong options, computed key text, explanation)])
MSR: list[tuple[str, list[tuple[str, str]], list[tuple[int, str, str, list[str], str, str]]]] = [
    ("GM-MSR-H01",
     [("Demand", "A walk-in clinic is open 10 hours a day, Monday to Saturday. Patients arrive at an average of 9 per "
       "hour on weekdays (Monday to Friday) and 14 per hour on Saturdays."),
      ("Staffing", "Each nurse practitioner sees 4 patients per hour. In every hour the clinic must schedule enough "
       "practitioners to see all of that hour's expected arrivals, and a practitioner cannot be scheduled for part of "
       "an hour. Practitioners are paid $62 per hour."),
      ("Manager's proposal", "Open for 12 hours on Saturdays instead of 10. Because Saturday patients would spread out "
       "over the longer day, Saturday arrivals are expected to fall to 12 per hour. Weekday hours and demand would not "
       "change.")],
     [(6, "Under the current schedule, what is the clinic's total weekly pay for nurse practitioners?",
       "$11,780", ["$9,145", "$11,160", "$12,400", "$10,540"], _usd(Fr(_PAY_NOW)),
       "Weekdays need 3 practitioners an hour (9/4 rounds up to 3): 3 × 10 × 5 = 150 hours. Saturdays need 4 "
       "(14/4 rounds up): 40 hours. 190 hours × $62 = $11,780."),
      (6, "If the manager's proposal were adopted, how would the clinic's weekly pay for nurse practitioners change?",
       "It would fall by $248.", ["It would rise by $248.", "It would rise by $496.", "It would not change at all.",
                                  "It would fall by $124."],
       f"It would {'fall' if _DELTA < 0 else 'rise'} by {_usd(Fr(abs(_DELTA)))}.",
       "Saturdays would need 12/4 = 3 practitioners for 12 hours = 36 hours, against 4 × 10 = 40 now: 4 fewer hours, "
       "or $248 less. Assuming 4 per hour for 12 hours (48 hours) gives the trap answer of a $496 rise."),
      (5, "What is the smallest whole-number weekday arrival rate, in patients per hour, at which the clinic would "
          "need 4 practitioners in each weekday hour?",
       "13", ["10", "12", "16", "17"], str(_FOURTH),
       "Three practitioners see 12 patients an hour, so a fourth is needed once arrivals exceed 12: at 13 per hour.")]),
    ("GM-MSR-H02",
     [("Sites", "North: 40,000 square feet, rent $9.50 per square foot per year, 12 km from the firm's customer hub. "
       "South: 32,000 square feet, rent $11.00 per square foot per year, 4 km from the hub. West: 48,000 square feet, "
       "rent $8.25 per square foot per year, 20 km from the hub."),
      ("Transport", "The firm's trucks make 30 round trips between the warehouse and the hub each working day; a round "
       "trip covers twice the site's distance from the hub. Trucks cost $1.80 per km to run. There are 250 working "
       "days a year."),
      ("Decision rule", "The firm needs at least 35,000 square feet. Finance will choose the eligible site with the "
       "lowest annual total of rent plus truck running costs.")],
     [(6, "Which site will finance choose, and what is that site's annual total of rent plus running costs?",
       "North, $704,000", ["South, $460,000", "West, $936,000", "North, $380,000", "West, $396,000"],
       f"{_PICK}, {_usd(_ELIG[_PICK])}",
       "South is too small. North: rent 40,000 × 9.50 = $380,000; running 30 × 24 × 250 × 1.80 = $324,000; total "
       "$704,000. West: $396,000 + 30 × 40 × 250 × 1.80 = $540,000, total $936,000."),
      (6, "Suppose the South site could be enlarged to exactly 35,000 square feet at the same rent per square foot. By "
          "how much would South's annual total be lower than North's?",
       "$211,000", ["$244,000", "$216,000", "$187,000", "$5,000"], _usd(_ELIG["North"] - _SOUTH_BIG),
       "South's rent would be 35,000 × 11 = $385,000 and its running costs 30 × 8 × 250 × 1.80 = $108,000, a total "
       "of $493,000. 704,000 - 493,000 = $211,000."),
      (6, "If the trucks made only 10 round trips each working day, by how much would West's annual total exceed "
          "North's?",
       "$88,000", ["$16,000", "$72,000", "$232,000", "$104,000"], _usd(_GAP10),
       "Rents differ by 396,000 - 380,000 = $16,000. Running costs at 10 trips: North 10 × 24 × 250 × 1.80 = "
       "$108,000 and West 10 × 40 × 250 × 1.80 = $180,000, a gap of $72,000. In all, $88,000.")]),
    ("GM-MSR-H03",
     [("Campaign results", "Email: 40,000 emails sent; 6% were opened; 15% of opened emails led to a click; 20% of "
       "clicks led to a new subscription. Social: 25,000 ad views; 3.2% of views led to a click; 25% of clicks led to "
       "a new subscription."),
      ("Costs and revenue", "The email campaign cost $1,800 in total. The social campaign cost $0.08 per ad view. "
       "Each new subscription brings in $96 of revenue in its first year."),
      ("Analyst's note", "Next quarter's budget is $4,000, to be spent on one campaign only. Results are expected to "
       "scale in proportion to spending, with every rate unchanged.")],
     [(5, "Which campaign had the lower cost per new subscription, and what was that cost?",
       "Social, $10.00", ["Email, $25.00", "Email, $0.75", "Social, $2.50", "Social, $25.00"],
       f"{_BEST}, ${float(_CPS[_BEST]):.2f}",
       "Email: 40,000 × 0.06 × 0.15 × 0.20 = 72 subscriptions for $1,800, or $25 each. Social: 25,000 × 0.032 × "
       "0.25 = 200 subscriptions for 25,000 × 0.08 = $2,000, or $10 each."),
      (6, "What was the email campaign's first-year subscription revenue minus its cost?",
       "$5,112", ["$6,912", "$32,760", "$3,312", "$5,400"], _usd(_EM_NET),
       "72 subscriptions × $96 = $6,912, minus $1,800 = $5,112. Using the 360 clicks instead of the 72 subscriptions "
       "gives the trap $32,760."),
      (6, "If the analyst's note is followed and the budget goes to the campaign that yields more subscriptions, how "
          "many more new subscriptions would it produce than the other campaign would have produced with the same "
          "budget?",
       "240", ["128", "160", "200", "400"], str(_EXTRA),
       "At $10 each, $4,000 buys 400 social subscriptions; at $25 each, it buys 160 email subscriptions. The "
       "difference is 240.")]),
]


# ====================================================================== build
def _mark(item: dict[str, Any], how: str, check: str | None = None) -> None:
    item["validation_results"]["key_verified_by"] = how
    if check:
        item["validation_results"]["check"] = check


def build() -> Bank:
    bank = Bank("gmat", seed=2026_11_26, written_tag="Y", gen_tag="Z")
    rng = bank.rng
    for diff, stem, t1, t2, domain, q, f1, f2, key, expl in DS:
        cases = list(domain())
        computed = ds_key(cases, q, f1, f2)
        assert computed == key, (stem, computed, key)
        item = bank.written("GM-DI-01", diff, "data_sufficiency", f"{stem}\n\n(1) {t1}\n(2) {t2}", key, expl,
                            options=list(DS_OPTIONS), calculator_allowed=True)
        _mark(item, CHECKED, f"di_hard: ds_key over {len(cases):,} enumerated cases")
    for diff, intro, head, rows, statements in TA:
        st = list(statements)
        assert len(st) == 3 and all(isinstance(v, bool) for _t, v in st), intro
        rng.shuffle(st)
        key = "|".join("Y" if v else "N" for _t, v in st)
        expl = " ".join(f"{t}: {'Yes' if v else 'No'}." for t, v in st)
        item = bank.written("GM-DI-02", diff, "table_analysis",
                            f"{intro}\n\nFor each statement, select Yes if it is true based on the information in "
                            "the table. Otherwise select No.", key, expl,
                            table=[head, *rows], statements=[t for t, _v in st], statement_options=["Yes", "No"],
                            calculator_allowed=True)
        _mark(item, CHECKED, "di_hard: statements evaluated in code")
    for diff, intro, stem, svg, alt, blanks, expl in GI:
        out, letters = [], []
        for label, (opts, correct) in zip(("i", "ii"), blanks, strict=True):
            assert correct in opts and len(set(opts)) == len(opts), (stem, correct)
            letters.append(LETTERS[opts.index(correct)])
            out.append({"label": label, "options": opts, "correct": correct, "correct_letter": letters[-1]})
        item = bank.written("GM-DI-03", diff, "graphics_interpretation", f"{intro}\n\n{stem}", "|".join(letters),
                            expl, blanks=out, figure={"asset": "inline-svg", "svg": svg, "alt_text": alt},
                            calculator_allowed=True)
        _mark(item, CHECKED, "di_hard: drop-downs computed from the plotted data")
    for diff, stem, cols, opts, test, expl in TPQ:
        pairs = [(i, j) for i, u in enumerate(opts) for j, v in enumerate(opts) if test(u, v)]
        assert len(pairs) == 1 and len(set(opts)) == len(opts), (stem, pairs)
        i, j = pairs[0]
        item = bank.written("GM-DI-04", diff, "two_part_analysis", stem, f"{LETTERS[i]}|{LETTERS[j]}", expl,
                            options=lettered(opts), columns=cols, calculator_allowed=True)
        _mark(item, CHECKED, "di_hard: tried every pair of options")
    for diff, stem, cols, opts, (k1, k2), expl in TPV:
        a, b = opts[k1], opts[k2]
        shown = list(opts)
        rng.shuffle(shown)
        item = bank.written("GM-DI-04", diff, "two_part_analysis", stem,
                            f"{LETTERS[shown.index(a)]}|{LETTERS[shown.index(b)]}", expl,
                            options=lettered(shown), columns=cols, calculator_allowed=True)
        _mark(item, AUTHOR)
    for set_id, tabs, questions in MSR:
        stim = "\n\n".join(f"Tab {k + 1} ({title}): {text}" for k, (title, text) in enumerate(tabs))
        for diff, stem, key, wrong, computed, expl in questions:
            assert key == computed, (set_id, stem, key, computed)
            opts = [key, *wrong]
            assert len(set(opts)) == 5, stem
            rng.shuffle(opts)
            item = bank.written("GM-DI-05", diff, "multiple_choice", stem, LETTERS[opts.index(key)], expl,
                                options=lettered(opts), stimulus=stim, tabs=len(tabs), passage_id=set_id,
                                calculator_allowed=True)
            _mark(item, CHECKED, "di_hard: numeric answer recomputed from the tab data")
    return bank


__all__ = ["build"]

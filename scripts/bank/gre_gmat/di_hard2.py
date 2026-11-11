"""Second batch of hand-written hard GMAT Focus Data Insights drafts (difficulty 6-7).

DI mocks were limited by the number of hard items. Every item here is hand-written, and every
key that rests on arithmetic or logic is recomputed in this module at build time, as in
di_hard.py:

* Data Sufficiency (GM-DI-01): each item carries an explicit enumeration domain and the key
  comes from `common.ds_key`; `build()` asserts it equals the intended key, and checks that the
  key is unchanged over a second, larger domain where one is given.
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
from di_hard import _band, _choose, _closest, bars, lines, scatter

CHECKED = "computed in di_hard2.py; needs an independent blind solve and subject review"
AUTHOR = "author key; needs an independent blind solve and subject review"

# ====================================================================== data sufficiency
# (diff, stem, statement 1, statement 2, domain, larger domain or None, question, s1, s2, key, explanation)
Dom = Callable[[], Iterable[Any]]
DS: list[tuple[int, str, str, str, Dom, Dom | None, Callable[[Any], Any],
               Callable[[Any], bool], Callable[[Any], bool], str, str]] = []


def _ds(diff: int, stem: str, t1: str, t2: str, domain: Dom, big: Dom | None,
        q: Callable[[Any], Any], f1: Callable[[Any], bool], f2: Callable[[Any], bool],
        key: str, expl: str) -> None:
    DS.append((diff, stem, t1, t2, domain, big, q, f1, f2, key, expl))


def _ndiv(n: int) -> int:
    count = 0
    for d in range(1, math.isqrt(n) + 1):
        if n % d == 0:
            count += 1 if d * d == n else 2
    return count


def _is_prime(n: int) -> bool:
    return n > 1 and all(n % p for p in range(2, math.isqrt(n) + 1))


def _median(xs: Iterable[Any]) -> Fr:
    s = sorted(xs)
    m = len(s) // 2
    return Fr(s[m]) if len(s) % 2 else Fr(s[m - 1] + s[m], 2)


def _grid(lo: int, hi: int, den: int) -> list[Fr]:
    return [Fr(k, den) for k in range(lo * den, hi * den + 1)]


def _circle(r: int, qmax: int) -> list[tuple[Fr, Fr]]:
    """Rational points (a, b) with a, b > 0 and a^2 + b^2 = r^2, from t = p/q in (0, 1)."""
    out = set()
    for q in range(2, qmax + 1):
        for p in range(1, q):
            t = Fr(p, q)
            a, b = r * (1 - t * t) / (1 + t * t), 2 * r * t / (1 + t * t)
            out.add((a, b))
            out.add((b, a))
    return sorted(out)


def _v2(n: int) -> int:
    return (n & -n).bit_length() - 1


# ---- key A
_ds(6, "If n is a positive integer, is n the square of an integer?",
    "n has an odd number of positive divisors.", "n^2 has exactly 9 positive divisors.",
    lambda: range(1, 3001), lambda: range(1, 12001), lambda n: math.isqrt(n) ** 2 == n,
    lambda n: _ndiv(n) % 2 == 1, lambda n: _ndiv(n * n) == 9, "A",
    "Divisors pair off as d and n/d, and only a perfect square has a divisor paired with itself, so (1) answers "
    "Yes. For (2), a square with 9 divisors is p^8 or p^2 q^2, so n is p^4 (a square, such as 16) or pq (not a "
    "square, such as 6).")
_ds(6, "If k is a positive integer, is k divisible by 6?",
    "k^3 is divisible by 36.", "k^2 + 3k is divisible by 18.",
    lambda: range(1, 3001), lambda: range(1, 12001), lambda k: k % 6 == 0,
    lambda k: k**3 % 36 == 0, lambda k: (k * k + 3 * k) % 18 == 0, "A",
    "36 = 2^2 × 3^2. If k^3 contains a factor 2, k does, and likewise for 3, so (1) forces k to be a multiple of "
    "6. k^2 + 3k = k(k + 3) is always even and is divisible by 9 exactly when 3 divides k, so (2) allows k = 3 "
    "(No: 18 is divisible by 18) and k = 6 (Yes).")
_ds(6, "The average (arithmetic mean) of five different positive integers is 6. Is the largest of the five "
    "integers greater than 15?",
    "The median of the five integers is 8.", "The smallest of the five integers is 1.",
    lambda: [c for c in itertools.combinations(range(1, 31), 5) if sum(c) == 30], None,
    lambda c: c[4] > 15, lambda c: c[2] == 8, lambda c: c[0] == 1, "A",
    "The five integers sum to 30. With a median of 8, the two smallest are at least 1 and 2 and the fourth is at "
    "least 9, so the largest is at most 30 - 3 - 8 - 9 = 10: always No. Statement (2) allows 1, 2, 3, 4, 20 (Yes) "
    "and 1, 4, 7, 8, 10 (No).")
_ds(6, "A right triangle has a hypotenuse of length 10. What is the area of the triangle?",
    "The perimeter of the triangle is 24.", "The longer leg of the triangle is less than twice as long as the "
    "shorter leg.",
    lambda: _circle(10, 30), lambda: _circle(10, 60), lambda c: c[0] * c[1] / 2,
    lambda c: c[0] + c[1] == 14, lambda c: max(c) < 2 * min(c), "A",
    "From (1) the legs a and b satisfy a + b = 14 and a^2 + b^2 = 100, so 2ab = 196 - 100 = 96 and the area ab/2 "
    "is 24. There is no need to find the legs. Statement (2) allows legs 6 and 8 (area 24) and legs 7.2 and 9.6 "
    "(area 34.56), among many others.")
_ds(6, "If p is a prime number, is p + 2 also a prime number?",
    "When p is divided by 3, the remainder is 1.", "p + 1 is divisible by 4.",
    lambda: [p for p in range(2, 3000) if _is_prime(p)], lambda: [p for p in range(2, 12000) if _is_prime(p)],
    lambda p: _is_prime(p + 2), lambda p: p % 3 == 1, lambda p: (p + 1) % 4 == 0, "A",
    "Under (1), p + 2 leaves remainder 0 on division by 3 and is greater than 3 (the smallest such prime is 7), so "
    "p + 2 is never prime: always No. Statement (2) allows p = 3 (5 is prime) and p = 7 (9 is not).")
_ds(6, "Is |x - 3| > |x + 1|?",
    "x^2 < x", "x < 2",
    lambda: _grid(-8, 8, 8), lambda: _grid(-20, 20, 16), lambda x: abs(x - 3) > abs(x + 1),
    lambda x: x * x < x, lambda x: x < 2, "A",
    "|x - 3| > |x + 1| says x is closer to -1 than to 3, that is, x < 1. Statement (1) means 0 < x < 1, so the "
    "answer is always Yes. Statement (2) allows x = 0 (Yes) and x = 1.5 (No: 1.5 against 2.5).")
_ds(6, "S is a set of five consecutive even integers. What is the sum of the integers in S?",
    "The average (arithmetic mean) of the two smallest integers in S is 11.",
    "The product of the smallest and the largest integers in S is 180.",
    lambda: range(-100, 101, 2), lambda: range(-400, 401, 2), lambda a: 5 * a + 20,
    lambda a: a + 1 == 11, lambda a: a * (a + 8) == 180, "A",
    "With smallest member a, the set is a, a + 2, ..., a + 8 and the sum is 5a + 20. (1) gives a + 1 = 11, so "
    "a = 10 and the sum is 70. (2) gives a(a + 8) = 180, so a = 10 or a = -18: the sum is 70 or -70.")

# ---- key B
_ds(7, "The price of a jacket was raised by x percent, and the new price was then lowered by y percent, where x "
    "and y are positive integers less than 100. Is the final price greater than the original price?",
    "x > y", "100(x - y) > xy",
    lambda: [(x, y) for x in range(1, 100) for y in range(1, 100)], None,
    lambda c: (100 + c[0]) * (100 - c[1]) > 10000, lambda c: c[0] > c[1], lambda c: 100 * (c[0] - c[1]) > c[0] * c[1],
    "B",
    "The final price is (1 + x/100)(1 - y/100) times the original, which exceeds 1 exactly when x - y - xy/100 > 0, "
    "that is, 100(x - y) > xy. So (2) answers Yes. Statement (1) allows x = 10, y = 5 (1.10 × 0.95 = 1.045, Yes) "
    "and x = 50, y = 40 (1.5 × 0.6 = 0.9, No).")
_ds(6, "In an arithmetic sequence a1, a2, a3, ..., each term after the first is the previous term plus a constant "
    "d. Is a10 > 0?",
    "a1 > 0", "a4 + a16 > 0",
    lambda: [(a, d) for a in range(-30, 31) for d in range(-30, 31)],
    lambda: [(a, d) for a in range(-90, 91) for d in range(-90, 91)],
    lambda c: c[0] + 9 * c[1] > 0, lambda c: c[0] > 0, lambda c: 2 * c[0] + 18 * c[1] > 0, "B",
    "a4 + a16 = (a1 + 3d) + (a1 + 15d) = 2(a1 + 9d) = 2 × a10, so (2) says a10 > 0. Statement (1) allows a1 = 1, "
    "d = 1 (a10 = 10) and a1 = 1, d = -1 (a10 = -8).")
_ds(6, "In the xy-plane, line l has equation y = mx + b, where m and b are constants. Does l contain a point (x, y) "
    "with x < 0 and y < 0?",
    "m < 0", "l crosses the y-axis below the origin.",
    lambda: [(m, b) for m in _grid(-5, 5, 4) for b in _grid(-5, 5, 4)], None,
    lambda c: c[0] > 0 or c[1] < 0, lambda c: c[0] < 0, lambda c: c[1] < 0, "B",
    "For x < 0, a line with positive slope eventually goes below the x-axis, so it always reaches the third "
    "quadrant. A line with slope 0 or a negative slope takes values greater than b for x < 0, so it reaches the "
    "quadrant exactly when b < 0. Statement (2) says b < 0: Yes whatever m is. Statement (1) allows b = -2 (Yes) "
    "and b = 3 (No).")
_ds(6, "If n is a positive integer, is n(n + 1)(n + 2) divisible by 24?",
    "n is a multiple of 3.", "n is even.",
    lambda: range(1, 3001), lambda: range(1, 12001), lambda n: n * (n + 1) * (n + 2) % 24 == 0,
    lambda n: n % 3 == 0, lambda n: n % 2 == 0, "B",
    "Any three consecutive integers include a multiple of 3. If n is even, n and n + 2 are consecutive even "
    "numbers, one of them a multiple of 4, so the product has 2 × 4 = 8 as a factor: divisible by 24. Statement "
    "(1) allows n = 3 (3 × 4 × 5 = 60, No) and n = 6 (6 × 7 × 8 = 336, Yes).")
_ds(6, "Each of the 20 students in a class scored either 70 or 90 on a test. Was the average (arithmetic mean) "
    "score of the class greater than 82?",
    "More than half of the students scored 90.",
    "If 4 more students, each scoring 70, had also taken the test, the average score of all the students would "
    "have been greater than 80.",
    lambda: range(0, 21), None,
    lambda k: Fr(70 * k + 90 * (20 - k), 20) > 82, lambda k: k < 10, lambda k: Fr(70 * k + 90 * (20 - k) + 280, 24) > 80,
    "B",
    "If k students scored 70, the mean is 90 - k, which exceeds 82 exactly when k < 8. Statement (1) says k is at "
    "most 9, which allows k = 9 (No) and k = 0 (Yes). Statement (2) says (2,080 - 20k)/24 > 80, so 20k < 160 and "
    "k < 8: Yes.")
_ds(6, "Two trains set out at the same time from stations 300 kilometres apart and travel towards each other on "
    "parallel tracks, each at its own constant speed. How many hours after setting out do they pass each other?",
    "The faster train travels at 1.5 times the speed of the slower train.",
    "One hour after setting out, the trains had not yet passed each other and were 200 kilometres apart.",
    lambda: [(a, b) for a in range(1, 151) for b in range(1, 151)],
    lambda: [(a, b) for a in range(1, 401) for b in range(1, 401)],
    lambda c: Fr(300, c[0] + c[1]), lambda c: 2 * max(c) == 3 * min(c), lambda c: c[0] + c[1] == 100, "B",
    "They close the gap at the sum of their speeds, so the time is 300 ÷ (sum of speeds). Statement (2) says the "
    "gap shrank by 100 km in the first hour, so the sum is 100 km/h and they pass after 3 hours; the separate "
    "speeds are not needed. Statement (1) fixes only the ratio of the speeds.")
_ds(6, "A triangle has sides of lengths a, b and c. Does the triangle have a right angle?",
    "a = 5 and b = 12", "The area of the triangle is ab/2.",
    lambda: [(a, b, c) for a in range(1, 31) for b in range(1, 31) for c in range(1, 31)
             if a < b + c and b < a + c and c < a + b], None,
    lambda t: sorted(t)[0] ** 2 + sorted(t)[1] ** 2 == sorted(t)[2] ** 2,
    lambda t: t[0] == 5 and t[1] == 12,
    lambda t: (t[0] + t[1] + t[2]) * (-t[0] + t[1] + t[2]) * (t[0] - t[1] + t[2]) * (t[0] + t[1] - t[2])
    == 4 * t[0] ** 2 * t[1] ** 2, "B",
    "The area of a triangle is (1/2)ab × sin C, where C is the angle between sides a and b. An area of ab/2 means "
    "sin C = 1, so C is a right angle: Yes. Statement (1) allows c = 13 (a right triangle) and c = 10 (not).")

# ---- key C
_ds(6, "A class is made up of boys and girls. Is the average (arithmetic mean) test score of the whole class "
    "greater than 75?",
    "The boys' average score is 72 and the girls' average score is 80.",
    "There are more girls than boys in the class.",
    lambda: [(nb, ng, ab, ag) for nb in range(1, 31) for ng in range(1, 31)
             for ab in range(60, 92, 4) for ag in range(60, 92, 4)], None,
    lambda c: Fr(c[0] * c[2] + c[1] * c[3], c[0] + c[1]) > 75,
    lambda c: c[2] == 72 and c[3] == 80, lambda c: c[1] > c[0], "C",
    "The class average is a weighted average of 72 and 80. Under (1) alone it could be close to 72 (many boys) or "
    "close to 80 (many girls). With (2) the girls carry more than half the weight, so the average is more than "
    "72 + 4 = 76: Yes. Statement (2) alone says nothing about the scores.")
_ds(6, "A van-hire firm charges a fixed fee plus a constant amount for each kilometre driven. What would the "
    "charge be for 300 kilometres?",
    "The charge for 100 kilometres is $70.", "The charge for 500 kilometres is twice the charge for 200 "
    "kilometres.",
    lambda: [(f, r) for f in range(0, 151) for r in range(1, 151)], None,
    lambda c: c[0] + 3 * c[1], lambda c: c[0] + c[1] == 70, lambda c: c[0] + 5 * c[1] == 2 * (c[0] + 2 * c[1]), "C",
    "Write the fee as f dollars and the rate as r dollars per 100 km. (1) gives f + r = 70. (2) gives "
    "f + 5r = 2f + 4r, so f = r. Each alone leaves many pairs; together f = r = 35 and the charge is "
    "35 + 3 × 35 = $140.")
_ds(6, "If x and y are positive integers, what is the value of xy?",
    "The greatest common divisor of x and y is 6.", "The least common multiple of x and y is 36.",
    lambda: [(x, y) for x in range(1, 201) for y in range(1, 201)], None,
    lambda c: c[0] * c[1], lambda c: math.gcd(*c) == 6, lambda c: math.lcm(*c) == 36, "C",
    "For any two positive integers, xy = gcd × lcm, so together xy = 6 × 36 = 216 (the pair is 6 and 36, or 12 "
    "and 18). Alone, (1) allows 6 and 12 or 6 and 18; (2) allows 36 and 1 or 36 and 36.")
_ds(6, "If n is a positive integer, what is the remainder when n is divided by 15?",
    "When 2n is divided by 5, the remainder is 4.", "When n^2 + n is divided by 3, the remainder is 2.",
    lambda: range(1, 3001), lambda: range(1, 12001), lambda n: n % 15,
    lambda n: 2 * n % 5 == 4, lambda n: (n * n + n) % 3 == 2, "C",
    "(1): 2n leaves remainder 4 on division by 5 only when n leaves remainder 2. (2): n^2 + n leaves 0, 2 and 0 "
    "on division by 3 for n = 0, 1 and 2 (mod 3), so n leaves remainder 1. Each alone fixes only one of the two, "
    "but together n = 15k + 7, so the remainder is 7.")
_ds(7, "In the xy-plane, point P has coordinates (a, b). Is the distance from P to the origin less than 5?",
    "|a| + |b| < 7", "|a - b| < 1",
    lambda: [(a, b) for a in _grid(-8, 8, 4) for b in _grid(-8, 8, 4)],
    lambda: [(a, b) for a in _grid(-8, 8, 8) for b in _grid(-8, 8, 8)],
    lambda c: c[0] ** 2 + c[1] ** 2 < 25, lambda c: abs(c[0]) + abs(c[1]) < 7, lambda c: abs(c[0] - c[1]) < 1, "C",
    "The question is whether a^2 + b^2 < 25. (1) allows (6.5, 0), which is too far, and (0, 0). (2) allows (5, 5). "
    "Together, a and b have the same sign or are very close to 0, so |a + b| is at most |a| + |b| < 7, and "
    "a^2 + b^2 = ((a + b)^2 + (a - b)^2)/2 < (49 + 1)/2 = 25: Yes.")
_ds(6, "What is the perimeter of a certain rectangle?",
    "The area of the rectangle is 60.", "Each diagonal of the rectangle has length 13.",
    lambda: [(Fr(l2, 2), Fr(w2, 2)) for l2 in range(1, 121) for w2 in range(1, 121)] + _circle(13, 30),
    lambda: [(Fr(l2, 2), Fr(w2, 2)) for l2 in range(1, 241) for w2 in range(1, 241)] + _circle(13, 60),
    lambda c: 2 * (c[0] + c[1]), lambda c: c[0] * c[1] == 60, lambda c: c[0] ** 2 + c[1] ** 2 == 169, "C",
    "With sides l and w, (1) gives lw = 60 and (2) gives l^2 + w^2 = 169. Alone, (1) allows 6 by 10 (perimeter 32) "
    "and 5 by 12 (perimeter 34), and (2) allows 5 by 12 and 7.8 by 10.4 (perimeter 36.4). Together "
    "(l + w)^2 = 169 + 120 = 289, so l + w = 17 and the perimeter is 34.")
_ds(6, "N is a two-digit positive integer. What is the value of N?",
    "The number formed by reversing the digits of N is 27 greater than N.", "N is a prime number.",
    lambda: range(10, 100), None,
    lambda n: n, lambda n: (n % 10) * 10 + n // 10 == n + 27, _is_prime, "C",
    "Reversing digits a and b changes the number by 9(b - a), so (1) means the units digit is 3 more than the tens "
    "digit: 14, 25, 36, 47, 58 or 69. Of these only 47 is prime. Statement (2) alone allows many primes.")

# ---- key D
_ds(6, "If n is a positive integer, is n odd?",
    "(n + 1)(n + 3) is divisible by 8.", "n^2 + 2n + 3 is even.",
    lambda: range(1, 3001), lambda: range(1, 12001), lambda n: n % 2 == 1,
    lambda n: (n + 1) * (n + 3) % 8 == 0, lambda n: (n * n + 2 * n + 3) % 2 == 0, "D",
    "(1): if n is even, (n + 1)(n + 3) is odd and cannot be divisible by 8; if n is odd it is a product of two "
    "consecutive even numbers, one a multiple of 4, so it is divisible by 8. So (1) holds exactly when n is odd. "
    "(2): n^2 + 2n + 3 has the same parity as n^2 + 1, which is even exactly when n is odd. Each statement alone "
    "answers Yes.")
_ds(6, "A container holds 40 litres of a mixture of acid and water. What percent of the mixture is acid?",
    "If 10 litres of water were added, acid would make up 20 percent of the mixture.",
    "If 10 litres of the mixture were poured off and replaced with 10 litres of water, acid would make up 18.75 "
    "percent of the mixture.",
    lambda: _grid(0, 40, 4), lambda: _grid(0, 40, 16), lambda a: a / 40,
    lambda a: a / 50 == Fr(1, 5), lambda a: a * Fr(3, 4) / 40 == Fr(1875, 10000), "D",
    "(1): acid ÷ 50 = 0.2, so there are 10 litres of acid: 25 percent. (2): pouring off a quarter of the mixture "
    "leaves three quarters of the acid, so 0.75 × acid ÷ 40 = 0.1875 and acid = 10 litres again. Each alone gives "
    "25 percent.")
_ds(6, "An empty tank is filled by a pump that works at a constant rate. How many minutes does it take to fill "
    "the tank?",
    "After 12 minutes the tank is three-eighths full.",
    "Filling the tank from one-quarter full to three-quarters full takes 4 minutes less than filling it from empty "
    "to five-eighths full.",
    lambda: _grid(1, 200, 2), lambda: _grid(1, 600, 4), lambda t: t,
    lambda t: 12 / t == Fr(3, 8), lambda t: t / 2 == t * Fr(5, 8) - 4, "D",
    "If the tank takes T minutes, (1) gives 12 = 3T/8, so T = 32. (2) gives T/2 = 5T/8 - 4, so T/8 = 4 and again "
    "T = 32. Each alone is sufficient.")
_ds(6, "An investment earned interest at r percent per year, compounded annually, and nothing was added or taken "
    "out. What is the value of r?",
    "After 2 years the investment was worth 21 percent more than at the start.",
    "The interest earned in the third year was $1,210, and the interest earned in the second year was $1,100.",
    lambda: [(r, p) for r in range(1, 41) for p in range(1000, 20001, 500)], None,
    lambda c: c[0],
    lambda c: (100 + c[0]) ** 2 == 12100, lambda c: c[1] * (100 + c[0]) * c[0] == 1100 * 10000
    and c[1] * (100 + c[0]) ** 2 * c[0] == 1210 * 1000000, "D",
    "(1): (1 + r/100)^2 = 1.21, so r = 10; the starting amount is not needed. (2): each year's interest is "
    "(1 + r/100) times the previous year's, so 1 + r/100 = 1,210/1,100 = 1.1 and r = 10. Each alone is "
    "sufficient.")
_ds(6, "Ana is paid a fixed hourly wage for each of her first 40 hours of work in a week and 1.5 times that wage "
    "for each hour over 40. How many hours did she work last week?",
    "Her hourly wage is $24, and she was paid $1,140 for last week.",
    "Last week her pay for hours over 40 was $180, which was 3/16 of her pay for her first 40 hours.",
    lambda: [(w, h) for w in range(10, 41) for h in _grid(20, 70, 2)], None,
    lambda c: c[1],
    lambda c: c[0] == 24 and c[0] * min(c[1], 40) + Fr(3, 2) * c[0] * max(c[1] - 40, 0) == 1140,
    lambda c: Fr(3, 2) * c[0] * max(c[1] - 40, 0) == 180 and c[0] * min(c[1], 40) * 3 == 180 * 16, "D",
    "(1): 40 × 24 = $960 leaves $180 at $36 an hour, which is 5 extra hours: 45. (2): she worked overtime, so her "
    "first-40-hours pay was 180 × 16/3 = $960, a wage of $24; the $180 then buys 180/36 = 5 overtime hours: 45 "
    "again.")
_ds(6, "If x and y are nonzero numbers, what is the value of x/y?",
    "(x + y)/(x - y) = 5", "2x^2 = 3xy",
    lambda: [(x, y) for x in _grid(-6, 6, 4) for y in _grid(-6, 6, 4) if x and y], None,
    lambda c: c[0] / c[1],
    lambda c: c[0] != c[1] and (c[0] + c[1]) / (c[0] - c[1]) == 5, lambda c: 2 * c[0] ** 2 == 3 * c[0] * c[1], "D",
    "(1): x + y = 5x - 5y, so 4x = 6y and x/y = 3/2. (2): x is not zero, so dividing by x gives 2x = 3y and again "
    "x/y = 3/2. Each alone is sufficient.")
_ds(6, "If n is a positive integer, what is the units digit of 3^n?",
    "When n is divided by 8, the remainder is 5.", "When n is divided by 12, the remainder is 9.",
    lambda: range(1, 3001), lambda: range(1, 12001), lambda n: pow(3, n, 10),
    lambda n: n % 8 == 5, lambda n: n % 12 == 9, "D",
    "The units digits of 3^n repeat 3, 9, 7, 1 with period 4, so only the remainder of n on division by 4 matters. "
    "(1): n = 8k + 5 leaves remainder 1 on division by 4. (2): n = 12k + 9 also leaves remainder 1. Either way the "
    "units digit is 3.")

# ---- key E
_ds(6, "If k is an integer and 1 < k < 30, what is the value of k?",
    "k has exactly 4 positive divisors.", "k + 1 is a prime number.",
    lambda: range(2, 30), None,
    lambda k: k, lambda k: _ndiv(k) == 4, lambda k: _is_prime(k + 1), "E",
    "Numbers below 30 with exactly 4 divisors are 6, 8, 10, 14, 15, 21, 22, 26 and 27. Of these, 6, 10 and 22 are "
    "one less than a prime (7, 11, 23), so even together the statements leave three values.")
_ds(6, "From May to June, did the combined price of one shirt and one pair of trousers at a shop rise?",
    "From May to June the shirt's price rose by 10 percent and the trousers' price fell by 8 percent.",
    "In May the shirt cost less than the pair of trousers.",
    lambda: [(s, p, ds_, dp) for s in range(10, 101, 5) for p in range(10, 101, 5)
             for ds_ in (-10, -8, 0, 8, 10) for dp in (-10, -8, 0, 8, 10)], None,
    lambda c: c[0] * c[2] + c[1] * c[3] > 0, lambda c: c[2] == 10 and c[3] == -8, lambda c: c[0] < c[1], "E",
    "Under (1) the total rises exactly when 0.10s > 0.08p, that is, when the shirt cost more than 80 percent of "
    "the trousers' price. (2) says the shirt cost less than the trousers, which allows $90 against $100 (rise of "
    "$1) and $50 against $100 (fall of $3).")
_ds(6, "A triangle has sides of lengths 7, 10 and x, where x is an integer. What is the value of x?",
    "The triangle has an obtuse angle.", "x is a prime number.",
    lambda: range(4, 17), None,
    lambda x: x,
    lambda x: (x > 10 and x * x > 149) or (x <= 10 and 100 > 49 + x * x), _is_prime, "E",
    "x is from 4 to 16. If x is the longest side, the triangle is obtuse when x^2 > 49 + 100, so x = 13 to 16. If "
    "10 is the longest side, it is obtuse when 100 > 49 + x^2, so x = 4 to 7. The primes among these are 5, 7 and "
    "13, so even together the statements allow three values.")
_ds(7, "If x and y are positive integers, what is the value of x + y?",
    "x^2 - y^2 = 32", "x + y is a multiple of 4.",
    lambda: [(x, y) for x in range(1, 201) for y in range(1, 201)], None,
    lambda c: c[0] + c[1], lambda c: c[0] ** 2 - c[1] ** 2 == 32, lambda c: (c[0] + c[1]) % 4 == 0, "E",
    "(x - y)(x + y) = 32 with both factors of the same parity and x + y the larger: 2 × 16 gives x = 9, y = 7, and "
    "4 × 8 gives x = 6, y = 2. The sums 16 and 8 are both multiples of 4, so (2) does not choose between them.")
_ds(6, "If n is a positive integer, is n^2 divisible by 32?",
    "n is divisible by 4.", "n^3 is divisible by 64.",
    lambda: range(1, 3001), lambda: range(1, 12001), lambda n: n * n % 32 == 0,
    lambda n: n % 4 == 0, lambda n: n**3 % 64 == 0, "E",
    "If 2^v is the largest power of 2 dividing n, then n^2 is divisible by 32 = 2^5 exactly when 2v ≥ 5, that is, "
    "v ≥ 3. Statement (2) says 3v ≥ 6, so v ≥ 2, which is exactly what (1) says. Both allow n = 4 (16, No) and "
    "n = 8 (64, Yes).")
_ds(6, "A car drove from Pell to Quorn, keeping a constant speed on each part of the trip described below. What "
    "was its average speed for the whole trip?",
    "It drove the first 60 kilometres at 60 kilometres per hour.",
    "It took exactly 1 hour to drive the last 40 percent of the distance.",
    lambda: [(d, s1, m, t3) for d in range(100, 301, 10) for s1 in (30, 40, 50, 60, 75)
             for m in (30, 40, 50, 60, 75) for t3 in (Fr(1, 2), Fr(1), Fr(3, 2), Fr(2))], None,
    lambda c: c[0] / (Fr(60, c[1]) + Fr(c[0] * 3, 5 * c[2]) - Fr(60, c[2]) + c[3]),
    lambda c: c[1] == 60, lambda c: c[3] == 1, "E",
    "Together the statements give the time for the first 60 km and the last 40 percent, but neither the total "
    "distance nor the speed between those parts. A 100 km trip takes 1 + 1 = 2 hours (50 km/h), while a 200 km "
    "trip with the middle 60 km at 60 km/h takes 3 hours (about 66.7 km/h).")
_ds(6, "S is the list 3, 9, x, y, where x and y are integers. What is the median of S?",
    "x + y = 14", "x < 5",
    lambda: [(x, y) for x in range(-30, 31) for y in range(-30, 31)], None,
    lambda c: _median([3, 9, c[0], c[1]]), lambda c: c[0] + c[1] == 14, lambda c: c[0] < 5, "E",
    "The median is the mean of the two middle values. Together, x = 4 and y = 10 give 3, 4, 9, 10 (median 6.5), "
    "while x = 2 and y = 12 give 2, 3, 9, 12 (median 6). The trap is to assume the middle values must be 3 and 9 "
    "or x and y.")
_ds(6, "A firm has fewer than 200 employees. How many employees does it have?",
    "If 3 employees left, the rest could be split exactly into teams of 7.",
    "The firm has fewer than 50 employees, and if 2 more joined, they could all be split exactly into teams of 4.",
    lambda: range(1, 200), None,
    lambda n: n, lambda n: (n - 3) % 7 == 0 and n > 3, lambda n: n < 50 and (n + 2) % 4 == 0, "E",
    "(1): n leaves remainder 3 on division by 7. (2): n < 50 and n leaves remainder 2 on division by 4. Together "
    "n leaves remainder 10 on division by 28, so n = 10 or 38: two values.")


# ====================================================================== table analysis
# Each table: (diff, intro, header, rows, [(statement, value computed from rows)]).
TA: list[tuple[int, str, list[str], list[list[Any]], list[tuple[str, bool]]]] = []


def _top(d: dict[str, Any]) -> str:
    best = max(d.values())
    assert sum(v == best for v in d.values()) == 1, d
    return max(d, key=d.__getitem__)


def _bottom(d: dict[str, Any]) -> str:
    low = min(d.values())
    assert sum(v == low for v in d.values()) == 1, d
    return min(d, key=d.__getitem__)


# ---- hotels
_HT = [("Quayside", 220, 82, 145), ("Larchmont", 140, 91, 118), ("Brannock", 310, 68, 172),
       ("Fenmoor", 95, 88, 210), ("Ostrava", 180, 76, 132), ("Wilde", 260, 72, 125)]
_revpar = {n: Fr(o * a, 100) for n, _r, o, a in _HT}
_nightly = {n: r * Fr(o, 100) * a for n, r, o, a in _HT}
TA.append((6, "The table shows, for six hotels owned by one group, the number of rooms, the average percentage of "
           "rooms occupied each night last year, and the average nightly rate paid for an occupied room. Revenue "
           "per available room is the average nightly room revenue divided by the number of rooms.",
           ["Hotel", "Rooms", "Occupancy (%)", "Average rate ($)"],
           [[n, str(r), str(o), str(a)] for n, r, o, a in _HT],
           [("The hotel with the highest average rate also has the highest revenue per available room",
             _top({n: a for n, _r, _o, a in _HT}) == _top(_revpar)),
            ("Across the six hotels together, more than 75 percent of all rooms were occupied on an average night",
             sum(Fr(r * o, 100) for _n, r, o, _a in _HT) > Fr(75, 100) * sum(r for _n, r, _o, _a in _HT)),
            ("On an average night, Brannock's room revenue was greater than the room revenue of Larchmont and "
             "Wilde combined", _nightly["Brannock"] > _nightly["Larchmont"] + _nightly["Wilde"])]))

# ---- clinical trial sites
_TS = [("Site 1", 120, 85, 9), ("Site 2", 80, 95, 3), ("Site 3", 150, 72, 14), ("Site 4", 60, 90, 2),
       ("Site 5", 110, 80, 11), ("Site 6", 45, 100, 5)]
_done = {n: Fr(e * c, 100) for n, e, c, _a in _TS}
_ae_rate = {n: Fr(a, e) for n, e, _c, a in _TS}
TA.append((7, "A drug trial ran at six sites. The table shows, for each site, the number of patients enrolled, the "
           "percentage of enrolled patients who completed the trial, and the number of enrolled patients who "
           "reported a serious side effect.",
           ["Site", "Patients enrolled", "Completed (%)", "Serious side effects (patients)"],
           [[n, str(e), str(c), str(a)] for n, e, c, a in _TS],
           [("More than 82 percent of all enrolled patients completed the trial",
             sum(_done.values()) > Fr(82, 100) * sum(e for _n, e, _c, _a in _TS)),
            ("The site with the most patients who completed the trial also had the highest rate of serious side "
             "effects per enrolled patient", _top(_done) == _top(_ae_rate)),
            ("At every site with a completion rate below 85 percent, more than 8 percent of enrolled patients "
             "reported a serious side effect", all(Fr(a, e) > Fr(8, 100) for _n, e, c, a in _TS if c < 85))]))

# ---- bus depots
_BD = [("Ashgrove", 42, 210, Fr("38.0")), ("Belmont", 28, 260, Fr("34.5")), ("Carrow", 55, 180, Fr("41.0")),
       ("Danby", 36, 240, Fr("36.0")), ("Elmstead", 20, 300, Fr("32.0"))]
_fuel = {n: b * k * l / 100 for n, b, k, l in _BD}
_km = {n: b * k for n, b, k, _l in _BD}
TA.append((6, "The table shows, for each of five bus depots, the number of buses, the average distance each bus "
           "travels per day, and the buses' average fuel use.",
           ["Depot", "Buses", "Km per bus per day", "Litres per 100 km"],
           [[n, str(b), str(k), f"{float(lv):.1f}"] for n, b, k, lv in _BD],
           [("The depot whose buses travel the greatest total distance per day also uses the most fuel per day",
             _top(_km) == _top(_fuel)),
            ("Across all five depots, the buses' average fuel use is more than 37 litres per 100 km",
             sum(_fuel.values()) * 100 > 37 * sum(_km.values())),
            ("If Carrow's fuel use fell to Elmstead's rate, Carrow would save more than 900 litres per day",
             _km["Carrow"] * (Fr("41.0") - Fr("32.0")) / 100 > 900)]))

# ---- software subscriptions
_SW = [("Basic", 4000, 6, 220, 9), ("Plus", 2500, 4, 220, 19), ("Pro", 1200, 3, 150, 39), ("Teams", 600, 2, 45, 99)]
_end = {n: s - Fr(s * c, 100) + a for n, s, c, a, _p in _SW}
_mrr0 = {n: s * p for n, s, _c, _a, p in _SW}
_mrr1 = {n: _end[n] * p for n, _s, _c, _a, p in _SW}
TA.append((6, "The table shows, for the four plans offered by a software firm, the number of subscribers at the "
           "start of March, the percentage of those subscribers who cancelled during March, the number of new "
           "subscribers who joined during March, and the monthly price. No new subscriber cancelled in March.",
           ["Plan", "Subscribers, 1 March", "Cancelled in March (%)", "New in March", "Monthly price ($)"],
           [[n, f"{s:,}", str(c), str(a), str(p)] for n, s, c, a, p in _SW],
           [("Every plan had more subscribers at the end of March than at the start",
             all(_end[n] > s for n, s, _c, _a, _p in _SW)),
            ("At the end of March, the Pro plan brought in more monthly revenue than the Basic plan",
             _mrr1["Pro"] > _mrr1["Basic"]),
            ("The firm's total monthly revenue from the four plans rose by more than 5 percent during March",
             sum(_mrr1.values()) > Fr(105, 100) * sum(_mrr0.values()))]))

# ---- university admissions
_UA = [("Architecture", 1800, 12, 55), ("Biology", 3200, 25, 40), ("Chemistry", 1500, 30, 35),
       ("Economics", 4100, 15, 50), ("History", 900, 45, 30), ("Nursing", 2600, 20, 70)]
_adm = {n: Fr(a * p, 100) for n, a, p, _y in _UA}
_enr = {n: _adm[n] * Fr(y, 100) for n, _a, _p, y in _UA}
TA.append((6, "The table shows, for six programmes at a university, the number of applicants last year, the "
           "percentage of applicants who were offered a place, and the percentage of those offered a place who "
           "enrolled.",
           ["Programme", "Applicants", "Offered a place (%)", "Offers accepted (%)"],
           [[n, f"{a:,}", str(p), str(y)] for n, a, p, y in _UA],
           [("The programme with the most applicants also enrolled the most students",
             _top({n: a for n, a, _p, _y in _UA}) == _top(_enr)),
            ("History enrolled more students than Architecture", _enr["History"] > _enr["Architecture"]),
            ("Fewer than 10 percent of all applicants to the six programmes enrolled",
             sum(_enr.values()) < Fr(10, 100) * sum(a for _n, a, _p, _y in _UA))]))

# ---- restaurants
_RS = [("Harbour St", 1400, 32, 31), ("Mill Lane", 950, 46, 28), ("Station Rd", 2100, 24, 35),
       ("Kingsgate", 700, 58, 26), ("Riverside", 1250, 38, 30)]
_sales = {n: c * a for n, c, a, _f in _RS}
_gross = {n: c * a * Fr(100 - f, 100) for n, c, a, f in _RS}
TA.append((6, "The table shows, for five restaurants in a chain, the average number of meals served per week, "
           "the average amount spent per meal, and food cost as a percentage of sales. Gross margin is sales minus "
           "food cost.",
           ["Restaurant", "Meals per week", "Average spend per meal ($)", "Food cost (% of sales)"],
           [[n, f"{c:,}", str(a), str(f)] for n, c, a, f in _RS],
           [("The restaurant that serves the most meals per week has the highest weekly sales",
             _top({n: c for n, c, _a, _f in _RS}) == _top(_sales)),
            ("Kingsgate's weekly gross margin is greater than Mill Lane's", _gross["Kingsgate"] > _gross["Mill Lane"]),
            ("Across the five restaurants, food cost is more than 30.5 percent of total weekly sales",
             sum(c * a * f for _n, c, a, f in _RS) > Fr(305, 10) * sum(_sales.values()))]))

# ---- power plants
_PP = [("Glenrock", "Wind", 300, 34), ("Harlow", "Gas", 450, 55), ("Inchmore", "Solar", 200, 22),
       ("Jardine", "Hydro", 120, 48), ("Kestrel", "Wind", 250, 38), ("Lomas", "Gas", 380, 60)]
_out = {n: Fr(c * f, 100) for n, _t, c, f in _PP}
_renew = sum(v for (n, t, _c, _f) in _PP for k, v in _out.items() if k == n and t != "Gas")
TA.append((7, "The table shows the type, the capacity and last year's capacity factor of six power plants in a "
           "region. A plant's output is its capacity multiplied by its capacity factor, for the same number of "
           "hours.",
           ["Plant", "Type", "Capacity (MW)", "Capacity factor (%)"],
           [[n, t, str(c), str(f)] for n, t, c, f in _PP],
           [("The two wind plants together produced more output than Harlow",
             _out["Glenrock"] + _out["Kestrel"] > _out["Harlow"]),
            ("The plants that are not gas-fired produced more than 40 percent of the six plants' total output",
             _renew > Fr(40, 100) * sum(_out.values())),
            ("If Inchmore's capacity were doubled and its capacity factor stayed the same, it would produce more "
             "than Jardine", 2 * _out["Inchmore"] > _out["Jardine"])]))

# ---- mobile games
_MG = [("Orbit Run", 820, Fr("2.5"), 18), ("Tile Quest", 450, Fr("6.0"), 11), ("Cave Kings", 280, Fr("9.0"), 24),
       ("Pixel Farm", 1200, Fr("1.5"), 15), ("Sky Duel", 640, Fr("4.0"), 9)]
_payers = {n: d * 1000 * p / 100 for n, d, p, _s in _MG}
_grev = {n: _payers[n] * s for n, _d, _p, s in _MG}
TA.append((6, "The table shows, for five games released by a studio, the number of downloads, the percentage of "
           "downloaders who made at least one purchase, and the average amount spent by each paying player.",
           ["Game", "Downloads (thousands)", "Paying players (%)", "Average spend per paying player ($)"],
           [[n, str(d), f"{float(p):.1f}", str(s)] for n, d, p, s in _MG],
           [("The game with the most paying players also earned the most revenue", _top(_payers) == _top(_grev)),
            ("Cave Kings earned more than 25 percent of the five games' total revenue",
             _grev["Cave Kings"] > Fr(25, 100) * sum(_grev.values())),
            ("Average revenue per download was higher for Tile Quest than for Orbit Run",
             _grev["Tile Quest"] / 450 > _grev["Orbit Run"] / 820)]))

# ---- town populations
_TP = [("Ardley", 48000, 4), ("Brisco", 52000, -2), ("Calder", 39000, 7), ("Dunmore", 61000, -3),
       ("Eskholm", 45000, 5)]
_p27 = {n: p * (1 + Fr(g, 100)) ** 2 for n, p, g in _TP}
TA.append((7, "The table shows the 2025 population of five towns and each town's annual percentage rate of "
           "population change, which a planning office assumes will stay the same each year, applied to the "
           "previous year's population.",
           ["Town", "Population, 2025", "Annual change (%)"],
           [[n, f"{p:,}", f"{g:+d}"] for n, p, g in _TP],
           [("In 2027 Calder is projected to have a larger population than Brisco", _p27["Calder"] > _p27["Brisco"]),
            ("The combined population of the five towns is projected to rise by more than 8,000 from 2025 to 2027",
             sum(_p27.values()) - sum(p for _n, p, _g in _TP) > 8000),
            ("In 2027 Dunmore is still projected to be the most populous of the five towns",
             _top(_p27) == "Dunmore")]))

# ---- library branches
_LB = [("Central", 64, 14200, 23500), ("Eastfield", 40, 6100, 9800), ("Harbourside", 48, 8800, 12600),
       ("Northgate", 32, 3900, 7400), ("Westmoor", 36, 5200, 8100)]
_per_member = {n: Fr(lo, m) for n, _h, m, lo in _LB}
_per_hour = {n: Fr(lo, h) for n, h, _m, lo in _LB}
TA.append((6, "The table shows, for five branches of a city library, the number of hours each branch opens per "
           "week, the number of registered members, and the number of loans in a typical four-week period.",
           ["Branch", "Opening hours per week", "Members", "Loans per 4 weeks"],
           [[n, str(h), f"{m:,}", f"{lo:,}"] for n, h, m, lo in _LB],
           [("The branch with the fewest members has the most loans per member", _bottom({n: m for n, _h, m, _lo in _LB}) == _top(_per_member)),
            ("Central makes more loans per opening hour than any other branch", _top(_per_hour) == "Central"),
            ("If Northgate opened 8 more hours per week and kept its loans per opening hour, it would make more "
             "than 9,500 loans per 4 weeks", _per_hour["Northgate"] * 40 > 9500)]))

# ---- dairy farms
_DF = [("Ashmead", 180, 28, Fr("4.1")), ("Brookend", 240, 24, Fr("4.4")), ("Coldharbour", 95, 33, Fr("3.8")),
       ("Dewpond", 310, 21, Fr("4.6")), ("Elmcroft", 150, 30, Fr("4.0"))]
_milk = {n: c * lv for n, c, lv, _f in _DF}
_fat = {n: c * lv * f / 100 for n, c, lv, f in _DF}
TA.append((6, "The table shows, for five dairy farms that supply one creamery, the number of cows, the average "
           "milk yield per cow per day and the average butterfat content of the milk.",
           ["Farm", "Cows", "Litres per cow per day", "Butterfat (%)"],
           [[n, str(c), str(lv), f"{float(f):.1f}"] for n, c, lv, f in _DF],
           [("The farm with the most cows also supplies the most butterfat per day", _top({n: c for n, c, _l, _f in _DF}) == _top(_fat)),
            ("Brookend supplies more milk per day than Ashmead and Coldharbour combined",
             _milk["Brookend"] > _milk["Ashmead"] + _milk["Coldharbour"]),
            ("The butterfat content of all the milk the creamery receives from the five farms is above 4.3 percent",
             sum(_fat.values()) > Fr(43, 1000) * sum(_milk.values()))]))

# ---- freight lanes
_FL2 = [("Lane 1", 860, 92, 14), ("Lane 2", 1240, 81, 22), ("Lane 3", 410, 97, 9), ("Lane 4", 1530, 76, 27),
        ("Lane 5", 690, 88, 18)]
_late2 = {n: Fr(c * (100 - p), 100) for n, c, p, _d in _FL2}
TA.append((6, "The table shows, for five shipping lanes run by a freight firm last quarter, the number of "
           "containers shipped, the percentage that arrived on time, and the average transit time.",
           ["Lane", "Containers", "On time (%)", "Average transit (days)"],
           [[n, f"{c:,}", str(p), str(d)] for n, c, p, d in _FL2],
           [("Lane 4 accounted for more than 40 percent of all the late containers on the five lanes",
             _late2["Lane 4"] > Fr(40, 100) * sum(_late2.values())),
            ("Across the five lanes, more than 84 percent of containers arrived on time",
             sum(Fr(c * p, 100) for _n, c, p, _d in _FL2) > Fr(84, 100) * sum(c for _n, c, _p, _d in _FL2)),
            ("The average transit time of all containers shipped on the five lanes was more than 21 days",
             sum(c * d for _n, c, _p, d in _FL2) > 21 * sum(c for _n, c, _p, _d in _FL2))]))


# ====================================================================== graphics interpretation
# (diff, intro, stem, svg, alt text, [(options, correct option)], explanation)
GI: list[tuple[int, str, str, str, str, list[tuple[list[str], str]], str]] = []


def _join(labels: Iterable[Any], values: Iterable[Any], fmt: str = "{} {}") -> str:
    return ", ".join(fmt.format(a, b) for a, b in zip(labels, values, strict=True))


# ---- loan approvals
_BR = ["Avon", "Bury", "Corby", "Deal", "Epsom"]
_REC, _APP = [120, 85, 150, 60, 95], [78, 60, 87, 45, 57]
_rate = [Fr(a, r) for r, a in zip(_REC, _APP, strict=True)]
_all = Fr(sum(_APP), sum(_REC))
GI.append((6, "The graph shows the number of loan applications received and the number approved at five branches "
           "of a bank last month.",
           "The branch with the highest approval rate (approved as a share of received) was (i)______. The number of "
           "branches whose approval rate was higher than the approval rate of the five branches combined was "
           "(ii)______.",
           bars("Loan applications by branch", _BR, [("Received", _REC), ("Approved", _APP)], "Applications"),
           "Grouped bar graph, received then approved: " +
           ", ".join(f"{b} {r} and {a}" for b, r, a in zip(_BR, _REC, _APP, strict=True)) + ".",
           [(_BR, _BR[_rate.index(max(_rate))]), (["1", "2", "3", "4"], str(sum(r > _all for r in _rate)))],
           "Rates: " + _join(_BR, [f"{float(r) * 100:.1f}%" for r in _rate]) + ". Deal, the smallest branch, has the "
           f"highest rate. Combined: {sum(_APP)}/{sum(_REC)}, about {float(_all) * 100:.1f}%, which Avon, Bury and "
           "Deal exceed."))

# ---- reservoir
_WK = [f"Wk {k}" for k in range(1, 9)]
_LEV = [78, 74, 69, 66, 58, 55, 51, 47]
_falls = [a - b for a, b in itertools.pairwise(_LEV)]
_big_fall = Fr(max(_falls) * 40, 100)
_avg_fall = Fr(_LEV[0] - _LEV[-1], len(_LEV) - 1)
_below = next(8 + k for k in range(1, 50) if _LEV[-1] - k * _avg_fall < 30)
_FALL_OPTS = ["2.0", "3.2", "8.0", "12.4"]
GI.append((6, "The graph shows the level of a reservoir, as a percentage of its full capacity of 40 million cubic "
           "metres, at the end of each of eight weeks.",
           "The largest fall in the volume of water during any one week shown was (i)______ million cubic metres. If "
           "the level kept falling by the average weekly amount from week 1 to week 8, it would first be below 30 "
           "percent at the end of week (ii)______.",
           lines("Reservoir level (% of capacity)", _WK, [("Level", _LEV)], "% of capacity", lo=40),
           "Line graph of the level in percent: " + _join(_WK, _LEV) + ".",
           [(_FALL_OPTS, _choose(_FALL_OPTS, [Fr(o) == _big_fall for o in _FALL_OPTS])),
            (["10", "11", "12", "13"], str(_below))],
           f"The largest weekly fall is {max(_falls)} percentage points (week 4 to week 5), and {max(_falls)}% of 40 "
           f"million is {float(_big_fall):g} million. The average fall is {_LEV[0] - _LEV[-1]}/7, about "
           f"{float(_avg_fall):.2f} points a week; from 47 the level is about 33.7 after week 11 and 29.3 after week 12."))

# ---- advertising and sales
_AD = [(2, 30), (3, 41), (4, 45), (5, 62), (6, 66), (7, 80), (8, 85), (9, 100)]
_over12 = sum(s > 12 * a for a, s in _AD)
_slope = Fr(_AD[-1][1] - _AD[0][1], _AD[-1][0] - _AD[0][0])
GI.append((6, "Each point on the graph shows one store's monthly advertising spending and its monthly sales, both in "
           "thousands of dollars.",
           "The number of stores whose sales were more than 12 times their advertising spending is (i)______. "
           "Between the store that spent the least and the store that spent the most, each additional $1,000 of "
           "advertising went with additional sales of closest to (ii)______.",
           scatter("Advertising and sales ($ thousands)", _AD, "Advertising ($ thousands)", "Sales ($ thousands)"),
           "Scatter plot of advertising and sales in $ thousands: " + "; ".join(f"{a} and {s}" for a, s in _AD) + ".",
           [(["2", "3", "4", "5"], str(_over12)),
            (["$7,000", "$10,000", "$12,000", "$15,000"],
             _closest(_slope, [("$7,000", Fr(7)), ("$10,000", Fr(10)), ("$12,000", Fr(12)), ("$15,000", Fr(15))]))],
           "Sales per dollar of advertising are 15, 13.7, 11.25, 12.4, 11, 11.4, 10.6 and 11.1, so 3 stores exceed 12. "
           "From spending 2 to 9 sales rise from 30 to 100: 70/7 = 10 thousand per thousand. The ratio 15 for the "
           "smallest store is the trap."))

# ---- age bands
_AGE = ["0-14", "15-29", "30-44", "45-59", "60-74", "75+"]
_POP = [9, 11, 14, 12, 10, 6]
_cum_p = list(itertools.accumulate(_POP))
_half = Fr(sum(_POP), 2)
_med_b = _AGE[next(i for i, c in enumerate(_cum_p) if c > _half)]
_dep = Fr(_POP[0] + _POP[4] + _POP[5], _POP[1] + _POP[2] + _POP[3])
_DEP_OPTS = [("1 to 2", Fr(1, 2)), ("2 to 3", Fr(2, 3)), ("3 to 4", Fr(3, 4)), ("1 to 1", Fr(1))]
GI.append((6, "The graph shows the population of a town, in thousands, in each age band.",
           "The median age of the town's residents is in the (i)______ band. The ratio of residents aged under 15 or "
           "60 and over to residents aged 15 to 59 is closest to (ii)______.",
           bars("Population by age band (thousands)", _AGE, [("Residents", _POP)], "Thousands"),
           "Bar graph of residents in thousands: " + _join(_AGE, _POP) + ".",
           [(_AGE[:5], _med_b), ([s for s, _v in _DEP_OPTS], _closest(_dep, _DEP_OPTS))],
           f"There are {sum(_POP)} thousand residents, so the median is the 31st thousand or so: running totals 9, 20, "
           f"34 put it in 30-44. Under 15 or 60 and over: 9 + 10 + 6 = 25; aged 15 to 59: 37. 25/37 is about "
           f"{float(_dep):.3f}, closest to 2 to 3."))

# ---- share prices
_QQ = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]
_PX, _PY = [40, 44, 39, 46, 52, 50], [25, 27, 30, 29, 33, 36]
_qch = [Fr(b, a) for a, b in itertools.pairwise(_PX)]
_gain_ratio = (Fr(_PY[-1], _PY[0]) - 1) / (Fr(_PX[-1], _PX[0]) - 1)
_GR = [("1.1", Fr(11, 10)), ("1.75", Fr(7, 4)), ("2.25", Fr(9, 4)), ("3", Fr(3))]
GI.append((6, "The graph shows the share prices, in dollars, of two firms, X and Y, at the end of each of six "
           "quarters.",
           "Firm X's largest percentage rise in share price from one quarter to the next ended in (i)______. From Q1 "
           "to Q6, firm Y's percentage gain in share price was closest to (ii)______ times firm X's percentage gain.",
           lines("Share price ($)", _QQ, [("Firm X", _PX), ("Firm Y", _PY)], "Dollars", lo=20),
           "Line graph of share prices. Firm X: " + _join(_QQ, _PX) + ". Firm Y: " + _join(_QQ, _PY) + ".",
           [(_QQ[1:], _QQ[1 + _qch.index(max(_qch))]), ([s for s, _v in _GR], _closest(_gain_ratio, _GR))],
           "X's rises are 4/40 = 10% (to Q2), 7/39, about 17.9% (to Q4), and 6/46, about 13.0% (to Q5): the largest "
           "ends in Q4, although the Q5 rise is larger in dollars. Y gained 11/25 = 44% and X gained 10/40 = 25%; "
           "44/25 = 1.76. The dollar gains, 11 and 10, give the trap 1.1."))

# ---- household budget
_CAT = ["Housing", "Food", "Transport", "Leisure", "Other"]
_SHR = [34, 18, 14, 9, 25]
_T25, _T24 = 52000, 48000
_trans = _T25 * _SHR[2] // 100
_house_ch = Fr(_T25 * _SHR[0], _T24 * 34) - 1
_HC = [("0 percent", Fr(0)), ("about 4 percent", Fr(4, 100)), ("about 8 percent", Fr(8, 100)),
       ("about 34 percent", Fr(34, 100))]
GI.append((6, "The graph shows how a household's spending in 2025 was divided among five categories. The household "
           "spent $52,000 in all in 2025. In 2024 it spent $48,000 in all, of which 34 percent went on housing.",
           "The household spent (i)______ on transport in 2025. From 2024 to 2025 its spending on housing rose by "
           "(ii)______.",
           bars("Share of spending, 2025 (%)", _CAT, [("Share", _SHR)], "Share (%)"),
           "Bar graph of 2025 spending shares: " + _join(_CAT, _SHR, "{} {}%") + ".",
           [(["$6,720", "$7,280", "$7,840", "$8,400"], f"${_trans:,}"),
            ([s for s, _v in _HC], _closest(_house_ch, _HC))],
           f"Transport: 14% of $52,000 = ${_trans:,}. Housing kept a 34% share, so it grew with the total: "
           f"52,000/48,000 - 1, about {float(_house_ch) * 100:.1f}%. An unchanged share does not mean unchanged "
           "spending."))

# ---- electricity demand
_HRS = ["00:00", "03:00", "06:00", "09:00", "12:00", "15:00", "18:00", "21:00"]
_GW = [22, 19, 24, 31, 33, 32, 38, 29]
_steps = [b - a for a, b in itertools.pairwise(_GW)]
_IV = [f"{a} to {b}" for a, b in itertools.pairwise(_HRS)]
_swing = Fr(max(_GW) - min(_GW), min(_GW))
_SW_OPTS = [("19 percent", Fr(19, 100)), ("50 percent", Fr(1, 2)), ("73 percent", Fr(73, 100)), ("100 percent", Fr(1))]
GI.append((6, "The graph shows a country's electricity demand, in gigawatts, at three-hour intervals over one day.",
           "The steepest rise in demand between two consecutive readings was from (i)______. The highest reading "
           "was greater than the lowest reading by closest to (ii)______.",
           lines("Electricity demand (GW)", _HRS, [("Demand", _GW)], "Gigawatts", lo=10),
           "Line graph of demand in gigawatts: " + _join(_HRS, _GW) + ".",
           [([_IV[1], _IV[2], _IV[5], _IV[6]], _IV[_steps.index(max(_steps))]),
            ([s for s, _v in _SW_OPTS], _closest(_swing, _SW_OPTS))],
           "The rises are 5 (03:00 to 06:00), 7 (06:00 to 09:00), 2 and 6 (15:00 to 18:00), so the steepest comes "
           "before the evening peak. The peak, 38, is 19 above the low of 19, which is 19/19 = 100% more."))

# ---- school pass rates
_SCH = ["Abbey", "Brook", "Cedar", "Down", "Elm"]
_PASS = [90, 70, 80, 75, 85]
_CAND = [40, 160, 90, 120, 60]
_passes = [c * p // 100 for c, p in zip(_CAND, _PASS, strict=True)]
assert all(c * p % 100 == 0 for c, p in zip(_CAND, _PASS, strict=True))
_overall = Fr(sum(_passes), sum(_CAND))
_PR_OPTS = ["below 75%", "75% to 77%", "77% to 79%", "79% to 81%"]
GI.append((6, "The graph shows the percentage of candidates who passed a national exam at five schools. The numbers "
           "of candidates were: Abbey 40, Brook 160, Cedar 90, Down 120 and Elm 60.",
           "The school with the greatest number of candidates who passed was (i)______. Of all the candidates at the "
           "five schools, the percentage who passed was (ii)______.",
           bars("Pass rate by school (%)", _SCH, [("Pass rate", _PASS)], "Pass rate (%)"),
           "Bar graph of pass rates: " + _join(_SCH, _PASS, "{} {}%") + ".",
           [(_SCH, _SCH[_passes.index(max(_passes))]),
            (_PR_OPTS, _band(_overall, [Fr(75, 100), Fr(77, 100), Fr(79, 100)], _PR_OPTS))],
           "Passes: " + _join(_SCH, _passes) + f". Brook has the lowest rate but the most passes. Overall "
           f"{sum(_passes)}/{sum(_CAND)}, about {float(_overall) * 100:.1f}%, below the simple average of the five "
           "rates (80%) because Brook is so large."))

# ---- subscribers
_MS = ["Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun"]
_SUB = [200, 205, 207, 214, 213, 220, 222]
_canc = [12 - (b - a) for a, b in itertools.pairwise(_SUB)]
GI.append((6, "The graph shows the number of subscribers, in thousands, to a streaming service at the end of each "
           "month from December to June. Exactly 12 thousand new subscribers joined in each month from January to "
           "June; every other change was due to cancellations.",
           "The month with the most cancellations was (i)______. From January to June, (ii)______ thousand "
           "subscribers cancelled in all.",
           lines("Subscribers at month end (thousands)", _MS, [("Subscribers", _SUB)], "Thousands", lo=190),
           "Line graph of subscribers in thousands: " + _join(_MS, _SUB) + ".",
           [(_MS[1:], _MS[1 + _canc.index(max(_canc))]), (["22", "50", "72", "94"], str(sum(_canc)))],
           "Cancellations are 12 minus each month's change: " + _join(_MS[1:], _canc) + ". April, the only month "
           f"with a fall, had 13. In all, 72 joined and the total rose by 22, so {sum(_canc)} thousand cancelled."))

# ---- plan and output
_PL = ["Plant A", "Plant B", "Plant C", "Plant D", "Plant E"]
_PLAN, _ACT = [500, 420, 380, 610, 270], [480, 431, 352, 575, 255]
_short = [Fr(p - a, p) for p, a in zip(_PLAN, _ACT, strict=True)]
GI.append((6, "The graph shows the planned and actual output, in tonnes, of five plants last month.",
           "The number of plants whose actual output met or exceeded the plan was (i)______. The plant with the "
           "largest shortfall as a percentage of its plan was (ii)______.",
           bars("Planned and actual output (tonnes)", _PL, [("Plan", _PLAN), ("Actual", _ACT)], "Tonnes"),
           "Grouped bar graph, plan then actual: " +
           ", ".join(f"{n} {p} and {a}" for n, p, a in zip(_PL, _PLAN, _ACT, strict=True)) + ".",
           [(["0", "1", "2", "3"], str(sum(a >= p for p, a in zip(_PLAN, _ACT, strict=True)))),
            (_PL, _PL[_short.index(max(_short))])],
           "Only Plant B beat its plan. Shortfalls: A 20 (4.0%), C 28 (about 7.4%), D 35 (about 5.7%), E 15 (about "
           "5.6%). D has the largest shortfall in tonnes but C the largest as a percentage."))

# ---- bus trips
_CT = [(2, 7), (3, 13), (4, 15), (5, 22), (6, 21), (8, 34), (9, 33)]
_per = [Fr(t * 10, p) for p, t in _CT]
_all_per = Fr(sum(t for _p, t in _CT) * 10, sum(p for p, _t in _CT))
_PER_OPTS = [("35", Fr(35)), ("39", Fr(39)), ("43", Fr(43)), ("47", Fr(47))]
GI.append((7, "Each point on the graph shows one city's population, in hundreds of thousands, and the number of "
           "bus trips taken there last year, in millions.",
           "The number of cities with more than 40 bus trips per resident last year is (i)______. Across the seven "
           "cities combined, the number of bus trips per resident was closest to (ii)______.",
           scatter("Population and bus trips", _CT, "Population (hundreds of thousands)", "Trips (millions)"),
           "Scatter plot of population in hundreds of thousands and trips in millions: " +
           "; ".join(f"{p} and {t}" for p, t in _CT) + ".",
           [(["2", "3", "4", "5"], str(sum(v > 40 for v in _per))), ([s for s, _v in _PER_OPTS], _closest(_all_per, _PER_OPTS))],
           "Trips per resident = trips (millions) × 10 ÷ population (hundreds of thousands): " +
           ", ".join(f"{float(v):.1f}" for v in _per) + f". Three exceed 40. Combined: 1,450/37, about "
           f"{float(_all_per):.1f}, found from the totals rather than by averaging the seven rates."))

# ---- park visitors
_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
_VIS = [420, 380, 450, 400, 610, 820, 760]
_price = [10, 10, 10, 10, 10, 7, 7]
_dr = [v * p for v, p in zip(_VIS, _price, strict=True)]
_wknd = Fr(_dr[5] + _dr[6], sum(_dr))
_WK_OPTS = ["less than 30%", "30% to 35%", "35% to 40%", "more than 40%"]
GI.append((6, "The graph shows the number of paying visitors to a garden attraction on each day of one week. Tickets "
           "cost $10 on weekdays (Monday to Friday) and $7 on Saturday and Sunday.",
           "The day with the highest ticket revenue was (i)______. Saturday and Sunday together brought in "
           "(ii)______ of the week's ticket revenue.",
           lines("Paying visitors per day", _DAYS, [("Visitors", _VIS)], "Visitors", lo=300),
           "Line graph of paying visitors: " + _join(_DAYS, _VIS) + ".",
           [(_DAYS, _DAYS[_dr.index(max(_dr))]),
            (_WK_OPTS, _band(_wknd, [Fr(30, 100), Fr(35, 100), Fr(40, 100)], _WK_OPTS))],
           "Revenue: " + _join(_DAYS, [f"${v:,}" for v in _dr]) + ". Friday beats Saturday despite fewer visitors. "
           f"The weekend brought in ${_dr[5] + _dr[6]:,} of ${sum(_dr):,}, about {float(_wknd) * 100:.1f}%, though it "
           "had about 41% of the visitors."))


# ====================================================================== two-part analysis
# Quantitative and logic items: (diff, stem, columns, options in display order, pair test,
# explanation). The key is the one pair of options that passes.
TPQ: list[tuple[int, str, list[str], list[str], Callable[[str, str], bool], str]] = []

TPQ.append((6, "Select a value for a and a value for b such that a and b are positive integers, a < b, the greatest "
            "common divisor of a and b is 6, the least common multiple of a and b is 180, and b - a < 20. Make only "
            "one selection in each column.",
            ["a", "b"], ["12", "18", "30", "36", "60", "90"],
            lambda u, v: int(u) < int(v) < int(u) + 20 and math.gcd(int(u), int(v)) == 6 and math.lcm(int(u), int(v)) == 180,
            "Write a = 6m and b = 6n with m and n sharing no factor; then 6mn = 180, so mn = 30. The coprime pairs "
            "with m < n are 1 × 30, 2 × 15, 3 × 10 and 5 × 6, giving (6, 180), (12, 90), (18, 60) and (30, 36). Only "
            "30 and 36 differ by less than 20."))
TPQ.append((6, "A theatre raised its ticket price by p percent, and the number of tickets it sold fell by q percent. "
            "As a result its ticket revenue rose by 8 percent. The value of p was exactly twice the value of q. "
            "Select the value of p and the value of q. Make only one selection in each column.",
            ["p", "q"], ["10", "20", "25", "35", "40", "50"],
            lambda u, v: int(u) == 2 * int(v) and (100 + int(u)) * (100 - int(v)) == 108 * 100,
            "Revenue is price times tickets, so (1 + p/100)(1 - q/100) = 1.08. With p = 2q and u = q/100: "
            "(1 + 2u)(1 - u) = 1.08, so 2u^2 - u + 0.08 = 0 and u = 0.1 or 0.4. q = 40 would need p = 80, which is "
            "not offered, so p = 20 and q = 10 (1.2 × 0.9 = 1.08). The other offered pair with p = 2q, 50 and 25, "
            "gives 1.125."))
TPQ.append((6, "Select a value for p and a value for q such that p and q are prime numbers, p^2 - q^2 = 72, and "
            "p + q < 25. Make only one selection in each column.",
            ["p", "q"], ["5", "7", "11", "13", "17", "19"],
            lambda u, v: _is_prime(int(u)) and _is_prime(int(v)) and int(u) ** 2 - int(v) ** 2 == 72 and int(u) + int(v) < 25,
            "(p - q)(p + q) = 72 with both factors even: 2 × 36 gives p = 19, q = 17; 4 × 18 gives p = 11, q = 7; "
            "6 × 12 gives p = 9, which is not prime. Only 11 + 7 = 18 is less than 25."))
TPQ.append((7, "A bus left a depot at 9:00 and travelled along a highway at a constant speed. A car left the same "
            "depot at 9:40, followed the same route at its own constant speed, and overtook the bus at 11:40. Had the "
            "car travelled 10 kilometres per hour more slowly, it would have overtaken the bus at 12:40. Select the "
            "car's speed and the bus's speed, in kilometres per hour. Make only one selection in each column.",
            ["Car (km/h)", "Bus (km/h)"], ["60", "75", "90", "100", "110", "120"],
            lambda u, v: 2 * int(u) * 3 == 8 * int(v) and 3 * (int(u) - 10) * 3 == 11 * int(v),
            "At 11:40 the car has driven 2 hours and the bus 8/3 hours over the same distance: 2c = 8b/3. At 12:40 "
            "the slower car has driven 3 hours and the bus 11/3 hours: 3(c - 10) = 11b/3. From the first, b = 3c/4; "
            "then 3c - 30 = 11c/4, so c = 120 and b = 90."))


def _four_lists() -> list[tuple[int, ...]]:
    return [c for c in itertools.combinations(range(1, 41), 4) if sum(c) == 40 and c[1] + c[2] == 18]


_FOUR = _four_lists()
TPQ.append((6, "A list consists of four different positive integers. Their average (arithmetic mean) is 10 and their "
            "median is 9. Select the least possible value and the greatest possible value of the largest integer in "
            "the list. Make only one selection in each column.",
            ["Least possible largest", "Greatest possible largest"], ["11", "14", "15", "18", "20", "21"],
            lambda u, v: int(u) == min(c[3] for c in _FOUR) and int(v) == max(c[3] for c in _FOUR),
            "In order a < b < c < d, the median gives b + c = 18 and the sum gives a + d = 22. The largest d is "
            "greatest when a = 1: d = 21 (for example 1, 8, 10, 21). To make d small, a must be as large as possible, "
            "but a < b and b is at most 8 (since b < c and b + c = 18), so a is at most 7 and d is at least 15 "
            "(7, 8, 10, 15)."))
TPQ.append((6, "A shop sells a coat at a 20 percent discount from its list price and makes a profit of 20 percent of "
            "its cost. If it sold the coat at the full list price, its profit would be $100. Select the shop's cost "
            "for the coat and the coat's list price, in dollars. Make only one selection in each column.",
            ["Cost ($)", "List price ($)"], ["150", "200", "240", "250", "300", "360"],
            lambda u, v: Fr(8, 10) * int(v) == Fr(12, 10) * int(u) and int(v) - int(u) == 100,
            "0.8L = 1.2C and L - C = 100. Then 0.8(C + 100) = 1.2C, so 0.4C = 80, C = 200 and L = 300. The pair 240 "
            "and 300 comes from taking 20 percent off the list price as the cost."))


def _zeros(n: int) -> int:
    z, f = 0, 5
    while f <= n:
        z += n // f
        f *= 5
    return z


TPQ.append((6, "For a positive integer n, n! is the product of the integers from 1 to n. Select the least value of n "
            "for which n! is divisible by 10^6, and the number of zeros at the end of 30! when it is written out in "
            "full. Make only one selection in each column.",
            ["Least n with 10^6 dividing n!", "Zeros at the end of 30!"], ["6", "7", "24", "25", "26", "30"],
            lambda u, v: int(u) == min(n for n in range(1, 100) if math.factorial(n) % 10**6 == 0)
            and int(v) == _zeros(30) and int(v) == len(str(math.factorial(30))) - len(str(math.factorial(30)).rstrip("0")),
            "Factors of 2 are plentiful, so count factors of 5. Up to 24 there are 4 (from 5, 10, 15, 20); 25 "
            "adds two more, so 25! is the first with six. 30! has 30/5 = 6 multiples of 5, and 25 contributes an "
            "extra one: 7 zeros."))
TPQ.append((6, "Of the 60 residents on a street, 35 own a cat and 28 own a dog. At least 5 residents own neither a "
            "cat nor a dog, and at most 10 own neither. Select the least possible number and the greatest possible "
            "number of residents who own both a cat and a dog. Make only one selection in each column.",
            ["Least possible", "Greatest possible"], ["3", "5", "8", "10", "13", "28"],
            lambda u, v: int(u) == min(b for b in range(0, 29) if 5 <= 60 - 35 - 28 + b <= 10)
            and int(v) == max(b for b in range(0, 29) if 5 <= 60 - 35 - 28 + b <= 10),
            "Neither = 60 - 35 - 28 + both = both - 3. Requiring 5 ≤ both - 3 ≤ 10 gives 8 ≤ both ≤ 13. Without "
            "the limits on 'neither', the range would be 3 to 28."))
TPQ.append((6, "A sector of a circle has an arc length of 4π and an area of 12π. Select the radius of the circle and "
            "the central angle of the sector, in degrees. Make only one selection in each column.",
            ["Radius", "Central angle (degrees)"], ["3", "6", "12", "60", "120", "240"],
            lambda u, v: Fr(int(v), 360) * 2 * int(u) == 4 and Fr(int(v), 360) * int(u) ** 2 == 12,
            "A sector's area is half its radius times its arc length: 12π = r × 4π / 2, so r = 6. The full "
            "circumference is 12π, and 4π is one third of it, so the angle is 120 degrees."))
TPQ.append((6, "A 30-litre drink mixture is 20 percent juice and 80 percent water. A worker removes some water by "
            "evaporation and then adds some pure juice, producing 25 litres of mixture that is 40 percent juice. "
            "Select the number of litres of water removed and the number of litres of juice added. Make only one "
            "selection in each column.",
            ["Water removed (litres)", "Juice added (litres)"], ["3", "4", "5", "6", "9", "10"],
            lambda u, v: 30 - int(u) + int(v) == 25 and 6 + int(v) == 10,
            "The mixture starts with 6 litres of juice and must end with 0.4 × 25 = 10, so 4 litres of juice were "
            "added. The volume goes 30 - w + 4 = 25, so w = 9 litres of water were removed. Taking 5 for the water "
            "is the trap of using only the change in volume."))

_STOPS = [o for o in itertools.permutations("RSTUVW")
          if (lambda s: s["U"] == s["S"] + 1 and s["T"] > s["R"] and s["T"] > s["W"] and s["V"] in (2, 5)
              and s["R"] != 1 and s["W"] < s["S"] and s["U"] != 6)({p: i + 1 for i, p in enumerate(o)})]
assert len(_STOPS) > 1
TPQ.append((6, "A courier makes exactly six deliveries, one at a time, to six addresses: R, S, T, U, V and W. "
            "U is visited immediately after S. T is visited later than both R and W. V is visited second or fifth. "
            "R is not visited first. W is visited earlier than S. U is not visited last.\n\nSelect the address that "
            "must be visited first and the address that must be visited last. Make only one selection in each "
            "column.",
            ["Must be first", "Must be last"], list("RSTUVW"),
            lambda u, v: all(o[0] == u for o in _STOPS) and all(o[5] == v for o in _STOPS),
            "First: T must follow R and W, U must follow S, S must follow W, V is second or fifth and R is not "
            "first, so only W can be first. Last: R, W and S must each come before another address, U is not last "
            "and V is second or fifth, so only T can be last, as in W V R S U T or W R S U V T."))
_PROJ = ["Aster", "Bracken", "Clover", "Dahlia", "Eyebright", "Foxglove"]
_FUND = [set(c) for c in itertools.combinations(_PROJ, 3)
         if not {"Aster", "Bracken"} <= set(c) and ("Clover" not in c or "Dahlia" in c)
         and (("Eyebright" in c) != ("Foxglove" in c)) and ("Aster" in c or "Clover" in c)]
TPQ.append((6, "A trust will fund exactly three of six projects: Aster, Bracken, Clover, Dahlia, Eyebright and "
            "Foxglove. It will not fund both Aster and Bracken. It will fund Clover only if it also funds Dahlia. It "
            "will fund exactly one of Eyebright and Foxglove. It will fund at least one of Aster and Clover.\n\n"
            "Select the project that must be funded and the project that cannot be funded. Make only one selection "
            "in each column.",
            ["Must be funded", "Cannot be funded"], list(_PROJ),
            lambda u, v: all(u in c for c in _FUND) and all(v not in c for c in _FUND),
            "Eyebright or Foxglove takes one place, leaving two. If Clover is funded, Dahlia must be too: Clover and "
            "Dahlia. If Clover is not, Aster is, and its partner cannot be Bracken or Clover, so it is Dahlia. Either "
            "way Dahlia is funded and Bracken is not."))


def _contest() -> list[tuple[int, int, int]]:
    """Cases (finalists who solved P2, non-finalist P1 solvers who solved P2, P2-only solvers)."""
    out = []
    for f2 in range(0, 11):          # 10 finalists, all among the 12 who solved P1
        for n2 in range(0, 3):       # the 2 other P1 solvers
            if f2 + n2 == 8:
                for only2 in range(0, 6):
                    out.append((f2, n2, only2))
    return out


_CON = _contest()
_CON_OPTS = ["At least 6 finalists solved problem 2.", "Exactly 5 finalists solved problem 2.",
             "Exactly 7 finalists solved problem 2.", "Some contestant solved problem 2 without solving problem 1.",
             "Every contestant who solved problem 2 was a finalist."]
_CON_TESTS = [lambda c: c[0] >= 6, lambda c: c[0] == 5, lambda c: c[0] == 7, lambda c: c[2] > 0,
              lambda c: c[1] == 0 and c[2] == 0]
_CON_MUST = [all(t(c) for c in _CON) for t in _CON_TESTS]
_CON_NEVER = [not any(t(c) for c in _CON) for t in _CON_TESTS]
assert _CON_MUST == [True, False, False, False, False] and _CON_NEVER == [False, True, False, False, False]

# Argument and logic items: (diff, stem, columns, options with the two keys first, (key 1, key 2), explanation)
TPV: list[tuple[int, str, list[str], list[str], tuple[int, int], str]] = [
    (6, "Security manager: Since our supermarket chain installed self-checkout machines in twelve of its stores, "
        "shoplifting losses in those twelve stores have risen sharply. The machines are causing the higher losses, "
        "so we should remove them.\n\nSelect the finding that would most strengthen the manager's argument and the "
        "finding that would most weaken it. Make only one selection in each column.",
     ["Strengthens", "Weakens"],
     ["In those stores, losses rose only on goods that are mostly paid for at the self-checkout machines.",
      "Shoplifting losses in those twelve stores had been rising at the same rate for years before the change.",
      "Over five years, self-checkout machines cost less to run than staffed tills that serve as many people.",
      "In a survey, most shoppers said they would rather use a staffed till when buying many items in one trip.",
      "The chain's stores without self-checkout machines have always had lower sales than the twelve stores."],
     (0, 1),
     "Losses rising only on goods that pass through the machines ties the rise to the machines. A rise that "
     "simply continues an earlier trend suggests the machines changed nothing. Running costs and shopper "
     "preferences do not bear on whether the machines caused the losses."),
    (6, "Researcher: Pupils at Lindale schools who belong to an after-school chess club score higher in mathematics "
        "than other Lindale pupils. Playing chess therefore improves pupils' mathematics.\n\nSelect the assumption "
        "on which the researcher's argument depends and the finding that would most weaken the argument. Make only "
        "one selection in each column.",
     ["Assumption required", "Most weakens"],
     ["Pupils who join a chess club were not already stronger at mathematics than other pupils before joining.",
      "Pupils who left the chess club after one term scored just as well in mathematics a year later as members.",
      "Some Lindale pupils who have never played chess score among the very highest in their year in mathematics.",
      "Chess clubs at Lindale schools meet for one hour after lessons on two afternoons a week during term.",
      "Chess is also taught as a regular part of the school day at a number of schools outside Lindale."],
     (0, 1),
     "If members were already stronger at mathematics, the difference would not show an effect of chess, so the "
     "argument needs that ruled out. Pupils who stopped playing doing just as well suggests that continued chess "
     "adds nothing. High-scoring non-players are compatible with chess helping on average."),
    (6, "After the police in Port Ellery let residents report minor thefts online instead of in person, the number "
        "of thefts recorded by the police rose by 40 percent in a year. Yet a survey of households found that "
        "fewer households had suffered a theft that year than the year before.\n\nSelect the finding that would "
        "most help to explain these results and the finding that would make them hardest to explain. Make only one "
        "selection in each column.",
     ["Helps explain", "Hardest to explain"],
     ["Before the online system, most victims of minor thefts did not report them, since that meant a visit to a "
      "police station.",
      "In both years, households in the survey said they had reported to the police the same share of the thefts "
      "they suffered.",
      "Port Ellery's population grew by about 2 percent in the year after the police introduced the online reporting system.",
      "Several towns near Port Ellery also let residents report minor thefts online during the same year as Port Ellery.",
      "Most of the minor thefts that residents reported online were thefts of bicycles or of items left in parked cars."],
     (0, 1),
     "If many thefts used to go unreported, easier reporting can raise recorded thefts while real thefts fall. "
     "If the reported share was unchanged, recorded thefts should have moved with real thefts, which deepens the "
     "puzzle. A 2 percent population rise is far too small to matter."),
    (6, "A dental practice plans to cut the number of missed appointments by sending each patient a text message "
        "reminder on the day before the appointment.\n\nSelect the finding that most supports the plan's chance of "
        "success and the finding that most suggests the plan will fail. Make only one selection in each column.",
     ["Supports success", "Suggests failure"],
     ["Most patients who missed an appointment last year said that they had simply forgotten about it.",
      "Most missed appointments at the practice are ones that patients booked on the same day as the visit.",
      "Sending a text message costs the practice much less than posting a reminder letter to a patient.",
      "Several patients have asked whether they could receive their reminders by email instead.",
      "The practice's busiest days, with the most appointments, are usually Mondays and Fridays."],
     (0, 1),
     "Reminders help with forgetting. But an appointment booked on the day cannot get a reminder on the day "
     "before, so if most missed appointments are of that kind the plan cannot reach them. Cost and channel "
     "preferences do not bear on whether missed appointments fall."),
    (7, "At a coding contest, exactly 12 contestants solved problem 1, and 8 of those 12 also solved problem 2. "
        "There were exactly 10 finalists, and every finalist solved problem 1. Some contestants may have solved "
        "problem 2 without solving problem 1.\n\nSelect the statement that must be true and the statement that "
        "cannot be true, given the information above. Make only one selection in each column.",
     ["Must be true", "Cannot be true"], list(_CON_OPTS), (0, 1),
     "The 10 finalists are 10 of the 12 who solved problem 1, so only 2 of those 12 are not finalists. At most 2 "
     "of the 8 who solved both are non-finalists, so at least 6 finalists solved problem 2, and exactly 5 is "
     "impossible. Exactly 7 is possible, and nothing says whether anyone solved problem 2 alone."),
    (6, "Agronomist: In the Varrow valley, farms that sow cover crops over winter report wheat yields 12 percent "
        "higher than farms that leave their fields bare. Wheat farmers elsewhere should sow winter cover crops to "
        "raise their yields.\n\nSelect the finding that would most strengthen the argument and the finding that "
        "would most weaken it. Make only one selection in each column.",
     ["Strengthens", "Weakens"],
     ["Varrow farms that began sowing cover crops saw their yields rise compared with their own earlier yields.",
      "Varrow farms that sow cover crops are mostly on the valley floor, which has the valley's richest soil.",
      "The price of cover-crop seed has fallen steadily over the past five years in the Varrow region.",
      "Some Varrow farms that sow cover crops also rotate their main crops from one year to the next.",
      "Wheat prices in the Varrow valley were higher than the national average for most of last year."],
     (0, 1),
     "A rise on the same farms after the change points to the cover crops. If cover-crop farms sit on the best "
     "soil, that could explain the gap without the cover crops. Seed prices and wheat prices do not bear on "
     "yields, and crop rotation on only some farms is too vague to explain the gap."),
]


# ====================================================================== multi-source reasoning
def _usd(v: Fr) -> str:
    v = Fr(v)
    return f"${v.numerator:,}" if v.denominator == 1 else f"${float(v):,.2f}"


# ---- set H04: school solar panels
_ROOF, _PANEL_M2, _PANEL_KW, _YIELD = 600, 2, Fr(4, 10), 1100
_KW_COST, _CONNECT, _GRID, _EXPORT, _USE = 1500, 6000, Fr(25, 100), Fr(5, 100), 120000


def _grant(kw: Fr) -> Fr:
    return Fr(30, 100) * _KW_COST * min(kw, 100)


def _net_cost(kw: Fr) -> Fr:
    return kw * _KW_COST + _CONNECT - _grant(kw)


def _savings(kw: Fr) -> Fr:
    out = kw * _YIELD
    return min(out, _USE) * _GRID + max(out - _USE, 0) * _EXPORT


_FULL_KW = Fr(_ROOF, _PANEL_M2) * _PANEL_KW
_PAYBACK = _net_cost(Fr(100)) / _savings(Fr(100))
_PB_OPTS = ["Less than 4 years", "Between 4 and 5 years", "Between 5 and 6 years", "Between 6 and 7 years",
            "More than 7 years"]
_PB_KEY = _band(_PAYBACK, [Fr(4), Fr(5), Fr(6), Fr(7)], _PB_OPTS)
_SAV_GAP = _savings(_FULL_KW) - _savings(Fr(100))
assert (_FULL_KW, _net_cost(_FULL_KW), _SAV_GAP) == (120, 141000, 3100)

# ---- set H05: hiring funnel
_APPS, _AD_COST = 100, 2000
_P_CV, _P_PHONE, _P_SITE, _P_ACCEPT = Fr(40, 100), Fr(50, 100), Fr(50, 100), Fr(80, 100)
_C_SCREEN, _C_PHONE, _C_SITE = 10, 60, 400


def _funnel(apps: Fr, phone: Fr = _P_PHONE, screen: int = _C_SCREEN, postings: int = 1) -> tuple[Fr, Fr]:
    """(expected hires, expected cost) for `apps` applicants."""
    at_phone = apps * _P_CV
    at_site = at_phone * phone
    hires = at_site * _P_SITE * _P_ACCEPT
    cost = postings * _AD_COST + apps * screen + at_phone * _C_PHONE + at_site * _C_SITE
    return hires, cost


_POSTS = next(k for k in range(1, 20) if _funnel(Fr(k * _APPS))[0] >= 12)
_POST_COST = _funnel(Fr(_POSTS * _APPS), postings=_POSTS)[1]
_AG_H, _AG_C = _funnel(Fr(_APPS), Fr(60, 100), 15)
_AG_CPH = _AG_C / _AG_H
_AG_APPS = next(a for a in range(1, 1000) if _funnel(Fr(a), Fr(60, 100), 15)[0] >= 12)
assert (_POSTS, _POST_COST, round(_AG_CPH), _AG_APPS) == (2, 26800, 1615, 125)

# ---- set H06: parcel rates
_BANDS_KG = [(2, 8), (5, 14), (10, 22), (20, 35)]
_FUEL, _REMOTE = Fr(12, 100), 6


def _base(kg: Fr, dims: tuple[int, int, int]) -> int:
    billed = max(kg, Fr(dims[0] * dims[1] * dims[2], 5000))
    return next(rate for top, rate in _BANDS_KG if billed <= top)


_BOXES = {"P": (Fr(4), (40, 30, 20)), "Q": (Fr(3), (50, 40, 30)), "R": (Fr(9), (30, 30, 30))}
_ALL3 = sum(_base(*b) for b in _BOXES.values()) * (1 + _FUEL)
_Q_FALL = (_base(*_BOXES["Q"]) - _base(Fr(3), (40, 30, 25))) * (1 + _FUEL)
_R_REMOTE = _base(*_BOXES["R"]) * (1 + _FUEL) + _REMOTE
assert (_ALL3, _Q_FALL, _R_REMOTE) == (Fr("79.52"), Fr("14.56"), Fr("30.64"))

# ---- set H07: van replacement
_KM_YR, _YEARS = 25000, 5
_VANS = {"Diesel": (32000, Fr(30, 100), Fr(8, 100) * Fr(150, 100) + Fr(6, 100)),
         "Electric": (46000, Fr(25, 100), Fr(20, 100) * Fr(20, 100) + Fr(3, 100))}


def _tco(kind: str, km_yr: int = _KM_YR, rebate: int = 0) -> Fr:
    price, resale, per_km = _VANS[kind]
    return price - rebate - price * resale + km_yr * _YEARS * per_km


_TCO_D, _TCO_E = _tco("Diesel"), _tco("Electric")
_CHEAPER = "Electric" if _TCO_E < _TCO_D else "Diesel"
_BREAK = min(k for k in range(1, 100000) if _tco("Electric", k) < _tco("Diesel", k))
_REB_SHARE = _tco("Electric", rebate=5000) / _TCO_D
_RS_OPTS = [("About 74%", Fr(74, 100)), ("About 85%", Fr(85, 100)), ("About 89%", Fr(89, 100)),
            ("About 96%", Fr(96, 100)), ("About 117%", Fr(117, 100))]
assert (_CHEAPER, _TCO_D - _TCO_E, _BREAK) == ("Electric", 1650, 22001)

# (set id, [(tab title, text)], [(diff, stem, key, four wrong options, computed key text, explanation)])
MSR: list[tuple[str, list[tuple[str, str]], list[tuple[int, str, str, list[str], str, str]]]] = [
    ("GM-MSR-H04",
     [("Roof and panels", "A school has 600 square metres of roof suitable for solar panels. Each panel takes up 2 "
       "square metres and is rated at 0.4 kW. On average, each kW of rating produces 1,100 kWh of electricity a "
       "year."),
      ("Costs and prices", "Installation costs $1,500 per kW of rating, plus a fixed connection fee of $6,000. The "
       "school uses 120,000 kWh of electricity a year and pays $0.25 per kWh for electricity from the grid. Any "
       "electricity the panels produce beyond the school's own use is sold to the grid at $0.05 per kWh."),
      ("Grant", "A state grant pays 30 percent of the installation cost, not including the connection fee, for "
       "systems of up to 100 kW. For a larger system the grant is the same amount as for a 100 kW system.")],
     [(6, "If the school covers all of its suitable roof with panels, what will the system cost the school after "
          "the grant?",
       "$141,000", ["$132,000", "$135,000", "$126,000", "$186,000"], _usd(_net_cost(_FULL_KW)),
       "300 panels × 0.4 kW = 120 kW. Installation is 120 × 1,500 = $180,000, plus $6,000. The grant is capped at "
       "30% of 100 × 1,500 = $45,000, so the cost is 186,000 - 45,000 = $141,000. Ignoring the cap gives "
       "$132,000."),
      (6, "For a 100 kW system, how long would the annual savings on electricity take to repay the system's cost "
          "after the grant?",
       _PB_KEY, [o for o in _PB_OPTS if o != _PB_KEY], _PB_KEY,
       "A 100 kW system costs 150,000 + 6,000 - 45,000 = $111,000. It produces 110,000 kWh, all used by the "
       "school, saving 110,000 × 0.25 = $27,500 a year: about 4.04 years. Leaving out the grant gives about 5.7 "
       "years."),
      (7, "Counting both the electricity it no longer has to buy and any electricity it sells to the grid, how much "
          "more would the school gain each year with the full-roof system than with a 100 kW system?",
       "$3,100", ["$5,500", "$2,500", "$30,600", "$4,400"], _usd(_SAV_GAP),
       "The full roof produces 132,000 kWh: 120,000 used ($30,000) and 12,000 sold ($600), $30,600 in all. The 100 "
       "kW system saves $27,500 and sells nothing. The gap is $3,100; valuing every kWh at $0.25 gives the trap $5,500, and $30,600 is the full-roof gain itself.")]),
    ("GM-MSR-H05",
     [("Hiring funnel", "Of the people who apply for an engineering job at a firm, 40 percent pass the CV screen. Of "
       "those, 50 percent pass a phone interview. Of those, 50 percent receive an offer after an on-site interview, "
       "and 80 percent of offers are accepted."),
      ("Costs", "Each job posting costs $2,000 and brings in 100 applicants. Screening a CV costs $10 per applicant, "
       "a phone interview costs $60 per candidate and an on-site interview costs $400 per candidate. A posting "
       "must be bought whole."),
      ("Proposal", "An agency would screen CVs for $15 per applicant instead of $10. Because its screening is more "
       "careful, 60 percent of candidates who pass its screen would pass the phone interview. The CV pass rate and "
       "every other rate and cost would not change. The firm wants at least 12 expected hires this quarter.")],
     [(6, "Without the agency, what is the least number of postings the firm must buy to expect at least 12 hires, "
          "and what would the expected total hiring cost be?",
       "2 postings, $26,800", ["1 posting, $13,400", "2 postings, $20,100", "3 postings, $40,200",
                               "2 postings, $22,800"],
       f"{_POSTS} postings, {_usd(_POST_COST)}",
       "Each applicant yields 0.4 × 0.5 × 0.5 × 0.8 = 0.08 hires, so 12 hires need 150 applicants: 2 postings. "
       "With 200 applicants: adverts $4,000, screening $2,000, 80 phone interviews $4,800 and 40 on-site interviews "
       "$16,000, for $26,800. Costing only 150 applicants gives $20,100."),
      (6, "Under the proposal, what would the expected cost per hire be for a single posting, to the nearest "
          "dollar?",
       "$1,615", ["$1,675", "$1,292", "$1,396", "$1,550"], _usd(Fr(round(_AG_CPH))),
       "100 applicants: 40 phone interviews, 24 on-site interviews and 24 × 0.5 × 0.8 = 9.6 hires. Cost: 2,000 + "
       "1,500 + 2,400 + 9,600 = $15,500, or about $1,615 per hire. Without the agency it is 13,400/8 = $1,675."),
      (6, "Under the proposal, what is the least number of applicants the firm would need in order to expect at "
          "least 12 hires?",
       "125", ["100", "120", "150", "200"], str(_AG_APPS),
       "Each applicant now yields 0.4 × 0.6 × 0.5 × 0.8 = 0.096 hires, and 12/0.096 = 125. Without the agency the "
       "firm needs 150.")]),
    ("GM-MSR-H06",
     [("Rate card", "A courier charges a base rate by billed weight: up to 2 kg, $8; over 2 kg up to 5 kg, $14; "
       "over 5 kg up to 10 kg, $22; over 10 kg up to 20 kg, $35. The billed weight of a parcel is the greater of "
       "its actual weight and its volume weight, which is its length × width × height in centimetres divided by "
       "5,000."),
      ("Surcharges", "A fuel surcharge of 12 percent is added to the base rate of every parcel. Delivery to a "
       "remote address adds a flat $6 per parcel, which is not subject to the fuel surcharge."),
      ("Order", "A customer is sending three boxes. Box P weighs 4 kg and measures 40 × 30 × 20 cm. Box Q weighs "
       "3 kg and measures 50 × 40 × 30 cm. Box R weighs 9 kg and measures 30 × 30 × 30 cm.")],
     [(6, "What is the total charge for sending boxes P, Q and R to an address that is not remote?",
       "$79.52", ["$56.00", "$71.00", "$80.64", "$73.92"], _usd(_ALL3),
       "Volume weights: P 4.8 kg, Q 12 kg, R 5.4 kg. Billed weights: P 4.8 ($14), Q 12 ($35), R 9 ($22). "
       "71 × 1.12 = $79.52. Using actual weights gives 50 × 1.12 = $56.00."),
      (6, "If box Q were repacked into a box measuring 40 × 30 × 25 cm, with its weight unchanged, by how much would "
          "the charge for sending box Q fall?",
       "$14.56", ["$13.00", "$21.28", "$23.52", "$6.72"], _usd(_Q_FALL),
       "The new volume weight is 30,000/5,000 = 6 kg, so the base rate falls from $35 to $22. With the fuel "
       "surcharge, the fall is 13 × 1.12 = $14.56. Billing on the 3 kg actual weight gives the trap 21 × 1.12."),
      (6, "What is the charge for sending box R alone to a remote address?",
       "$30.64", ["$31.36", "$24.64", "$28.00", "$46.48"], _usd(_R_REMOTE),
       "R is billed on its actual 9 kg: $22. 22 × 1.12 = $24.64, plus the $6 remote fee, which is not "
       "surcharged: $30.64. Surcharging the remote fee too gives $31.36.")]),
    ("GM-MSR-H07",
     [("Vans", "A diesel van costs $32,000 and can be resold after 5 years for 30 percent of its price. An electric "
       "van costs $46,000 and can be resold after 5 years for 25 percent of its price."),
      ("Running costs", "The diesel van uses 8 litres of fuel per 100 km, at $1.50 per litre, and maintenance costs "
       "$0.06 per km. The electric van uses 20 kWh per 100 km, at $0.20 per kWh, and maintenance costs $0.03 per "
       "km."),
      ("Fleet policy", "Each van is driven 25,000 km a year. The fleet manager compares the 5-year total cost of "
       "each type: purchase price, minus resale value, plus 5 years of running costs. A government rebate of $5,000 "
       "off the purchase price of each electric van has been proposed; resale value would still be 25 percent of "
       "the $46,000 price.")],
     [(6, "Without the rebate, which type of van has the lower 5-year total cost, and by how much?",
       "Electric, $1,650", ["Diesel, $1,650", "Electric, $13,750", "Diesel, $14,000", "Diesel, $12,100"],
       f"{_CHEAPER}, {_usd(abs(_TCO_D - _TCO_E))}",
       "Diesel: 32,000 - 9,600 + 125,000 × (0.12 + 0.06) = 22,400 + 22,500 = $44,900. Electric: 46,000 - 11,500 + "
       "125,000 × (0.04 + 0.03) = 34,500 + 8,750 = $43,250. Electric is $1,650 cheaper."),
      (7, "Without the rebate, what is the least whole number of kilometres a year that each van must be driven for "
          "the electric van's 5-year total cost to be lower than the diesel van's?",
       "22,001", ["20,001", "22,000", "24,201", "110,001"], f"{_BREAK:,}",
       "The electric van costs 34,500 - 22,400 = $12,100 more before running costs and saves 0.18 - 0.07 = $0.11 "
       "per km, so it needs more than 110,000 km over 5 years: more than 22,000 km a year, so 22,001."),
      (6, "With the rebate, the electric van's 5-year total cost would be closest to what percentage of the diesel "
          "van's?",
       _closest(_REB_SHARE, _RS_OPTS), [s for s, _v in _RS_OPTS if s != _closest(_REB_SHARE, _RS_OPTS)],
       _closest(_REB_SHARE, _RS_OPTS),
       "With the rebate the electric total is 43,250 - 5,000 = $38,250, and 38,250/44,900 is about 85%. Ignoring "
       "the rebate gives about 96%, and dividing the other way gives about 117%.")]),
]


# ====================================================================== build
def _mark(item: dict[str, Any], how: str, check: str | None = None) -> None:
    item["validation_results"]["key_verified_by"] = how
    if check:
        item["validation_results"]["check"] = check


def build() -> Bank:
    bank = Bank("gmat", seed=2026_11_35, written_tag="U", gen_tag="T")
    rng = bank.rng
    for diff, stem, t1, t2, domain, big, q, f1, f2, key, expl in DS:
        cases = list(domain())
        computed = ds_key(cases, q, f1, f2)
        assert computed == key, (stem, computed, key)
        note = f"di_hard2: ds_key over {len(cases):,} enumerated cases"
        if big is not None:
            more = list(big())
            assert ds_key(more, q, f1, f2) == key, (stem, "key depends on the domain bound")
            note += f", same key over {len(more):,}"
        assert 6 <= diff <= 7, stem
        item = bank.written("GM-DI-01", diff, "data_sufficiency", f"{stem}\n\n(1) {t1}\n(2) {t2}", key, expl,
                            options=list(DS_OPTIONS), calculator_allowed=True)
        _mark(item, CHECKED, note)
    for diff, intro, head, rows, statements in TA:
        st = list(statements)
        assert len(st) == 3 and all(isinstance(v, bool) for _t, v in st), intro
        assert all(len(r) == len(head) for r in rows), intro
        rng.shuffle(st)
        key = "|".join("Y" if v else "N" for _t, v in st)
        expl = " ".join(f"{t}: {'Yes' if v else 'No'}." for t, v in st)
        item = bank.written("GM-DI-02", diff, "table_analysis",
                            f"{intro}\n\nFor each statement, select Yes if it is true based on the information in "
                            "the table. Otherwise select No.", key, expl,
                            table=[head, *rows], statements=[t for t, _v in st], statement_options=["Yes", "No"],
                            calculator_allowed=True)
        _mark(item, CHECKED, "di_hard2: statements evaluated in code")
    for diff, intro, stem, svg, alt, blanks, expl in GI:
        out, letters = [], []
        for label, (opts, correct) in zip(("i", "ii"), blanks, strict=True):
            assert correct in opts and len(set(opts)) == len(opts), (stem, correct)
            letters.append(LETTERS[opts.index(correct)])
            out.append({"label": label, "options": opts, "correct": correct, "correct_letter": letters[-1]})
        item = bank.written("GM-DI-03", diff, "graphics_interpretation", f"{intro}\n\n{stem}", "|".join(letters),
                            expl, blanks=out, figure={"asset": "inline-svg", "svg": svg, "alt_text": alt},
                            calculator_allowed=True)
        _mark(item, CHECKED, "di_hard2: drop-downs computed from the plotted data")
    for diff, stem, cols, opts, test, expl in TPQ:
        pairs = [(i, j) for i, u in enumerate(opts) for j, v in enumerate(opts) if test(u, v)]
        assert len(pairs) == 1 and len(set(opts)) == len(opts) <= len(LETTERS), (stem, pairs)
        i, j = pairs[0]
        item = bank.written("GM-DI-04", diff, "two_part_analysis", stem, f"{LETTERS[i]}|{LETTERS[j]}", expl,
                            options=lettered(opts), columns=cols, calculator_allowed=True)
        _mark(item, CHECKED, "di_hard2: tried every pair of options")
    for diff, stem, cols, opts, (k1, k2), expl in TPV:
        a, b = opts[k1], opts[k2]
        shown = list(opts)
        rng.shuffle(shown)
        item = bank.written("GM-DI-04", diff, "two_part_analysis", stem,
                            f"{LETTERS[shown.index(a)]}|{LETTERS[shown.index(b)]}", expl,
                            options=lettered(shown), columns=cols, calculator_allowed=True)
        if opts == _CON_OPTS:
            _mark(item, CHECKED, "di_hard2: must/cannot checked over every case")
        else:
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
            _mark(item, CHECKED, "di_hard2: numeric answer recomputed from the tab data")
    return bank


__all__ = ["build"]

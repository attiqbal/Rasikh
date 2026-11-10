"""Hand-written hard GRE Quantitative drafts (difficulty 6-7), each key re-computed here.

The generated templates are thin at the hard end, so these add distinct hard items for the
harder part 2. Every item carries `computed`: the answer worked out in Python at build time.
`build()` asserts it equals the written key, so a wrong key stops the build.
"""
import math
from fractions import Fraction as Fr
from itertools import combinations

from common import LETTERS, QC_OPTIONS, Bank, lettered, qc_key


def _divisors(n: int) -> int:
    return sum(1 for d in range(1, n + 1) if n % d == 0)


def _is_prime(n: int) -> bool:
    return n > 1 and all(n % p for p in range(2, math.isqrt(n) + 1))


def _sd(xs: list[float]) -> float:
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


SALES = ("Sales by region, in thousands of units\n\n"
         "Region | 2024 | 2025\nNorth | 240 | 300\nSouth | 180 | 162\n"
         "East | 300 | 330\nWest | 80 | 108")
_S24, _S25 = {"North": 240, "South": 180, "East": 300, "West": 80}, \
    {"North": 300, "South": 162, "East": 330, "West": 108}


# Multiple choice: (skill, diff, stem, options in display order, key text, computed, explanation[, stimulus])
MC = [
    ("GRE-QR-01", 6, "How many positive integers less than 1,000 are divisible by neither 6 nor 15?",
     ["767", "799", "800", "833", "867"], "800",
     sum(1 for n in range(1, 1000) if n % 6 and n % 15),
     "Divisible by 6: 166. By 15: 66. By both (by 30): 33. Either: 166 + 66 - 33 = 199. "
     "Neither: 999 - 199 = 800."),
    ("GRE-QR-01", 6, "How many positive divisors does 720 have?",
     ["24", "30", "28", "36", "32"], "30", _divisors(720),
     "720 = 2^4 × 3^2 × 5, so it has (4 + 1)(2 + 1)(1 + 1) = 30 divisors."),
    ("GRE-QR-02", 6, "The price of a jacket rises by 25 percent, then falls by 20 percent, then rises "
     "by 10 percent. What is the overall change in price?",
     ["A 5% decrease", "No change", "A 5% increase", "A 10% increase", "A 15% increase"],
     "A 10% increase", f"A {(Fr(5, 4) * Fr(4, 5) * Fr(11, 10) - 1) * 100}% increase",
     "Multiply the factors: 1.25 × 0.80 × 1.10 = 1.10, a 10 percent increase overall."),
    ("GRE-QR-03", 6, "How many integers x satisfy |2x - 5| < 7?",
     ["6", "7", "8", "11", "12"], "6", sum(1 for x in range(-50, 50) if abs(2 * x - 5) < 7),
     "-7 < 2x - 5 < 7 gives -1 < x < 6, so x = 0, 1, 2, 3, 4 or 5: six integers."),
    ("GRE-QR-04", 6, "If 2^(x + 3) - 2^x = 112, what is the value of x?",
     ["4", "5", "6", "7", "8"], "4", next(x for x in range(20) if 2 ** (x + 3) - 2 ** x == 112),
     "2^(x + 3) - 2^x = 2^x (8 - 1) = 7 × 2^x = 112, so 2^x = 16 and x = 4."),
    ("GRE-QR-04", 6, "If f(x) = 2x + 1 and g(x) = x^2 - 3, what is f(g(2)) - g(f(2))?",
     ["-21", "-19", "-17", "19", "25"], "-19",
     (2 * (2 ** 2 - 3) + 1) - ((2 * 2 + 1) ** 2 - 3),
     "g(2) = 1, so f(g(2)) = 3. f(2) = 5, so g(f(2)) = 22. The difference is 3 - 22 = -19."),
    ("GRE-QR-05", 6, "A right triangle has legs of length 9 and 12. What is the length of the "
     "altitude drawn to the hypotenuse?",
     ["6", "6.5", "7.2", "7.5", "8"], "7.2", 9 * 12 / math.hypot(9, 12),
     "The hypotenuse is 15. Twice the area is 9 × 12 = 108 = 15 × h, so h = 7.2."),
    ("GRE-QR-06", 7, "A committee of 4 is chosen from 5 men and 4 women. How many different "
     "committees include at least 2 women?",
     ["60", "66", "76", "80", "81"], "81",
     sum(1 for c in combinations(range(9), 4) if sum(1 for p in c if p >= 5) >= 2),
     "Two women: C(4,2) × C(5,2) = 60. Three: C(4,3) × 5 = 20. Four: 1. Total 81."),
    ("GRE-QR-06", 7, "Each value in the data set 2, 4, 6, 8, 10 is multiplied by 3, and then 5 is "
     "added to each result. What is the standard deviation of the new data set?",
     ["2√2", "6√2", "6√2 + 5", "12", "18"], "6√2",
     "6√2" if math.isclose(_sd([3 * x + 5 for x in (2, 4, 6, 8, 10)]), 6 * math.sqrt(2)) else "?",
     "Adding 5 does not change spread; multiplying by 3 triples it. The original standard "
     "deviation is √8 = 2√2, so the new one is 6√2."),
    ("GRE-QR-07", 6, "Which of the following is closest to (0.0049 × 3,980) / 0.21?",
     ["0.9", "9", "90", "900", "9,000"], "90",
     min((0.9, 9, 90, 900, 9000), key=lambda v: abs(v - 0.0049 * 3980 / 0.21)),
     "Estimate: 0.005 × 4,000 = 20, and 20 / 0.2 = 100. The exact value is about 92.9, closest to 90."),
    ("GRE-QR-08", 7, "Pipe A fills a tank in 6 hours and pipe B fills it in 9 hours. A drain empties "
     "the full tank in 12 hours. If the tank starts empty with both pipes and the drain open, "
     "how many hours does it take to fill?",
     ["27/7", "4", "9/2", "5", "36/7"], "36/7", 1 / (Fr(1, 6) + Fr(1, 9) - Fr(1, 12)),
     "Net rate = 1/6 + 1/9 - 1/12 = (6 + 4 - 3)/36 = 7/36 of the tank per hour, so 36/7 hours."),
    ("GRE-QR-10", 6, "By approximately what percent did total sales for the four regions increase "
     "from 2024 to 2025?",
     ["10%", "11.1%", "12.5%", "14.3%", "25%"], "12.5%",
     f"{(sum(_S25.values()) - sum(_S24.values())) * 100 / sum(_S24.values()):g}%",
     "Totals: 800 in 2024 and 900 in 2025. The increase is 100 / 800 = 12.5 percent.", SALES),
    ("GRE-QR-10", 7, "Which region had the greatest percent change in sales, in either direction, "
     "from 2024 to 2025?",
     ["North", "South", "East", "West", "North and West equally"], "West",
     max(_S24, key=lambda r: abs(_S25[r] - _S24[r]) / _S24[r]),
     "North +25%, South -10%, East +10%, West +35%. West changed the most, even though its "
     "change in units (28) was the smallest but one.", SALES),
    ("GRE-QR-11", 6, "Line k passes through (2, 5) and is perpendicular to the line "
     "y = (2/3)x + 1. What is the y-intercept of line k?",
     ["2", "5", "6.5", "7", "8"], "8", 5 - Fr(-3, 2) * 2,
     "The perpendicular slope is -3/2. y - 5 = -3/2 (x - 2) gives y = -1.5x + 8."),
]

# Quantitative comparison: (skill, diff, given, quantity A, quantity B, key, cases (A, B), explanation)
QC = [
    ("GRE-QR-01", 6, "n is a positive integer less than 100 that has exactly 3 positive divisors.",
     "The number of possible values of n", "4", "C",
     [(sum(1 for n in range(1, 100) if _divisors(n) == 3), 4)],
     "Only squares of primes have exactly 3 divisors: 4, 9, 25, 49. That is 4 values."),
    ("GRE-QR-02", 6, "x > 0", "x increased by 40% and then decreased by 40%", "0.84x", "C",
     [(Fr(14, 10) * Fr(6, 10) * x, Fr(84, 100) * x) for x in (1, 7, 50)],
     "1.4 × 0.6 = 0.84, so the quantities are equal for every positive x."),
    ("GRE-QR-03", 7, "x^2 - 5x + 6 < 0", "x", "2.5", "D",
     [(Fr(21, 10), Fr(5, 2)), (Fr(29, 10), Fr(5, 2)), (Fr(5, 2), Fr(5, 2))],
     "(x - 2)(x - 3) < 0 means 2 < x < 3. x can be below, at or above 2.5."),
    ("GRE-QR-04", 6, "", "3^40", "4^30", "A", [(3 ** 40, 4 ** 30)],
     "3^40 = (3^4)^10 = 81^10 and 4^30 = 2^60 = (2^6)^10 = 64^10. 81^10 is greater."),
    ("GRE-QR-05", 6, "A triangle has sides of length 7, 10 and x, where x is an integer.",
     "The number of possible values of x", "13", "C",
     [(sum(1 for x in range(1, 30) if 3 < x < 17), 13)],
     "The triangle inequality gives 3 < x < 17, so x = 4 to 16: 13 values."),
    ("GRE-QR-06", 6, "Two fair six-sided dice are rolled.", "The probability that the sum is 7",
     "The probability that the sum is at least 10", "C",
     [(Fr(sum(1 for a in range(1, 7) for b in range(1, 7) if a + b == 7), 36),
       Fr(sum(1 for a in range(1, 7) for b in range(1, 7) if a + b >= 10), 36))],
     "Sum 7: 6 of 36 outcomes. Sum at least 10: (4,6), (5,5), (6,4), (5,6), (6,5) and (6,6), "
     "also 6 of 36. The probabilities are equal."),
    ("GRE-QR-08", 6, "Ann paints a fence alone in 4 hours. Ann and Bo together paint it in 2.4 hours.",
     "The number of hours Bo takes alone", "6", "C",
     [(1 / (1 / Fr(12, 5) - Fr(1, 4)), 6)],
     "Bo's rate = 1/2.4 - 1/4 = 5/12 - 3/12 = 1/6 of the fence per hour, so 6 hours."),
    ("GRE-QR-09", 6, "x < y < 0", "x^2", "xy", "A",
     [(x * x, x * y) for x, y in ((-5, -1), (-2, -1), (-Fr(1, 2), -Fr(1, 3)))],
     "x^2 - xy = x(x - y). Both x and x - y are negative, so the product is positive."),
    ("GRE-QR-09", 7, "p is a prime number greater than 2.", "The remainder when p^2 is divided by 8",
     "1", "C", [(p * p % 8, 1) for p in range(3, 200) if _is_prime(p)],
     "An odd number is 2k + 1, and (2k + 1)^2 = 4k(k + 1) + 1. k(k + 1) is even, so the "
     "remainder is 1."),
    ("GRE-QR-09", 6, "x > 0", "x / (x + 1)", "(x + 1) / (x + 2)", "B",
     [(Fr(x) / (x + 1), Fr(x + 1) / (x + 2)) for x in (Fr(1, 10), 1, 3, 1000)],
     "Cross-multiply: x(x + 2) = x^2 + 2x is less than (x + 1)^2 = x^2 + 2x + 1."),
    ("GRE-QR-11", 6, "", "The number of points (x, y) with integer coordinates on the circle "
     "x^2 + y^2 = 25", "12", "C",
     [(sum(1 for x in range(-5, 6) for y in range(-5, 6) if x * x + y * y == 25), 12)],
     "(±5, 0), (0, ±5), (±3, ±4) and (±4, ±3): 4 + 4 + 4 = 12 points."),
]

# Numeric entry: (skill, diff, stem, key, computed, explanation)
NE = [
    ("GRE-QR-01", 6, "What is the remainder when 3^47 is divided by 5?", "2", pow(3, 47, 5),
     "Powers of 3 end in a cycle of remainders 3, 4, 2, 1 mod 5. 47 = 4 × 11 + 3, so the "
     "remainder is the third in the cycle: 2."),
    ("GRE-QR-02", 6, "Solution A is 20% salt and solution B is 50% salt. How many litres of B must "
     "be added to 30 litres of A to make a mixture that is 30% salt?", "15",
     next(x for x in range(100) if Fr(6) + Fr(x, 2) == Fr(3, 10) * (30 + x)),
     "Salt: 6 + 0.5x = 0.3(30 + x), so 0.2x = 3 and x = 15."),
    ("GRE-QR-03", 6, "If 3x + 2y = 19 and 2x + 3y = 16, what is the value of x - y?", "3",
     next(x - y for x in range(-20, 20) for y in range(-20, 20)
          if 3 * x + 2 * y == 19 and 2 * x + 3 * y == 16),
     "Subtract the second equation from the first: x - y = 3."),
    ("GRE-QR-05", 7, "The interior angles of a convex polygon add up to 1,980 degrees. How many "
     "diagonals does the polygon have?", "65",
     (lambda n: n * (n - 3) // 2)(1980 // 180 + 2),
     "(n - 2) × 180 = 1,980 gives n = 13. Diagonals: 13 × 10 / 2 = 65."),
    ("GRE-QR-06", 7, "The data set 3, 7, 7, 10, x has a mean equal to its median, and x is greater "
     "than 7. What is x?", "8",
     next(x for x in range(8, 100) if Fr(27 + x, 5) == sorted([3, 7, 7, 10, x])[2]),
     "With x > 7 the median is 7, so (27 + x)/5 = 7 and x = 8."),
    ("GRE-QR-07", 6, "What is the value of (1/3 + 1/4) / (1/3 - 1/4)?", "7",
     (Fr(1, 3) + Fr(1, 4)) / (Fr(1, 3) - Fr(1, 4)),
     "(7/12) / (1/12) = 7."),
    ("GRE-QR-08", 6, "A car drives from A to B at 60 km per hour and returns along the same road at "
     "40 km per hour. What is its average speed, in km per hour, for the round trip?", "48",
     Fr(2 * 120, Fr(120, 60) + Fr(120, 40)),
     "Use any distance, say 120 km each way: 2 hours out, 3 hours back. 240 km / 5 hours = 48."),
]

# Multi-select: (skill, diff, stem, option values, test, explanation)
MS = [
    ("GRE-QR-03", 6, "Which of the following values of x satisfy x^3 - 4x = 0? Indicate all such values.",
     [-2, -1, 0, 1, 2, 4], lambda x: x ** 3 - 4 * x == 0,
     "x(x - 2)(x + 2) = 0, so x = -2, 0 or 2."),
    ("GRE-QR-01", 7, "Which of the following are factors of 2^4 × 3^3 × 7? Indicate all such numbers.",
     [12, 27, 42, 81, 112, 98], lambda d: (2 ** 4 * 3 ** 3 * 7) % d == 0,
     "12 = 2^2 × 3, 27 = 3^3, 42 = 2 × 3 × 7 and 112 = 2^4 × 7 divide it. 81 = 3^4 needs four "
     "3s and 98 = 2 × 7^2 needs two 7s."),
]


def _same(key: str, computed: object) -> bool:
    if isinstance(computed, str):
        return computed == key
    try:
        return Fr(key.replace(",", "")) == Fr(computed).limit_denominator(10**6)  # type: ignore[arg-type]
    except (ValueError, TypeError):
        return False


def build() -> Bank:
    bank = Bank("gre", seed=2026_11_13)
    for row in MC:
        skill, diff, stem, opts, key, computed, expl = row[:7]
        assert key in opts and len(set(opts)) == len(opts), stem
        assert _same(key, computed), (stem, key, computed)
        extra = {"stimulus": row[7]} if len(row) > 7 else {}
        item = bank.written(skill, diff, "multiple_choice", stem, LETTERS[opts.index(key)], expl,
                            options=lettered(opts), calculator_allowed=True, **extra)
        item["validation_results"]["key_verified_by"] = "computed in quant_hard_gre.py; needs subject review"
    for skill, diff, given, qa, qb, key, cases, expl in QC:
        assert qc_key(cases) == key, (qa, key)
        stem = "Compare the two quantities.\n\n" + (f"{given}\n\n" if given else "") + \
            f"Quantity A: {qa}\nQuantity B: {qb}"
        item = bank.written(skill, diff, "quantitative_comparison", stem, key, expl,
                            options=list(QC_OPTIONS), calculator_allowed=True)
        item["validation_results"]["key_verified_by"] = "computed in quant_hard_gre.py; needs subject review"
    for skill, diff, stem, key, computed, expl in NE:
        assert _same(key, computed), (stem, key, computed)
        item = bank.written(skill, diff, "numeric_entry", stem, key, expl,
                            accepted_answers=[key], calculator_allowed=True)
        item["validation_results"]["key_verified_by"] = "computed in quant_hard_gre.py; needs subject review"
    for skill, diff, stem, values, test, expl in MS:
        key = ",".join(LETTERS[i] for i, v in enumerate(values) if test(v))
        assert key, stem
        item = bank.written(skill, diff, "multi_select", stem, key, expl,
                            options=lettered([str(v) for v in values]), select_count="any",
                            calculator_allowed=True)
        item["validation_results"]["key_verified_by"] = "computed in quant_hard_gre.py; needs subject review"
    return bank

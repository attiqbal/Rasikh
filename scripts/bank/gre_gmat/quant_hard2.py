"""Second set of hand-written hard quantitative drafts (difficulty 6-7) for GRE and GMAT.

Hard items are the thinnest band, and the harder part 2 / adaptive top bands need more. Every
item carries `computed`: the answer worked out in Python at build time, and the build asserts it
equals the written key, so a wrong key stops the build. Each multiple-choice item has at least one
distractor equal to the result of a named wrong method; the explanation says which.

GMAT Focus has no geometry, so the GMAT list has none, and its numbers are workable by hand.
"""
import math
from fractions import Fraction as Fr
from itertools import combinations, permutations, product

from common import LETTERS, QC_OPTIONS, Bank, accepted_forms, lettered, qc_key

VERIFIED = "computed in quant_hard2.py; needs subject review"


def _divisors(n: int) -> int:
    return sum(1 for d in range(1, n + 1) if n % d == 0)


def _sd(xs: list[float]) -> float:
    m = sum(xs) / len(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / len(xs))


def _median(xs: list) -> Fr:
    s, n = sorted(xs), len(xs)
    return Fr(s[n // 2]) if n % 2 else Fr(s[n // 2 - 1] + s[n // 2], 2)


def _pick(label: str, ok: bool) -> str:
    """Return the label only when the numeric check behind it holds."""
    return label if ok else "?"


def _units(n: int) -> int:
    return n % 10


# ---------------------------------------------------------------- GRE ----------------------

BOOKS = ("Books read last month by 30 members of a reading club\n\n"
         "Books | Members\n1 | 8\n2 | 4\n3 | 3\n4 | 6\n5 | 9")
_BOOKS = [1] * 8 + [2] * 4 + [3] * 3 + [4] * 6 + [5] * 9

BUDGET = ("Spending of the town of Larkford, by department\n\n"
          "Department | 2024 share | 2025 share\nEducation | 35% | 32%\nHealth | 20% | 22%\n"
          "Transport | 15% | 16%\nSafety | 18% | 18%\nOther | 12% | 12%\n\n"
          "Total spending: $40 million in 2024 and $45 million in 2025.")
_B24 = {"Education": Fr(35, 100) * 40, "Health": Fr(20, 100) * 40, "Transport": Fr(15, 100) * 40,
        "Safety": Fr(18, 100) * 40, "Other": Fr(12, 100) * 40}
_B25 = {"Education": Fr(32, 100) * 45, "Health": Fr(22, 100) * 45, "Transport": Fr(16, 100) * 45,
        "Safety": Fr(18, 100) * 45, "Other": Fr(12, 100) * 45}

_ROOTS = [(7 + s * math.sqrt(49 - 12)) / 2 for s in (1, -1)]
_TRI_AREA = 0.5 * (4 * math.sqrt(3)) ** 2 * math.sin(math.pi / 3)

# Multiple choice: (skill, diff, stem, options in display order, key, computed, explanation[, stimulus])
GRE_MC = [
    ("GRE-QR-01", 6, "How many positive integers less than or equal to 200 have no common factor "
     "greater than 1 with 200?",
     ["60", "70", "80", "100", "120"], "80",
     sum(1 for n in range(1, 201) if math.gcd(n, 200) == 1),
     "200 = 2^3 × 5^2. Multiples of 2: 100. Multiples of 5: 40. Multiples of 10: 20. Sharing a "
     "factor: 100 + 40 - 20 = 120, so 200 - 120 = 80 share none. Trap: 60 comes from subtracting "
     "100 and 40 without adding back the 20 multiples of 10; 120 is the count that do share a factor."),
    ("GRE-QR-01", 6, "What is the units digit of 7^83 + 3^61?",
     ["0", "1", "4", "6", "9"], "6", _units(pow(7, 83, 10) + pow(3, 61, 10)),
     "Units digits of powers of 7 cycle 7, 9, 3, 1, and 83 leaves remainder 3 on division by 4, "
     "so 7^83 ends in 3. Powers of 3 cycle 3, 9, 7, 1, and 61 leaves remainder 1, so 3^61 ends in 3. "
     "3 + 3 = 6. Trap: 0 comes from adding the bases' units digits, 7 + 3."),
    ("GRE-QR-01", 7, "What is the greatest integer n such that 3^n is a factor of 30! "
     "(the product of the integers from 1 to 30)?",
     ["9", "10", "12", "13", "14"], "14",
     max(n for n in range(40) if math.factorial(30) % 3 ** n == 0),
     "Count factors of 3: 30/3 = 10 multiples of 3, 30/9 = 3 multiples of 9 add one more each, "
     "and 27 adds one more again. 10 + 3 + 1 = 14. Trap: 10 counts only the multiples of 3, and "
     "13 forgets the third factor of 3 in 27."),
    ("GRE-QR-01", 6, "When the positive integer n is divided by 9, the remainder is 5. What is the "
     "remainder when 4n is divided by 9?",
     ["1", "2", "4", "5", "8"], "2",
     {4 * n % 9 for n in range(5, 500, 9)}.pop() if len({4 * n % 9 for n in range(5, 500, 9)}) == 1 else -1,
     "4n leaves the same remainder as 4 × 5 = 20, and 20 = 2 × 9 + 2, so the remainder is 2. "
     "Trap: 5 assumes the remainder is unchanged by multiplying, and 20 is not a possible remainder."),
    ("GRE-QR-01", 6, "What is the least positive integer n such that 360n is the cube of an integer?",
     ["10", "15", "45", "75", "90"], "75",
     next(n for n in range(1, 10000) if round((360 * n) ** (1 / 3)) ** 3 == 360 * n),
     "360 = 2^3 × 3^2 × 5. A cube needs every exponent to be a multiple of 3, so n must supply "
     "one more 3 and two more 5s: n = 3 × 25 = 75. Trap: 15 adds one 3 and one 5, leaving 5^2 "
     "instead of 5^3, and 10 makes 3,600, which is a perfect square, not a cube."),
    ("GRE-QR-02", 6, "In a club the ratio of boys to girls is 5 to 3. After 12 more girls join and no "
     "one leaves, the ratio of boys to girls is 5 to 6. How many boys are in the club?",
     ["10", "12", "20", "24", "30"], "20",
     next(5 * k for k in range(1, 100) if Fr(5 * k, 3 * k + 12) == Fr(5, 6)),
     "Write boys = 5k and girls = 3k. Then 5k / (3k + 12) = 5/6 gives 30k = 15k + 60, so k = 4 and "
     "there are 20 boys. Trap: 12 is the original number of girls, and 24 is the number of girls "
     "after the new members join."),
    ("GRE-QR-02", 6, "A shop prices a lamp 60 percent above its cost. At a sale the lamp is offered at "
     "25 percent off the marked price, and members get a further 10 percent off the sale price. "
     "A member buys the lamp. What is the shop's profit as a percent of cost?",
     ["8%", "12%", "20%", "25%", "35%"], "8%",
     f"{(Fr(16, 10) * Fr(75, 100) * Fr(9, 10) - 1) * 100}%",
     "Multiply the factors: 1.6 × 0.75 × 0.9 = 1.08, a profit of 8 percent of cost. Trap: 25% "
     "adds and subtracts the percents (60 - 25 - 10), and 20% stops after the sale discount."),
    ("GRE-QR-02", 6, "A town's population grew by 20 percent in one year and fell by x percent the "
     "next year, ending at 96 percent of its starting size. What is x?",
     ["4", "16", "20", "24", "25"], "20", (1 - Fr(96, 100) / Fr(120, 100)) * 100,
     "1.2 × (1 - x/100) = 0.96 gives 1 - x/100 = 0.8, so x = 20. Trap: 24 treats the percents as "
     "additive (20 + 4), and 4 is simply the net loss in percentage points."),
    ("GRE-QR-02", 7, "For three positive numbers, a : b = 3 : 4 and b : c = 6 : 7. If "
     "a + b + c = 140, what is c?",
     ["36", "48", "49", "56", "70"], "56", Fr(140 * 14, 9 + 12 + 14),
     "Scale b to 12 in both ratios: a : b : c = 9 : 12 : 14, which has 35 parts, so one part is 4 "
     "and c = 56. Trap: 70 joins the ratios as 3 : 4 : 7 without rescaling b, giving c = 7/14 × 140."),
    ("GRE-QR-03", 6, "What is the sum of all values of x for which |x - 3| + |x + 2| = 7?",
     ["1", "2", "3", "4", "7"], "1",
     sum(Fr(x, 2) for x in range(-40, 40) if abs(Fr(x, 2) - 3) + abs(Fr(x, 2) + 2) == 7),
     "For x > 3 the equation is 2x - 1 = 7, so x = 4. For x < -2 it is -2x + 1 = 7, so x = -3. "
     "Between -2 and 3 the left side is always 5. The sum is 4 + (-3) = 1. Trap: 4 keeps only the "
     "solution from the case where both expressions are positive."),
    ("GRE-QR-03", 7, "The roots of x^2 - 7x + 3 = 0 are a and b. What is the value of a^2 + b^2?",
     ["43", "46", "49", "52", "55"], "43", round(sum(r * r for r in _ROOTS)),
     "a + b = 7 and ab = 3, so a^2 + b^2 = (a + b)^2 - 2ab = 49 - 6 = 43. Trap: 46 subtracts ab "
     "only once, and 49 forgets the cross term entirely."),
    ("GRE-QR-03", 6, "If 3 ≤ x ≤ 7 and -4 ≤ y ≤ 2, what is the least possible value of xy?",
     ["-28", "-14", "-12", "-8", "6"], "-28",
     min(Fr(x, 2) * Fr(y, 2) for x in range(6, 15) for y in range(-8, 5)),
     "The product is most negative when x is as large as possible and y as negative as possible: "
     "7 × (-4) = -28. Trap: -12 pairs the smallest x with the smallest y, and -14 uses x = 7 with "
     "y = -2."),
    ("GRE-QR-04", 6, "If 4^x = 9, what is the value of 8^x?",
     ["9", "13.5", "18", "24", "27"], "27", round(8 ** (math.log(9) / math.log(4)), 9),
     "4^x = (2^x)^2 = 9, so 2^x = 3 and 8^x = (2^x)^3 = 27. Trap: 13.5 multiplies 9 by 3/2 instead "
     "of raising it to the power 3/2, and 18 doubles 9 because 8 is twice 4."),
    ("GRE-QR-04", 7, "The function f is defined by f(x) = ax + b, where a > 0. If f(f(x)) = 9x + 8 "
     "for all x, what is f(5)?",
     ["-19", "11", "15", "17", "23"], "17",
     next(a * 5 + b for a in range(1, 10) for b in range(-20, 20) if a * a == 9 and a * b + b == 8),
     "f(f(x)) = a(ax + b) + b = a^2 x + ab + b. So a^2 = 9 with a > 0 gives a = 3, and 4b = 8 "
     "gives b = 2. f(5) = 17. Trap: -19 uses a = -3, b = -4, which the condition a > 0 rules out."),
    ("GRE-QR-05", 7, "A square is inscribed in a circle of radius 6, and a smaller circle is "
     "inscribed in the square. What is the area of the region inside the square but outside the "
     "smaller circle?",
     ["72 - 18π", "72 - 36π", "144 - 36π", "36π - 72", "18π"], "72 - 18π",
     _pick("72 - 18π", math.isclose((6 * math.sqrt(2)) ** 2 - math.pi * (3 * math.sqrt(2)) ** 2,
                                    72 - 18 * math.pi)),
     "The square's diagonal is 12, so its side is 6√2 and its area 72. The small circle's radius is "
     "half the side, 3√2, so its area is 18π. Trap: 72 - 36π uses the large circle's radius 6, and "
     "144 - 36π takes the square's side to be the diameter 12."),
    ("GRE-QR-05", 7, "An equilateral triangle is inscribed in a circle of radius 4. What is the area "
     "of the triangle?",
     ["8√3", "12√3", "16√3", "24√3", "48"], "12√3",
     _pick("12√3", math.isclose(_TRI_AREA, 12 * math.sqrt(3))),
     "The centre lies 2/3 of the way down each altitude, so the altitude is 6 and the side is "
     "6 × 2/√3 = 4√3. Area = (√3/4)(4√3)^2 = 12√3. Trap: 16√3 takes the side to be the diameter 8."),
    ("GRE-QR-05", 6, "A rectangle with sides 6 and 8 is inscribed in a circle. What is the area of the "
     "part of the circle that lies outside the rectangle?",
     ["25π - 96", "25π - 48", "36π - 48", "64π - 48", "100π - 48"], "25π - 48",
     _pick("25π - 48", math.isclose(math.pi * (math.hypot(6, 8) / 2) ** 2 - 48, 25 * math.pi - 48)),
     "The rectangle's diagonal, 10, is a diameter, so the radius is 5 and the circle's area 25π. "
     "Subtract the rectangle, 48. Trap: 100π - 48 uses the diagonal as the radius, and 64π - 48 "
     "uses the longer side."),
    ("GRE-QR-05", 7, "Points A, B and C lie on a circle with centre O and radius 9, and C is on the "
     "major arc AB. If angle ACB measures 40 degrees, what is the length of the minor arc AB?",
     ["π", "2π", "4π", "8π", "14π"], "4π",
     _pick("4π", math.isclose(2 * math.pi * 9 * (2 * 40) / 360, 4 * math.pi)),
     "An inscribed angle is half the central angle on the same arc, so angle AOB = 80 degrees and "
     "the arc is 80/360 × 18π = 4π. Trap: 2π treats the 40-degree inscribed angle as central, and "
     "14π is the major arc."),
    ("GRE-QR-06", 7, "What is the median number of books read by the 30 members?",
     ["3", "3.25", "3.5", "4", "5"], "3.5", _median(_BOOKS),
     "With 30 values the median is the mean of the 15th and 16th. Cumulative counts are 8, 12, 15, "
     "21, 30, so the 15th value is 3 and the 16th is 4: the median is 3.5. Trap: 3 is the middle of "
     "the list 1 to 5, ignoring the counts, and 5 is the mode.", BOOKS),
    ("GRE-QR-06", 6, "Class P has 20 students with an average score of 72. Class Q has an average of "
     "84. The two classes together average 79. How many students are in class Q?",
     ["14", "20", "24", "28", "35"], "28",
     next(n for n in range(1, 200) if Fr(20 * 72 + 84 * n, 20 + n) == 79),
     "Balance the deviations: 20 × (79 - 72) = n × (84 - 79), so 140 = 5n and n = 28. Trap: 20 "
     "assumes equal class sizes, and 14 inverts the ratio (20 × 5/7)."),
    ("GRE-QR-06", 7, "A bag holds 5 red and 3 blue marbles. Three marbles are drawn at random "
     "without replacement. What is the probability that at least one is blue?",
     ["5/28", "15/28", "387/512", "23/28", "25/28"], "23/28",
     Fr(sum(1 for c in combinations(range(8), 3) if any(i >= 5 for i in c)), math.comb(8, 3)),
     "P(no blue) = C(5,3)/C(8,3) = 10/56 = 5/28, so P(at least one blue) = 23/28. Trap: 387/512 "
     "is 1 - (5/8)^3, which treats the draws as made with replacement."),
    ("GRE-QR-06", 6, "How many four-digit even numbers have four different digits?",
     ["2,296", "2,320", "2,520", "2,800", "4,536"], "2,296",
     sum(1 for p in permutations(range(10), 4) if p[0] and p[3] % 2 == 0),
     "Ending in 0: 9 × 8 × 7 = 504. Ending in 2, 4, 6 or 8: 4 choices, then 8 for the first digit "
     "(not 0, not the last), then 8 × 7: 4 × 8 × 8 × 7 = 1,792. Total 2,296. Trap: 2,520 is "
     "5 × 9 × 8 × 7, which forgets that the first digit cannot be 0."),
    ("GRE-QR-06", 7, "In how many ways can 6 people sit in a row of 6 chairs if two of them, Pell and "
     "Quint, must not sit next to each other?",
     ["120", "240", "360", "480", "600"], "480",
     sum(1 for p in permutations(range(6)) if abs(p.index(0) - p.index(1)) != 1),
     "All seatings: 720. Seatings with the pair together: treat them as one block, 5! × 2 = 240. "
     "720 - 240 = 480. Trap: 240 is the count with the two together, and 600 subtracts only "
     "5! = 120, forgetting the pair can sit in either order."),
    ("GRE-QR-06", 7, "A bag holds 4 red and 6 green counters. Two are drawn at random without "
     "replacement. Given that at least one is red, what is the probability that both are red?",
     ["2/15", "1/5", "4/15", "1/3", "2/5"], "1/5",
     Fr(sum(1 for c in combinations(range(10), 2) if all(i < 4 for i in c)),
        sum(1 for c in combinations(range(10), 2) if any(i < 4 for i in c))),
     "P(both red) = 6/45. P(at least one red) = 1 - 15/45 = 30/45. The conditional probability is "
     "6/30 = 1/5. Trap: 2/15 is the unconditional probability of both red."),
    ("GRE-QR-07", 6, "Which of the following is greatest?",
     ["19/40", "7/15", "0.48", "25/52", "13/27"], "13/27",
     max(["19/40", "7/15", "0.48", "25/52", "13/27"], key=lambda s: Fr(s)),
     "Compare each with 1/2: 19/40 is 1/40 short, 7/15 is 1/30 short, 0.48 is 1/50 short, 25/52 "
     "is 1/52 short and 13/27 is 1/54 short. The smallest shortfall wins: 13/27. Trap: 25/52 looks "
     "biggest because its numerator and denominator are the largest."),
    ("GRE-QR-07", 6, "What is the value of √0.0016 + ∛0.008 + (0.5)^-2?",
     ["0.64", "4.06", "4.24", "4.6", "4.64"], "4.24",
     Fr(4, 100) + Fr(2, 10) + 4,
     "√0.0016 = 0.04, ∛0.008 = 0.2 and (0.5)^-2 = 4. The sum is 4.24. Trap: 4.6 takes √0.0016 as "
     "0.4, and 4.06 takes ∛0.008 as 0.02, both decimal-place slips."),
    ("GRE-QR-08", 6, "Ana can finish a job in 6 hours and Ben can finish it in 9 hours. They work "
     "together for 2 hours, then Ben leaves. How many more hours does Ana need to finish the job?",
     ["4/3", "2", "8/3", "3", "4"], "8/3", (1 - 2 * (Fr(1, 6) + Fr(1, 9))) * 6,
     "Together they do 1/6 + 1/9 = 5/18 per hour, so 10/18 = 5/9 in 2 hours. Ana does the "
     "remaining 4/9 at 1/6 per hour: 4/9 × 6 = 8/3 hours. Trap: 4 finishes the 4/9 at Ben's rate."),
    ("GRE-QR-08", 7, "Runners Ade and Bim start together at the same point of a 400-metre track and "
     "run in the same direction. Ade laps the track every 80 seconds and Bim every 100 seconds. "
     "After how many seconds does Ade first pass Bim?",
     ["400/9", "100", "180", "320", "400"], "400",
     Fr(400, Fr(400, 80) - Fr(400, 100)),
     "Speeds are 5 and 4 metres per second, so Ade gains 1 metre per second and needs 400 seconds "
     "to gain a full lap. Trap: 400/9 adds the speeds, which is the answer for opposite directions, "
     "and 180 adds the lap times."),
    ("GRE-QR-08", 7, "A tank holds 40 litres of a solution that is 25 percent acid. Some of the "
     "solution is drained and replaced with the same volume of pure acid, giving 40 litres that are "
     "40 percent acid. How many litres were drained?",
     ["6", "8", "10", "12", "16"], "8",
     next(Fr(x, 4) for x in range(1, 160) if 10 - Fr(25, 100) * Fr(x, 4) + Fr(x, 4) == 16),
     "Acid starts at 10 litres and must reach 16. Replacing x litres removes 0.25x of acid and adds "
     "x, a net gain of 0.75x = 6, so x = 8. Trap: 6 ignores the acid drained out, and 10 is the "
     "answer for adding pure acid without draining."),
    ("GRE-QR-10", 6, "By how much did Larkford's spending on Health increase from 2024 to 2025?",
     ["$0.4 million", "$0.8 million", "$0.9 million", "$1.5 million", "$1.9 million"],
     "$1.9 million", f"${float(_B25['Health'] - _B24['Health']):.1f} million",
     "Health: 20% of $40 million = $8 million; 22% of $45 million = $9.9 million. The increase is "
     "$1.9 million. Trap: $0.9 million applies the 2-point change in share to the 2025 total only.",
     BUDGET),
    ("GRE-QR-10", 7, "By approximately what percent did Larkford's spending on Education change "
     "from 2024 to 2025?",
     ["-3%", "-1.4%", "+0.4%", "+2.9%", "+12.5%"], "+2.9%",
     f"+{float((_B25['Education'] / _B24['Education'] - 1) * 100):.1f}%",
     "Education: $14 million in 2024 and 0.32 × 45 = $14.4 million in 2025, a rise of 0.4/14, about "
     "2.9 percent. Trap: -3% reads the fall in share (35% to 32%) as a fall in dollars, and +0.4% "
     "is the change in millions, not percent.", BUDGET),
    ("GRE-QR-10", 7, "Which department had the greatest percent increase in spending, in dollars, "
     "from 2024 to 2025?",
     ["Education", "Health", "Transport", "Safety", "Other"], "Health",
     max(_B24, key=lambda d: _B25[d] / _B24[d]),
     "Dollar ratios: Health 9.9/8 = 1.2375, Transport 7.2/6 = 1.2, Safety and Other 1.125, "
     "Education about 1.029. Health rose most. Trap: Transport looks close, but its share moved by "
     "only 1 point against Health's 2.", BUDGET),
    ("GRE-QR-11", 7, "A circle in the xy-plane has centre (3, -2) and passes through (7, 1). Which of "
     "the following points also lies on the circle?",
     ["(6, 0)", "(-1, 2)", "(3, 4)", "(-2, 1)", "(7, -5)"], "(7, -5)",
     next(p for p in ["(6, 0)", "(-1, 2)", "(3, 4)", "(-2, 1)", "(7, -5)"]
          if (lambda x, y: (x - 3) ** 2 + (y + 2) ** 2 == 25)(*map(int, p.strip("()").split(", ")))),
     "The radius is √(4^2 + 3^2) = 5. (7, -5) is 4 right and 3 down from the centre, so it is 5 "
     "away. Trap: (6, 0) is 3 across and 2 up, a total of 5 steps but only √13 away in a straight line."),
    ("GRE-QR-11", 6, "The line y = x - 5 meets the parabola y = x^2 - 6x + 5 at two points. What is "
     "the distance between those points?",
     ["3", "3√2", "5", "3√5", "6"], "3√2",
     _pick("3√2", math.isclose(math.dist((2, -3), (5, 0)), 3 * math.sqrt(2))
           and all(x - 5 == x * x - 6 * x + 5 for x in (2, 5))),
     "x - 5 = x^2 - 6x + 5 gives x^2 - 7x + 10 = 0, so x = 2 or 5, and the points are (2, -3) and "
     "(5, 0). The distance is √(9 + 9) = 3√2. Trap: 3 is only the horizontal gap."),
    ("GRE-QR-11", 6, "What is the area of the region enclosed by the graph of y = |x - 2| - 3 and "
     "the x-axis?",
     ["6", "9", "12", "15", "18"], "9", Fr(1, 2) * (5 - (-1)) * 3,
     "The graph is a V with vertex (2, -3) crossing the x-axis at x = -1 and x = 5. The triangle has "
     "base 6 and height 3, so its area is 9. Trap: 18 forgets the factor 1/2."),
]

# Quantitative comparison: (skill, diff, given, quantity A, quantity B, key, cases (A, B), explanation)
GRE_QC = [
    ("GRE-QR-09", 6, "n is a positive integer.", "The remainder when n^2 + n is divided by 2", "0", "C",
     [((n * n + n) % 2, 0) for n in range(1, 200)],
     "n^2 + n = n(n + 1), a product of consecutive integers, so it is always even."),
    ("GRE-QR-06", 7, "Set S: 10, 20, 30, 40, 50\nSet T: 10, 30, 30, 30, 50",
     "The standard deviation of set S", "The standard deviation of set T", "A",
     [(_sd([10, 20, 30, 40, 50]), _sd([10, 30, 30, 30, 50]))],
     "Both sets have mean 30 and range 40. Squared deviations: S has 400 + 100 + 0 + 100 + 400 = "
     "1,000; T has 400 + 0 + 0 + 0 + 400 = 800. S is more spread out. Same mean and range is the "
     "trap that suggests C."),
    ("GRE-QR-06", 7, "", "The number of different arrangements of the letters of BANANA",
     "The number of arrangements of the letters of ORANGE in which the three vowels are next to "
     "one another", "B",
     [(len(set(permutations("BANANA"))),
       sum(1 for p in permutations("ORANGE")
           if max(p.index(v) for v in "OAE") - min(p.index(v) for v in "OAE") == 2))],
     "BANANA: 6!/(3! × 2!) = 60. ORANGE with O, A, E as a block: 4! orders of the block and R, N, G, "
     "times 3! orders inside the block, 144. Quantity B is greater."),
    ("GRE-QR-05", 7, "A circle and a square have the same perimeter.", "The area of the circle",
     "The area of the square", "A",
     [(math.pi * r * r, (math.pi * r / 2) ** 2) for r in (1, 2.5, 10)],
     "With radius r the perimeter is 2πr, so the square's side is πr/2 and its area π^2 r^2/4, "
     "about 2.47r^2, less than πr^2, about 3.14r^2. For a fixed perimeter a circle encloses more."),
    ("GRE-QR-05", 6, "A triangle has sides of length 5, 12 and x, and the angle between the sides of "
     "length 5 and 12 is greater than 90 degrees.", "x", "13", "A",
     [(math.sqrt(25 + 144 - 120 * math.cos(math.radians(t))), 13) for t in (91, 120, 179)],
     "At exactly 90 degrees the third side would be 13. Opening the angle wider lengthens the "
     "opposite side, so x > 13."),
    ("GRE-QR-01", 6, "", "The number of zeros at the end of 100! (the product of the integers from "
     "1 to 100)", "24", "C",
     [(len(str(math.factorial(100))) - len(str(math.factorial(100)).rstrip("0")), 24)],
     "Count factors of 5: 100/5 = 20 and 100/25 = 4, so 24. Stopping at 20 is the trap."),
    ("GRE-QR-02", 6, "30 litres of a 12% salt solution are mixed with 20 litres of a 32% salt "
     "solution.", "The percent of salt in the mixture", "22", "B",
     [((Fr(12, 100) * 30 + Fr(32, 100) * 20) / 50 * 100, 22)],
     "Salt: 3.6 + 6.4 = 10 litres in 50, so 20 percent. The simple average of 12 and 32 is 22, but "
     "the larger volume is the weaker solution, so the mixture is below 22."),
    ("GRE-QR-04", 7, "", "2^30 + 2^30", "3^20", "B", [(2 ** 30 + 2 ** 30, 3 ** 20)],
     "2^30 + 2^30 = 2^31 = 2 × 1,024^3, about 2.1 × 10^9. 3^20 = 9^10 = 81^5, about 3.5 × 10^9. "
     "Comparing per power: 2^31 = 2 × 2^30 and 3^20 = (3^2)^10 = 9^10, which beats 8^10 = 2^30 by "
     "(9/8)^10, about 3.2, more than the factor 2."),
    ("GRE-QR-03", 7, "x^2 = 4x", "x", "2", "D", [(0, 2), (4, 2)],
     "x^2 - 4x = x(x - 4) = 0, so x = 0 or x = 4. Dividing both sides by x loses the root 0 and "
     "wrongly suggests A."),
    ("GRE-QR-08", 6, "Machine P makes 300 bolts in 5 hours and machine Q makes 300 bolts in 3 hours, "
     "each at a constant rate.", "The number of hours P and Q working together take to make 600 "
     "bolts", "4", "B", [(Fr(600, Fr(300, 5) + Fr(300, 3)), 4)],
     "Rates are 60 and 100 bolts per hour, 160 together, so 600 bolts take 3.75 hours. Averaging "
     "the times (4) is the trap."),
    ("GRE-QR-11", 7, "Line l in the xy-plane has positive slope and a negative y-intercept.",
     "The x-intercept of line l", "0", "A",
     [(Fr(-b, m), 0) for m in (Fr(1, 3), 1, 7) for b in (-5, Fr(-1, 2))],
     "y = mx + b with m > 0 and b < 0 crosses the x-axis at x = -b/m, a positive number."),
    ("GRE-QR-01", 7, "a and b are positive integers with ab = 72 and a < b. The greatest common "
     "divisor of a and b is 6.", "a + b", "30", "B",
     [(a + 72 // a, 30) for a in range(1, 72) if 72 % a == 0 and a < 72 // a and math.gcd(a, 72 // a) == 6],
     "Write a = 6m and b = 6n with m and n coprime. Then mn = 2, so a = 6 and b = 12, and a + b = 18. "
     "Only one pair works, so the answer is not D."),
]

# Numeric entry: (skill, diff, stem, key, computed, explanation)
GRE_NE = [
    ("GRE-QR-01", 7, "How many positive integers less than 500 leave a remainder of 2 when divided "
     "by 7 and a remainder of 3 when divided by 5?", "14",
     sum(1 for n in range(1, 500) if n % 7 == 2 and n % 5 == 3),
     "The first such number is 23, and the pattern repeats every 35: 23, 58, ..., 478. That is "
     "(478 - 23)/35 + 1 = 14 numbers."),
    ("GRE-QR-06", 6, "The mean of six numbers is 15. When one of the numbers is removed, the mean "
     "of the rest is 14. When a second number is then removed, the mean of the remaining four is "
     "15. What is the second number removed?", "10", 5 * 14 - 4 * 15,
     "Totals: 90, then 70, then 60. The first number removed is 20 and the second is 70 - 60 = 10."),
    ("GRE-QR-06", 7, "An integer is chosen at random from 1 to 60 inclusive. What is the probability "
     "that it is divisible by 4 or by 6 but not by both? Give your answer as a fraction.", "1/4",
     Fr(sum(1 for n in range(1, 61) if (n % 4 == 0) != (n % 6 == 0)), 60),
     "Divisible by 4: 15. By 6: 10. By both, that is by 12: 5. Exactly one: 15 + 10 - 2 × 5 = 15, "
     "and 15/60 = 1/4."),
    ("GRE-QR-05", 7, "Two circles have radii 9 and 3, and their centres are 10 units apart. A line is "
     "tangent to both circles, and both circles lie on the same side of it. What is the distance "
     "between the two points of tangency?", "8", math.sqrt(10 ** 2 - (9 - 3) ** 2),
     "Both radii are perpendicular to the tangent, so the tangent segment, the difference of the "
     "radii (6) and the line of centres (10) form a right triangle: √(100 - 36) = 8."),
    ("GRE-QR-08", 7, "A boat moves at 15 km per hour in still water. It travels 36 km downstream and "
     "36 km back upstream in a total of 5 hours. What is the speed of the current, in km per hour?",
     "3", next(c for c in range(1, 15) if Fr(36, 15 + c) + Fr(36, 15 - c) == 5),
     "36/(15 + c) + 36/(15 - c) = 5 gives 1,080 = 5(225 - c^2), so c^2 = 9 and c = 3."),
    ("GRE-QR-04", 6, "f(x) = x^2 - 2x and g(x) = f(x + 1) - f(x - 1). What is g(10)?", "36",
     (lambda f: f(11) - f(9))(lambda x: x * x - 2 * x),
     "f(11) = 99 and f(9) = 63, so g(10) = 36. In general g(x) = 4x - 4."),
    ("GRE-QR-10", 6, "Larkford's 2025 spending on Transport was what percent of its 2024 spending on "
     "Health?", "90", _B25["Transport"] / _B24["Health"] * 100,
     "Transport 2025: 0.16 × 45 = $7.2 million. Health 2024: 0.20 × 40 = $8 million. 7.2/8 = 90%."),
    ("GRE-QR-11", 6, "The vertex of the parabola y = 2x^2 - 12x + k lies on the line y = x + 1. "
     "What is k?", "22",
     next(k for k in range(-100, 100) if 2 * 9 - 12 * 3 + k == 3 + 1),
     "The vertex is at x = 12/4 = 3, where y = 18 - 36 + k = k - 18. On the line, y = 4, so k = 22."),
]

# Multi-select: (skill, diff, stem, [(option text, is correct)], explanation)
_S = [2, 5, 7, 10, 16]
GRE_MS = [
    ("GRE-QR-01", 7, "Which of the following could be the remainder when the square of an integer "
     "is divided by 12? Indicate all such remainders.",
     [(str(r), r in {n * n % 12 for n in range(12)}) for r in (0, 1, 3, 4, 6, 9)],
     "Squares of 0 to 11 leave remainders 0, 1, 4, 9 on division by 12, and every integer behaves "
     "like one of these. 3 and 6 never occur."),
    ("GRE-QR-06", 7, "The data set 2, 5, 7, 10, 16 has mean 8. If one of the following numbers is "
     "added to the set, which would make the standard deviation smaller? Indicate all such numbers.",
     [(str(x), _sd(_S + [x]) < _sd(_S)) for x in (1, 3, 6, 11, 13, 14)],
     "The variance is 114/5 = 22.8. A new value lowers the standard deviation only if its squared "
     "distance from the mean is under (6/5) × 22.8 = 27.36, that is, within about 5.2 of 8. So 3, 6, "
     "11 and 13 work; 1 and 14 do not."),
    ("GRE-QR-03", 7, "Which of the following values of x satisfy (x - 1)(x + 3)/(x - 4) > 0? "
     "Indicate all such values.",
     [(str(x), x != 4 and (x - 1) * (x + 3) * (x - 4) > 0) for x in (-4, -2, 0, 2, 4, 6)],
     "The sign changes at -3, 1 and 4. The expression is positive for -3 < x < 1 and for x > 4, so "
     "-2, 0 and 6 work. At x = 4 it is undefined."),
    ("GRE-QR-05", 7, "Two sides of a triangle have lengths 6 and 8. Which of the following could be "
     "the area of the triangle? Indicate all such areas.",
     [(str(a), 0 < a <= 24) for a in (6, 12, 20, 24, 25, 30)],
     "Area = (1/2)(6)(8) sin C, which can be any value above 0 up to 24, reached when the angle is "
     "90 degrees. So 6, 12, 20 and 24 are possible."),
    ("GRE-QR-02", 6, "x is 25 percent greater than y, and y is 20 percent less than z, where z > 0. "
     "Which of the following must be true? Indicate all such statements.",
     [(t, f(Fr(125, 100) * Fr(80, 100) * 100, Fr(80, 100) * 100, Fr(100))) for t, f in (
         ("x = z", lambda x, y, z: x == z),
         ("x is 20% greater than y", lambda x, y, z: x == Fr(12, 10) * y),
         ("z is 25% greater than y", lambda x, y, z: z == Fr(125, 100) * y),
         ("y = 0.75x", lambda x, y, z: y == Fr(3, 4) * x),
         ("x - y = 0.2z", lambda x, y, z: x - y == Fr(2, 10) * z),
         ("z is 20% greater than y", lambda x, y, z: z == Fr(12, 10) * y))],
     "x = 1.25 × 0.8z = z and y = 0.8z. So x = z, z = 1.25y and x - y = 0.2z. Reversing a 20% "
     "drop needs a 25% rise, so the 20% statements are false."),
]

# ---------------------------------------------------------------- GMAT ---------------------
# Problem solving only, no geometry, numbers workable by hand.
# (skill, diff, stem, options in display order, key, computed, explanation)


def _lcm(a: int, b: int) -> int:
    return a * b // math.gcd(a, b)


def _is_prime_gm(n: int) -> bool:
    return n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))


_EVEN_K = [k * (k + 1) * (k + 2) for k in range(2, 400, 2)]

GMAT_MC = [
    # GM-QR-01 number properties, sequences
    ("GM-QR-01", 7, "When the positive integer n is divided by 12 the remainder is 7, and when n is "
     "divided by 9 the remainder is 4. What is the remainder when n is divided by 36?",
     ["4", "7", "11", "28", "31"], "31",
     {n % 36 for n in range(1, 2000) if n % 12 == 7 and n % 9 == 4}.pop()
     if len({n % 36 for n in range(1, 2000) if n % 12 == 7 and n % 9 == 4}) == 1 else -1,
     "Numbers leaving remainder 7 on division by 12 are 7, 19, 31, ...; the first that leaves 4 on "
     "division by 9 is 31. Since 36 is the least common multiple of 12 and 9, every such n is 31 more "
     "than a multiple of 36. Trap: 11 adds the two remainders and 28 multiplies them."),
    ("GM-QR-01", 6, "How many positive factors of 2^3 × 3^2 × 5 are even?",
     ["6", "9", "12", "18", "24"], "18",
     sum(1 for d in range(1, 361) if 360 % d == 0 and d % 2 == 0),
     "All factors: 4 × 3 × 2 = 24. Odd factors use no 2: 3 × 2 = 6. Even factors: 24 - 6 = 18. "
     "Trap: 24 counts every factor, and 12 assumes half of them are even."),
    ("GM-QR-01", 7, "If k is an even positive integer, what is the greatest integer that must be a "
     "factor of k(k + 1)(k + 2)?",
     ["6", "12", "24", "48", "120"], "24",
     math.gcd(*_EVEN_K),
     "k and k + 2 are consecutive even numbers, so one of them is a multiple of 4 and their product "
     "is a multiple of 8. Three consecutive integers include a multiple of 3. So 24 always divides "
     "the product, and k = 2 gives exactly 24. Trap: 6 is the rule for any three consecutive "
     "integers, which ignores that k is even."),
    ("GM-QR-01", 6, "How many positive integers less than 100 have an odd number of positive "
     "factors?",
     ["9", "10", "18", "45", "50"], "9", sum(1 for n in range(1, 100) if _divisors(n) % 2),
     "Factors pair up as d and n/d, except when d = n/d, so only perfect squares have an odd count: "
     "1, 4, 9, ..., 81, which is 9 numbers. Trap: 50 counts odd numbers, and 10 includes 100."),
    ("GM-QR-01", 6, "What is the units digit of 13^41 × 17^22?",
     ["1", "3", "5", "7", "9"], "7", _units(pow(13, 41, 10) * pow(17, 22, 10)),
     "Units digits of powers of 3 cycle 3, 9, 7, 1; 41 leaves remainder 1 on division by 4, so "
     "13^41 ends in 3. Powers of 7 cycle 7, 9, 3, 1; 22 leaves remainder 2, so 17^22 ends in 9. "
     "3 × 9 = 27 ends in 7. Trap: 1 comes from 3 × 7 = 21, using the base digits without the cycles."),
    ("GM-QR-01", 6, "The least common multiple of the positive integers a and 24 is 120, and their "
     "greatest common divisor is 4. What is a?",
     ["5", "10", "20", "30", "40"], "20",
     [a for a in range(1, 500) if math.gcd(a, 24) == 4 and _lcm(a, 24) == 120][0]
     if len([a for a in range(1, 500) if math.gcd(a, 24) == 4 and _lcm(a, 24) == 120]) == 1 else -1,
     "For two positive integers, gcd × lcm = product, so 24a = 4 × 120 = 480 and a = 20. Check: "
     "gcd(20, 24) = 4. Trap: 5 is 120/24, and 40 has lcm 120 with 24 but gcd 8."),
    ("GM-QR-01", 6, "In an arithmetic sequence the 5th term is 17 and the 12th term is 45. What is "
     "the sum of the first 20 terms?",
     ["780", "800", "820", "840", "1,560"], "780",
     sum(1 + 4 * (i - 1) for i in range(1, 21)),
     "7 steps add 28, so the common difference is 4 and the first term is 17 - 16 = 1. The 20th term "
     "is 1 + 19 × 4 = 77, and the sum is 20 × (1 + 77)/2 = 780. Trap: 820 takes the 20th term as "
     "1 + 20 × 4 = 81, and 1,560 forgets to halve."),
    ("GM-QR-01", 7, "A sequence has a_1 = 1, a_2 = 3, and a_n = a_(n-1) + 2a_(n-2) for n ≥ 3. "
     "What is a_6?",
     ["21", "43", "53", "64", "85"], "43",
     (lambda s: [s.append(s[-1] + 2 * s[-2]) for _ in range(4)] and s[5])([1, 3]),
     "a_3 = 3 + 2 = 5, a_4 = 5 + 6 = 11, a_5 = 11 + 10 = 21, a_6 = 21 + 22 = 43. Trap: 21 is a_5, "
     "an off-by-one slip, and 85 is a_7."),
    ("GM-QR-01", 6, "What is the remainder when 2^100 is divided by 7?",
     ["1", "2", "3", "4", "6"], "2", pow(2, 100, 7),
     "Powers of 2 leave remainders 2, 4, 1 on division by 7, repeating every 3. 100 = 3 × 33 + 1, so "
     "the remainder is the first in the cycle, 2. Trap: 4 uses a cycle of length 4, as for units "
     "digits."),
    ("GM-QR-01", 6, "How many integers between 100 and 400 are multiples of 6 but not multiples "
     "of 9?",
     ["17", "33", "34", "39", "50"], "33",
     sum(1 for n in range(101, 400) if n % 6 == 0 and n % 9),
     "Multiples of 6 from 102 to 396: 50. Those that are also multiples of 9 are multiples of 18, "
     "from 108 to 396: 17. 50 - 17 = 33. Trap: 39 removes only the multiples of 54 (6 × 9), and "
     "50 removes nothing."),
    ("GM-QR-01", 7, "When 60!/30! is written as an integer, how many zeros does it end in? "
     "(n! is the product of the integers from 1 to n.)",
     ["7", "8", "12", "14", "21"], "7",
     (lambda v: len(str(v)) - len(str(v).rstrip("0")))(math.factorial(60) // math.factorial(30)),
     "60! has 12 + 2 = 14 factors of 5 and 30! has 6 + 1 = 7, so the quotient keeps 7, with more "
     "than enough 2s. Trap: 14 counts the zeros of 60! alone, and 21 adds the two counts "
     "instead of subtracting."),
    ("GM-QR-01", 6, "p and q are different prime numbers and p + q = 31. What is pq?",
     ["58", "120", "150", "238", "240"], "58",
     [p * (31 - p) for p in range(2, 16) if _is_prime_gm(p) and _is_prime_gm(31 - p)][0],
     "Two odd primes add to an even number, so one of p and q must be 2, and the other is 29: "
     "pq = 58. Trap: 240 = 15 × 16 and 238 = 14 × 17 use pairs that add to 31 but are not primes."),
    ("GM-QR-01", 7, "How many ordered pairs of positive integers (x, y) satisfy 1/x + 1/y = 1/6?",
     ["4", "5", "8", "9", "10"], "9",
     sum(1 for x in range(7, 100) if (6 * x) % (x - 6) == 0),
     "Clearing fractions gives xy - 6x - 6y = 0, so (x - 6)(y - 6) = 36. 36 has 9 positive "
     "factors, each giving one ordered pair. Trap: 5 counts unordered pairs."),
    # GM-QR-02 percents, ratios
    ("GM-QR-02", 6, "A salary is raised by 10 percent, then cut by 10 percent, then raised by 10 "
     "percent again. By what percent has the original salary changed overall?",
     ["1% increase", "8.9% increase", "9.9% increase", "10% increase", "11.1% increase"],
     "8.9% increase", f"{float((Fr(11, 10) * Fr(9, 10) * Fr(11, 10) - 1) * 100):.1f}% increase",
     "1.1 × 0.9 × 1.1 = 0.99 × 1.1 = 1.089, an increase of 8.9 percent. Trap: 10% treats the "
     "rise and the cut as cancelling, and 9.9% stops after 0.9 × 1.1."),
    ("GM-QR-02", 6, "A company raised a product's price by 25 percent, and its revenue from the "
     "product rose by 5 percent. By what percent did the number of units sold change?",
     ["-20%", "-18%", "-16%", "-15%", "+16%"], "-16%",
     f"{(Fr(105, 100) / Fr(125, 100) - 1) * 100}%",
     "Revenue = price × units, so units changed by a factor of 1.05/1.25 = 0.84, a 16 percent fall. "
     "Trap: -20% subtracts the percents, 5 - 25."),
    ("GM-QR-02", 7, "A 40-litre mixture contains milk and water in the ratio 3 : 5. How many litres "
     "of water must be added so that the ratio becomes 1 : 3?",
     ["5", "10", "15", "20", "25"], "20",
     next(x for x in range(0, 100) if Fr(15, 25 + x) == Fr(1, 3)),
     "Milk is 15 litres and water 25. Milk stays at 15, so water must reach 45: add 20. Trap: 5 "
     "reads 1 : 3 as milk to the whole mixture, making the total 45."),
    ("GM-QR-02", 7, "Alloy X is copper and zinc in the ratio 2 : 3 by weight, and alloy Y is copper "
     "and zinc in the ratio 3 : 7. How many kilograms of Y must be melted with 20 kilograms of X to "
     "give an alloy with copper and zinc in the ratio 1 : 2?",
     ["10", "20", "30", "40", "60"], "40",
     next(y for y in range(1, 200) if Fr(8 + Fr(3, 10) * y, 12 + Fr(7, 10) * y) == Fr(1, 2)),
     "X gives 8 kg copper and 12 kg zinc; y kg of Y gives 0.3y copper and 0.7y zinc. "
     "2(8 + 0.3y) = 12 + 0.7y gives 16 + 0.6y = 12 + 0.7y, so y = 40. Trap: 20 assumes equal "
     "weights of the two alloys."),
    ("GM-QR-02", 6, "Ana's salary is 20 percent greater than Ben's. By what percent is Ben's salary "
     "less than Ana's?",
     ["16 2/3%", "20%", "25%", "80%", "83 1/3%"], "16 2/3%",
     (lambda v: f"{v.numerator // v.denominator} {v - v.numerator // v.denominator}%")(
         (1 - 1 / Fr(12, 10)) * 100),
     "If Ben earns 100, Ana earns 120, and Ben is 20 less than 120: 20/120 = 1/6, about 16.7 "
     "percent. Trap: 20% uses Ben's salary as the base, and 83 1/3% is Ben's salary as a percent "
     "of Ana's."),
    ("GM-QR-02", 7, "A jar holds red and blue marbles in the ratio 2 : 3. After 10 red marbles are "
     "added and 5 blue marbles are removed, the ratio of red to blue is 3 : 2. How many marbles "
     "were in the jar at first?",
     ["35", "40", "45", "50", "55"], "35",
     next(5 * k for k in range(1, 100) if Fr(2 * k + 10, 3 * k - 5) == Fr(3, 2)),
     "With 2k red and 3k blue, 2(2k + 10) = 3(3k - 5) gives 4k + 20 = 9k - 15, so k = 7 and the "
     "jar held 35. Trap: 40 is the number after the change (24 + 16)."),
    ("GM-QR-02", 6, "A trader buys 60 identical items for $480. She sells 40 of them at a 25 "
     "percent profit and the rest at a 10 percent loss. What is her overall profit as a percent "
     "of cost?",
     ["7.5%", "10%", "12%", "13 1/3%", "15%"], "13 1/3%",
     (lambda v: f"{v.numerator // v.denominator} {v - v.numerator // v.denominator}%")(
         (40 * 8 * Fr(125, 100) + 20 * 8 * Fr(90, 100) - 480) / 480 * 100),
     "Each item costs $8. Revenue: 40 × 10 + 20 × 7.20 = 400 + 144 = 544. Profit 64 on 480 is "
     "13 1/3 percent. Trap: 7.5% averages 25 and -10 without weighting by the 40 and 20 items."),
    ("GM-QR-02", 6, "How much interest does $10,000 earn in 3 years at 10 percent per year, "
     "compounded annually?",
     ["$3,000", "$3,100", "$3,300", "$3,310", "$3,331"], "$3,310",
     f"${10000 * Fr(11, 10) ** 3 - 10000:,}",
     "10,000 × 1.1^3 = 13,310, so the interest is $3,310. Trap: $3,000 is simple interest, and "
     "$3,331 is the result for 1.1^3 taken as 1.3331."),
    ("GM-QR-02", 7, "Last year 40 percent of a club's members were women. This year total "
     "membership is 25 percent higher and the number of women is 50 percent higher. What percent "
     "of this year's members are women?",
     ["45%", "48%", "50%", "60%", "65%"], "48%",
     f"{Fr(40, 100) * Fr(15, 10) / Fr(125, 100) * 100}%",
     "Out of 100 members last year, 40 were women. Now there are 125 members and 60 women: "
     "60/125 = 48 percent. Trap: 60% forgets that the total grew too."),
    ("GM-QR-02", 6, "If 120 percent of a equals 80 percent of b, where a > 0, then b is what percent "
     "greater than a?",
     ["20%", "33 1/3%", "40%", "45%", "50%"], "50%", f"{(Fr(120, 80) - 1) * 100}%",
     "1.2a = 0.8b gives b = 1.5a, which is 50 percent greater. Trap: 40% subtracts the percents, "
     "and 33 1/3% gives how much smaller a is than b."),
    ("GM-QR-02", 7, "The ratio of Ola's age to Pia's age is 5 : 7. In 8 years the ratio will be "
     "3 : 4. What is the sum of their ages now?",
     ["72", "84", "96", "112", "120"], "96",
     next(12 * k for k in range(1, 50) if Fr(5 * k + 8, 7 * k + 8) == Fr(3, 4)),
     "With ages 5k and 7k, 4(5k + 8) = 3(7k + 8) gives k = 8: ages 40 and 56, sum 96. Trap: 112 "
     "is the sum in 8 years, 48 + 64."),
    ("GM-QR-02", 6, "A batter uses flour, sugar and butter in the ratio 6 : 2 : 3 by weight. A baker "
     "has 900 g of flour, 250 g of sugar and 600 g of butter. What is the greatest weight of batter "
     "she can make in this ratio?",
     ["1,100 g", "1,375 g", "1,650 g", "1,750 g", "2,200 g"], "1,375 g",
     f"{min(Fr(900, 6), Fr(250, 2), Fr(600, 3)) * 11:,} g",
     "One part can be at most 900/6 = 150, 250/2 = 125 or 600/3 = 200 grams; sugar limits it to 125. "
     "11 parts make 1,375 g. Trap: 1,650 g lets flour set the size, and 1,750 g adds all three "
     "amounts."),
    ("GM-QR-02", 7, "A shop's price for a jacket is p dollars. If the price is cut by 20 percent, "
     "the shop must sell 30 more jackets to keep the same revenue. If the price is cut by 25 "
     "percent instead, how many more jackets than now must it sell to keep the same revenue?",
     ["37.5", "40", "45", "50", "60"], "40",
     next(Fr(n) * Fr(4, 3) - n for n in range(1, 1000) if Fr(n) * Fr(5, 4) - n == 30),
     "At 80 percent of the price, units must rise by a factor of 1/0.8 = 1.25, so 0.25n = 30 and "
     "n = 120. At 75 percent, units must reach 120/0.75 = 160: 40 more. Trap: 37.5 scales 30 by "
     "25/20, as if the extra sales grew in step with the size of the cut."),
    # GM-QR-03 equations, inequalities, absolute value
    ("GM-QR-03", 7, "How many integers x satisfy |x + 3| + |x - 5| ≤ 10?",
     ["7", "8", "9", "10", "11"], "11",
     sum(1 for x in range(-50, 50) if abs(x + 3) + abs(x - 5) <= 10),
     "Between -3 and 5 the sum is the fixed distance 8. Above 5 it is 2x - 2 ≤ 10, so x ≤ 6; below "
     "-3 it is -2x + 2 ≤ 10, so x ≥ -4. The integers -4 to 6 make 11. Trap: 9 counts only -3 to 5."),
    ("GM-QR-03", 7, "If x^2 < x, which of the following must be true?",
     ["x > 1", "x^3 > x", "1/x > 1", "x < -1", "x^2 > 1/2"], "1/x > 1",
     (lambda xs: [o for o, f in (("x > 1", lambda x: x > 1), ("x^3 > x", lambda x: x ** 3 > x),
                                 ("1/x > 1", lambda x: 1 / x > 1), ("x < -1", lambda x: x < -1),
                                 ("x^2 > 1/2", lambda x: x * x > Fr(1, 2)))
                  if all(f(x) for x in xs)])([Fr(k, 100) for k in range(-300, 300) if Fr(k, 100) ** 2 < Fr(k, 100)])[0],
     "x^2 < x means x(x - 1) < 0, so 0 < x < 1, and then 1/x > 1. Trap: x^2 > 1/2 holds for "
     "x = 0.9 but not for x = 0.5, so it could be true but need not be."),
    ("GM-QR-03", 6, "How many ordered pairs of positive integers (x, y) satisfy 2x + 3y = 23?",
     ["2", "3", "4", "5", "7"], "4",
     sum(1 for x in range(1, 23) for y in range(1, 23) if 2 * x + 3 * y == 23),
     "2x is even, so 3y must be odd and y odd: y = 1, 3, 5, 7 give x = 10, 7, 4, 1. y = 9 makes x "
     "negative. Trap: 3 drops y = 7 (x = 1), and 7 counts every y up to 7."),
    ("GM-QR-03", 7, "If a and b are positive integers and 3^a × 5^b = 75 × 15^2, what is ab?",
     ["6", "7", "10", "12", "16"], "12",
     next(a * b for a in range(1, 10) for b in range(1, 10) if 3 ** a * 5 ** b == 75 * 15 ** 2),
     "75 = 3 × 5^2 and 15^2 = 3^2 × 5^2, so the product is 3^3 × 5^4: a = 3, b = 4, ab = 12. "
     "Trap: 7 is a + b, and 6 treats 15^2 as 3 × 5^2."),
    ("GM-QR-03", 7, "If x + y = 8 and xy = 13, what is the value of x^3 + y^3?",
     ["200", "238", "312", "473", "512"], "200", 8 ** 3 - 3 * 13 * 8,
     "x^3 + y^3 = (x + y)^3 - 3xy(x + y) = 512 - 312 = 200. Trap: 473 subtracts only 3xy = 39, and "
     "312 is the subtracted term itself."),
    ("GM-QR-03", 6, "If -3 < a < 5 and -2 < b < 4, which of the following could be the value of "
     "a - b?",
     ["-8", "-7", "6", "7", "9"], "6",
     [o for o in ("-8", "-7", "6", "7", "9") if -7 < int(o) < 7][0],
     "a - b is greatest with a near 5 and b near -2, and least with a near -3 and b near 4, so "
     "-7 < a - b < 7. Only 6 fits. Trap: 7 and -7 are the limits, which cannot be reached because "
     "the inequalities are strict, and 9 adds the upper bounds, 5 + 4."),
    ("GM-QR-03", 7, "What is the sum of all values of x that satisfy 1/(x - 1) + 1/(x + 1) = 4/3?",
     ["3/2", "2", "5/2", "3", "7/2"], "3/2",
     sum(Fr(k, 2) for k in range(-40, 40) if abs(k) != 2
         and 1 / (Fr(k, 2) - 1) + 1 / (Fr(k, 2) + 1) == Fr(4, 3)),
     "The left side is 2x/(x^2 - 1). 6x = 4x^2 - 4 gives 2x^2 - 3x - 2 = 0, so x = 2 or x = -1/2, "
     "and neither makes a denominator zero. Sum 3/2. Trap: 2 keeps only the positive root."),
    ("GM-QR-03", 7, "For every number x, f(x + 1) = f(x) + 2x + 3, and f(0) = 1. What is f(5)?",
     ["16", "25", "30", "35", "36"], "36",
     (lambda f: [f.append(f[-1] + 2 * x + 3) for x in range(5)] and f[5])([1]),
     "f(1) = 1 + 3 = 4, f(2) = 4 + 5 = 9, f(3) = 16, f(4) = 25, f(5) = 25 + 11 = 36. In fact "
     "f(x) = (x + 1)^2. Trap: 25 is f(4), stopping one step short."),
    ("GM-QR-03", 6, "How many pairs of positive integers (x, y) satisfy x^2 - y^2 = 45?",
     ["3", "4", "5", "6", "9"], "3",
     sum(1 for x in range(1, 100) for y in range(1, 100) if x * x - y * y == 45),
     "(x - y)(x + y) = 45 with x - y < x + y: 1 × 45, 3 × 15 and 5 × 9 give (23, 22), (9, 6) and "
     "(7, 2). Trap: 6 counts both orders of each factor pair, but x - y must be the smaller factor."),
    ("GM-QR-03", 7, "What is the sum of all values of x that satisfy |x - 2| = 3|x|?",
     ["-3/2", "-1", "-1/2", "1/2", "3/2"], "-1/2",
     sum(Fr(k, 4) for k in range(-40, 40) if abs(Fr(k, 4) - 2) == 3 * abs(Fr(k, 4))),
     "For 0 ≤ x < 2: 2 - x = 3x, so x = 1/2. For x < 0: 2 - x = -3x, so x = -1. For x ≥ 2: "
     "x - 2 = 3x gives x = -1, which is not in that range. Sum -1/2. Trap: 1/2 keeps only the "
     "non-negative case."),
    ("GM-QR-03", 7, "How many integers x satisfy (x - 3)^2 < 2x - 6?",
     ["0", "1", "2", "3", "infinitely many"], "1",
     sum(1 for x in range(-100, 100) if (x - 3) ** 2 < 2 * x - 6),
     "Put t = x - 3: t^2 < 2t means t(t - 2) < 0, so 0 < t < 2 and t = 1, x = 4. Trap: dividing "
     "both sides by x - 3 gives x - 3 < 2 for every x below 5, infinitely many, but the sign of "
     "x - 3 was never checked."),
    ("GM-QR-03", 6, "If x + 1/x = 5, what is the value of x^2 + 1/x^2?",
     ["21", "23", "25", "27", "125"], "23",
     round(sum(r * r + 1 / (r * r) for r in [(5 + math.sqrt(21)) / 2]), 9),
     "Square both sides: x^2 + 2 + 1/x^2 = 25, so x^2 + 1/x^2 = 23. Trap: 25 squares the 5 but "
     "forgets the middle term 2 × x × (1/x) = 2."),
    # GM-QR-04 word problems, rates and work
    ("GM-QR-04", 6, "Working together, Ama and Bo finish a job in 12 days. Ama works twice as fast "
     "as Bo. How many days would Ama take to do the job alone?",
     ["18", "20", "24", "30", "36"], "18",
     1 / (Fr(2, 3) * Fr(1, 12)),
     "Ama does 2/3 of the combined rate of 1/12 per day, that is 1/18 per day, so 18 days. Trap: "
     "24 doubles 12, and 36 is Bo's time."),
    ("GM-QR-04", 7, "A train 300 metres long passes completely through a station platform 600 metres "
     "long in 45 seconds. What is the train's speed in kilometres per hour?",
     ["24", "36", "48", "60", "72"], "72", Fr(300 + 600, 45) * Fr(3600, 1000),
     "From the front entering to the back leaving, the train covers 600 + 300 = 900 m in 45 s: "
     "20 m per second, which is 72 km per hour. Trap: 48 uses only the platform's 600 m."),
    ("GM-QR-04", 6, "Car A leaves a depot at 9:00 a.m. travelling at 40 miles per hour. Car B leaves "
     "the same depot at 10:30 a.m. on the same road in the same direction at 60 miles per hour. "
     "At what time does car B catch up with car A?",
     ["12:00 noon", "12:30 p.m.", "1:00 p.m.", "1:30 p.m.", "3:00 p.m."], "1:30 p.m.",
     (lambda m: f"{(m // 60 - 1) % 12 + 1}:{m % 60:02d} {'p.m.' if m >= 720 else 'a.m.'}")(
         630 + int(Fr(40 * Fr(3, 2), 60 - 40) * 60)),
     "By 10:30 car A is 40 × 1.5 = 60 miles ahead. B gains 20 miles per hour, so it needs 3 hours: "
     "1:30 p.m. Trap: 12:00 noon adds the 3 hours to A's start time, 9:00, instead of B's."),
    ("GM-QR-04", 7, "A hiker walks up a trail at 3 km per hour and comes back down the same trail at "
     "6 km per hour. The round trip takes 6 hours. How long is the trail one way, in kilometres?",
     ["9", "10.5", "12", "13.5", "18"], "12",
     next(Fr(d, 2) for d in range(1, 100) if Fr(d, 2) / 3 + Fr(d, 2) / 6 == 6),
     "d/3 + d/6 = d/2 = 6, so d = 12. Trap: 13.5 uses the average of the two speeds, 4.5 km per "
     "hour, for the whole 6 hours and halves the result."),
    ("GM-QR-04", 6, "A phone plan charges $20 a month plus $0.05 for each minute beyond the first "
     "400 minutes. One month's bill was $41.50. How many minutes were used that month?",
     ["430", "530", "730", "800", "830"], "830",
     400 + (Fr(4150, 100) - 20) / Fr(5, 100),
     "The extra charge is $21.50, which pays for 21.50/0.05 = 430 minutes beyond the first 400: "
     "830 in all. Trap: 430 forgets the 400 free minutes."),
    ("GM-QR-04", 7, "A shop sells 100 umbrellas a day at $20 each. For every $1 it lowers the price, "
     "it sells 10 more a day. What is the greatest daily revenue it can reach by lowering the "
     "price in whole dollars?",
     ["$2,250", "$2,400", "$2,500", "$2,750", "$3,000"], "$2,250",
     f"${max((20 - k) * (100 + 10 * k) for k in range(0, 21)):,}",
     "Revenue is (20 - k)(100 + 10k) = 10(20 - k)(10 + k), which peaks halfway between the zeros "
     "k = 20 and k = -10, at k = 5: 15 × 150 = 2,250. Trap: $2,500 takes the peak at k = 10, the "
     "midpoint of 0 and 20."),
    ("GM-QR-04", 7, "In 6 years a woman will be three times as old as her son. Six years ago she was "
     "seven times as old as he was. What is the sum of their ages now?",
     ["36", "42", "48", "54", "60"], "60",
     next(m + s for s in range(1, 100) for m in range(1, 200)
          if m + 6 == 3 * (s + 6) and m - 6 == 7 * (s - 6)),
     "m + 6 = 3(s + 6) gives m = 3s + 12, and m - 6 = 7(s - 6) gives m = 7s - 36. So 4s = 48: "
     "s = 12, m = 48, sum 60. Trap: 48 is the woman's age alone."),
    ("GM-QR-04", 6, "A theatre sold 50 tickets for $460. Adult tickets cost $12 and child tickets "
     "cost $7. How many adult tickets were sold?",
     ["18", "22", "25", "28", "32"], "22",
     next(a for a in range(51) if 12 * a + 7 * (50 - a) == 460),
     "If all 50 were child tickets they would bring $350. Each adult ticket adds $5, and $110 "
     "extra means 22 adult tickets. Trap: 28 is the number of child tickets."),
    ("GM-QR-04", 7, "A rower moves at 8 km per hour in still water. A trip upstream takes three times "
     "as long as the same trip downstream. What is the speed of the current, in km per hour?",
     ["2", "8/3", "3", "4", "16/3"], "4",
     next(Fr(k, 3) for k in range(1, 24) if 8 + Fr(k, 3) == 3 * (8 - Fr(k, 3))),
     "Same distance, so speeds are in the ratio 3 : 1: 8 + c = 3(8 - c), giving 4c = 16 and c = 4. "
     "Trap: 8/3 divides the still-water speed by 3, and 16/3 solves 8 = 3(8 - c), treating the "
     "still-water speed as the downstream speed."),
    ("GM-QR-04", 6, "A salesperson earns $1,500 a month plus 6 percent of her monthly sales above "
     "$10,000. Last month she earned $2,340. What were her sales?",
     ["$14,000", "$22,000", "$24,000", "$25,000", "$39,000"], "$24,000",
     f"${10000 + (2340 - 1500) / Fr(6, 100):,}",
     "Commission is $840, which is 6 percent of $14,000 above the threshold, so sales were "
     "$24,000. Trap: $14,000 forgets to add the $10,000, and $39,000 divides the whole $2,340 "
     "by 0.06."),
    ("GM-QR-04", 7, "Two runners start together from the same point on a 600-metre circular track "
     "and run in opposite directions at 4 and 6 metres per second. How many times do they meet "
     "during the first 5 1/2 minutes, not counting the start?",
     ["1", "2", "4", "5", "6"], "5",
     sum(1 for t in range(1, 331) if (10 * t) % 600 == 0),
     "Running in opposite directions they close at 10 m per second, so they meet every 600/10 = 60 "
     "seconds. In 330 seconds that is 5 meetings. Trap: 1 uses the difference of speeds, 2 m per "
     "second, which is the rule for the same direction."),
    ("GM-QR-04", 7, "Eight workers, all working at the same rate, can finish a job in 15 days. After "
     "5 days, 2 more workers at the same rate join them. How many days does the whole job take?",
     ["9", "10", "11", "12", "13"], "13", 5 + (8 * 15 - 8 * 5) / Fr(10),
     "The job is 120 worker-days. After 5 days, 40 are done and 80 remain, which 10 workers finish "
     "in 8 days: 13 days in all. Trap: 12 is 120/10, as if all 10 had worked from the start."),
    # GM-QR-05 counting, probability, statistics
    ("GM-QR-05", 6, "How many different arrangements are there of the six letters of the word "
     "TATTOO?",
     ["60", "120", "180", "360", "720"], "60", len(set(permutations("TATTOO"))),
     "Three Ts and two Os repeat: 6!/(3! × 2!) = 720/12 = 60. Trap: 120 divides by 3! only, "
     "forgetting the repeated O."),
    ("GM-QR-05", 7, "A group of 4 people is chosen from 6 married couples. How many groups contain "
     "no married couple?",
     ["240", "360", "480", "495", "720"], "240",
     sum(1 for c in combinations(range(12), 4) if len({p // 2 for p in c}) == 4),
     "Choose 4 of the 6 couples, C(6,4) = 15, then one partner from each, 2^4 = 16: 240. Trap: "
     "495 is C(12,4), every group of 4 with couples allowed."),
    ("GM-QR-05", 7, "Three fair six-sided dice are rolled. What is the probability that the total "
     "is 5?",
     ["1/108", "1/72", "1/36", "1/24", "5/216"], "1/36",
     Fr(sum(1 for r in product(range(1, 7), repeat=3) if sum(r) == 5), 216),
     "Totals of 5 come from 1, 1, 3 and 1, 2, 2, each in 3 orders: 6 outcomes of 216, so 1/36. "
     "Trap: 1/108 counts the two sets of values without their orders, 2/216."),
    ("GM-QR-05", 7, "A fair six-sided die is rolled three times. What is the probability of rolling "
     "at least one 6?",
     ["1/6", "25/72", "91/216", "1/2", "125/216"], "91/216",
     Fr(sum(1 for r in product(range(1, 7), repeat=3) if 6 in r), 216),
     "P(no 6) = (5/6)^3 = 125/216, so P(at least one) = 91/216. Trap: 1/2 adds 1/6 three times, "
     "and 25/72 is the probability of exactly one 6."),
    ("GM-QR-05", 6, "The mean of 8 numbers is 21. Two of the numbers, 26 and x, are removed, and the "
     "mean of the other 6 is 18. What is x?",
     ["18", "24", "26", "30", "34"], "34", 8 * 21 - 6 * 18 - 26,
     "The totals are 168 and 108, so the two removed numbers add to 60 and x = 34. Trap: 24 "
     "multiplies the 3-point drop in mean by 8 and stops there."),
    ("GM-QR-05", 7, "The list 4, 7, 7, 11, x, y has mean 8 and median 7.5, and x ≤ y. If x and y are "
     "integers, what is y - x?",
     ["1", "3", "5", "7", "9"], "3",
     (lambda d: d.pop() if len(d) == 1 else -1)({y - x for x in range(-50, 60) for y in range(x, 60)
                                                  if x + y == 19 and _median([4, 7, 7, 11, x, y]) == Fr(15, 2)}),
     "The sum is 48, so x + y = 19. The median is the mean of the 3rd and 4th values, which must be "
     "7 and 8, so one of x and y is 8 and the other is 11: y - x = 3. Trap: 7 assumes x = 6 and "
     "y = 13, which makes the median 7."),
    ("GM-QR-05", 7, "Which of the following data sets has the greatest standard deviation?",
     ["{2, 4, 6, 8, 10}", "{0, 3, 6, 9, 12}", "{1, 9, 9, 9, 17}", "{4, 4, 10, 16, 16}",
      "{5, 5, 5, 15, 15}"], "{4, 4, 10, 16, 16}",
     max(["{2, 4, 6, 8, 10}", "{0, 3, 6, 9, 12}", "{1, 9, 9, 9, 17}", "{4, 4, 10, 16, 16}",
          "{5, 5, 5, 15, 15}"], key=lambda t: _sd([int(v) for v in t.strip("{}").split(", ")])),
     "Sum the squared distances from the mean: 40, 90, 128, 144 and 120. {4, 4, 10, 16, 16} has "
     "four values 6 from its mean, the most spread. Trap: {1, 9, 9, 9, 17} has the widest range, "
     "but three of its values sit on the mean."),
    ("GM-QR-05", 6, "In a class the boys' average score is 70 and the girls' average is 82. The "
     "class average is 77. What fraction of the class are girls?",
     ["1/4", "1/3", "5/12", "1/2", "7/12"], "7/12",
     Fr(77 - 70, 82 - 70),
     "The class average is 7 above the boys' and 5 below the girls', so girls and boys are in the "
     "ratio 7 : 5 and girls are 7/12. Trap: 5/12 attaches the distances to the wrong groups."),
    ("GM-QR-05", 7, "Of 40 employees, 24 speak French, 18 speak Spanish and 8 speak neither. If one "
     "employee is picked at random, what is the probability that the person speaks exactly one of "
     "the two languages?",
     ["1/4", "2/5", "11/20", "3/5", "4/5"], "11/20",
     Fr((24 - (24 + 18 - 32)) + (18 - (24 + 18 - 32)), 40),
     "32 speak at least one, so 24 + 18 - 32 = 10 speak both and 32 - 10 = 22 speak exactly one: "
     "22/40 = 11/20. Trap: 4/5 is the probability of at least one, and 1/4 is that of both."),
    ("GM-QR-05", 7, "How many three-digit positive integers have digits that strictly increase from "
     "left to right?",
     ["72", "84", "120", "504", "720"], "84",
     sum(1 for n in range(100, 1000) if str(n)[0] < str(n)[1] < str(n)[2]),
     "Any 3 different digits from 1 to 9 can be put in increasing order in exactly one way, and 0 "
     "can never appear (it would have to come first). C(9,3) = 84. Trap: 120 is C(10,3), which "
     "lets 0 be chosen."),
    ("GM-QR-05", 7, "Two different integers are chosen at random from 1 to 20 inclusive. What is the "
     "probability that their product is even?",
     ["9/38", "1/2", "3/4", "29/38", "4/5"], "29/38",
     Fr(sum(1 for a, b in combinations(range(1, 21), 2) if a * b % 2 == 0), math.comb(20, 2)),
     "The product is odd only if both are odd: C(10,2)/C(20,2) = 45/190 = 9/38. So P(even) = 29/38. "
     "Trap: 3/4 is 1 - (1/2)^2, which allows the same number to be picked twice."),
    ("GM-QR-05", 6, "Six people sit at a round table. Two of them insist on sitting next to each "
     "other. How many different seating arrangements are there, if only the order around the "
     "table matters?",
     ["24", "48", "120", "144", "240"], "48",
     len({min(tuple(p[i:] + p[:i]) for i in range(6)) for p in permutations(range(6))
          if abs(p.index(0) - p.index(1)) in (1, 5)}),
     "Treat the pair as one unit: 5 units round a table give 4! = 24 orders, and the pair can swap: "
     "48. Trap: 240 is the count for a straight row, 5! × 2."),
    # GM-QR-06 mental maths, estimation
    ("GM-QR-06", 6, "Which of the following is closest to (0.0098 × 5,120)/0.249?",
     ["0.2", "2", "20", "200", "2,000"], "200",
     min((0.2, 2, 20, 200, 2000), key=lambda v: abs(v - 0.0098 * 5120 / 0.249)),
     "0.0098 is about 0.01, so the top is about 51.2; dividing by about 0.25 multiplies by 4: about "
     "205. Trap: 20 divides by 2.5 instead of 0.25."),
    ("GM-QR-06", 7, "What is the least positive integer n for which 2^n > 10^5?",
     ["13", "14", "15", "16", "17"], "17", next(n for n in range(100) if 2 ** n > 10 ** 5),
     "2^10 = 1,024, about 10^3, so 10^5 is about 100 × 2^10. 2^16 = 65,536 is too small and "
     "2^17 = 131,072 is enough. Trap: 15 uses 2^3 ≈ 10 for each power of 10, and 16 stops at "
     "65,536."),
    ("GM-QR-06", 7, "Which of the following is closest to √50 + √18?",
     ["8.2", "9.0", "9.9", "10.6", "11.3"], "11.3",
     min(("8.2", "9.0", "9.9", "10.6", "11.3"), key=lambda v: abs(float(v) - math.sqrt(50) - math.sqrt(18))),
     "√50 = 5√2 and √18 = 3√2, so the sum is 8√2, about 8 × 1.414 = 11.3. Trap: 8.2 is √68, adding "
     "the numbers under the roots."),
    ("GM-QR-06", 6, "What is the value of (2^20 - 2^18)/(2^18 + 2^16)?",
     ["2/5", "3/5", "12/5", "4", "16/5"], "12/5",
     Fr(2 ** 20 - 2 ** 18, 2 ** 18 + 2 ** 16),
     "Factor out powers of 2: 2^18(4 - 1) / (2^16(4 + 1)) = 4 × 3/5 = 12/5. Trap: 4 cancels the "
     "powers of 2 term by term as if the sums were products."),
    ("GM-QR-06", 7, "What is the value of 1/(1 × 2) + 1/(2 × 3) + 1/(3 × 4) + ... + 1/(19 × 20)?",
     ["1/20", "19/20", "1", "21/20", "20/19"], "19/20",
     sum(Fr(1, k * (k + 1)) for k in range(1, 20)),
     "Each term is 1/k - 1/(k + 1), so the sum telescopes to 1 - 1/20 = 19/20. Trap: 1 is the "
     "value the sum approaches but never reaches, and 1/20 keeps the last term instead of "
     "subtracting it."),
    ("GM-QR-06", 7, "The decimal 0.363636..., in which 36 repeats forever, is added to the decimal "
     "0.0363636..., in which 36 repeats forever after the first 0. What is the sum as a fraction?",
     ["4/11", "7/18", "2/5", "11/27", "22/45"], "2/5", Fr(36, 99) + Fr(36, 990),
     "0.3636... = 36/99 = 4/11 and 0.03636... is one tenth of it, 2/55. 20/55 + 2/55 = 22/55 = 2/5. "
     "Trap: 4/11 ignores the second decimal altogether."),
    ("GM-QR-06", 7, "What is the value of (1 - 1/4)(1 - 1/9)(1 - 1/16) ... (1 - 1/100), where the "
     "factors use the squares of 2 through 10?",
     ["1/10", "9/20", "1/2", "11/20", "3/5"], "11/20",
     math.prod(1 - Fr(1, k * k) for k in range(2, 11)),
     "Each factor is (k - 1)(k + 1)/k^2. In the product almost everything cancels, leaving "
     "(1/2) × (11/10) = 11/20. Trap: 1/2 is the limit for an endless product, and 1/10 keeps only "
     "the first half of the cancellation."),
    ("GM-QR-06", 6, "If x = 0.81, which of the following is greatest?",
     ["x^2", "2x - 1", "x√x", "√x", "x^(1/4)"], "x^(1/4)",
     max(["x^2", "2x - 1", "x√x", "√x", "x^(1/4)"], key=lambda t: {
         "x^2": 0.81 ** 2, "2x - 1": 2 * 0.81 - 1, "x√x": 0.81 ** 1.5, "√x": 0.81 ** 0.5,
         "x^(1/4)": 0.81 ** 0.25}[t]),
     "For a number between 0 and 1, higher powers are smaller and higher roots are larger. "
     "x = 0.9^2, so √x = 0.9 and x^(1/4) = √0.9, about 0.95. Trap: √x is the usual pick, but "
     "the fourth root moves even closer to 1."),
]


def _same(key: str, computed: object) -> bool:
    if isinstance(computed, str):
        return computed == key
    try:
        return Fr(key.replace(",", "")) == Fr(computed).limit_denominator(10**6)  # type: ignore[arg-type]
    except (ValueError, TypeError):
        return False


def _mc(bank: Bank, rows: list, calculator: bool) -> None:
    for row in rows:
        skill, diff, stem, opts, key, computed, expl = row[:7]
        assert 6 <= diff <= 7 and len(opts) == 5, stem
        assert key in opts and len(set(opts)) == len(opts), stem
        assert _same(key, computed), (stem, key, computed)
        extra = {"stimulus": row[7]} if len(row) > 7 else {}
        item = bank.written(skill, diff, "multiple_choice", stem, LETTERS[opts.index(key)], expl,
                            options=lettered(opts), calculator_allowed=calculator, **extra)
        item["validation_results"]["key_verified_by"] = VERIFIED


def build_gre() -> Bank:
    bank = Bank("gre", seed=2026_11_24, written_tag="H")
    _mc(bank, GRE_MC, True)
    for skill, diff, given, qa, qb, key, cases, expl in GRE_QC:
        assert qc_key(cases) == key, (qa, key)
        stem = "Compare the two quantities.\n\n" + (f"{given}\n\n" if given else "") + \
            f"Quantity A: {qa}\nQuantity B: {qb}"
        item = bank.written(skill, diff, "quantitative_comparison", stem, key, expl,
                            options=list(QC_OPTIONS), calculator_allowed=True)
        item["validation_results"]["key_verified_by"] = VERIFIED
    for skill, diff, stem, key, computed, expl in GRE_NE:
        assert _same(key, computed), (stem, key, computed)
        item = bank.written(skill, diff, "numeric_entry", stem, key, expl,
                            accepted_answers=accepted_forms(Fr(key)), calculator_allowed=True)
        item["validation_results"]["key_verified_by"] = VERIFIED
    for skill, diff, stem, opts, expl in GRE_MS:
        key = ",".join(LETTERS[i] for i, (_, ok) in enumerate(opts) if ok)
        assert key and len(key.split(",")) < len(opts), stem
        item = bank.written(skill, diff, "multi_select", stem, key, expl,
                            options=lettered([t for t, _ in opts]), select_count="any",
                            calculator_allowed=True)
        item["validation_results"]["key_verified_by"] = VERIFIED
    return bank


def build_gmat() -> Bank:
    bank = Bank("gmat", seed=2026_11_25, written_tag="H")
    _mc(bank, GMAT_MC, False)
    return bank

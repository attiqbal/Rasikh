"""Quantitative top-up (2026-12-03): thin GRE and GMAT skills across easy to hard.

Skills that had the fewest items per band: GRE exponents and functions (QR-04), fractions and estimation
(QR-07), quantitative comparison strategy (QR-09), data interpretation (QR-10), coordinate geometry (QR-11)
and GMAT mental maths and estimation (GM-QR-06). Every key is recomputed here (exact `Fraction`, `math`, brute
force) and the build asserts it equals the written key, so a wrong key stops the build. Each multiple-choice item
has at least one distractor produced by a named wrong method; the explanation says which. Original items: no
College Board, ETS or GMAC text. All stay draft; approval comes only from blind solves.
"""
from __future__ import annotations

import math
from fractions import Fraction as Fr

from common import LETTERS, QC_OPTIONS, Bank, lettered, qc_key

VERIFIED = "computed in quant_topup4.py; needs blind solve and subject review"


def ok(label: str, cond: bool) -> str:
    """The label only when the numeric check behind it holds, otherwise a marker that fails the build."""
    return label if cond else "?"


# --------------------------------------------------------------------------- GRE multiple choice
# (skill, diff, stem, options in display order, key, computed, explanation[, stimulus])
GRE_MC = [
    ("GRE-QR-04", 3, "What is the value of (3^8 - 3^6) / 3^6?",
     ["2", "3", "6", "8", "9"], "8", (3 ** 8 - 3 ** 6) // 3 ** 6,
     "Factor out 3^6: (3^8 - 3^6)/3^6 = 3^2 - 1 = 8. Trap: 2 is the difference of the exponents, 8 - 6."),
    ("GRE-QR-04", 2, "If f(x) = 2x^2 - 5x + 1, what is f(-2)?",
     ["-17", "-1", "1", "19", "21"], "19", 2 * 4 - 5 * (-2) + 1,
     "f(-2) = 2(4) - 5(-2) + 1 = 8 + 10 + 1 = 19. Trap: -1 comes from reading -5x as -10 at x = -2 "
     "(8 - 10 + 1)."),
    ("GRE-QR-04", 4, "If f(x) = 3x - 2 and g(x) = x^2 + 1, what is g(f(2))?",
     ["5", "13", "17", "20", "26"], "17", (3 * 2 - 2) ** 2 + 1,
     "f(2) = 4, and g(4) = 16 + 1 = 17. Trap: 13 is f(g(2)), applying the functions in the wrong order."),
    ("GRE-QR-04", 4, "If 2^x * 4^(x+1) = 128, what is x?",
     ["1", "5/3", "2", "7/3", "5"], "5/3",
     next(x for x in (Fr(n, 3) for n in range(-30, 31)) if 3 * x + 2 == 7),
     "Write everything in base 2: 2^x * 2^(2x+2) = 2^(3x+2) = 2^7, so 3x + 2 = 7 and x = 5/3. Trap: 7/3 "
     "forgets the +2 from 4^(x+1) (3x = 7)."),
    ("GRE-QR-04", 5, "If x > 0 and x^2 + 1/x^2 = 14, what is the value of x + 1/x?",
     ["2", "√12", "√14", "4", "12"], "4",
     ok("4", Fr(4) ** 2 == 14 + 2),
     "Square the sum: (x + 1/x)^2 = x^2 + 2 + 1/x^2 = 16, and x > 0 makes the sum positive, so it is 4. "
     "Trap: √12 subtracts 2 instead of adding it."),
    ("GRE-QR-04", 6, "If 2^a = 3 and 3^b = 5, what is the value of 2^(ab)?",
     ["5", "6", "8", "15", "125"], "5",
     ok("5", abs(2 ** (math.log2(3) * math.log(5, 3)) - 5) < 1e-9),
     "2^(ab) = (2^a)^b = 3^b = 5. Trap: 15 multiplies 3 and 5 as if the exponents were added."),
    ("GRE-QR-04", 5, "What is the sum of the digits of 2^10 * 5^7?",
     ["7", "8", "10", "13", "23"], "8", sum(int(c) for c in str(2 ** 10 * 5 ** 7)),
     "2^10 * 5^7 = 2^3 * (2^7 * 5^7) = 8 * 10^7 = 80,000,000, whose digits sum to 8. Trap: 7 and 23 are the digit sums "
     "of 2^10 (1,024) and 5^7 (78,125) taken separately."),
    ("GRE-QR-04", 7, "For all nonzero x, a function f satisfies f(x) + 2f(1/x) = 3x. What is f(2)?",
     ["-2", "-1", "0", "1", "3"], "-1",
     next(a for a in (Fr(n, 2) for n in range(-12, 13)) if a + 2 * (Fr(3, 2) - 2 * a) == 6),
     "Put x = 2: f(2) + 2f(1/2) = 6. Put x = 1/2: f(1/2) + 2f(2) = 3/2, so f(1/2) = 3/2 - 2f(2). Then "
     "f(2) + 3 - 4f(2) = 6, so -3f(2) = 3 and f(2) = -1. Trap: 1 comes from a sign error when solving -3f(2) = 3."),
    ("GRE-QR-04", 4, "A function f satisfies f(x + 2) = f(x) + 4 for every x, and f(0) = 1. What is f(10)?",
     ["11", "21", "41", "44", "45"], "21", 1 + 5 * 4,
     "Going from 0 to 10 takes five steps of 2, each adding 4: 1 + 5 * 4 = 21. Trap: 41 adds 4 ten times."),
    ("GRE-QR-04", 3, "What is the value of √50 + √18?",
     ["4√2", "√68", "8√2", "15√2", "34√2"], "8√2",
     ok("8√2", abs(math.sqrt(50) + math.sqrt(18) - 8 * math.sqrt(2)) < 1e-9),
     "√50 = 5√2 and √18 = 3√2, so the sum is 8√2. Trap: √68 adds the numbers under the roots."),
    ("GRE-QR-04", 5, "If x > 0 and x^(-2/3) = 1/9, what is x?",
     ["3", "9", "27", "81", "243"], "27", 9 ** 1.5,
     "x^(-2/3) = 1/9 means x^(2/3) = 9, so x = 9^(3/2) = 27. Trap: 81 squares 9 instead of taking the "
     "3/2 power."),
    ("GRE-QR-04", 3, "What is the minimum value of x^2 - 4x + 7?",
     ["-1", "2", "3", "4", "7"], "3", min(x * x - 4 * x + 7 for x in range(-20, 21)),
     "Complete the square: x^2 - 4x + 7 = (x - 2)^2 + 3, so the minimum is 3. Trap: 2 is where the "
     "minimum occurs, not its value."),
    ("GRE-QR-04", 6, "If 3^x + 3^(x+1) = 108, what is x?",
     ["2", "3", "4", "27", "36"], "3", next(x for x in range(-5, 10) if 3 ** x + 3 ** (x + 1) == 108),
     "3^x + 3 * 3^x = 4 * 3^x = 108, so 3^x = 27 and x = 3. Trap: 27 is the value of 3^x, not x."),
    # -- fractions, decimals and estimation (QR-07)
    ("GRE-QR-07", 6, "What is the value of 1/(1 × 2) + 1/(2 × 3) + 1/(3 × 4) + ... + 1/(9 × 10)?",
     ["8/9", "9/10", "10/11", "1", "11/10"], "9/10", sum(Fr(1, n * (n + 1)) for n in range(1, 10)),
     "Each term is 1/n - 1/(n + 1), so the sum telescopes to 1 - 1/10 = 9/10. Trap: 1 is the limit if the "
     "sum never ended."),
    ("GRE-QR-07", 5, "What is the value of 0.36 / 0.0048?",
     ["0.75", "7.5", "75", "750", "7,500"], "75", Fr("0.36") / Fr("0.0048"),
     "Multiply top and bottom by 10,000: 3,600 / 48 = 75. Trap: 7.5 and 750 come from moving the decimal "
     "point the wrong number of places."),
    ("GRE-QR-07", 4, "Which of the following fractions is closest to 1/2?",
     ["4/9", "5/11", "7/15", "11/21", "13/25"], "13/25",
     ok("13/25", min([Fr(4, 9), Fr(5, 11), Fr(7, 15), Fr(11, 21), Fr(13, 25)], key=lambda f: abs(f - Fr(1, 2)))
        == Fr(13, 25)),
     "Each fraction is one half-step from 1/2: the gaps are 1/18, 1/22, 1/30, 1/42 and 1/50, so 13/25 is "
     "the closest. Trap: 4/9 and 5/11 look close because their numbers are small, but their gaps are "
     "the largest."),
    ("GRE-QR-07", 3, "Which of the following has the greatest value?",
     ["0.4^2", "0.4", "√0.4", "0.4/2", "0.4^3"], "√0.4",
     ok("√0.4", max([0.4 ** 2, 0.4, math.sqrt(0.4), 0.2, 0.4 ** 3]) == math.sqrt(0.4)),
     "For a number between 0 and 1, squaring and cubing make it smaller and halving does too, but a square "
     "root makes it larger: √0.4 is about 0.63, more than 0.4. Trap: assuming the operations always "
     "increase a value."),
    ("GRE-QR-07", 3, "Approximately what is the value of (4.02 × 49.8) / 0.2?",
     ["100", "200", "500", "1,000", "2,000"], "1,000", round(4.02 * 49.8 / 0.2, -1),
     "Round to 4 × 50 / 0.2 = 200 / 0.2 = 1,000. Trap: 100 divides by 2 instead of 0.2."),
    ("GRE-QR-07", 6, "A tank is 3/8 full. After 45 liters are added, it is 7/8 full. How many liters does "
     "the tank hold when full?",
     ["60", "72", "90", "120", "135"], "90", next(c for c in range(1, 500) if Fr(3, 8) * c + 45 == Fr(7, 8) * c),
     "The 45 liters fill 7/8 - 3/8 = 1/2 of the tank, so the capacity is 90 liters. Trap: 120 divides 45 "
     "by 3/8."),
    ("GRE-QR-07", 7, "What is the value of (1 - 1/2)(1 - 1/3)(1 - 1/4) ... (1 - 1/50)?",
     ["1/100", "1/50", "1/49", "1/25", "1/2"], "1/50",
     math.prod((Fr(n - 1, n) for n in range(2, 51)), start=Fr(1)),
     "The factors are 1/2, 2/3, 3/4, ..., 49/50, and the product telescopes to 1/50. Trap: 1/49 stops one "
     "factor early."),
    ("GRE-QR-07", 5, "How many integers n satisfy 1/3 < n/12 < 5/6?",
     ["4", "5", "6", "7", "8"], "5", sum(1 for n in range(-50, 50) if Fr(1, 3) < Fr(n, 12) < Fr(5, 6)),
     "Multiply by 12: 4 < n < 10, so n = 5, 6, 7, 8, 9, which is 5 integers. Trap: 6 counts both ends."),
    ("GRE-QR-07", 4, "If 3/x = 0.075, what is the value of x?",
     ["0.225", "4", "25", "40", "225"], "40", Fr(3) / Fr("0.075"),
     "x = 3 / 0.075 = 3000 / 75 = 40. Trap: 0.225 multiplies 3 by 0.075 instead of dividing."),
    # -- data interpretation (QR-10): stimulus tables; every answer is computed from the table
    ("GRE-QR-10", 2, "What was the total output of Birch Bakery over the four years, in thousands of loaves?",
     ["144", "198", "219", "225", "231"], "219", 55 + 52 + 58 + 54,
     "55 + 52 + 58 + 54 = 219. Trap: 198 and 144 are the Ash and Cedar column totals.",
     "Annual output of three bakeries (thousands of loaves)\n\nYear | Ash | Birch | Cedar\n"
     "2021 | 40 | 55 | 30\n2022 | 46 | 52 | 36\n2023 | 52 | 58 | 33\n2024 | 60 | 54 | 45"),
    ("GRE-QR-10", 3, "In which year was Cedar Bakery's output the greatest percent of Ash Bakery's output?",
     ["2021", "2022", "2023", "2024", "It was the same in every year"], "2022",
     ok("2022", max(((30, 40, "2021"), (36, 46, "2022"), (33, 52, "2023"), (45, 60, "2024")),
                    key=lambda t: Fr(t[0], t[1]))[2] == "2022"),
     "Cedar/Ash is 30/40 = 75% in 2021, 36/46 = about 78% in 2022, 33/52 = about 63% in 2023 and 45/60 = 75% "
     "in 2024, so 2022 is the greatest. Trap: 2024 has the largest Cedar output but not the largest share.",
     "Annual output of three bakeries (thousands of loaves)\n\nYear | Ash | Birch | Cedar\n"
     "2021 | 40 | 55 | 30\n2022 | 46 | 52 | 36\n2023 | 52 | 58 | 33\n2024 | 60 | 54 | 45"),
    ("GRE-QR-10", 4, "From 2022 to 2024, Ash Bakery's output increased by approximately what percent?",
     ["14%", "23%", "30%", "35%", "60%"], "30%", round(float(Fr(60 - 46, 46) * 100), 0),
     "The increase is 60 - 46 = 14 thousand, and 14/46 is about 30%. Trap: 14% is the absolute increase "
     "read as a percent.",
     "Annual output of three bakeries (thousands of loaves)\n\nYear | Ash | Birch | Cedar\n"
     "2021 | 40 | 55 | 30\n2022 | 46 | 52 | 36\n2023 | 52 | 58 | 33\n2024 | 60 | 54 | 45"),
    ("GRE-QR-10", 4, "In 2021, Birch Bakery produced what fraction of the output of the three bakeries "
     "combined?",
     ["11/50", "11/25", "2/5", "1/2", "11/20"], "11/25", Fr(55, 40 + 55 + 30),
     "The combined output was 40 + 55 + 30 = 125, and 55/125 = 11/25. Trap: 11/50 divides by 250 instead of 125.",
     "Annual output of three bakeries (thousands of loaves)\n\nYear | Ash | Birch | Cedar\n"
     "2021 | 40 | 55 | 30\n2022 | 46 | 52 | 36\n2023 | 52 | 58 | 33\n2024 | 60 | 54 | 45"),
    ("GRE-QR-10", 2, "How many of the commuters surveyed are aged 30 to 49?",
     ["130", "160", "166", "170", "210"], "166", 70 + 30 + 66,
     "Add the 30-49 column: 70 + 30 + 66 = 166. Trap: 160 is the train row total.",
     "Main mode of travel of 400 commuters, by age group\n\nMode | Under 30 | 30-49 | 50 and over\n"
     "Train | 52 | 70 | 38\nBus | 44 | 30 | 36\nCar | 24 | 66 | 40"),
    ("GRE-QR-10", 3, "What percent of the commuters surveyed travel mainly by car?",
     ["26%", "30%", "32.5%", "35%", "40%"], "32.5%", ok("32.5%", Fr(24 + 66 + 40, 400) == Fr(325, 1000)),
     "Car commuters: 24 + 66 + 40 = 130, and 130/400 = 32.5%. Trap: 40% is the share of the largest "
     "single group.",
     "Main mode of travel of 400 commuters, by age group\n\nMode | Under 30 | 30-49 | 50 and over\n"
     "Train | 52 | 70 | 38\nBus | 44 | 30 | 36\nCar | 24 | 66 | 40"),
    ("GRE-QR-10", 5, "Of the commuters under 30, what fraction travel mainly by bus?",
     ["11/40", "11/30", "1/3", "11/25", "3/10"], "11/30", Fr(44, 52 + 44 + 24),
     "There are 52 + 44 + 24 = 120 commuters under 30, and 44/120 = 11/30. Trap: 11/40 divides by 160, the "
     "total of the train row.",
     "Main mode of travel of 400 commuters, by age group\n\nMode | Under 30 | 30-49 | 50 and over\n"
     "Train | 52 | 70 | 38\nBus | 44 | 30 | 36\nCar | 24 | 66 | 40"),
    ("GRE-QR-10", 6, "Suppose 14 of the train commuters aged 30 to 49 switched to the bus. The bus "
     "commuters would then be what percent of all 400 commuters?",
     ["27.5%", "29%", "31%", "33%", "35%"], "31%", ok("31%", Fr(44 + 30 + 36 + 14, 400) == Fr(31, 100)),
     "Bus commuters are now 44 + 30 + 36 + 14 = 124, and 124/400 = 31%. Trap: 27.5% ignores the switch "
     "(110/400).",
     "Main mode of travel of 400 commuters, by age group\n\nMode | Under 30 | 30-49 | 50 and over\n"
     "Train | 52 | 70 | 38\nBus | 44 | 30 | 36\nCar | 24 | 66 | 40"),
    # -- coordinate geometry (QR-11)
    ("GRE-QR-11", 2, "What is the slope of the line through the points (2, -1) and (6, 7)?",
     ["1/2", "2", "3", "4", "6"], "2", Fr(7 - (-1), 6 - 2),
     "Slope = (7 - (-1)) / (6 - 2) = 8/4 = 2. Trap: 4 is the horizontal change only."),
    ("GRE-QR-11", 3, "What is the distance between the points (-1, 2) and (4, 14)?",
     ["9", "11", "12", "13", "17"], "13", math.hypot(4 - (-1), 14 - 2),
     "The legs are 5 and 12, so the distance is √(25 + 144) = 13. Trap: 17 adds the legs."),
    ("GRE-QR-11", 4, "A line crosses the y-axis at (0, 5) and the x-axis at (4, 0). What is the area of the "
     "triangle formed by the line and the two axes?",
     ["9", "10", "12", "18", "20"], "10", Fr(1, 2) * 4 * 5,
     "The legs are 4 and 5, so the area is (1/2)(4)(5) = 10. Trap: 20 forgets the 1/2."),
    ("GRE-QR-11", 4, "What are the coordinates of the midpoint of the segment with endpoints (-3, 4) and "
     "(7, -2)?",
     ["(-5, 3)", "(2, 1)", "(2, 3)", "(4, 2)", "(5, 1)"], "(2, 1)",
     ok("(2, 1)", ((-3 + 7) / 2, (4 + -2) / 2) == (2, 1)),
     "Average the coordinates: ((-3 + 7)/2, (4 + (-2))/2) = (2, 1). Trap: (4, 2) adds without halving."),
    ("GRE-QR-11", 5, "Line l has slope -2/3 and passes through the point (6, 1). What is the y-intercept of l?",
     ["-3", "1", "3", "5", "7"], "5", 1 - Fr(-2, 3) * 6,
     "y - 1 = -2/3 (x - 6), so at x = 0, y = 1 + 4 = 5. Trap: -3 subtracts the slope term (1 - 4) instead of adding it."),
    ("GRE-QR-11", 5, "The lines y = 3x - 1 and 2y + x = 12 intersect at a point (a, b). What is a + b?",
     ["5", "6", "7", "8", "10"], "7", next(x + 3 * x - 1 for x in range(-20, 21) if 2 * (3 * x - 1) + x == 12),
     "Substitute: 2(3x - 1) + x = 12, so 7x = 14, x = 2 and y = 5. Then a + b = 7. Trap: 5 gives only b."),
    ("GRE-QR-11", 5, "What is the area of the region enclosed by the graphs of y = |x| and y = 6?",
     ["18", "36", "48", "72", "144"], "36", Fr(1, 2) * 12 * 6,
     "The vertices are (-6, 6), (6, 6) and (0, 0): base 12, height 6, area 36. Trap: 72 forgets the 1/2."),
    ("GRE-QR-11", 5, "The line through (a, 3) and (5, a) has slope 2. What is the value of a?",
     ["3", "13/3", "5", "6", "13"], "13/3", next(a for a in (Fr(n, 3) for n in range(-60, 61))
                                                  if a != 5 and Fr(a - 3, 5 - a) == 2),
     "Slope = (a - 3)/(5 - a) = 2, so a - 3 = 10 - 2a, 3a = 13 and a = 13/3. Trap: 13 forgets to divide by 3."),
]

# --------------------------------------------------------------------------- GRE quantitative comparison
# (skill, diff, given, quantity A, quantity B, key, cases (A, B), explanation)
_SQ = [Fr(n, 2) for n in range(-8, 9) if n != 0]
GRE_QC = [
    ("GRE-QR-09", 2, "y = 5.", "y^2", "20", "A", [(25, 20)], "y^2 = 25, which is greater than 20."),
    ("GRE-QR-09", 3, "x > 1.", "x^2", "x", "A", [(x * x, x) for x in (Fr(11, 10), Fr(3, 2), Fr(2), Fr(10), Fr(100))],
     "For x > 1, multiplying x by itself gives a larger number, so x^2 > x."),
    ("GRE-QR-09", 4, "x is not zero.", "x^2", "x", "D", [(x * x, x) for x in [*_SQ, Fr(1)]],
     "x = 2 gives 4 > 2, x = 1 gives 1 = 1 and x = 1/2 gives 1/4 < 1/2. Different cases give different "
     "relationships."),
    ("GRE-QR-09", 5, "0 < x < 1.", "x^3", "x^2", "B", [(x ** 3, x ** 2) for x in (Fr(1, 10), Fr(1, 2), Fr(9, 10))],
     "x^3 = x^2 * x, and multiplying a positive number by x < 1 makes it smaller, so x^3 < x^2."),
    ("GRE-QR-09", 5, "a and b are positive integers and a + b = 10.", "ab", "24", "D",
     [(a * (10 - a), 24) for a in range(1, 10)],
     "a = 4 gives ab = 24 (equal), a = 5 gives 25 (A greater) and a = 1 gives 9 (B greater)."),
    ("GRE-QR-09", 6, "x^2 = 16.", "x", "3", "D", [(x, 3) for x in (4, -4)],
     "x = 4 makes A greater, and x = -4 makes B greater."),
    ("GRE-QR-09", 6, "n is an integer greater than 1.", "2^n", "n^2", "D", [(2 ** n, n * n) for n in range(2, 11)],
     "n = 2 gives 4 = 4, n = 3 gives 8 < 9 and n = 5 gives 32 > 25."),
    ("GRE-QR-09", 4, "The average (arithmetic mean) of four numbers is 12, and one of the numbers is 20.",
     "The average of the other three numbers", "9", "A", [(Fr(48 - 20, 3), 9)],
     "The four numbers total 48, so the other three total 28, with average 28/3 = 9 1/3, which is greater "
     "than 9."),
    ("GRE-QR-09", 5, "x is a positive integer.", "x / (x + 1)", "(x + 1) / (x + 2)", "B",
     [(Fr(x, x + 1), Fr(x + 1, x + 2)) for x in range(1, 40)],
     "Cross-multiplying: x(x + 2) = x^2 + 2x is less than (x + 1)^2 = x^2 + 2x + 1, so A < B."),
    ("GRE-QR-09", 6, "A right triangle has legs a and b and hypotenuse c, with a, b and c positive.",
     "(a + b)^2", "2c^2", "D",
     [((a + b) ** 2, 2 * (a * a + b * b)) for a, b in ((1, 1), (3, 4), (5, 12))],
     "(a + b)^2 = c^2 + 2ab, and 2ab <= c^2, with equality only when a = b. So A = B for a = b = 1 but "
     "A < B for the 3-4-5 triangle."),
    ("GRE-QR-09", 7, "x and y are positive numbers and x + y = 1.", "x^2 + y^2", "1/2", "D",
     [(Fr(x, 6) ** 2 + (1 - Fr(x, 6)) ** 2, Fr(1, 2)) for x in range(1, 6)],
     "At x = y = 1/2 the quantities are equal (1/2), but at x = 1/3 we get 1/9 + 4/9 = 5/9 > 1/2."),
]

# --------------------------------------------------------------------------- GMAT multiple choice (no calculator)
GMAT_MC = [
    ("GM-QR-06", 3, "Which of the following is closest to (19.8 × 5.05) / 9.9?",
     ["5", "8", "10", "20", "50"], "10", round(19.8 * 5.05 / 9.9),
     "19.8 / 9.9 = 2, and 2 × 5.05 = 10.1, so the value is close to 10. Trap: 20 divides by 5 instead of 9.9."),
    ("GM-QR-06", 3, "What is the value of 15% of 80 plus 25% of 40?",
     ["20", "22", "24", "26", "28"], "22", Fr(15, 100) * 80 + Fr(25, 100) * 40,
     "15% of 80 is 12 and 25% of 40 is 10, so the total is 22. Trap: 26 swaps the percents (25% of 80 plus "
     "15% of 40)."),
    ("GM-QR-06", 4, "What is the value of (2.5 × 10^6) / (5 × 10^2)?",
     ["5", "50", "500", "5,000", "50,000"], "5,000", Fr(25, 10) * 10 ** 6 / (5 * 10 ** 2),
     "2.5/5 = 0.5 and 10^6/10^2 = 10^4, so the result is 0.5 × 10^4 = 5,000. Trap: 50,000 forgets the 0.5."),
    ("GM-QR-06", 3, "What is the value of 998 × 12?",
     ["11,876", "11,966", "11,976", "11,986", "12,024"], "11,976", 998 * 12,
     "998 × 12 = 1,000 × 12 - 2 × 12 = 12,000 - 24 = 11,976. Trap: 12,024 adds the 24 instead of subtracting it."),
    ("GM-QR-06", 4, "Which of the following is closest to √80 + √35?",
     ["12", "13", "14", "15", "17"], "15", round(math.sqrt(80) + math.sqrt(35)),
     "√80 is just under 9 (about 8.94) and √35 is just under 6 (about 5.92), so the sum is about 14.9, "
     "closest to 15. Trap: 14 comes from rounding both roots down."),
    ("GM-QR-06", 5, "What is the value of (1/3 - 1/4) / (1/6 - 1/8)?",
     ["1/2", "1", "2", "3", "4"], "2", (Fr(1, 3) - Fr(1, 4)) / (Fr(1, 6) - Fr(1, 8)),
     "1/3 - 1/4 = 1/12 and 1/6 - 1/8 = 1/24, so the ratio is 2. Trap: 1/2 inverts the division."),
    ("GM-QR-06", 5, "What is the value of 7.8 × 7.8 - 2.2 × 2.2?",
     ["50.4", "54", "56", "60.8", "61.6"], "56", Fr("7.8") ** 2 - Fr("2.2") ** 2,
     "Difference of squares: (7.8 - 2.2)(7.8 + 2.2) = 5.6 × 10 = 56. Trap: 50.4 uses 5.6 × 9."),
    ("GM-QR-06", 3, "Which of the following is closest to 4,999 × 0.0201?",
     ["10", "50", "100", "200", "1,000"], "100", round(4999 * 0.0201, -2),
     "4,999 is about 5,000 and 0.0201 is about 0.02, so the product is about 100 (the exact value is "
     "100.48). Trap: 10 and 1,000 misplace the decimal point."),
]


def _same(key: str, computed: object) -> bool:
    if isinstance(computed, str):
        return computed == key
    try:
        return Fr(key.replace(",", "").replace("%", "")) == Fr(computed).limit_denominator(10 ** 6)  # type: ignore[arg-type]
    except (ValueError, TypeError):
        pass
    try:  # forms like "1/50" with a Fraction, or irrational labels already checked via ok()
        return abs(float(Fr(key)) - float(computed)) < 1e-9  # type: ignore[arg-type]
    except (ValueError, TypeError):
        return False


def _mc(bank: Bank, rows: list, calculator: bool) -> None:
    for row in rows:
        skill, diff, stem, opts, key, computed, expl = row[:7]
        assert 1 <= diff <= 7 and len(opts) == 5, stem
        assert key in opts and len(set(opts)) == len(opts), stem
        assert _same(key, computed), (stem, key, computed)
        extra = {"stimulus": row[7]} if len(row) > 7 else {}
        item = bank.written(skill, diff, "multiple_choice", stem, LETTERS[opts.index(key)], expl,
                            options=lettered(opts), calculator_allowed=calculator, **extra)
        item["validation_results"]["key_verified_by"] = VERIFIED


def build_gre() -> Bank:
    bank = Bank("gre", seed=2026_12_03, written_tag="N")
    _mc(bank, GRE_MC, True)
    for skill, diff, given, qa, qb, key, cases, expl in GRE_QC:
        assert qc_key(cases) == key, (qa, qb, key, qc_key(cases))
        stem = "Compare the two quantities.\n\n" + (f"{given}\n\n" if given else "") + \
            f"Quantity A: {qa}\nQuantity B: {qb}"
        item = bank.written(skill, diff, "quantitative_comparison", stem, key, expl,
                            options=list(QC_OPTIONS), calculator_allowed=True)
        item["validation_results"]["key_verified_by"] = VERIFIED
    return bank


def build_gmat() -> Bank:
    bank = Bank("gmat", seed=2026_12_04, written_tag="N")
    _mc(bank, GMAT_MC, False)
    return bank

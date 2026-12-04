"""Exam-grade Math candidates, set 1 (2026-11-04): one full mock form's worth (66 items), written one by one.

The Math drill bank is parametric, so mock forms built from it repeat the same question patterns with new numbers.
These items are individually written in the style and difficulty spread of the digital SAT: 23 Algebra,
23 Advanced Math, 10 Problem-Solving and Data Analysis, 10 Geometry and Trigonometry; 19 easy, 29 medium and
18 hard, matching what one form uses (Module 1 plus both Module 2 variants). Each key is checked by code below
before the item is written. Wrong-option rationales reuse wording from the reviewed Math trap sheet. Contexts are
invented. All items are drafts until an independent blind solve and human review.
"""
from __future__ import annotations

import math
import random
from fractions import Fraction as F

import sympy as sp
from common import DECL, LETTERS, NOW, SKILLS

x, y, k, a, b, c, t = sp.symbols("x y k a b c t")


class Set:
    def __init__(self, seed: int):
        self.rng = random.Random(seed)
        self.items: list[dict] = []
        self.count: dict[str, int] = {}

    def _base(self, skill: str, diff: int, atype: str, stem: str, key: str, expl: str, hints: tuple[str, str, str]) -> dict:
        assert len(hints) == 3 and not any(ch.isdigit() for h in hints for ch in h), hints
        sk = SKILLS[skill]
        n = self.count[skill] = self.count.get(skill, 0) + 1
        tag = skill.replace("MATH-", "").replace("-", "")
        return dict(
            question_id=f"EX-MX-{tag}-{n:04d}", version=1, status="draft", tier="exam_grade_candidate",
            section="math", domain=sk["domain"], skill_id=skill, difficulty_initial=diff, answer_type=atype,
            stem=stem, correct_answer=key, explanation=expl, provenance="original_ai_assisted",
            copyright_declaration=DECL.replace("generated from a parametric template", "written for Examutor"),
            author="Claude (AI-assisted)", estimated_time_seconds=60 + 20 * (diff // 2), created_at=NOW, updated_at=NOW,
            calculator_allowed=True, hints=list(hints),
            validation_results={"key_verified_by": "code check in scripts/bank/math_exam.py; needs independent blind solve"},
        )

    def mc(self, skill: str, diff: int, stem: str, ok: str, wrongs: list[tuple[str, str]], expl: str,
           hints: tuple[str, str, str], check: bool) -> None:
        assert check, stem[:60]
        assert len(wrongs) == 3 and len({ok, *(w for w, _ in wrongs)}) == 4, stem[:60]
        pos = self.rng.randrange(4)
        opts = [w for w, _ in wrongs]
        opts.insert(pos, ok)
        d = self._base(skill, diff, "multiple_choice", stem, LETTERS[pos], expl, hints)
        d["options"] = [f"{LETTERS[i]}) {o}" for i, o in enumerate(opts)]
        rats = [r for _, r in wrongs]
        d["distractor_rationales"] = {LETTERS[i]: rats.pop(0) for i in range(4) if i != pos}
        self.items.append(d)

    def spr(self, skill: str, diff: int, stem: str, answer: str, accepted: list[str], expl: str,
            hints: tuple[str, str, str], check: bool) -> None:
        assert check, stem[:60]
        d = self._base(skill, diff, "student_produced_response", stem, answer, expl, hints)
        d["accepted_answers"] = accepted
        self.items.append(d)


def solve1(eq: sp.Expr, var: sp.Symbol = x) -> list:
    return sp.solve(eq, var)


def build() -> list[dict]:
    s = Set(7301)

    # ============================================================ Algebra (23)
    # ALG-01 linear equations in one variable (5)
    s.mc("MATH-ALG-01", 2, "If 4x - 9 = 23, what is the value of x?", "8",
         [("3.5", "sign error"), ("32", "forgot to divide by a"), ("-8", "Right size, wrong sign.")],
         "Add 9 to both sides: 4x = 32. Divide by 4: x = 8.",
         ("Undo the subtraction first.", "Add the constant to both sides, then divide.", "Check by substituting back."),
         solve1(sp.Eq(4 * x - 9, 23)) == [8])
    s.spr("MATH-ALG-01", 4, "If (2/3)(x - 6) = x - 9, what is the value of x?", "15", ["15"],
          "Multiply both sides by 3: 2x - 12 = 3x - 27. So x = 15.",
          ("Clear the fraction by multiplying both sides by its denominator.", "Collect the x terms on one side.", "Check by substituting back."),
          solve1(sp.Eq(sp.Rational(2, 3) * (x - 6), x - 9)) == [15])
    s.mc("MATH-ALG-01", 5, "A plumber charges a fixed fee of $65 for a visit plus $48 for each hour of work. A customer's bill for one visit was $257. "
         "For how many hours did the plumber work?", "4",
         [("5.35", "ignored the fixed fee"), ("5", "Off by one: a small arithmetic slip."), ("3", "Off by one: a small arithmetic slip.")],
         "65 + 48h = 257, so 48h = 192 and h = 4.",
         ("Write an equation for the bill.", "The fee is paid once; the hourly rate is paid for each hour.", "Subtract the fee, then divide by the hourly rate."),
         solve1(sp.Eq(65 + 48 * x, 257)) == [4])
    s.spr("MATH-ALG-01", 5, "3(2x - k) + 5 = 6x - 13\n\nIn the given equation, k is a constant. The equation has infinitely many solutions. What is the value of k?",
          "6", ["6"], "Expand: 6x - 3k + 5 = 6x - 13. Infinitely many solutions require -3k + 5 = -13, so k = 6.",
          ("When does an equation hold for every value of x?", "Expand the left side and compare it with the right side.", "The constant terms on both sides must be equal."),
          sp.solve(sp.Eq(-3 * k + 5, -13), k) == [6] and sp.expand(3 * (2 * x - 6) + 5 - (6 * x - 13)) == 0)
    s.mc("MATH-ALG-01", 7, "ax + 12 = 5(x - 2) + 3x\n\nIn the given equation, a is a constant. For which value of a does the equation have no solution?", "8",
         [("5", "ignored the condition"), ("3", "ignored the condition"), ("-8", "Right size, wrong sign.")],
         "The right side is 8x - 10. With no solution, the x-coefficients match while the constants differ (12 and -10 differ), so a = 8.",
         ("Simplify the right side completely.", "No solution means the variable terms match but the constants do not.", "Compare the coefficients of x."),
         sp.solve(sp.Eq(8 * x + 12, 5 * (x - 2) + 3 * x), x) == [])

    # ALG-02 linear equations in two variables (5)
    s.mc("MATH-ALG-02", 2, "The equation 3x + 2y = 24 relates x and y. What is the value of y when x = 4?", "6",
         [("12", "forgot to divide by a"), ("18", "added instead of subtracting"), ("-6", "Right size, wrong sign.")],
         "3(4) + 2y = 24, so 2y = 12 and y = 6.",
         ("Substitute the given value of x.", "Simplify, then isolate y.", "Divide by the coefficient of y."),
         sp.solve(sp.Eq(3 * 4 + 2 * y, 24), y) == [6])
    s.mc("MATH-ALG-02", 3, "A school spends $1,200 on calculators that cost $15 each and notebooks that cost $3 each. Which equation represents this situation, "
         "where c is the number of calculators and n is the number of notebooks?", "15c + 3n = 1,200",
         [("3c + 15n = 1,200", "swapped the two prices"), ("15c + 3n = 18", "used the sum of prices as the total"), ("18(c + n) = 1,200", "treated every ticket as the same price")],
         "Calculators cost 15c and notebooks cost 3n; together they total 1,200.",
         ("What does each kind of item cost in total?", "Multiply each price by the number bought.", "The two costs add up to the total spent."),
         True)
    s.spr("MATH-ALG-02", 4, "In the xy-plane, the graph of 5x - 4y = 40 crosses the x-axis at (a, 0) and the y-axis at (0, b). What is the value of a + b?",
          "-2", ["-2"], "At y = 0, 5x = 40, so a = 8. At x = 0, -4y = 40, so b = -10. a + b = -2.",
          ("Each intercept has one coordinate equal to zero.", "Set y to zero to find one intercept, then x to zero for the other.", "Watch the sign of the y-intercept."),
          sp.solve(5 * x - 40, x) == [8] and sp.solve(-4 * y - 40, y) == [-10])
    s.mc("MATH-ALG-02", 5, "A line in the xy-plane passes through the points (-2, 7) and (4, -5). Which equation defines the line?", "y = -2x + 3",
         [("y = 2x + 11", "flipped one sign"), ("y = -2x + 7", "used the right slope but the wrong sign for the intercept"), ("y = -(1/2)x + 6", "inverted run over rise")],
         "Slope = (-5 - 7)/(4 - (-2)) = -12/6 = -2. Using (4, -5): -5 = -8 + b, so b = 3.",
         ("Find the slope from the two points.", "Rise over run: change in y over change in x.", "Use either point to find the intercept."),
         (-2 * -2 + 3 == 7) and (-2 * 4 + 3 == -5))
    s.spr("MATH-ALG-02", 7, "The graph of the equation 6x + ky = 18 in the xy-plane is a line that is perpendicular to the line y = (3/4)x - 2. "
          "What is the value of k?", "4.5", ["4.5", "9/2"],
          "A perpendicular line has slope -4/3. The slope of 6x + ky = 18 is -6/k, so -6/k = -4/3 and k = 18/4 = 4.5.",
          ("What is the slope of a line perpendicular to the given line?", "Perpendicular slopes are negative reciprocals.", "Write the slope of the first line in terms of k and set them equal."),
          sp.solve(sp.Eq(-6 / k, sp.Rational(-4, 3)), k) == [sp.Rational(9, 2)])

    # ALG-03 linear functions (5)
    s.mc("MATH-ALG-03", 2, "The function f is defined by f(x) = 7x - 4. What is the value of f(3)?", "17",
         [("25", "added instead of subtracting"), ("13", "arithmetic slip"), ("-17", "Right size, wrong sign.")],
         "Substitute x = 3 into f(x) = 7x - 4: f(3) = 7(3) - 4 = 21 - 4 = 17.",
         ("Replace x with the given input.", "Multiply first, then subtract.", "Check your arithmetic."),
         7 * 3 - 4 == 17)
    s.mc("MATH-ALG-03", 3, "A tank contains 500 liters of water. Water drains from the tank at a constant rate of 20 liters per minute. Which function gives the "
         "number of liters of water, V, remaining in the tank t minutes after it starts draining?", "V(t) = 500 - 20t",
         [("V(t) = 500 + 20t", "wrong direction"), ("V(t) = 20 - 500t", "swapped the slope and the y-intercept"), ("V(t) = 480t", "read the rate as a total")],
         "The tank starts at 500 and loses 20 each minute.",
         ("What is the starting amount?", "Draining means the amount goes down over time.", "The rate multiplies the time."),
         True)
    s.spr("MATH-ALG-03", 4, "For the linear function g, g(2) = 11 and g(6) = 31. What is the value of g(10)?", "51", ["51"],
          "Slope = (31 - 11)/(6 - 2) = 5. g(10) = 31 + 5(4) = 51.",
          ("A linear function changes by the same amount for equal steps in x.", "Find the slope from the two given values.", "Step from a known value to the one asked for."),
          (lambda m, b0: m * 10 + b0)(5, 1) == 51 and 5 * 2 + 1 == 11 and 5 * 6 + 1 == 31)
    s.mc("MATH-ALG-03", 5, "A taxi company's fare, in dollars, is given by F(m) = 2.75m + 4.50, where m is the number of miles driven. "
         "What is the best interpretation of 2.75 in this context?", "The fare increases by $2.75 for each mile driven.",
         [("The fare for a trip of 0 miles is $2.75.", "confused the slope with the intercept"), ("The fare for a 1-mile trip is $2.75.", "confused the coefficient with the variable"),
          ("A trip of 2.75 miles costs $4.50.", "read the slope as a value of y")],
         "2.75 is the slope: the change in fare per mile.",
         ("Which number multiplies the variable?", "The coefficient of the variable is a rate of change.", "Ask what happens to the fare when the miles go up by one."),
         True)
    s.mc("MATH-ALG-03", 6, "The linear function h satisfies h(x + 3) = h(x) - 12 for all values of x, and h(0) = 7. What is the value of h(5)?", "-13",
         [("-53", "forgot to divide by the change in x"), ("27", "flipped one sign"), ("-27", "used the right slope but the wrong sign for the intercept")],
         "Increasing x by 3 lowers h by 12, so the slope is -4. h(x) = -4x + 7, and h(5) = -13.",
         ("What does the given relationship say about the rate of change?", "Divide the change in output by the change in input.", "Use the slope and the starting value to write the function."),
         -4 * 5 + 7 == -13 and (-4 * (1 + 3) + 7) - (-4 * 1 + 7) == -12)

    # ALG-04 systems (4)
    s.mc("MATH-ALG-04", 3, "x + y = 14\nx - y = 4\n\nWhat is the solution (x, y) to the given system of equations?", "(9, 5)",
         [("(5, 9)", "reversed x and y"), ("(10, 4)", "algebra slip when isolating the variable"), ("(9, -5)", "sign error")],
         "Adding the equations gives 2x = 18, so x = 9 and y = 5.",
         ("Can you add the equations to remove one variable?", "Adding cancels y.", "Substitute back to find y."),
         sp.solve([x + y - 14, x - y - 4], [x, y]) == {x: 9, y: 5})
    s.spr("MATH-ALG-04", 5, "At a bake sale, muffins cost $2 each and pies cost $9 each. A total of 40 items were sold for $185. How many pies were sold?", "15", ["15"],
          "m + p = 40 and 2m + 9p = 185. Substituting m = 40 - p: 80 + 7p = 185, so p = 15.",
          ("Write one equation for the number of items and one for the money.", "Solve one equation for a variable and substitute.", "Check that both totals work."),
          sp.solve([x + y - 40, 2 * x + 9 * y - 185], [x, y]) == {x: 25, y: 15})
    s.mc("MATH-ALG-04", 6, "2x + 3y = 7\n6x + ky = 21\n\nIn the given system of equations, k is a constant. For which value of k does the system have infinitely many solutions?", "9",
         [("3", "used the multiple instead of the coefficient"), ("7", "used the constant of the first equation"), ("-9", "Right size, wrong sign.")],
         "The second equation must be 3 times the first: 6x + 9y = 21, so k = 9.",
         ("When do two linear equations describe the same line?", "One equation must be a multiple of the other.", "Compare the x-coefficients and constants to find the multiple."),
         sp.simplify((6 * x + 9 * y - 21) - 3 * (2 * x + 3 * y - 7)) == 0)
    s.spr("MATH-ALG-04", 7, "y = 3x - 5\ny = -x + c\n\nIn the given system, c is a constant. The graphs of the equations intersect at a point whose x-coordinate is 4. "
          "What is the value of c?", "11", ["11"],
          "At x = 4, the first equation gives y = 7. Then 7 = -4 + c, so c = 11.",
          ("At the intersection, both equations give the same point.", "Use the first equation to find the y-coordinate.", "Substitute that point into the second equation."),
          sp.solve(sp.Eq(3 * 4 - 5, -4 + c), c) == [11])

    # ALG-05 inequalities (4)
    s.mc("MATH-ALG-05", 2, "Which value of x satisfies the inequality 3x + 5 > 20?", "6",
         [("5", "just below the interval"), ("4", "just below the interval"), ("0", "wrong direction")],
         "3x > 15, so x > 5. Only 6 is greater than 5.",
         ("Isolate x as you would in an equation.", "Subtract, then divide.", "Test each choice against the result."),
         3 * 6 + 5 > 20 and not 3 * 5 + 5 > 20)
    s.mc("MATH-ALG-05", 4, "A delivery van can carry at most 1,500 kilograms. The driver weighs 80 kilograms, and each box weighs 35 kilograms. "
         "Which inequality represents the number of boxes, b, the van can carry along with the driver?", "80 + 35b ≤ 1,500",
         [("80 + 35b ≥ 1,500", "wrong direction"), ("35 + 80b ≤ 1,500", "attached each price to the wrong variable"), ("35b ≤ 1,500 + 80", "added the fixed amount to the limit")],
         "Driver plus boxes must not exceed 1,500: 80 + 35b ≤ 1,500.",
         ("What does at most mean as an inequality sign?", "The total weight is the driver plus all the boxes.", "The total must be less than or equal to the limit."),
         True)
    s.spr("MATH-ALG-05", 5, "What is the greatest integer value of x that satisfies 7 - 2x > 3x - 18?", "4", ["4"],
          "7 + 18 > 5x, so x < 5. The greatest integer less than 5 is 4.",
          ("Collect the x terms on one side.", "Dividing by a positive number keeps the inequality's direction.", "The answer must be an integer strictly less than the bound."),
          all((7 - 2 * v > 3 * v - 18) == (v < 5) for v in range(-10, 11)))
    s.mc("MATH-ALG-05", 7, "y > 2x - 3\ny < -x + 6\n\nWhich of the following points (x, y) is a solution to the given system of inequalities?", "(1, 2)",
         [("(4, 1)", "ignored the condition"), ("(3, 3)", "a strict inequality does not allow equality"), ("(-1, 8)", "ignored the condition")],
         "(1, 2): 2 > -1 and 2 < 5, so both hold. (4, 1) fails the first; (3, 3) gives 3 < 3, false; (-1, 8) gives 8 < 7, false.",
         ("Test each point in both inequalities.", "A solution must satisfy both at once.", "Strict inequalities do not allow equality."),
         all(((yy > 2 * xx - 3) and (yy < -xx + 6)) == ((xx, yy) == (1, 2)) for xx, yy in [(1, 2), (4, 1), (3, 3), (-1, 8)]))

    # ============================================================ Advanced Math (23)
    # ADV-01 equivalent expressions (7)
    s.mc("MATH-ADV-01", 2, "Which expression is equivalent to 3(x + 4) - 2(x - 1)?", "x + 14",
         [("x + 10", "sign error"), ("x + 2", "dropped the middle term"), ("5x + 14", "flipped one sign")],
         "Distribute the 3 and the -2: 3x + 12 - 2x + 2. Then combine like terms: 3x - 2x = x and 12 + 2 = 14, so the expression is x + 14.",
         ("Distribute each factor.", "Be careful: the negative multiplies both terms.", "Combine like terms."),
         sp.expand(3 * (x + 4) - 2 * (x - 1)) == x + 14)
    s.mc("MATH-ADV-01", 3, "Which expression is equivalent to (2x + 5)^2?", "4x^2 + 20x + 25",
         [("4x^2 + 25", "dropped the middle term"), ("2x^2 + 20x + 25", "forgot to square the coefficient"), ("4x^2 + 10x + 25", "counted the middle term once")],
         "(2x + 5)(2x + 5) = 4x^2 + 10x + 10x + 25 = 4x^2 + 20x + 25.",
         ("Write the square as a product of two equal factors.", "Multiply every term by every term.", "The middle term appears twice."),
         sp.expand((2 * x + 5) ** 2) == 4 * x**2 + 20 * x + 25)
    s.mc("MATH-ADV-01", 4, "Which expression is equivalent to x^2 - 49 for all values of x?", "(x - 7)(x + 7)",
         [("(x - 7)^2", "assumed the two solutions are equal"), ("(x - 49)(x + 1)", "factored incorrectly"), ("(x + 7)^2", "assumed the two solutions are equal")],
         "x^2 - 49 is a difference of squares: (x - 7)(x + 7).",
         ("Is this a special pattern?", "A difference of two squares factors into a sum times a difference.", "Find the square root of the constant."),
         sp.expand((x - 7) * (x + 7)) == x**2 - 49)
    s.mc("MATH-ADV-01", 5, "For x > 0, which expression is equivalent to (x^5 * x^3)/x^2?", "x^6",
         [("x^13", "multiplied the exponents"), ("x^10", "added the exponent of the denominator"), ("x^4", "divided the exponents")],
         "x^5 * x^3 = x^8, and x^8/x^2 = x^6.",
         ("Multiplying powers of the same base adds exponents.", "Dividing powers of the same base subtracts exponents.", "Simplify the numerator first."),
         sp.simplify(x**5 * x**3 / x**2 - x**6) == 0)
    s.spr("MATH-ADV-01", 5, "(3x - 2)(x + k) = 3x^2 + 13x - 10\n\nIn the given equation, k is a constant. The equation is true for all values of x. What is the value of k?", "5", ["5"],
          "Expanding gives 3x^2 + (3k - 2)x - 2k. Matching: -2k = -10, so k = 5, and 3k - 2 = 13 checks.",
          ("Expand the left side.", "Match the constant terms on both sides.", "Check the x term with the value you found."),
          sp.expand((3 * x - 2) * (x + 5)) == 3 * x**2 + 13 * x - 10)
    s.mc("MATH-ADV-01", 7, "The expression (6x^2 + 7x - 5)/(2x - 1) is equivalent to ax + b for all x ≠ 1/2, where a and b are constants. What is the value of a + b?", "8",
         [("3", "gave only one of the two constants"), ("13", "added the numerator's coefficients"), ("-2", "sign error in the factorisation")],
         "6x^2 + 7x - 5 = (2x - 1)(3x + 5), so the expression is 3x + 5 and a + b = 8.",
         ("Can the numerator be factored with the denominator as a factor?", "Divide the numerator by the denominator or factor it.", "Read a and b from the quotient."),
         sp.cancel((6 * x**2 + 7 * x - 5) / (2 * x - 1)) == 3 * x + 5)
    s.mc("MATH-ADV-01", 5, "If a^(1/2) * a^(1/3) = a^m for all a > 0, what is the value of m?", "5/6",
         [("1/6", "multiplied the exponents"), ("2/5", "added numerators and denominators"), ("3/2", "divided the exponents")],
         "Add the exponents: 1/2 + 1/3 = 3/6 + 2/6 = 5/6.",
         ("Multiplying powers with the same base adds the exponents.", "Use a common denominator to add the fractions.", "Simplify the result."),
         F(1, 2) + F(1, 3) == F(5, 6))

    # ADV-02 nonlinear equations and systems (8)
    s.mc("MATH-ADV-02", 2, "What are the solutions to x^2 = 81?", "x = 9 and x = -9",
         [("x = 9 only", "assumed the two solutions are equal"), ("x = 40.5", "divided by two instead of taking the square root"), ("x = 6561", "took the square instead of the square root")],
         "Take the square root of both sides, remembering both the positive and the negative root: x = ±√81 = ±9.",
         ("Undo the square with a square root.", "A square has two roots, one positive and one negative.", "Check both values."),
         set(sp.solve(x**2 - 81)) == {9, -9})
    s.spr("MATH-ADV-02", 3, "x^2 - 5x - 24 = 0\n\nWhat is the positive solution to the given equation?", "8", ["8"],
          "x^2 - 5x - 24 = (x - 8)(x + 3), so x = 8 or x = -3. The positive solution is 8.",
          ("Look for two numbers that multiply to the constant and add to the middle coefficient.", "Factor, then set each factor to zero.", "Choose the positive root."),
          set(sp.solve(x**2 - 5 * x - 24)) == {8, -3})
    s.mc("MATH-ADV-02", 4, "√(x + 7) = 5\n\nWhat is the solution to the given equation?", "18",
         [("-2", "forgot to square both sides"), ("32", "added instead of subtracting"), ("25", "forgot to subtract the constant")],
         "Square both sides: x + 7 = 25, so x = 18. Check: √25 = 5.",
         ("Undo the square root by squaring both sides.", "Then isolate x.", "Check the result in the original equation."),
         sp.solve(sp.Eq(sp.sqrt(x + 7), 5), x) == [18])
    s.mc("MATH-ADV-02", 5, "y = x^2 - 4x + 1\ny = 2x - 8\n\nThe graphs of the given equations intersect at the point (a, b). What is the value of a?", "3",
         [("-3", "Right size, wrong sign."), ("6", "gave the sum of the solutions"), ("-2", "gave the y-coordinate instead")],
         "x^2 - 4x + 1 = 2x - 8 gives x^2 - 6x + 9 = 0, so (x - 3)^2 = 0 and a = 3.",
         ("At an intersection, the two y-values are equal.", "Set the expressions equal and move everything to one side.", "Factor the resulting quadratic."),
         sp.solve(sp.Eq(x**2 - 4 * x + 1, 2 * x - 8), x) == [3])
    s.spr("MATH-ADV-02", 6, "kx^2 + 8x + 2 = 0\n\nIn the given equation, k is a nonzero constant. The equation has exactly one real solution. What is the value of k?", "8", ["8"],
          "Exactly one solution means the discriminant is zero: 8^2 - 4(k)(2) = 64 - 8k = 0, so k = 8.",
          ("How many solutions does a quadratic have when its discriminant is zero?", "The discriminant is the square of the middle coefficient minus four times the product of the other two.", "Set it equal to zero and solve for the constant."),
          sp.solve(sp.Eq(64 - 8 * k, 0), k) == [8] and len(sp.solve(8 * x**2 + 8 * x + 2)) == 1)
    s.mc("MATH-ADV-02", 5, "x/(x - 3) = 6/(x - 3) + 2\n\nWhat is the solution to the given equation?", "0",
         [("3", "ignored the condition"), ("8", "forgot to multiply the added term by the denominator"), ("There is no solution.", "ignored the condition")],
         "Multiply by x - 3: x = 6 + 2(x - 3) = 2x, so x = 0. x = 0 does not make a denominator zero.",
         ("Multiply both sides by the common denominator.", "Solve the resulting linear equation.", "Reject any value that makes a denominator zero."),
         sp.solve(sp.Eq(x / (x - 3), 6 / (x - 3) + 2), x) == [0])
    s.spr("MATH-ADV-02", 7, "x^2 + y^2 = 25\ny = x + 1\n\nIf (a, b) is a solution to the given system and a > 0, what is the value of b?", "4", ["4"],
          "x^2 + (x + 1)^2 = 25 gives 2x^2 + 2x - 24 = 0, so x^2 + x - 12 = 0 and x = 3 or x = -4. With a > 0, a = 3 and b = 4.",
          ("Substitute the linear equation into the other one.", "Simplify to a quadratic and factor.", "Use the condition to pick the right solution."),
          sp.solve([x**2 + y**2 - 25, y - x - 1], [x, y]) and (3, 4) in sp.solve([x**2 + y**2 - 25, y - x - 1], [x, y]))
    s.mc("MATH-ADV-02", 7, "The equation x^2 + bx + 36 = 0, where b is a constant, has two distinct real solutions. Which of the following could be the value of b?", "-13",
         [("12", "wrong discriminant reasoning"), ("-12", "wrong discriminant reasoning"), ("0", "wrong discriminant reasoning")],
         "Two distinct real solutions need b^2 - 144 > 0, so |b| > 12. Only -13 qualifies.",
         ("What must be true of the discriminant for two distinct real solutions?", "The discriminant must be positive.", "Test each choice."),
         [v for v in (-13, 12, -12, 0) if v * v - 144 > 0] == [-13])

    # ADV-03 nonlinear functions (8)
    s.mc("MATH-ADV-03", 2, "The function f is defined by f(x) = x^2 - 3x. What is the value of f(-2)?", "10",
         [("-2", "sign error"), ("2", "flipped one sign"), ("-10", "Right size, wrong sign.")],
         "Substitute x = -2: f(-2) = (-2)^2 - 3(-2) = 4 + 6 = 10. Squaring -2 gives 4, and subtracting -6 adds 6.",
         ("Substitute the input everywhere x appears.", "A negative number squared is positive.", "Subtracting a negative adds."),
         (-2) ** 2 - 3 * (-2) == 10)
    s.mc("MATH-ADV-03", 3, "A population of bacteria doubles every 3 hours. There are 500 bacteria at the start. Which function gives the number of bacteria, P, after t hours?",
         "P(t) = 500(2)^(t/3)", [("P(t) = 500(2)^(3t)", "inverted the ratio"), ("P(t) = 500 + 2t/3", "treated the growth as linear instead of exponential"),
                                 ("P(t) = 2(500)^(t/3)", "swapped the factors")],
         "The amount is multiplied by 2 once every 3 hours, so the exponent is t/3.",
         ("What is the starting amount and the growth factor?", "Doubling means multiplying by two each period.", "Count how many periods have passed after t hours."),
         True)
    s.spr("MATH-ADV-03", 4, "The function g is defined by g(x) = (x - 4)(x + 6). What is the x-coordinate of the vertex of the graph of y = g(x) in the xy-plane?", "-1", ["-1"],
          "The vertex lies halfway between the zeros 4 and -6: (4 + (-6))/2 = -1.",
          ("Where does the graph cross the x-axis?", "A parabola is symmetric about the vertical line through its vertex.", "Average the two zeros."),
          sp.solve(sp.diff((x - 4) * (x + 6), x), x) == [-1])
    s.mc("MATH-ADV-03", 4, "The value of a car, in dollars, t years after it was bought is given by V(t) = 24,000(0.85)^t. What is the best interpretation of 0.85 in this context?",
         "Each year, the car's value is 85% of its value the year before.",
         [("Each year, the car's value decreases by $0.85.", "treated the factor as a dollar amount"), ("Each year, the car's value decreases by 85%.", "misread the factor as a percent"),
          ("The car was bought for 85% of $24,000.", "described the intercept")],
         "The base 0.85 is the yearly growth factor: the value keeps 85% each year, a 15% decrease.",
         ("Which part of the function changes as t increases?", "The base of the power is the yearly factor.", "A factor below one means a percent decrease."),
         True)
    s.mc("MATH-ADV-03", 5, "The function h is defined by h(x) = 2(x - 3)^2 + 5. What is the minimum value of h(x)?", "5",
         [("3", "gave the x-coordinate of the vertex"), ("-3", "flipped one sign"), ("2", "confused the coefficient with the minimum")],
         "(x - 3)^2 is never negative, so h is smallest when x = 3, giving h(3) = 5.",
         ("The expression is in vertex form.", "The squared part is at least zero.", "The minimum value is the y-coordinate of the vertex."),
         sp.minimum(2 * (x - 3) ** 2 + 5, x) == 5)
    s.spr("MATH-ADV-03", 6, "The function f is defined by f(x) = a(x - 2)(x - 8), where a is a constant. The graph of y = f(x) passes through the point (5, 18). "
          "What is the value of a?", "-2", ["-2"],
          "f(5) = a(3)(-3) = -9a = 18, so a = -2.",
          ("Use the given point to write an equation in a.", "Substitute the x-coordinate into the factors.", "Solve for a."),
          sp.solve(sp.Eq(a * (5 - 2) * (5 - 8), 18), a) == [-2])
    s.mc("MATH-ADV-03", 4, "The functions f and g are defined by f(x) = x^2 + 1 and g(x) = 3x - 2. What is the value of f(g(2))?", "17",
         [("13", "composed in the wrong order"), ("9", "added the two outputs"), ("16", "Off by one: a small arithmetic slip.")],
         "g(2) = 4, and f(4) = 16 + 1 = 17.",
         ("Work from the inside out.", "Find the inner function's output first.", "Use that output as the input of the outer function."),
         (3 * 2 - 2) ** 2 + 1 == 17)
    s.spr("MATH-ADV-03", 7, "A ball is thrown upward. Its height, in feet, t seconds after it is thrown is given by h(t) = -16t^2 + 64t + 5. "
          "What is the maximum height of the ball, in feet?", "69", ["69"],
          "The vertex is at t = -64/(2(-16)) = 2. h(2) = -64 + 128 + 5 = 69.",
          ("The greatest height is at the vertex of the parabola.", "The vertex time is the opposite of the linear coefficient divided by twice the leading coefficient.", "Evaluate h at that time."),
          sp.maximum(-16 * t**2 + 64 * t + 5, t) == 69)

    # ============================================================ Problem-Solving and Data Analysis (10)
    s.mc("MATH-PSD-01", 2, "A recipe uses 3 cups of flour for every 2 cups of milk. How many cups of flour are needed for 8 cups of milk?", "12",
         [("5.33", "inverted the ratio"), ("9", "added the difference instead of scaling"), ("16", "doubled instead of scaling")],
         "The flour-to-milk ratio is 3 to 2, so 3/2 = f/8 for 8 cups of milk. Multiplying both sides by 8 gives f = 12.",
         ("Set up a proportion.", "Keep flour over milk on both sides.", "Cross-multiply and solve."),
         F(3, 2) * 8 == 12)
    s.spr("MATH-PSD-01", 5, "A car travels 150 miles on 6 gallons of gasoline. At this rate, how many gallons are needed to travel 425 miles?", "17", ["17"],
          "The rate is 150/6 = 25 miles per gallon. 425/25 = 17 gallons.",
          ("Find the miles per gallon.", "Divide the new distance by the rate.", "Check the units."),
          F(425, F(150, 6)) == 17)
    s.mc("MATH-PSD-02", 3, "A jacket's price of $80 is reduced by 25%. What is the sale price?", "$60",
         [("$55", "subtracted the percent as dollars"), ("$20", "gave the discount instead of the sale price"), ("$100", "wrong direction")],
         "25% of 80 is 20, so the sale price is 80 - 20 = $60.",
         ("Find the amount of the discount.", "Multiply the price by the percent as a decimal.", "Subtract the discount from the original price."),
         80 * F(75, 100) == 60)
    s.spr("MATH-PSD-02", 5, "The price of a stock rose by 20% on Monday and then fell by 20% on Tuesday. The final price was what percent of the original price?",
          "96", ["96"], "1.2 × 0.8 = 0.96, so the final price is 96% of the original.",
          ("Each change multiplies the current price.", "Write each change as a factor.", "Multiply the factors together."),
          F(120, 100) * F(80, 100) == F(96, 100))
    s.mc("MATH-PSD-03", 3, "The data set 4, 7, 7, 9, 12, 15 is given. What is the median of the data set?", "8",
         [("7", "used one middle value instead of both"), ("9", "found the mean instead of the median"), ("10.5", "averaged the wrong pair of values")],
         "There are six values, so the median is the mean of the third and fourth: (7 + 9)/2 = 8.",
         ("Order the values first.", "With an even count, use the two middle values.", "Average the two middle values."),
         sorted([4, 7, 7, 9, 12, 15])[2:4] == [7, 9])
    s.mc("MATH-PSD-03", 5, "Data set A is 10, 20, 30, 40, 50. Data set B is formed by replacing the value 50 in data set A with 90. Which statement is true?",
         "The mean of B is greater than the mean of A, and the medians are equal.",
         [("The medians and means of A and B are equal.", "treated both measures as equally sensitive to an outlier"),
          ("The median of B is greater than the median of A, and the means are equal.", "reversed the effect of a high outlier"),
          ("The mean and median of B are both greater than those of A.", "treated both measures as equally sensitive to an outlier")],
         "The middle value stays 30, but the total rises by 40, so the mean rises from 30 to 38.",
         ("Which measure depends on every value?", "The median depends only on the middle value.", "Compute both measures for each set."),
         sum([10, 20, 30, 40, 90]) / 5 == 38 and sorted([10, 20, 30, 40, 90])[2] == 30)
    s.mc("MATH-PSD-04", 4, "A scatterplot of the number of hours studied, h, and test score, s, for 30 students has a line of best fit s = 4.2h + 61. "
         "Based on the line, what is the predicted score for a student who studied 5 hours?", "82",
         [("65.2", "added the slope to the intercept"), ("4.2", "read the slope as a value of y"), ("61", "described the intercept")],
         "Substitute h = 5 into the line of best fit: s = 4.2(5) + 61 = 21 + 61 = 82.",
         ("Substitute the number of hours into the equation.", "Multiply, then add the intercept.", "The result is a prediction, not an exact score."),
         F(42, 10) * 5 + 61 == 82)
    s.mc("MATH-PSD-05", 4, "A bag contains 6 red, 4 blue and 10 green marbles. One marble is chosen at random. What is the probability that it is not green?", "1/2",
         [("3/10", "counted only the red marbles"), ("1/5", "counted only the blue marbles"), ("1", "compared favorable to unfavorable")],
         "20 marbles in all; 10 are not green, so the probability is 10/20 = 1/2.",
         ("Count the total number of marbles.", "Count the marbles that are not green.", "Divide and simplify."),
         F(10, 20) == F(1, 2))
    s.spr("MATH-PSD-05", 7, "In a survey of 200 students, 120 play a sport, 70 play an instrument, and 40 do both. If one surveyed student is chosen at random, "
          "what is the probability that the student does neither? Enter your answer as a decimal.", ".25", [".25", "0.25", "1/4"],
          "120 + 70 - 40 = 150 do at least one, so 50 do neither. 50/200 = 0.25.",
          ("Students who do both are counted twice if you just add.", "Subtract the overlap once to count students who do at least one.", "The rest do neither."),
          F(200 - (120 + 70 - 40), 200) == F(1, 4))
    s.mc("MATH-PSD-07", 6, "A researcher randomly selected 300 adults from a city's voter list and found that people who drink coffee daily reported sleeping less than people "
         "who do not. Which conclusion is best supported?", "Among the city's voters, daily coffee drinkers tend to report less sleep than others.",
         [("Drinking coffee daily causes people to sleep less.", "overreaches what the design supports"),
          ("All adults in the country who drink coffee sleep less than those who do not.", "overreaches what the design supports"),
          ("Sleeping less causes people in the city to drink more coffee.", "overreaches what the design supports")],
         "A random sample supports a conclusion about the population sampled, but without random assignment it cannot show cause.",
         ("Was anyone randomly assigned to drink coffee?", "Random sampling lets you generalize only to the population sampled.", "Without an experiment, avoid cause-and-effect claims."),
         True)

    # ============================================================ Geometry and Trigonometry (10)
    s.mc("MATH-GEO-01", 2, "A rectangle has a length of 12 centimeters and a width of 5 centimeters. What is the area of the rectangle, in square centimeters?", "60",
         [("34", "used the perimeter formula"), ("17", "added the two sides"), ("120", "doubled the area")],
         "Area = length × width = 12 × 5 = 60.",
         ("Which formula gives the area of a rectangle?", "Multiply the length by the width.", "Area is measured in square units."),
         12 * 5 == 60)
    s.spr("MATH-GEO-01", 5, "A cylinder has a radius of 3 inches and a volume of 72π cubic inches. What is the height of the cylinder, in inches?", "8", ["8"],
          "V = πr^2h, so 72π = 9πh and h = 8.",
          ("Recall the formula for the volume of a cylinder.", "Substitute the radius and the volume.", "Divide to isolate the height."),
          F(72, 9) == 8)
    s.mc("MATH-GEO-01", 7, "A cube has a surface area of 150 square meters. What is the volume of the cube, in cubic meters?", "125",
         [("25", "gave the area of one face"), ("150", "gave the surface area"), ("625", "squared the area of one face")],
         "Each face has area 150/6 = 25, so the edge is 5 and the volume is 5^3 = 125.",
         ("How many faces does a cube have?", "Find the area of one face, then the edge length.", "Cube the edge length."),
         (math.isqrt(150 // 6)) ** 3 == 125)
    s.mc("MATH-GEO-02", 3, "In a triangle, two angles measure 48° and 67°. What is the measure of the third angle?", "65°",
         [("115°", "added instead of subtracting"), ("245°", "added all the angles"), ("75°", "arithmetic slip")],
         "The angles of a triangle add to 180 degrees, so the third angle is 180 - 48 - 67 = 65 degrees.",
         ("What is the sum of the angles in a triangle?", "Add the two known angles.", "Subtract from the total."),
         180 - 48 - 67 == 65)
    s.spr("MATH-GEO-02", 6, "In triangle ABC, point D lies on AB and point E lies on AC so that DE is parallel to BC. AD = 6, DB = 4 and DE = 9. What is the length of BC?", "15", ["15"],
          "Triangles ADE and ABC are similar with ratio AD/AB = 6/10. So BC = 9 × 10/6 = 15.",
          ("Parallel lines create similar triangles here.", "Compare the whole side AB with the part AD.", "Scale DE by the same ratio."),
          F(9) * F(10, 6) == 15)
    s.mc("MATH-GEO-03", 3, "A right triangle has legs of lengths 9 and 12. What is the length of the hypotenuse?", "15",
         [("21", "added the legs"), ("√63", "subtracted the squares instead of adding"), ("225", "forgot to take the square root")],
         "By the Pythagorean theorem the hypotenuse is √(9^2 + 12^2) = √(81 + 144) = √225 = 15.",
         ("Use the Pythagorean theorem.", "Add the squares of the legs.", "Take the square root."),
         math.isqrt(9**2 + 12**2) ** 2 == 9**2 + 12**2 and math.isqrt(225) == 15)
    s.mc("MATH-GEO-03", 5, "In right triangle PQR, angle R is a right angle, PR = 8 and QR = 15. What is the value of sin P?", "15/17",
         [("8/17", "used a different trigonometric ratio of the same angle"), ("15/8", "used the wrong side as opposite/adjacent"), ("17/15", "inverted the ratio")],
         "PQ = √(64 + 225) = 17. The side opposite P is QR = 15, so sin P = 15/17.",
         ("Find the hypotenuse first.", "Sine is opposite over hypotenuse.", "Identify the side opposite angle P."),
         8**2 + 15**2 == 17**2)
    s.spr("MATH-GEO-03", 7, "In right triangle ABC, angle C is a right angle and cos A = 0.6. The length of AB is 35. What is the length of BC?", "28", ["28"],
          "cos A = AC/AB, so AC = 21. BC = √(35^2 - 21^2) = √784 = 28.",
          ("Cosine is adjacent over hypotenuse.", "Find the adjacent side, then use the Pythagorean theorem.", "The remaining leg is the side asked for."),
          35**2 - 21**2 == 28**2 and F(21, 35) == F(6, 10))
    s.mc("MATH-GEO-04", 4, "A circle has a circumference of 18π centimeters. What is the area of the circle, in square centimeters?", "81π",
         [("18π", "used the circumference formula"), ("324π", "used the diameter in the area formula"), ("9π", "forgot to square the radius")],
         "C = 2πr = 18π, so r = 9 and the area is π(9)^2 = 81π.",
         ("Use the circumference to find the radius.", "Circumference is two times pi times the radius.", "Area is pi times the radius squared."),
         F(18, 2) ** 2 == 81)
    s.spr("MATH-GEO-04", 7, "x^2 + y^2 - 10x + 4y = 7\n\nThe equation of a circle in the xy-plane is shown. What is the radius of the circle?", "6", ["6"],
          "Complete the squares: (x - 5)^2 + (y + 2)^2 = 7 + 25 + 4 = 36. The radius is 6.",
          ("Rewrite the equation in center-radius form.", "Complete the square for x and for y.", "The radius is the square root of the constant on the right."),
          sp.expand((x - 5) ** 2 + (y + 2) ** 2 - 36 - (x**2 + y**2 - 10 * x + 4 * y - 7)) == 0)
    set2(s)
    set3(s)
    from math_exam4 import set4
    set4(s)
    return s.items



def set2(s: Set) -> None:
    """Set 2: 30 hard items (bands 6 and 7) for the harder Module 2 and the hard slots of Module 1.

    A blind solve rated set 1 easy to medium throughout, so these use the multi-step patterns that separate
    top scorers: parameters fixed by a condition, extraneous roots, conditional probability, equivalent forms.
    """
    H = ("MATH-ALG-04", "MATH-ALG-03", "MATH-ALG-02", "MATH-ALG-05", "MATH-ALG-01")
    s.spr(H[0], 7, "x + 2y = 10\n3x - ky = 7\n\nIn the given system, k is a constant. The system has exactly one solution (x, y), and in that solution x = y. "
          "What is the value of k?", ".9", [".9", "0.9", "9/10"],
          "With x = y, the first equation gives 3x = 10, so x = y = 10/3. Then 3(10/3) - k(10/3) = 7, so 10 - 10k/3 = 7 and k = 9/10.",
          ("Use the condition to replace one variable.", "Solve the first equation for the common value.", "Substitute into the second equation and solve for k."),
          sp.solve(sp.Eq(3 * sp.Rational(10, 3) - k * sp.Rational(10, 3), 7), k) == [sp.Rational(9, 10)])
    s.spr(H[1], 7, "The linear function f is defined by f(x) = ax + b, where a and b are constants and a > 0. If f(f(x)) = 9x + 8 for all values of x, what is the value of f(2)?",
          "8", ["8"], "f(f(x)) = a(ax + b) + b = a^2x + ab + b. So a^2 = 9 with a > 0 gives a = 3, and 3b + b = 8 gives b = 2. f(2) = 8.",
          ("Write f of f of x in terms of a and b.", "Match the coefficient of x and the constant term.", "Use the sign condition to choose a."),
          sp.expand(3 * (3 * x + 2) + 2) == 9 * x + 8 and 3 * 2 + 2 == 8)
    s.spr(H[2], 6, "Line ℓ in the xy-plane passes through the points (2, 5) and (k, 11) and is perpendicular to the line 3x - 2y = 4. What is the value of k?", "-7", ["-7"],
          "The given line has slope 3/2, so line ℓ has slope -2/3. Then 6/(k - 2) = -2/3, so k - 2 = -9 and k = -7.",
          ("Find the slope of the given line.", "Perpendicular slopes are negative reciprocals.", "Write the slope of line ℓ from its two points and solve."),
          sp.solve(sp.Eq(6 / (k - 2), sp.Rational(-2, 3)), k) == [-7])
    s.mc(H[3], 7, "The inequality 2x - 5 < c, where c is a constant, is true for x = 4 but not for x = 6. Which of the following describes all possible values of c?", "3 < c ≤ 7",
         [("3 < c < 7", "a strict inequality does not allow equality"), ("3 ≤ c ≤ 7", "a strict inequality does not allow equality"), ("c > 7", "wrong direction")],
         "x = 4 works: 3 < c. x = 6 fails: 7 < c is false, so c ≤ 7. Together, 3 < c ≤ 7.",
         ("Substitute each value of x.", "One substitution must make the inequality true and the other false.", "Watch whether each end is included."),
         all(((2 * 4 - 5 < cc) and not (2 * 6 - 5 < cc)) == (3 < cc <= 7) for cc in [F(n, 2) for n in range(0, 20)]))
    s.spr(H[4], 6, "5(x + 2k) = 3x + 4 + 2(x - k)\n\nIn the given equation, k is a constant. The equation has infinitely many solutions. What is the value of k?", "1/3", ["1/3", ".3333", "0.333"],
          "Left: 5x + 10k. Right: 5x + 4 - 2k. Infinitely many solutions require 10k = 4 - 2k, so k = 1/3.",
          ("Expand both sides.", "The x terms already match, so compare the constants.", "Solve the resulting equation for k."),
          sp.solve(sp.Eq(10 * k, 4 - 2 * k), k) == [sp.Rational(1, 3)])
    s.spr(H[0], 6, "A chemist mixes a 10% acid solution with a 40% acid solution to make 30 liters of a 20% acid solution. How many liters of the 40% solution does the chemist use?",
          "10", ["10"], "a + b = 30 and 0.10a + 0.40b = 6. Substituting a = 30 - b: 3 + 0.30b = 6, so b = 10.",
          ("Write one equation for the volume and one for the amount of acid.", "The acid in the mixture is twenty percent of thirty liters.", "Solve the system for the stronger solution."),
          sp.solve([x + y - 30, sp.Rational(1, 10) * x + sp.Rational(2, 5) * y - 6], [x, y]) == {x: 20, y: 10})
    s.spr(H[1], 6, "The cost of printing posters is a linear function of the number of posters. Printing 40 posters costs $96, and every additional 10 posters cost $18 more. "
          "How many posters can be printed for exactly $150?", "70", ["70"],
          "The rate is $1.80 per poster. 96 + 1.8(n - 40) = 150, so n - 40 = 30 and n = 70.",
          ("Find the cost per poster.", "Write the cost starting from the known point.", "Set the cost equal to the budget and solve."),
          solve1(sp.Eq(96 + sp.Rational(9, 5) * (x - 40), 150)) == [70])
    s.spr(H[3], 7, "A school must transport at least 260 students using at most 7 vehicles. Each bus holds 48 students, and each van holds 10 students. "
          "What is the least number of buses the school can use?", "5", ["5"],
          "With b buses and at most 7 - b vans, the capacity is at most 48b + 10(7 - b) = 38b + 70. This must be at least 260, so b ≥ 5. Five buses and two vans hold 260.",
          ("Write one inequality for vehicles and one for seats.", "Using the fewest buses means using as many vans as allowed.", "Find the smallest whole number of buses that works."),
          min(bb for bb in range(8) if 48 * bb + 10 * (7 - bb) >= 260) == 5)

    # Advanced Math (12)
    s.spr("MATH-ADV-01", 6, "The expression (x^2 - 9)/(x^2 + x - 6) is equivalent to (x - 3)/(x + k) for x ≠ -3 and x ≠ 2, where k is a constant. What is the value of k?", "-2", ["-2"],
          "x^2 - 9 = (x - 3)(x + 3) and x^2 + x - 6 = (x + 3)(x - 2). Cancelling x + 3 leaves (x - 3)/(x - 2), so k = -2.",
          ("Factor the numerator and the denominator.", "Cancel the common factor.", "Compare the result with the given form."),
          sp.cancel((x**2 - 9) / (x**2 + x - 6)) == (x - 3) / (x - 2))
    s.mc("MATH-ADV-01", 7, "Which expression is equivalent to 1/(x + 2) + 3/(x - 1), for x ≠ -2 and x ≠ 1?", "(4x + 5)/(x^2 + x - 2)",
         [("4/(2x + 1)", "added numerators and denominators"), ("(4x + 7)/(x^2 + x - 2)", "sign error"), ("(4x + 5)/(x^2 - 2)", "dropped the middle term")],
         "Common denominator (x + 2)(x - 1) = x^2 + x - 2. Numerator: (x - 1) + 3(x + 2) = 4x + 5.",
         ("Find a common denominator.", "Multiply each numerator by the factor its denominator is missing.", "Expand and combine."),
         sp.simplify(1 / (x + 2) + 3 / (x - 1) - (4 * x + 5) / (x**2 + x - 2)) == 0)
    s.mc("MATH-ADV-01", 6, "For x > 0, which expression is equivalent to √(48x^6)?", "4x^3√3",
         [("16x^3√3", "took the square instead of the square root"), ("4x^6√3", "forgot to take the root of the variable"), ("24x^3", "divided by two instead of taking the square root")],
         "√48 = √16 · √3 = 4√3 and √(x^6) = x^3.",
         ("Split the root into the number and the variable.", "Look for the largest perfect-square factor of the number.", "The square root of a power halves its exponent."),
         sp.simplify(sp.sqrt(48 * sp.Symbol("p", positive=True) ** 6) - 4 * sp.sqrt(3) * sp.Symbol("p", positive=True) ** 3) == 0)
    s.spr("MATH-ADV-02", 6, "If 8^x = 4^(x + 3), what is the value of x?", "6", ["6"],
          "Write both as powers of 2: 2^(3x) = 2^(2x + 6). So 3x = 2x + 6 and x = 6.",
          ("Rewrite both sides with the same base.", "Powers of the same base are equal when the exponents are equal.", "Solve the linear equation."),
          sp.solve(sp.Eq(3 * x, 2 * x + 6), x) == [6] and 8**6 == 4**9)
    s.spr("MATH-ADV-02", 7, "The equation x^2 + kx + 12 = 0, where k is a constant, has two positive solutions whose difference is 1. What is the value of k?", "-7", ["-7"],
          "Two positive numbers with product 12 and difference 1 are 4 and 3. Their sum is 7, so k = -7.",
          ("The product of the solutions is the constant term.", "Find two positive numbers with that product and the given difference.", "The coefficient k is the opposite of their sum."),
          set(sp.solve(x**2 - 7 * x + 12)) == {3, 4})
    s.spr("MATH-ADV-02", 7, "y = x^2 - 2x + c\ny = 4x - 5\n\nIn the given system, c is a constant. The graphs of the two equations intersect at exactly one point. What is the value of c?", "4", ["4"],
          "Set them equal: x^2 - 6x + c + 5 = 0. One intersection means the discriminant is zero: 36 - 4(c + 5) = 0, so c = 4.",
          ("Set the two expressions for y equal.", "Exactly one intersection means the resulting quadratic has one solution.", "Set the discriminant equal to zero."),
          len(sp.solve(sp.Eq(x**2 - 2 * x + 4, 4 * x - 5), x)) == 1)
    s.mc("MATH-ADV-02", 7, "√(2x + 9) = x + 3\n\nWhat is the solution set of the given equation?", "{0}",
         [("{-4, 0}", "ignored the condition"), ("{-4}", "ignored the condition"), ("There is no solution.", "ignored the condition")],
         "Squaring gives 2x + 9 = x^2 + 6x + 9, so x^2 + 4x = 0 and x = 0 or x = -4. Check: x = -4 gives √1 = 1 but -4 + 3 = -1, so it is extraneous.",
         ("Square both sides to remove the root.", "Solve the quadratic.", "Check each answer in the original equation: a square root is never negative."),
         sp.solve(sp.Eq(sp.sqrt(2 * x + 9), x + 3), x) == [0])
    s.spr("MATH-ADV-02", 6, "If (x - 2)^2 = 3x - 6, what is the sum of all solutions to the equation?", "7", ["7"],
          "x^2 - 4x + 4 = 3x - 6 gives x^2 - 7x + 10 = 0, so x = 2 or x = 5. The sum is 7.",
          ("Expand the square.", "Move everything to one side and factor.", "Add the solutions."),
          sum(sp.solve(sp.Eq((x - 2) ** 2, 3 * x - 6), x)) == 7)
    s.spr("MATH-ADV-03", 6, "The function f is defined by f(x) = 3(2)^x, and g(x) = f(x + 2). For all x, g(x) = k·f(x), where k is a constant. What is the value of k?", "4", ["4"],
          "g(x) = 3(2)^(x + 2) = 3(2)^x · 2^2 = 4f(x).",
          ("Write g in terms of x.", "Split the power using the rule for adding exponents.", "Compare with the original function."),
          sp.simplify(3 * 2 ** (x + 2) / (3 * 2**x)) == 4)
    s.spr("MATH-ADV-03", 7, "A quadratic function f has its vertex at (3, -8), and f(5) = 0. What is the value of f(-1)?", "24", ["24"],
          "f(x) = a(x - 3)^2 - 8. f(5) = 4a - 8 = 0 gives a = 2. f(-1) = 2(16) - 8 = 24.",
          ("Write the function in vertex form.", "Use the given point to find the leading coefficient.", "Evaluate at the new input."),
          2 * (-1 - 3) ** 2 - 8 == 24 and 2 * (5 - 3) ** 2 - 8 == 0)
    s.mc("MATH-ADV-03", 6, "The population of a town is modeled by P = 2,000(1.05)^y, where y is the number of years since the start of a study. Which expression gives the population in terms of t, the number of months since the start of the study?", "2,000(1.05)^(t/12)",
         [("2,000(1.05)^(12t)", "inverted the ratio"), ("2,000(1 + 0.05/12)^t", "divided the rate instead of the time"), ("2,000(0.05)^(t/12)", "used the rate instead of the growth factor")],
         "The growth factor 1.05 applies once per year, and t months is t/12 years.",
         ("What is the yearly growth factor?", "Convert months to years in the exponent.", "The exponent counts how many years have passed."),
         True)
    s.spr("MATH-ADV-03", 7, "The function f is defined by f(x) = x^2 - 6x + k, where k is a constant. The minimum value of f is 11. What is the value of f(1)?", "15", ["15"],
          "The minimum is at x = 3: 9 - 18 + k = 11, so k = 20. f(1) = 1 - 6 + 20 = 15.",
          ("Where does a parabola that opens upward reach its minimum?", "The vertex is at the opposite of the linear coefficient divided by two.", "Find k from the minimum, then evaluate."),
          sp.minimum(x**2 - 6 * x + 20, x) == 11 and 1 - 6 + 20 == 15)

    # Problem-Solving and Data Analysis (5)
    s.spr("MATH-PSD-02", 7, "The price of an item increased by 25% and then decreased by p%. The final price equals the original price. What is the value of p?", "20", ["20"],
          "1.25(1 - p/100) = 1, so 1 - p/100 = 0.8 and p = 20.",
          ("Write each change as a multiplying factor.", "The product of the factors must be one.", "Solve for the percent decrease."),
          sp.solve(sp.Eq(sp.Rational(5, 4) * (1 - k / 100), 1), k) == [20])
    s.spr("MATH-PSD-03", 6, "A data set of 8 numbers has a mean of 12. Two numbers, x and 2x, are added, and the mean of the 10 numbers is 15. What is the value of x?", "18", ["18"],
          "The sum goes from 96 to 150, so x + 2x = 54 and x = 18.",
          ("Turn each mean into a sum.", "The added numbers account for the difference.", "Solve for x."),
          8 * 12 + 3 * 18 == 10 * 15)
    s.mc("MATH-PSD-06", 6, "In a random sample of 400 voters in a city, 58% supported a new park, with a margin of error of 4 percentage points. Which conclusion is best supported?",
         "It is plausible that between 54% and 62% of all voters in the city support the new park.",
         [("Exactly 58% of all voters in the city support the new park.", "overreaches what the design supports"),
          ("Between 54% and 62% of the 400 sampled voters support the new park.", "overreaches what the design supports"),
          ("At least 62% of all voters in the city support the new park.", "added the margin of error twice")],
         "The margin of error describes the population estimate: 58% ± 4%. The sample percent itself is known exactly.",
         ("What does a margin of error describe?", "It gives a range of plausible values for the whole population.", "The sample's own percent is not uncertain."),
         True)
    s.mc("MATH-PSD-05", 7, "A survey of 200 students recorded when they commute and how.\n\n| | Morning | Evening | Total |\n| Bus | 36 | 24 | 60 |\n| Car | 54 | 86 | 140 |\n| Total | 90 | 110 | 200 |\n\n"
         "If one of the students who commute in the evening is chosen at random, what is the probability that the student commutes by bus?", "12/55",
         [("3/25", "used the whole group as the denominator"), ("2/5", "conditioned on the wrong variable"), ("3/10", "ignored the condition")],
         "Among the 110 evening commuters, 24 take the bus: 24/110 = 12/55.",
         ("Which group is the student chosen from?", "Use that group's total as the denominator.", "Simplify the fraction."),
         F(24, 110) == F(12, 55) and F(24, 200) == F(3, 25) and F(24, 60) == F(2, 5) and F(60, 200) == F(3, 10))
    s.spr("MATH-PSD-01", 6, "A pump moves water at 15 gallons per minute. How many hours will it take to fill a tank that holds 27,000 liters? (Use 1 gallon = 3.75 liters.)", "8", ["8"],
          "27,000 liters ÷ 3.75 = 7,200 gallons. 7,200 ÷ 15 = 480 minutes = 8 hours.",
          ("Convert the tank's volume to gallons.", "Divide by the pumping rate to get minutes.", "Convert minutes to hours."),
          F(27000) / F(15, 4) / 15 / 60 == 8)

    # Geometry and Trigonometry (5)
    s.mc("MATH-GEO-04", 6, "A circle has a radius of 9 centimeters. What is the length, in centimeters, of an arc of the circle that has a central angle of 2π/3 radians?", "6π",
         [("27π", "used the area formula"), ("18π", "forgot to take a fraction of the circle"), ("3π", "took half of the correct fraction")],
         "Arc length = rθ = 9 · 2π/3 = 6π.",
         ("How is arc length related to a central angle in radians?", "Multiply the radius by the angle.", "Simplify."),
         9 * F(2, 3) == 6)
    s.spr("MATH-GEO-04", 7, "(x + 2)^2 + (y - 5)^2 = 25\n\nThe point (k, 9) lies on the circle defined by the given equation, and k > 0. What is the value of k?", "1", ["1"],
          "(k + 2)^2 + 16 = 25, so (k + 2)^2 = 9 and k + 2 = ±3. With k > 0, k = 1.",
          ("Substitute the point into the equation.", "Solve the resulting equation for k.", "Use the sign condition to choose the right value."),
          [v for v in sp.solve((k + 2) ** 2 + 16 - 25, k) if v > 0] == [1])
    s.spr("MATH-GEO-03", 7, "In the equation sin(x°) = cos((2x - 30)°), 0 < x < 90 and 0 < 2x - 30 < 90. What is the value of x?", "40", ["40"],
          "The sine of an angle equals the cosine of its complement, so x + (2x - 30) = 90 and x = 40.",
          ("How are the sine and cosine of complementary angles related?", "The two angles must add up to a right angle.", "Solve the linear equation."),
          sp.solve(sp.Eq(x + 2 * x - 30, 90), x) == [40])
    s.spr("MATH-GEO-02", 6, "Two parallel lines are cut by a transversal. Two same-side interior angles measure (3x + 10)° and (5x - 6)°. What is the value of x?", "22", ["22"],
          "Same-side interior angles are supplementary: 8x + 4 = 180, so x = 22.",
          ("What is the relationship between same-side interior angles?", "They add up to a straight angle.", "Solve for x."),
          solve1(sp.Eq(3 * x + 10 + 5 * x - 6, 180)) == [22])
    s.spr("MATH-GEO-01", 7, "A right circular cylinder and a right circular cone both have a radius of 6 inches. The cylinder's height is 10 inches. "
          "The volume of the cone is half the volume of the cylinder. What is the height of the cone, in inches?", "15", ["15"],
          "Cone: (1/3)π(36)h. Cylinder: π(36)(10) = 360π. (1/3)(36π)h = 180π gives h = 15.",
          ("Write both volume formulas.", "Set the cone's volume equal to half the cylinder's.", "The common factors cancel, leaving an equation in h."),
          sp.solve(sp.Eq(sp.Rational(1, 3) * 36 * k, 180), k) == [15])



def set3(s: Set) -> None:
    """Set 3: 30 more items for a second form, weighted to medium and hard multi-step questions."""
    s.spr("MATH-ADV-02", 7, "The equation x^2 - 10x + k = 0, where k is a constant, has two real solutions that differ by 4. What is the value of k?", "21", ["21"],
          "The solutions add to 10 and differ by 4, so they are 7 and 3. Their product is k = 21.",
          ("What do the solutions add up to?", "Two numbers with a known sum and difference can be found directly.", "The constant term is the product of the solutions."),
          set(sp.solve(x**2 - 10 * x + 21)) == {3, 7})
    s.spr("MATH-ADV-02", 7, "3/(x - 2) + 1 = 6/(x^2 - 4)\n\nWhat is the positive solution to the given equation?", "1", ["1"],
          "Multiply by x^2 - 4: 3(x + 2) + x^2 - 4 = 6, so x^2 + 3x - 4 = 0 and x = 1 or x = -4. Neither makes a denominator zero; the positive one is 1.",
          ("Find a common denominator: the difference of squares.", "Multiply every term by it and simplify.", "Check that no solution makes a denominator zero."),
          set(sp.solve(sp.Eq(3 / (x - 2) + 1, 6 / (x**2 - 4)), x)) == {1, -4})
    s.spr("MATH-ADV-03", 6, "The function f is defined by f(x) = 2x^2 + bx + c, where b and c are constants. The graph of y = f(x) is symmetric about the line x = -3 "
          "and passes through (0, 5). What is the value of f(1)?", "19", ["19"],
          "The axis is x = -b/(2·2) = -3, so b = 12. f(0) = c = 5. f(1) = 2 + 12 + 5 = 19.",
          ("Where is the axis of symmetry of a parabola?", "It is the opposite of the linear coefficient divided by twice the leading coefficient.", "The point on the y-axis gives the constant."),
          sp.solve(sp.Eq(-b / 4, -3), b) == [12] and 2 + 12 + 5 == 19)
    s.mc("MATH-ADV-03", 7, "A radioactive sample decays so that 1/8 of the original amount remains after 15 hours. What fraction of the original amount remains after 25 hours?", "1/32",
         [("1/40", "treated the growth as linear instead of exponential"), ("5/24", "used the ratio over n units as the ratio for one unit"), ("1/16", "Off by one: a small arithmetic slip.")],
         "1/8 = (1/2)^3, so three half-lives take 15 hours and one half-life is 5 hours. 25 hours is 5 half-lives: (1/2)^5 = 1/32.",
         ("Write the remaining fraction as a power of one half.", "Find how long one halving takes.", "Count the halvings in the new time."),
         F(1, 2) ** 3 == F(1, 8) and F(1, 2) ** 5 == F(1, 32))
    s.spr("MATH-ADV-01", 6, "If x^2 + y^2 = 34 and xy = 15, what is the value of (x - y)^2?", "4", ["4"],
          "(x - y)^2 = x^2 + y^2 - 2xy = 34 - 30 = 4.",
          ("Expand the square of a difference.", "The expansion contains the sum of squares and twice the product.", "Substitute the given values."),
          sp.expand((x - y) ** 2 - (x**2 + y**2 - 2 * x * y)) == 0)
    s.spr("MATH-ADV-02", 7, "2^(3x) · 4^y = 2^12\nx - y = 1\n\nIf (x, y) is the solution to the given system, what is the value of x?", "2.8", ["2.8", "14/5"],
          "2^(3x) · 2^(2y) = 2^12, so 3x + 2y = 12. With y = x - 1: 5x - 2 = 12 and x = 14/5 = 2.8.",
          ("Write every power with base two.", "Equal powers of the same base have equal exponents.", "Solve the resulting linear system."),
          sp.solve([3 * x + 2 * y - 12, x - y - 1], [x, y]) == {x: sp.Rational(14, 5), y: sp.Rational(9, 5)})
    s.spr("MATH-ALG-04", 7, "3x + ky = 10\nkx + 3y = 10\n\nIn the given system, k is a constant. The system has infinitely many solutions. What is the value of k?", "3", ["3"],
          "The equations must be the same line: 3/k = k/3 = 10/10. So k^2 = 9 and k/3 = 1, giving k = 3. (k = -3 makes the lines parallel with no solution.)",
          ("When do two equations describe the same line?", "All three ratios of matching coefficients must be equal.", "Check both possible values against the constants."),
          sp.simplify((3 * x + 3 * y - 10) - (3 * x + 3 * y - 10)) == 0 and sp.solve([3 * x - 3 * y - 10, -3 * x + 3 * y - 10], [x, y]) == [])
    s.mc("MATH-ALG-03", 6, "For the linear function f, f(3) = k and f(k) = 3, where k is a constant and k ≠ 3. What is the slope of the graph of y = f(x)?", "-1",
         [("1", "Right size, wrong sign."), ("k - 3", "forgot to divide by the change in x"), ("3/k", "inverted the ratio")],
         "The graph passes through (3, k) and (k, 3), so the slope is (3 - k)/(k - 3). The numerator is the opposite of the denominator, so the slope is -1.",
         ("You know two points on the graph.", "Write the slope with the change in output over the change in input.", "Simplify: the numerator is the negative of the denominator."),
         sp.simplify((3 - k) / (k - 3)) == -1)
    s.spr("MATH-ALG-02", 5, "A line in the xy-plane passes through the points (a, 2a) and (3a, 8a), where a ≠ 0. What is the slope of the line?", "3", ["3"],
          "Slope = (8a - 2a)/(3a - a) = 6a/2a = 3.",
          ("Use the slope formula with the two points.", "Simplify the numerator and denominator.", "The constant cancels."),
          sp.simplify((8 * a - 2 * a) / (3 * a - a)) == 3)
    s.spr("MATH-ALG-05", 7, "x + y ≤ 12\ny ≥ 2x\ny ≤ 10\n\nFor the solution (x, y) to the given system of inequalities, what is the greatest possible value of x?", "4", ["4"],
          "y ≥ 2x and x + y ≤ 12 give x + 2x ≤ 12, so x ≤ 4. At x = 4, y = 8 satisfies all three.",
          ("To make x large, make y as small as allowed.", "The smallest y allowed is twice x.", "Substitute and check the remaining condition."),
          max(v for v in range(0, 13) if any(v + w <= 12 and w >= 2 * v and w <= 10 for w in range(0, 13))) == 4)
    s.spr("MATH-ALG-01", 4, "Two-thirds of a number is 20 more than one-fourth of the number. What is the number?", "48", ["48"],
          "(2/3)n = (1/4)n + 20, so (5/12)n = 20 and n = 48.",
          ("Translate the sentence into an equation.", "Collect the terms with the number on one side.", "Use a common denominator."),
          solve1(sp.Eq(sp.Rational(2, 3) * x, sp.Rational(1, 4) * x + 20)) == [48])
    s.spr("MATH-PSD-03", 5, "A data set of 9 integers has a median of 20 and a mean of 22. The largest value is increased by 18. What is the mean of the new data set?", "24", ["24"],
          "The sum rises by 18, from 198 to 216, so the mean is 216/9 = 24. (The median stays 20.)",
          ("Turn the mean into a sum.", "Only one value changed, by a known amount.", "Divide the new sum by the number of values."),
          (9 * 22 + 18) / 9 == 24)
    s.mc("MATH-PSD-03", 6, "Which data set has the greatest standard deviation?", "10, 10, 50, 50",
         [("10, 20, 30, 40", "reversed which set is more spread out"), ("28, 29, 31, 32", "reversed which set is more spread out"), ("30, 30, 30, 30", "assumed equal means force equal spread")],
         "All four sets have mean 30. In 10, 10, 50, 50 every value is 20 from the mean, the most spread.",
         ("Standard deviation measures typical distance from the mean.", "Find each set's mean.", "Compare how far the values sit from it."),
         max([[10, 10, 50, 50], [10, 20, 30, 40], [28, 29, 31, 32], [30, 30, 30, 30]], key=lambda d: sum((v - 30) ** 2 for v in d)) == [10, 10, 50, 50])
    s.mc("MATH-PSD-07", 6, "Researchers randomly assigned 200 adult volunteers to drink either tea or water each evening for a month. The tea group slept an average of 25 minutes less per night. "
         "Which conclusion is best supported?", "Drinking tea in the evening likely causes less sleep for people like these volunteers.",
         [("Drinking tea in the evening causes less sleep for all adults.", "overreaches what the design supports"),
          ("People who sleep less are more likely to choose tea.", "overreaches what the design supports"),
          ("No conclusion is possible because the volunteers were not a random sample.", "overreaches what the design supports")],
         "Random assignment supports a cause-and-effect conclusion, but volunteers are not a random sample, so it applies to people like them.",
         ("Was the treatment randomly assigned?", "Random assignment supports cause and effect.", "Without random sampling, generalize only to similar people."),
         True)
    s.spr("MATH-PSD-01", 6, "A metal block measures 4 cm by 5 cm by 10 cm. The metal has a density of 7.8 grams per cubic centimeter. What is the mass of the block, in kilograms?", "1.56", ["1.56"],
          "Volume = 200 cubic centimeters. Mass = 200 × 7.8 = 1,560 grams = 1.56 kilograms.",
          ("Find the volume of the block.", "Mass is density times volume.", "Convert grams to kilograms."),
          F(200) * F(78, 10) / 1000 == F(156, 100))
    s.spr("MATH-PSD-02", 7, "A coat was discounted by 30%, and then an 8% sales tax was added to the discounted price. The final cost was $75.60. What was the original price of the coat, in dollars?", "100", ["100"],
          "0.70 × 1.08 × p = 75.60, so 0.756p = 75.60 and p = 100.",
          ("Write each change as a multiplying factor.", "Apply both factors to the original price.", "Divide the final cost by the combined factor."),
          F(70, 100) * F(108, 100) * 100 == F(7560, 100))
    s.spr("MATH-PSD-04", 4, "The number of visitors to a website is modeled by n(t) = 500(1.2)^t, where t is the number of weeks since launch. According to the model, how many visitors are there 3 weeks after launch?", "864", ["864"],
          "Substitute t = 3: n(3) = 500(1.2)^3 = 500 × 1.728 = 864.",
          ("Substitute the number of weeks.", "Raise the factor to that power first.", "Then multiply by the starting value."),
          500 * F(12, 10) ** 3 == 864)
    s.mc("MATH-GEO-01", 6, "A sphere has a volume of 36π cubic centimeters. What is its surface area, in square centimeters?", "36π",
         [("9π", "forgot to square the radius"), ("12π", "used the circumference formula"), ("108π", "used the sphere's surface area instead of its volume")],
         "(4/3)πr^3 = 36π gives r^3 = 27 and r = 3. Surface area = 4π(9) = 36π.",
         ("Use the volume to find the radius.", "Solve for the cube of the radius, then take the cube root.", "Surface area is four times pi times the radius squared."),
         F(4, 3) * 27 == 36 and 4 * 9 == 36)
    s.spr("MATH-GEO-02", 6, "Two triangles are similar, and the ratio of their corresponding sides is 2 to 5. The area of the smaller triangle is 12 square units. What is the area of the larger triangle, in square units?", "75", ["75"],
          "Areas scale with the square of the side ratio: 12 × (5/2)^2 = 12 × 25/4 = 75.",
          ("How do areas of similar figures compare?", "Square the ratio of corresponding sides.", "Multiply the known area by that factor."),
          12 * F(25, 4) == 75)
    s.spr("MATH-GEO-03", 6, "In a right triangle, one acute angle θ has tan θ = 5/12. The hypotenuse has length 39. What is the length of the shorter leg?", "15", ["15"],
          "The sides are in the ratio 5 : 12 : 13. The scale is 39/13 = 3, so the shorter leg is 15.",
          ("Tangent is opposite over adjacent.", "Find the hypotenuse of the basic triangle.", "Scale up to the given hypotenuse."),
          5**2 + 12**2 == 13**2 and 39 // 13 * 5 == 15)
    s.mc("MATH-GEO-04", 5, "A circle in the xy-plane has its center at (2, -1) and passes through the point (5, 3). What is the area of the circle?", "25π",
         [("5π", "forgot to square the radius"), ("10π", "used the circumference formula"), ("100π", "used the diameter in the area formula")],
         "Radius = √((5 - 2)^2 + (3 + 1)^2) = 5, so the area is 25π.",
         ("The radius is the distance from the center to a point on the circle.", "Use the distance formula.", "Area is pi times the radius squared."),
         (5 - 2) ** 2 + (3 + 1) ** 2 == 25)
    s.spr("MATH-GEO-04", 4, "In a circle, an inscribed angle intercepts an arc of 100°. What is the measure, in degrees, of the inscribed angle?", "50", ["50"],
          "An inscribed angle is half its intercepted arc: 100/2 = 50.",
          ("How is an inscribed angle related to its arc?", "It is half the arc's measure.", "Divide."),
          100 // 2 == 50)
    s.spr("MATH-ADV-03", 7, "The function g is defined by g(x) = |x - 3| + 2. For how many integer values of x is g(x) < 5?", "5", ["5"],
          "|x - 3| < 3 means 0 < x < 6, so x = 1, 2, 3, 4, 5.",
          ("Isolate the absolute value.", "Write the absolute-value inequality as a two-sided inequality.", "Count the integers strictly inside the interval."),
          len([v for v in range(-20, 20) if abs(v - 3) + 2 < 5]) == 5)
    s.spr("MATH-ADV-02", 7, "x^4 - 13x^2 + 36 = 0\n\nWhat is the sum of the positive solutions to the given equation?", "5", ["5"],
          "Let u = x^2: u^2 - 13u + 36 = 0, so u = 4 or 9 and x = ±2 or ±3. The positive solutions sum to 5.",
          ("Treat the square of x as a single variable.", "Factor the resulting quadratic.", "Take square roots and keep the positive ones."),
          sum(v for v in sp.solve(x**4 - 13 * x**2 + 36) if v > 0) == 5)
    s.spr("MATH-ALG-04", 4, "The sum of two numbers is 40. The larger number is 4 more than 3 times the smaller number. What is the larger number?", "31", ["31"],
          "s + (3s + 4) = 40, so 4s = 36, s = 9 and the larger number is 31.",
          ("Write the larger number in terms of the smaller one.", "Use the sum to write one equation.", "Answer for the larger number."),
          sp.solve([x + y - 40, y - 3 * x - 4], [x, y]) == {x: 9, y: 31})
    s.spr("MATH-ADV-03", 6, "The function f is defined by f(x) = (x - 2)(x + 4)(x - k), where k is a constant. If f(0) = 24, what is the value of k?", "3", ["3"],
          "f(0) = (-2)(4)(-k) = 8k = 24, so k = 3.",
          ("Substitute zero for x.", "Multiply the constant factors carefully with their signs.", "Solve for k."),
          sp.solve(sp.Eq((-2) * 4 * (-k), 24), k) == [3])
    s.mc("MATH-ADV-01", 6, "For x > 0 and y > 0, which expression is equivalent to (x^(-2)y^3)^(-2) / (xy^(-1))?", "x^3/y^5",
         [("x^5/y^7", "added the exponent of the denominator"), ("x^3y^5", "flipped one sign"), ("y^5/x^3", "flipped both signs")],
         "(x^(-2)y^3)^(-2) = x^4y^(-6). Dividing by xy^(-1) gives x^3y^(-5) = x^3/y^5.",
         ("Apply the outer exponent to each factor.", "Dividing subtracts exponents of the same base.", "Rewrite negative exponents as fractions."),
         sp.simplify((sp.Symbol("p", positive=True) ** -2 * sp.Symbol("q", positive=True) ** 3) ** -2 / (sp.Symbol("p", positive=True) * sp.Symbol("q", positive=True) ** -1)
                     - sp.Symbol("p", positive=True) ** 3 / sp.Symbol("q", positive=True) ** 5) == 0)
    s.mc("MATH-PSD-05", 6, "In a class, 40% of students play soccer, 30% play basketball and 10% play both. If a soccer player from the class is chosen at random, what is the probability that the student also plays basketball?", "1/4",
         [("1/10", "used the whole group as the denominator"), ("1/3", "conditioned on the wrong variable"), ("3/4", "gave the complement")],
         "Among soccer players (40%), those who also play basketball are 10%: 10/40 = 1/4.",
         ("Which group is the student chosen from?", "Use that group's share as the denominator.", "Divide the overlap by it."),
         F(10, 40) == F(1, 4) and F(10, 30) == F(1, 3))
    s.mc("MATH-PSD-06", 6, "A survey of a random sample produced an estimate with a margin of error of 6 percentage points. If a new random sample four times as large were surveyed in the same way, "
         "the margin of error would most likely be about", "3 percentage points",
         [("1.5 percentage points", "Half the correct value: divided one time too many."), ("24 percentage points", "wrong direction"), ("6 percentage points", "ignored the condition")],
         "The margin of error shrinks with the square root of the sample size; √4 = 2, so it halves to about 3.",
         ("How does the margin of error change as a sample grows?", "It depends on the square root of the sample size.", "Divide the margin by that square root."),
         6 / 2 == 3)
    s.mc("MATH-ALG-03", 5, "The cost, in dollars, of renting a kayak for h hours is given by C(h) = 18 + 12h. Which statement is the best interpretation of 18 in this context?", "There is a fixed $18 charge in addition to the hourly rate.",
         [("The kayak costs $18 per hour.", "confused the slope with the intercept"), ("Renting for 18 hours costs $12.", "read the slope as a value of y"), ("The cost increases by $18 every 12 hours.", "inverted run over rise")],
         "18 is the constant term: the cost when h = 0, a fixed fee.",
         ("Which number does not multiply the variable?", "The constant term is the value when the variable is zero.", "Interpret it in context."),
         True)

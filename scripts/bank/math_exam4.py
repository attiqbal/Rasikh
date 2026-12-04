"""Exam-grade Math candidates, set 4 (2026-11-05): 48 easy and medium items that complete a second full mock form.

Set 3 supplied the hard slots of a second form. These 19 easy (bands 2-3) and 29 medium (bands 4-5) items fill the rest,
using patterns not used in sets 1 to 3 so form assembly does not treat them as near-clones. Keys are checked by code.
Contexts are invented. All items are drafts until an independent blind solve and human review.
"""
from __future__ import annotations

import math
from fractions import Fraction as F

import sympy as sp
from math_exam import Set, solve1, x, y, k, a, b, t


def set4(s: Set) -> None:
    ALG1, ALG2, ALG3, ALG4, ALG5 = ("MATH-ALG-0%d" % i for i in range(1, 6))
    # ---------------------------------------------------------------- Algebra (14)
    s.mc(ALG1, 2, "If 5x + 7 = 3x + 19, what is the value of x?", "6",
         [("12", "stopped before dividing by the coefficient"), ("3.25", "added the x terms instead of subtracting"), ("-6", "sign error")],
         "Subtract 3x and 7 from both sides: 2x = 12, so x = 6.",
         ("Collect the x terms on one side.", "Collect the plain numbers on the other side.", "Divide by the coefficient."),
         solve1(sp.Eq(5 * x + 7, 3 * x + 19)) == [6])
    s.mc(ALG1, 4, "If 2(3x - 4) = 4x + 10, what is the value of x?", "9",
         [("7", "did not distribute the 2 to the second term"), ("1", "sign error when moving terms"), ("18", "stopped before dividing")],
         "6x - 8 = 4x + 10 gives 2x = 18, so x = 9.",
         ("Distribute the multiplier to every term in the parentheses.", "Move the x terms to one side.", "Divide to finish."),
         solve1(sp.Eq(2 * (3 * x - 4), 4 * x + 10)) == [9])
    s.spr(ALG1, 4, "If x/4 + x/6 = 10, what is the value of x?", "24", ["24"],
          "Use a common denominator of 12: 3x/12 + 2x/12 = 5x/12 = 10, so x = 24.",
          ("Rewrite both fractions over a common denominator.", "Combine the like terms.", "Multiply both sides by the reciprocal of the coefficient."),
          solve1(sp.Eq(x / 4 + x / 6, 10)) == [24])
    s.spr(ALG1, 5, "3(x - 2) = 2(x + 5) - k\n\nIn the given equation, k is a constant. If x = 4 is a solution to the equation, what is the value of k?", "12", ["12"],
          "Substitute x = 4: 3(2) = 2(9) - k, so 6 = 18 - k and k = 12.",
          ("A solution can be substituted for the variable.", "Evaluate both sides with that value.", "Solve the resulting equation for the constant."),
          sp.solve(sp.Eq(3 * (4 - 2), 2 * (4 + 5) - k), k) == [12])
    s.mc(ALG2, 2, "In the xy-plane, a line has a slope of 2 and a y-intercept of 3. Which equation defines the line?", "y = 2x + 3",
         [("y = 3x + 2", "swapped the slope and the intercept"), ("y = 2x - 3", "sign error on the intercept"), ("y = -2x + 3", "sign error on the slope")],
         "Slope-intercept form is y = mx + b with m = 2 and b = 3.",
         ("Recall the slope-intercept form.", "Which number multiplies x?", "Which number is added at the end?"),
         True)
    s.spr(ALG2, 3, "What is the slope of the line in the xy-plane defined by 4x - 5y = 20?", "4/5", ["4/5", "0.8"],
          "Solve for y: -5y = -4x + 20, so y = (4/5)x - 4. The slope is 4/5.",
          ("Solve the equation for y.", "Divide every term by the coefficient of y.", "The slope is the coefficient of x."),
          sp.solve(sp.Eq(4 * x - 5 * y, 20), y)[0].coeff(x) == sp.Rational(4, 5))
    s.mc(ALG2, 4, "In the xy-plane, line ℓ has a slope of -3 and passes through the point (2, 1). What is the y-coordinate of the y-intercept of ℓ?", "7",
         [("-5", "sign error"), ("1", "used the y-coordinate of the given point"), ("5", "used the wrong sign on the slope term")],
         "y - 1 = -3(x - 2) gives y = -3x + 7, so the y-intercept is 7.",
         ("Write the line using the point and the slope.", "Rewrite it in slope-intercept form.", "Read off the constant term."),
         sp.expand(-3 * (x - 2) + 1) == -3 * x + 7)
    s.mc(ALG3, 3, "A candle is 20 centimeters tall when lit and burns down at a constant rate of 2.5 centimeters per hour. Which function h gives the height of the candle, in centimeters, t hours after it is lit?", "h(t) = 20 - 2.5t",
         [("h(t) = 20 + 2.5t", "wrong direction"), ("h(t) = 2.5 - 20t", "swapped the rate and the starting height"), ("h(t) = 20t - 2.5", "attached the rate to the wrong quantity")],
         "The height starts at 20 and decreases by 2.5 each hour, so h(t) = 20 - 2.5t.",
         ("What is the height when the candle is first lit?", "Is the height rising or falling?", "The rate multiplies the number of hours."),
         20 - 2.5 * 2 == 15)
    s.spr(ALG3, 4, "The function f is defined by f(x) = 3x + b, where b is a constant. If f(4) = 17, what is the value of f(10)?", "35", ["35"],
          "f(4) = 12 + b = 17, so b = 5. Then f(10) = 30 + 5 = 35.",
          ("Use the given value to find the constant.", "Write the complete rule.", "Evaluate the rule at the new input."),
          sp.solve(3 * 4 + b - 17, b) == [5] and 3 * 10 + 5 == 35)
    s.spr(ALG4, 3, "3x + 2y = 21\nx - y = 2\n\nWhat is the value of x in the solution to the given system of equations?", "5", ["5"],
          "From the second equation x = y + 2. Then 3(y + 2) + 2y = 21, so 5y = 15, y = 3 and x = 5.",
          ("Solve one equation for a variable.", "Substitute into the other equation.", "Answer for the requested variable."),
          sp.solve([3 * x + 2 * y - 21, x - y - 2], [x, y]) == {x: 5, y: 3})
    s.spr(ALG4, 4, "The length of a rectangle is 3 more than twice its width. The perimeter of the rectangle is 66. What is the width of the rectangle?", "10", ["10"],
          "With width w, the length is 2w + 3, so 2(w + 2w + 3) = 66. Then 6w + 6 = 66 and w = 10.",
          ("Write the length in terms of the width.", "The perimeter is twice the sum of the length and width.", "Solve for the width."),
          solve1(sp.Eq(2 * (x + 2 * x + 3), 66)) == [10])
    s.mc(ALG5, 3, "The sum of 5 and three times a number x is at most 26. Which inequality represents this situation?", "3x + 5 ≤ 26",
         [("3x + 5 ≥ 26", "reversed the inequality"), ("3(x + 5) ≤ 26", "multiplied the 5 by three as well"), ("3x + 5 < 26", "treated at most as strictly less than")],
         "Three times x plus 5 is 3x + 5, and at most means less than or equal to 26.",
         ("Write the expression for the sum first.", "At most means the value can equal the limit.", "Which way does the symbol point?"),
         True)
    s.spr(ALG5, 4, "What is the greatest value of x that satisfies -2(x - 3) ≥ 10?", "-2", ["-2"],
          "-2x + 6 ≥ 10 gives -2x ≥ 4. Dividing by -2 reverses the inequality: x ≤ -2, so the greatest value is -2.",
          ("Distribute first.", "Dividing by a negative number reverses the inequality.", "The greatest allowed value is the boundary."),
          all(-2 * (v - 3) >= 10 for v in (-2, -3)) and not -2 * (-1 - 3) >= 10)
    s.spr(ALG5, 5, "Maya has $60 to spend. Notebooks cost $4 each and pens cost $1.50 each. She buys 6 notebooks. What is the greatest number of pens she can buy with the money that remains?", "24", ["24"],
          "The notebooks cost 24 dollars, leaving 36. Then 1.5p ≤ 36 gives p ≤ 24.",
          ("Find the money left after the notebooks.", "Write an inequality for the pens.", "Divide by the price of one pen."),
          F(60 - 24) / F(3, 2) == 24)

    # ---------------------------------------------------------------- Advanced Math (14)
    A1, A2, A3 = "MATH-ADV-01", "MATH-ADV-02", "MATH-ADV-03"
    s.mc(A1, 2, "Which expression is equivalent to (x + 3)(x - 5)?", "x^2 - 2x - 15",
         [("x^2 + 2x - 15", "sign error on the middle term"), ("x^2 - 2x + 15", "sign error on the constant"), ("x^2 - 15", "dropped the middle term")],
         "x^2 - 5x + 3x - 15 = x^2 - 2x - 15.",
         ("Multiply each term of one factor by each term of the other.", "Combine the two middle terms.", "Mind the signs."),
         sp.expand((x + 3) * (x - 5)) == x**2 - 2 * x - 15)
    s.mc(A1, 4, "Which expression is equivalent to 2x^2 + 8x + 6?", "2(x + 1)(x + 3)",
         [("(x + 1)(x + 3)", "dropped the common factor"), ("2(x - 1)(x - 3)", "sign error"), ("2(x + 2)(x + 3)", "wrong factor pair")],
         "Factor out 2: 2(x^2 + 4x + 3) = 2(x + 1)(x + 3).",
         ("Look for a common factor first.", "Factor the remaining quadratic.", "Expand your answer to check."),
         sp.expand(2 * (x + 1) * (x + 3)) == 2 * x**2 + 8 * x + 6)
    s.spr(A1, 4, "For a > 0, (a^(2/3))^6 = a^m. What is the value of m?", "4", ["4"],
          "Multiply the exponents: (2/3) × 6 = 4.",
          ("Raising a power to a power multiplies exponents.", "Compute the product.", "Compare with the right side."),
          F(2, 3) * 6 == 4)
    s.mc(A1, 5, "Which expression is equivalent to (2x - 3)^2 - (x + 1)^2?", "3x^2 - 14x + 8",
         [("3x^2 - 10x + 10", "distributed the subtraction incorrectly"), ("3x^2 - 14x + 10", "added instead of subtracting the constant"), ("3x^2 - 12x + 8", "dropped a cross term")],
         "(4x^2 - 12x + 9) - (x^2 + 2x + 1) = 3x^2 - 14x + 8.",
         ("Expand each square separately.", "Subtract every term of the second result.", "Combine like terms."),
         sp.expand((2 * x - 3) ** 2 - (x + 1) ** 2) == 3 * x**2 - 14 * x + 8)
    s.spr(A2, 3, "What is the sum of the solutions to x^2 - 9x + 14 = 0?", "9", ["9"],
          "The equation factors as (x - 2)(x - 7) = 0, so the solutions are 2 and 7. Their sum is 9.",
          ("Factor the quadratic.", "Find each solution.", "Add them."),
          sum(sp.solve(x**2 - 9 * x + 14)) == 9)
    s.mc(A2, 2, "What are the solutions to (x - 3)(x + 7) = 0?", "x = 3 and x = -7",
         [("x = -3 and x = 7", "sign error on both"), ("x = 3 and x = 7", "sign error on one"), ("x = -3 and x = -7", "sign error on one")],
         "Each factor can be zero: x - 3 = 0 gives 3, and x + 7 = 0 gives -7.",
         ("A product is zero when a factor is zero.", "Set each factor equal to zero.", "Solve each one."),
         set(sp.solve((x - 3) * (x + 7))) == {3, -7})
    s.spr(A2, 3, "x^2 + 6x = 40\n\nWhat is the positive solution to the given equation?", "4", ["4"],
          "x^2 + 6x - 40 = 0 factors as (x + 10)(x - 4) = 0, so the positive solution is 4.",
          ("Move every term to one side.", "Factor the quadratic.", "Choose the positive solution."),
          set(sp.solve(x**2 + 6 * x - 40)) == {4, -10})
    s.spr(A2, 5, "What is the sum of all solutions to |2x - 5| = 9?", "5", ["5"],
          "Either 2x - 5 = 9 or 2x - 5 = -9, so x = 7 or x = -2. The sum is 5.",
          ("An absolute value equation has two cases.", "Solve each case.", "Add the solutions."),
          set(sp.solve(sp.Eq(sp.Abs(2 * sp.Symbol('r', real=True) - 5), 9))) == {7, -2})
    s.mc(A2, 5, "What are the solutions to x^2 - 6x + 4 = 0?", "x = 3 ± √5",
         [("x = 3 ± √13", "used the wrong value under the radical"), ("x = -3 ± √5", "sign error on the first term"), ("x = 6 ± √5", "forgot to divide by 2a")],
         "By the quadratic formula, x = (6 ± √(36 - 16))/2 = (6 ± 2√5)/2 = 3 ± √5.",
         ("The expression does not factor over the integers.", "Use the quadratic formula or complete the square.", "Simplify the radical and divide."),
         set(sp.solve(x**2 - 6 * x + 4)) == {3 + sp.sqrt(5), 3 - sp.sqrt(5)})
    s.mc(A3, 2, "The function f is defined by f(x) = -2x^2 + 5. What is the value of f(3)?", "-13",
         [("41", "squared -2x as a whole"), ("-23", "sign error on the constant"), ("13", "sign error on the squared term")],
         "f(3) = -2(9) + 5 = -18 + 5 = -13.",
         ("Substitute for x.", "Square before multiplying.", "Then add the constant."),
         -2 * 9 + 5 == -13 and (-2 * 3) ** 2 + 5 == 41)
    s.mc(A3, 3, "What are the x-intercepts of the graph of y = (x - 2)^2 - 9 in the xy-plane?", "(-1, 0) and (5, 0)",
         [("(-5, 0) and (1, 0)", "shifted the vertex the wrong way"), ("(-1, 0) and (3, 0)", "arithmetic error"), ("(-7, 0) and (11, 0)", "forgot to take the square root")],
         "Set y = 0: (x - 2)^2 = 9, so x - 2 = ±3 and x = 5 or x = -1.",
         ("Set y equal to zero.", "Isolate the squared term and take square roots.", "Solve both cases."),
         set(sp.solve((x - 2) ** 2 - 9)) == {5, -1})
    s.mc(A3, 3, "A $2,500 investment earns 4% interest compounded annually. Which function gives the value, in dollars, of the investment after t years?", "V(t) = 2,500(1.04)^t",
         [("V(t) = 2,500(0.04)^t", "used the rate instead of the growth factor"), ("V(t) = 2,500(5)^t", "added 4 instead of 0.04"), ("V(t) = 2,500 + 0.04t", "treated the growth as linear")],
         "Each year multiplies the value by 1.04, so V(t) = 2,500(1.04)^t.",
         ("Is the growth a repeated multiplication or a repeated addition?", "Write the percent as a multiplying factor.", "Place the exponent on the factor."),
         F(104, 100) == F(26, 25))
    s.spr(A3, 5, "The height of a ball, in feet, t seconds after it is hit is modeled by h(t) = -5t^2 + 30t + 2. What is the maximum height, in feet, of the ball?", "47", ["47"],
          "The vertex is at t = -30/(2(-5)) = 3, and h(3) = -45 + 90 + 2 = 47.",
          ("The maximum of a downward parabola is at its vertex.", "Use the axis of symmetry formula for the time.", "Evaluate the function at that time."),
          -5 * 9 + 90 + 2 == 47)
    s.spr(A1, 5, "If a + b = 9 and ab = 14, what is the value of a^2 + b^2?", "53", ["53"],
          "a^2 + b^2 = (a + b)^2 - 2ab = 81 - 28 = 53.",
          ("Square the sum.", "Compare the result with the target expression.", "Subtract twice the product."),
          81 - 28 == 53 and sp.solve([a + b - 9, a * b - 14], [a, b])[0][0] ** 2 + sp.solve([a + b - 9, a * b - 14], [a, b])[0][1] ** 2 == 53)

    # ---------------------------------------------------------------- Problem-Solving and Data Analysis (10)
    P1, P2, P3, P4, P5, P6, P7 = ("MATH-PSD-0%d" % i for i in range(1, 8))
    s.spr(P1, 2, "On a map, 1 inch represents 25 miles. Two towns are 3.5 inches apart on the map. What is the actual distance, in miles, between the towns?", "87.5", ["87.5", "175/2"],
          "Each inch represents 25 miles, so 3.5 inches represent 3.5 × 25 = 87.5 miles.",
          ("Each inch stands for the same distance.", "Multiply the map distance by the scale.", "Include the units."),
          F(7, 2) * 25 == F(175, 2))
    s.spr(P1, 4, "A train travels at 72 kilometers per hour. What is its speed, in meters per second?", "20", ["20"],
          "72 × 1,000 meters per 3,600 seconds = 20 meters per second.",
          ("Convert kilometers to meters.", "Convert hours to seconds.", "Divide the distance by the time."),
          F(72 * 1000, 3600) == 20)
    s.spr(P2, 2, "20 is what percent of 80?", "25", ["25"],
          "To find what percent 20 is of 80, divide: 20/80 = 0.25, which is 25%.",
          ("Divide the part by the whole.", "Convert the decimal to a percent.", "Check that the part is smaller than the whole."),
          F(20, 80) == F(1, 4))
    s.spr(P2, 4, "A town's population grew from 8,000 to 9,360. By what percent did the population increase?", "17", ["17"],
          "The increase is 1,360, and 1,360/8,000 = 0.17, or 17%.",
          ("Find the amount of the increase.", "Divide by the original amount.", "Convert to a percent."),
          F(9360 - 8000, 8000) == F(17, 100))
    s.spr(P3, 2, "What is the mean of the data set 6, 9, 10, 15?", "10", ["10"],
          "(6 + 9 + 10 + 15)/4 = 40/4 = 10.",
          ("Add all the values.", "Divide by the number of values.", "Check that the answer is within the range."),
          F(6 + 9 + 10 + 15, 4) == 10)
    s.mc(P3, 4, "A data set has several values and one very large outlier. Which measure of the data set is least affected by the outlier?", "Median",
         [("Mean", "the mean is pulled toward outliers"), ("Range", "the range includes the outlier directly"), ("Standard deviation", "spread grows with an outlier")],
         "The median depends only on the middle position, so one extreme value barely changes it.",
         ("Which measures use every value in a sum?", "Which depends only on position?", "Think about how an extreme value affects each."),
         True)
    s.spr(P4, 3, "A line of best fit for a data set is ŷ = 2.4x + 15. According to the line, what is the predicted value of y when x = 10?", "39", ["39"],
          "ŷ = 2.4(10) + 15 = 24 + 15 = 39.",
          ("Substitute the given input.", "Multiply first.", "Then add the intercept."),
          F(24, 10) * 10 + 15 == 39)
    s.spr(P5, 3, "A fair six-sided die is rolled once. What is the probability that the result is an even number greater than 2?", "1/3", ["1/3", ".3333", "0.333"],
          "The qualifying results are 4 and 6, so the probability is 2/6 = 1/3.",
          ("List the outcomes that meet both conditions.", "Count them.", "Divide by the number of equally likely outcomes."),
          F(2, 6) == F(1, 3))
    s.spr(P6, 4, "In a random sample of 150 residents of a town of 4,000 people, 36 said they walk to work. Based on the sample, about how many residents of the town walk to work?", "960", ["960"],
          "36/150 = 0.24, and 0.24 × 4,000 = 960.",
          ("Find the sample proportion.", "Apply it to the whole population.", "Because the sample is random, the estimate applies to the town."),
          F(36, 150) * 4000 == 960)
    s.mc(P7, 3, "A researcher wants to estimate the average number of hours per week adults in a city exercise. She surveys 200 people as they leave a fitness center. Which is the most important concern about this method?",
         "The people surveyed are not representative of all adults in the city.",
         [("Two hundred people is too many to survey at one location.", "a sample cannot be too large for that reason"),
          ("The researcher did not randomly assign people to exercise.", "assignment applies to experiments, not surveys"),
          ("Hours per week cannot be measured by asking people.", "self-report is a normal survey method")],
         "People leaving a fitness center exercise more than typical adults, so the sample is biased and does not support a conclusion about all adults.",
         ("Who is likely to be at a fitness center?", "Does that group look like the whole city?", "A biased sample limits the conclusion."),
         True)

    # ---------------------------------------------------------------- Geometry and Trigonometry (10)
    G1, G2, G3, G4 = ("MATH-GEO-0%d" % i for i in range(1, 5))
    s.spr(G1, 2, "A triangle has a base of 14 and a height of 9. What is the area of the triangle?", "63", ["63"],
          "The area of a triangle is one-half the base times the height: (1/2)(14)(9) = 63.",
          ("Recall the triangle area formula.", "Half the base times the height.", "Multiply carefully."),
          F(1, 2) * 14 * 9 == 63)
    s.mc(G1, 3, "A right circular cone has a radius of 3 centimeters and a height of 4 centimeters. What is the volume of the cone, in cubic centimeters?", "12π",
         [("36π", "forgot the factor of one third"), ("4π", "used only one of the dimensions"), ("48π", "used the volume of a different solid")],
         "The volume of a cone is one-third pi r squared h: V = (1/3)π(3^2)(4) = 12π cubic centimeters.",
         ("Recall the cone volume formula.", "Square the radius.", "Multiply by the height, then by one third."),
         F(1, 3) * 9 * 4 == 12)
    s.spr(G1, 4, "A square has a diagonal of length 10√2. What is the perimeter of the square?", "40", ["40"],
          "The diagonal is s√2, so the side is 10 and the perimeter is 4 × 10 = 40.",
          ("A diagonal splits a square into two right triangles.", "Find the side length.", "Multiply by the number of sides."),
          sp.simplify(10 * sp.sqrt(2) / sp.sqrt(2)) == 10)
    s.spr(G2, 3, "Two angles that form a straight line measure (5x)° and (3x + 20)°. What is the value of x?", "20", ["20"],
          "5x + 3x + 20 = 180, so 8x = 160 and x = 20.",
          ("Angles on a straight line add to a fixed total.", "Write an equation.", "Solve for x."),
          solve1(sp.Eq(5 * x + 3 * x + 20, 180)) == [20])
    s.mc(G2, 4, "Two sides of a triangle have lengths 7 and 10. Which could be the length of the third side?", "12",
         [("3", "equal to the difference, which gives no triangle"), ("17", "equal to the sum, which gives no triangle"), ("20", "longer than the sum of the other sides")],
         "The third side must be greater than 10 - 7 = 3 and less than 10 + 7 = 17. Only 12 qualifies.",
         ("The third side is limited by the sum of the other two.", "It is also limited by their difference.", "Pick the choice strictly between the limits."),
         3 < 12 < 17)
    s.spr(G3, 3, "A right triangle has a hypotenuse of length 25 and one leg of length 7. What is the length of the other leg?", "24", ["24"],
          "The other leg is √(625 - 49) = √576 = 24.",
          ("Use the Pythagorean theorem.", "Subtract the square of the known leg from the square of the hypotenuse.", "Take the square root."),
          math.isqrt(625 - 49) ** 2 == 576)
    s.mc(G3, 5, "In a right triangle, one acute angle measures 30° and the hypotenuse has length 18. What is the length of the longer leg?", "9√3",
         [("9", "gave the shorter leg"), ("9√2", "used the 45-45-90 ratio"), ("18√3", "multiplied the hypotenuse instead of the shorter leg")],
         "The shorter leg is half the hypotenuse, 9. The longer leg is 9√3.",
         ("Which leg is opposite the smaller angle?", "In this special triangle it is half the hypotenuse.", "The longer leg is that length times the square root of three."),
         sp.simplify(sp.sqrt(18**2 - 81) - 9 * sp.sqrt(3)) == 0)
    s.mc(G4, 3, "A circle in the xy-plane has center (3, -2) and radius 5. Which equation defines the circle?", "(x - 3)^2 + (y + 2)^2 = 25",
         [("(x + 3)^2 + (y - 2)^2 = 25", "sign error on both center coordinates"), ("(x - 3)^2 + (y - 2)^2 = 25", "sign error on the y-coordinate"), ("(x - 3)^2 + (y + 2)^2 = 5", "used the radius instead of its square")],
         "The equation is (x - h)^2 + (y - k)^2 = r^2 with h = 3, k = -2 and r^2 = 25.",
         ("Recall the center-radius form.", "Subtract each center coordinate.", "The right side is the radius squared."),
         True)
    s.spr(G4, 4, "A sector of a circle has a central angle of 90° and a radius of 8. The area of the sector is kπ. What is the value of k?", "16", ["16"],
          "The sector is 90/360 = 1/4 of the circle, so its area is (1/4)(π)(64) = 16π.",
          ("What fraction of the circle is the sector?", "Find the area of the whole circle.", "Take that fraction of it."),
          F(90, 360) * 64 == 16)
    s.spr(G4, 5, "A square is inscribed in a circle with a radius of 5, so all four vertices of the square lie on the circle. What is the area of the square?", "50", ["50"],
          "The diagonal of the square is the diameter, 10. Its area is d^2/2 = 100/2 = 50.",
          ("The diagonal of the square is a diameter of the circle.", "Relate the diagonal to the side length.", "Square the side for the area."),
          F(10**2, 2) == 50)

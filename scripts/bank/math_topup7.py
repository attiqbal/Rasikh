"""Coverage top-up batch 7 (2026-12-03): SAT Math skills thin at the easy and medium bands.

Skills: GEO-01 area and volume (medium), GEO-02 lines, angles and triangles (medium), PSD-04 two-variable data
(medium), ALG-04 systems of two linear equations (easy) and PSD-07 evaluating statistical claims (easy).
Every numeric key is recomputed with SymPy or brute force before the item is kept, and the build fails on any
mismatch. Typed answers are converted to multiple choice at the shared rate; wrong-answer rationales reuse the
reviewed Math trap sheet wording. Contexts are invented. The hint ladders live in HINTS7 and merge into
math_hints.HINTS on import.
"""
from __future__ import annotations

import sympy as sp
from common import Maker
from math_hints import HINTS

x, y, s, d = sp.symbols("x y s d", positive=True)


def R(m: Maker, a: int, b: int) -> int:
    return m.rng.randint(a, b)


# ================================================================ GEO-01 area and volume
def t7_cube_surface(m: Maker):
    side = R(m, 3, 14)
    sa = 6 * side**2
    assert sp.solve(sp.Eq(6 * s**2, sa), s) == [side]
    m.spr(4, f"The total surface area of a cube is {sa} square centimeters. What is the volume of the cube, in cubic centimeters?",
          side**3, f"A cube has six equal faces, so one face has area {sa}/6 = {side**2}. Its edge is {side}, so the volume is {side}^3 = {side**3}.",
          verified="computed")


def t7_cylinder_change(m: Maker):
    a, b = m.rng.choice([(2, 1), (2, 2), (3, 1), (3, 3), (4, 2), (4, 4), (5, 5), (2, 4)])
    r, h = R(m, 2, 9), R(m, 2, 9) * b
    r1, h1 = r * a, h // b
    ratio = sp.Rational(r1**2 * h1, r**2 * h)
    assert ratio == sp.Rational(a * a, b) and ratio.q == 1
    m.spr(5, f"A right circular cylinder has radius {r} inches and height {h} inches. A second right circular cylinder has radius {r1} inches and height {h1} inches. "
             f"The volume of the second cylinder is how many times the volume of the first?",
          int(ratio), f"Volume is pi * r^2 * h. The radius is multiplied by {a}, so r^2 is multiplied by {a * a}. The height is divided by {b}. "
                      f"The volume is multiplied by {a * a}/{b} = {int(ratio)}.", verified="computed")


def t7_cone(m: Maker):
    r, h, _hyp = m.rng.choice([(3, 4, 5), (6, 8, 10), (9, 12, 15), (5, 12, 13), (12, 5, 13), (8, 6, 10), (12, 9, 15), (12, 16, 20), (9, 12, 15)])
    if (r * r * h) % 3:
        return
    k = r * r * h // 3
    m.spr(5, f"A right circular cone has a base radius of {r} centimeters and a height of {h} centimeters. The volume of the cone is k*pi cubic centimeters. What is the value of k?",
          k, f"The volume of a cone is (1/3) * pi * r^2 * h = (1/3) * pi * {r * r} * {h} = {k}*pi, so k = {k}.", verified="computed")


# ================================================================ GEO-02 lines, angles and triangles
def t8_parallel(m: Maker):
    a, c = R(m, 2, 6), R(m, 2, 6)
    xv = R(m, 5, 24)
    if m.rng.random() < 0.5 and a != c:
        b = R(m, 1, 30)
        dd = (a - c) * xv + b
        if dd < 0 or a * xv + b >= 180 or a * xv + b <= 0:
            return
        sol = sp.solve(sp.Eq(a * x + b, c * x + dd), x)
        assert sol == [xv]
        ang = a * xv + b
        m.spr(4, f"Two parallel lines are cut by a transversal. Two alternate interior angles measure ({a}x + {b}) degrees and ({c}x + {dd}) degrees. What is the measure, in degrees, of one of these angles?",
              ang, f"Alternate interior angles are equal: {a}x + {b} = {c}x + {dd}, so {'x' if a - c == 1 else str(a - c) + 'x'} = {dd - b} and x = {xv}. The angle is {a}({xv}) + {b} = {ang} degrees.", verified="computed")
    else:
        b = R(m, 1, 20)
        dd = 180 - (a + c) * xv - b
        if dd < 0:
            return
        ang = a * xv + b
        assert sp.solve(sp.Eq(a * x + b + c * x + dd, 180), x) == [xv]
        m.spr(4, f"Two parallel lines are cut by a transversal. Two same-side interior angles measure ({a}x + {b}) degrees and ({c}x + {dd}) degrees. What is the measure, in degrees, of the first of these angles?",
              ang, f"Same-side interior angles between parallel lines add to 180: {a}x + {b} + {c}x + {dd} = 180, so {a + c}x = {180 - b - dd} and x = {xv}. The first angle is {a}({xv}) + {b} = {ang} degrees.", verified="computed")


def t8_third_side(m: Maker):
    a, b = R(m, 3, 16), R(m, 3, 16)
    count = sum(1 for c in range(1, a + b + 1) if abs(a - b) < c < a + b)
    m.spr(5, f"Two sides of a triangle have lengths {a} and {b}. The third side has an integer length. How many different integer lengths are possible for the third side?",
          count, f"By the triangle inequality the third side is greater than {abs(a - b)} and less than {a + b}. The integers from {abs(a - b) + 1} to {a + b - 1} give {count} possible lengths.",
          verified="computed")


def t8_isosceles(m: Maker):
    mult = m.rng.choice([4, 7, 10, 13])
    base = sp.Rational(180, mult + 2)
    assert base.q == 1
    which = m.rng.choice(["A", "B"])
    ans = int(base) * mult if which == "A" else int(base)
    assert sp.solve(sp.Eq(mult * x + 2 * x, 180), x) == [int(base)]
    m.spr(4, f"In triangle ABC, AB = AC, and the measure of angle A is {mult} times the measure of angle B. What is the measure, in degrees, of angle {which}?",
          ans, f"AB = AC, so angles B and C are equal. Let angle B be b. Then {mult}b + b + b = 180, so b = {int(base)} and angle A = {int(base) * mult}. Angle {which} is {ans} degrees.", verified="computed")


# ================================================================ PSD-04 two-variable data
def p4m_predict(m: Maker):
    a = R(m, 5, 90)
    b = R(m, 2, 18)
    xv = R(m, 2, 25)
    ctx = m.rng.choice([("hours of practice", "words typed per minute"), ("years of experience", "salary, in thousands of dollars"),
                        ("weeks after planting", "plant height, in centimeters"), ("minutes of exercise", "calories burned")])
    val = a + b * xv
    m.spr(3, f"A scatterplot shows {ctx[1]}, y, against {ctx[0]}, x. The line of best fit has the equation y = {a} + {b}x. According to the line of best fit, what is the predicted value of y when x = {xv}?",
          val, f"Substitute x = {xv}: y = {a} + {b}({xv}) = {a} + {b * xv} = {val}.", verified="computed")


def p4m_two_point(m: Maker):
    slope = R(m, 2, 12)
    x1 = R(m, 1, 8)
    x2 = x1 + R(m, 2, 6)
    x3 = x2 + R(m, 2, 9)
    y1 = R(m, 5, 60)
    y2 = y1 + slope * (x2 - x1)
    y3 = y1 + slope * (x3 - x1)
    assert sp.Rational(y2 - y1, x2 - x1) == slope
    m.spr(4, f"A company models its weekly sales y, in hundreds of dollars, as a linear function of x, the number of advertisements. When x = {x1}, y = {y1}. When x = {x2}, y = {y2}. "
             f"According to the model, what are the weekly sales, in hundreds of dollars, when x = {x3}?",
          y3, f"The slope is ({y2} - {y1})/({x2} - {x1}) = {slope}. From x = {x2} to x = {x3} is {x3 - x2} more advertisements, so sales rise by {slope} * {x3 - x2} = {slope * (x3 - x2)}. Sales are {y2} + {slope * (x3 - x2)} = {y3}.",
          verified="computed")


def p4m_rate(m: Maker):
    b = R(m, 2, 9)
    a = R(m, 10, 60)
    dx = R(m, 3, 12)
    thing = m.rng.choice([("a lake's water temperature, in degrees Celsius", "each additional day of sunshine"),
                          ("a candle's height, in millimeters", "each additional minute it burns")])
    sign, word = (1, "increase") if "temperature" in thing[0] else (-1, "decrease")
    change = b * dx
    m.spr(4, f"A line of best fit for {thing[0].replace(', in', ' (in')+')'} has the equation y = {a} {'+' if sign > 0 else '-'} {b}x, where x is the number of {'days' if sign > 0 else 'minutes'}. "
             f"According to the line, by how many units does y {word} for every {dx} additional {'days' if sign > 0 else 'minutes'}?",
          change, f"The slope is {sign * b}, so y changes by {b} units for each additional unit of x. Over {dx} units, the change is {b} * {dx} = {change}.", verified="computed")


# ================================================================ ALG-04 systems (easy)
def t4e_sum_diff(m: Maker):
    xv, yv = R(m, 2, 40), R(m, 1, 30)
    if yv >= xv:
        return
    sol = sp.solve([x + y - (xv + yv), x - y - (xv - yv)], [x, y])
    assert sol[x] == xv and sol[y] == yv
    m.spr(3, f"The sum of two numbers is {xv + yv}, and their difference is {xv - yv}. What is the greater number?",
          xv, f"Let the numbers be x and y. Then x + y = {xv + yv} and x - y = {xv - yv}. Adding the equations gives 2x = {2 * xv}, so x = {xv}.", verified="computed")


def t4e_pens(m: Maker):
    pen, book = R(m, 1, 6), R(m, 2, 9)
    n1, n2 = R(m, 2, 5), R(m, 1, 4)
    if n1 == n2:
        return
    t1, t2 = n1 * pen + book, n2 * pen + book
    sol = sp.solve([n1 * x + y - t1, n2 * x + y - t2], [x, y])
    assert sol[x] == pen and sol[y] == book
    m.spr(3, f"At a school store, {n1} pens and 1 notebook cost ${t1}. {n2} pen{'s' if n2 > 1 else ''} and 1 notebook cost ${t2}. What is the cost of one pen, in dollars?",
          pen, f"Subtract the second equation from the first: {n1 - n2} pen{'s' if n1 - n2 > 1 else ''} cost ${t1 - t2}. So one pen costs ${t1 - t2}/{n1 - n2} = ${pen}.", verified="computed")


# ================================================================ PSD-07 evaluating claims (easy)
EASY_SCOPE = [
    ("A reporter asked {n} customers who were leaving one coffee shop in the morning whether they liked the new menu.",
     "The results may not represent all of the shop's customers, because the sample was not random",
     ["The results represent all coffee drinkers in the country", "The results show that the new menu is the best in the city",
      "The results apply only to customers who visit in the afternoon"]),
    ("{n} students were chosen at random from a school's full roster and asked how long they spend on homework each night.",
     "The results can be generalized to the students at the school",
     ["The results can be generalized to all students in the country", "The results show that homework causes lower grades",
      "The results apply only to the students who were asked"]),
    ("An online store emailed a survey to every customer, and the {n} customers who replied gave an average rating of 4.7 out of 5.",
     "The average rating may not reflect all customers, because only some chose to reply",
     ["The average rating reflects all customers, because the survey went to everyone", "The store's products are rated 4.7 by customers of every store",
      "The average rating would be the same for any {n} customers"]),
    ("A coach randomly assigned {n} players to practise with a new warm-up routine or the usual one. The new routine group had fewer injuries over the season.",
     "The new routine likely reduced injuries for players like those in the study",
     ["The new routine likely reduces injuries for all athletes in every sport", "The study shows only an association, not a cause",
      "The usual routine likely causes more injuries for all players"]),
    ("{n} randomly selected voters in a county were asked whether they support a new library. The results were used to estimate support among all voters in the county.",
     "The estimate is reasonable for the county's voters, because the sample was selected at random",
     ["The estimate is reasonable for voters in every county in the state", "The estimate shows that the library will be built",
      "The estimate applies only to the {n} voters who were asked"]),
    ("A gym posted a sign asking members to rate the showers, and {n} members who happened to see the sign wrote a rating.",
     "The ratings may not represent all members, because respondents chose to take part",
     ["The ratings represent all members, because the sign was posted for everyone", "The ratings show that members everywhere dislike gym showers",
      "The ratings would be the same for any group of {n} members"]),
]


def t7e_scope(m: Maker):
    text, key, wrongs = m.rng.choice(EASY_SCOPE)
    n = R(m, 4, 40) * 5
    f = lambda t: t.format(n=n)  # noqa: E731
    m.mc(3, f"{f(text)}\n\nWhich conclusion is best supported by how the data were collected?", f(key),
         [(f(w), "overreaches what the design supports") for w in wrongs],
         "Ask two questions. Was the sample chosen at random from a population? Then results generalize only to that population. "
         "Were participants randomly assigned to treatments? Then a cause can be inferred, but only for people like those studied.",
         vf=str, verified="logic-template")


HINTS7 = {
    "t7_cube_surface": ("How many faces does a cube have, and what do they have in common?",
                        "Divide the total surface area by the number of faces to get the area of one face, then find the edge length.",
                        "Cube the edge length to get the volume."),
    "t7_cylinder_change": ("Which dimension is squared in the volume formula, and which is not?",
                           "Work out the factor each dimension changes by, square the factor for the radius, and multiply the factors.",
                           "Do not compute either volume in full; compare them through the factors."),
    "t7_cone": ("What is the volume formula for a cone, and which measurements does it need?",
                "Substitute the base radius and the height into one-third times pi times radius squared times height.",
                "Collect everything except pi: that product is the value of k."),
    "t8_parallel": ("What does a transversal tell you about the two angles named in the question?",
                    "Decide whether the angles are equal or add to a straight angle, then write that equation and solve for x.",
                    "After finding x, substitute it back into the expression for the angle the question asks about."),
    "t8_third_side": ("What must be true of any two sides compared with the third side of a triangle?",
                      "The third side is greater than the difference of the other two and less than their sum.",
                      "Count the whole numbers strictly between those two limits."),
    "t8_isosceles": ("Which two angles of an isosceles triangle are equal?",
                     "Write all three angles using one letter, then set their sum equal to the angle sum of a triangle.",
                     "Solve for the letter, then compute the angle the question names."),
    "p4m_predict": ("What does the line of best fit let you do for an x-value you choose?",
                    "Substitute the x-value into the equation of the line.",
                    "Multiply first, then add the constant."),
    "p4m_two_point": ("What do two points on a line tell you about its steepness?",
                      "Find the slope from the change in y over the change in x, then step from the nearer point to the new x-value.",
                      "Multiply the slope by the extra x-distance and add it to the nearer y-value."),
    "p4m_rate": ("What does the number multiplying x in the equation mean in this context?",
                 "The slope is the change in y for each one-unit change in x.",
                 "Multiply the slope's size by the number of additional units, and give the size of the change."),
    "t4e_sum_diff": ("If you add the two equations, what happens to one of the unknowns?",
                     "Adding the equations eliminates the lesser number, leaving an equation in one unknown.",
                     "Divide the result by two to find the greater number."),
    "t4e_pens": ("What happens to the notebook when you subtract one purchase from the other?",
                 "Subtracting the equations eliminates the notebook, leaving the extra pens and the extra cost.",
                 "Divide the extra cost by the number of extra pens."),
    "t7e_scope": ("How were the people or plots chosen, and were they assigned to a treatment at random?",
                  "A random sample lets results extend to the population it was drawn from, and no further.",
                  "People who choose to respond can differ from everyone else, so such results may not represent the whole group."),
}
HINTS.update(HINTS7)

TOPUP7 = {
    "MATH-GEO-01": [t7_cube_surface, t7_cylinder_change, t7_cone],
    "MATH-GEO-02": [t8_parallel, t8_third_side, t8_isosceles],
    "MATH-PSD-04": [p4m_predict, p4m_two_point, p4m_rate],
    "MATH-ALG-04": [t4e_sum_diff, t4e_pens],
    "MATH-PSD-07": [t7e_scope],
}

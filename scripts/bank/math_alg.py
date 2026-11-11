"""Algebra and Advanced Math templates. Each template adds at most one item to Maker m."""
from __future__ import annotations

import sympy as sp
from common import NAMES, Maker, cf, fmt, money, par

x, y, k, h, n = sp.symbols("x y k h n")
CONTEXTS = [
    ("bike rental shop", "flat fee", "per hour", "hours"),
    ("tutoring service", "sign-up fee", "per session", "sessions"),
    ("moving company", "base charge", "per mile", "miles"),
    ("photo studio", "booking fee", "per printed photo", "photos"),
    ("climbing gym", "membership fee", "per visit", "visits"),
    ("print shop", "setup fee", "per poster", "posters"),
]


def R(m: Maker, a, b):
    return m.rng.randint(a, b)


# ---------------- ALG-01 linear equations in one variable
def alg01_context(m: Maker):
    biz, fee, per, unit = m.rng.choice(CONTEXTS)
    f, r, q = R(m, 10, 60), R(m, 3, 25), R(m, 2, 30)
    total = f + r * q
    nm = m.rng.choice(NAMES)
    sol = sp.solve(f + r * h - total, h)[0]
    assert sol == q
    m.spr(2, f"A {biz} charges a {fee} of ${f} plus ${r} {per}. {nm} paid a total of ${total}. How many {unit} did {nm} pay for?",
          q, f"Let {unit[0]} be the number of {unit}. The total is {f} + {r}{unit[0]}. Solving {f} + {r}{unit[0]} = {total} gives {r}{unit[0]} = {total - f}, so {unit[0]} = {q}.")


def alg01_solve_mc(m: Maker):
    a, b, c = R(m, 2, 9), R(m, 1, 20), R(m, 10, 80)
    sol = sp.solve(a * x + b - c, x)[0]
    m.mc(1, f"What value of x satisfies the equation {a}x + {b} = {c}?", sol,
         [(sp.Rational(c + b, a), "added b instead of subtracting"), (sp.Rational(c, a) - b, "divided only part of the equation by a"),
          (sp.Rational(c - b, 1), "forgot to divide by a"), (sp.Rational(a * (c - b), 1), "multiplied instead of dividing")],
         f"Subtract {b} from both sides: {a}x = {c - b}. Divide by {a}: x = {fmt(sol)}.", vf=lambda v: fmt(sp.nsimplify(v)))


def alg01_both_sides(m: Maker):
    a, c = R(m, 3, 9), R(m, 1, 2)
    if a == c:
        return
    b, d = R(m, 1, 30), R(m, 1, 30)
    sol = sp.solve(a * x + b - (c * x + d), x)[0]
    if sol.q != 1 or sol <= 0:
        return
    m.spr(3, f"{a}x + {b} = {c}x + {d + int(sol) * (a - c)}\n\nWhat is the solution to the given equation?" if False else
          f"If {cf(a)}x + {b} = {cf(c)}x + {int(a * sol + b - c * sol)}, what is the value of x?", int(sol),
          f"Subtract {c}x and {b} from both sides: {a - c}x = {int(a * sol + b - c * sol) - b}, so x = {int(sol)}.")


def alg01_structure(m: Maker):
    a, b = R(m, 2, 8), R(m, 1, 15)
    xv = R(m, 2, 12)
    c = a * xv + b
    mult = R(m, 2, 4)
    m.spr(3, f"If {a}x + {b} = {c}, what is the value of {mult * a}x + {mult * b}?", mult * c,
          f"{mult * a}x + {mult * b} is {mult} times ({a}x + {b}), so it equals {mult} * {c} = {mult * c}. (Solving for x is not needed.)")


def alg01_no_solution(m: Maker):
    a = R(m, 2, 9)
    b = R(m, 2, 12)
    kk = R(m, 1, 10)
    # a(x + kk) = a x + a*b has infinitely many solutions when kk = b
    m.spr(5, f"{a}(x + k) = {a}x + {a * b}\n\nIn the given equation, k is a constant. If the equation has infinitely many solutions, what is the value of k?",
          b, f"Distribute: {a}x + {a}k = {a}x + {a * b}. Infinitely many solutions require {a}k = {a * b}, so k = {b}.")


def alg01_no_sol_mc(m: Maker):
    a, b = R(m, 2, 9), R(m, 3, 15)
    q = 2 + (a + b) % 4  # coefficient on c, derived from a and b so no extra random draw
    key = sp.Rational(b, q)
    ws = [(b, "forgot to divide by the coefficient of c"), (b * q, "multiplied instead of dividing"), (q, "used the coefficient of c"), (sp.Rational(q, b), "inverted the quotient"), (-key, "sign flip, which gives no solution")]
    m.mc(5, f"{a}x + {b} = {a}x + {q}c\n\nIn the given equation, c is a constant. For which of the following values of c does the equation have infinitely many solutions?", key,
         ws, f"Subtract {a}x from both sides: {b} = {q}c. The two sides are identical only when c = {fmt(key)}; any other c gives no solution.", vf=lambda v: fmt(sp.nsimplify(v)))


# ---------------- ALG-02 linear equations in two variables
def alg02_two_points(m: Maker):
    nm = m.rng.choice(NAMES)
    rate, base = R(m, 5, 40), R(m, 10, 80)
    t1, t2 = R(m, 1, 4), R(m, 5, 9)
    c1, c2 = base + rate * t1, base + rate * t2
    m.spr(3, f"A plumber charges a fixed visit fee plus an hourly rate. For a job of {t1} hour{'' if t1 == 1 else 's'} {nm} paid ${c1}, and for a job of {t2} hours {nm} paid ${c2}. What is the plumber's hourly rate, in dollars?",
          rate, f"The rate is the slope: ({c2} - {c1}) / ({t2} - {t1}) = {c2 - c1} / {t2 - t1} = {rate}.")


def alg02_interpret(m: Maker):
    rate, base = R(m, 5, 45), R(m, 20, 150)
    what = m.rng.choice([("C", "the total cost, in dollars, of a camp", "n", "campers", "cost"), ("T", "the total amount, in dollars, a club collects", "n", "members", "amount collected"),
                         ("P", "the total price, in dollars, of a catering order", "n", "guests", "price")])
    var, desc, nv, unit, noun = what
    m.mc(3, f"The equation {var} = {rate}{nv} + {base} gives {desc} for {nv} {unit}. What does {rate} represent in the equation?",
         f"The {noun} per {unit[:-1]}",
         [(f"The {noun} when there are 0 {unit}", "confused the slope with the intercept"), (f"The total {noun} for all {unit}", "read the rate as a total"),
          (f"The number of {unit}", "confused the coefficient with the variable"), ("The fixed charge that does not depend on the number", "described the constant term")],
         f"{rate} multiplies {nv}, so it is the change in {var} for each 1-unit increase in {nv}: the per-unit cost.", vf=str)


def alg02_model(m: Maker):
    a, s = R(m, 8, 25), R(m, 3, 12)
    t0 = R(m, 100, 400)
    # Build the total from whole ticket counts (derived from the same draw) so it is always reachable.
    total = a * (6 + t0 % 17) + s * (8 + t0 // 7 % 23)
    m.mc(4, f"Tickets to a school play cost ${a} for adults and ${s} for students. A total of ${total} was collected. If a is the number of adult tickets sold and s is the number of student tickets sold, which equation represents this situation?",
         f"{a}a + {s}s = {total}",
         [(f"{s}a + {a}s = {total}", "swapped the two prices"), (f"{a}a + {s}s = {a + s}", "used the sum of prices as the total"), (f"{a + s}(a + s) = {total}", "treated every ticket as the same price"), (f"{a}s + {s}a = {total}", "attached each price to the wrong variable")],
         f"Adult revenue is {a} times the number of adult tickets and student revenue is {s} times the number of student tickets; together they equal {total}.", vf=str)


def alg02_line_value(m: Maker):
    xa, xb = R(m, 0, 4), R(m, 6, 12)
    sl = R(m, 2, 7)
    ya = R(m, 1, 20)
    yb = ya + sl * (xb - xa)
    xt = R(m, 13, 20)
    ans = ya + sl * (xt - xa)
    m.spr(3, f"A line in the xy-plane passes through the points ({xa}, {ya}) and ({xb}, {yb}). What is the y-coordinate of the point on the line with x-coordinate {xt}?",
          ans, f"The slope is ({yb} - {ya}) / ({xb} - {xa}) = {sl}. From ({xa}, {ya}), at x = {xt} the line is at y = {ya} + {sl}({xt} - {xa}) = {ans}.")


# ---------------- ALG-03 linear functions
def alg03_slope(m: Maker):
    x1, y1 = R(m, -5, 5), R(m, -8, 8)
    sl = R(m, -6, 6)
    if sl == 0:
        return
    dx = R(m, 2, 6)
    x2, y2 = x1 + dx, y1 + sl * dx
    m.mc(2, f"What is the slope of the line in the xy-plane that passes through the points ({x1}, {y1}) and ({x2}, {y2})?", sl,
         [(-sl, "sign error"), (sp.Rational(1, sl), "inverted run over rise"), (sl * dx, "forgot to divide by the change in x"), (sl + 1, "arithmetic slip")],
         f"Slope = ({y2} - {par(y1)}) / ({x2} - {par(x1)}) = {sl * dx} / {dx} = {sl}.", vf=lambda v: fmt(sp.nsimplify(v)))


def alg03_intercept(m: Maker):
    A, B = R(m, 2, 9), R(m, 2, 9)
    C = B * R(m, 2, 12)
    inter = sp.Rational(C, B)
    m.spr(3, f"The graph of {A}x + {B}y = {C} in the xy-plane has a y-intercept at (0, b). What is the value of b?", int(inter),
          f"At x = 0: {B}y = {C}, so y = {C // B}.")


def alg03_perp(m: Maker):
    p, q = R(m, 2, 6), R(m, 2, 6)
    if p == q:
        return
    b = R(m, 1, 9)
    sl = sp.Rational(p, q)
    shown = fmt(sl) if sl.q == 1 else f"({fmt(sl)})"
    m.mc(5, f"Line s is y = {shown}x + {b}. A second line is perpendicular to s. What is the second line's slope?", sp.Rational(-q, p),
         [(sp.Rational(q, p), "reciprocal without the sign change"), (sp.Rational(-p, q), "negative without taking the reciprocal"), (sp.Rational(p, q), "used the slope of line s"), (-b, "used the intercept")],
         f"Perpendicular slopes multiply to -1, so the second line's slope is the negative reciprocal of {fmt(sl)}, which is {fmt(sp.Rational(-q, p))}.", vf=lambda v: fmt(sp.nsimplify(v)))


def alg03_function(m: Maker):
    a = R(m, 2, 9)
    b = R(m, -9, 15)
    x1, x2 = R(m, 1, 5), R(m, 6, 10)
    xt = R(m, 11, 20)
    m.spr(3, f"The linear function f satisfies f({x1}) = {a * x1 + b} and f({x2}) = {a * x2 + b}. What is the value of f({xt})?", a * xt + b,
          f"The slope is ({a * x2 + b} - {par(a * x1 + b)}) / ({x2} - {x1}) = {a}. Then f({xt}) = {par(a * x1 + b)} + {a}({xt} - {x1}) = {a * xt + b}.")


# ---------------- ALG-04 systems
def alg04_elim(m: Maker):
    xv, yv = R(m, 1, 12), R(m, 1, 12)
    if xv == yv:
        yv = yv % 12 + 1  # a solution with x = y cannot tell the two variables apart
    a, b = R(m, 1, 5), R(m, 1, 5)
    c, d = R(m, 1, 5), R(m, 1, 5)
    if a * d - b * c == 0:
        return
    e1, e2 = a * xv + b * yv, c * xv - d * yv
    sol = sp.solve([a * x + b * y - e1, c * x - d * y - e2], [x, y])
    assert sol[x] == xv and sol[y] == yv
    pick = m.rng.choice(["x", "y"])
    m.spr(3, f"{cf(a)}x + {cf(b)}y = {e1}\n{cf(c)}x - {cf(d)}y = {e2}\n\nThe two lines described by these equations meet at the point (x, y). What is the value of {pick}?",
          xv if pick == "x" else yv,
          f"Multiply the first equation by {d} and the second by {b}, then add the results to eliminate y: {a * d + b * c}x = {d * e1 + b * e2}, so x = {xv}. "
          f"Substituting x = {xv} into the first equation gives y = {yv}.")


def alg04_word(m: Maker):
    ap, cp = R(m, 8, 20), R(m, 3, 7)
    na, nc = R(m, 20, 80), R(m, 30, 90)
    total_people = na + nc
    revenue = ap * na + cp * nc
    sol = sp.solve([x + y - total_people, ap * x + cp * y - revenue], [x, y])
    assert sol[x] == na
    m.spr(4, f"A fair sold {total_people} tickets and collected ${revenue}. Adult tickets cost ${ap} and child tickets cost ${cp}. How many adult tickets were sold?", na,
          f"Let a be adult tickets and c child tickets. a + c = {total_people} and {ap}a + {cp}c = {revenue}. Substituting c = {total_people} - a gives {ap - cp}a = {revenue - cp * total_people}, so a = {na}.")


def alg04_nosol(m: Maker):
    a, b = R(m, 2, 7), R(m, 2, 7)
    mult = R(m, 2, 4)
    c = R(m, 1, 12)
    kk = mult * a
    m.spr(5, f"{a}x + {b}y = {c}\n{kk}x + {mult * b}y = k\n\nIn the given system, k is a constant. If the system has no solution, what could be the value of k? (Give a value other than {mult * c}.)" if False else
          f"{a}x + {b}y = {c}\n{kk}x + {mult * b}y = k\n\nHere k is a constant, and the two equations have infinitely many common solutions. What is k?",
          mult * c, f"The second left side is {mult} times the first, so the equations describe the same line only if k = {mult} * {c} = {mult * c}.")


def alg04_sum(m: Maker):
    xv, yv = R(m, 2, 15), R(m, 2, 15)
    a, b = R(m, 2, 6), R(m, 2, 6)
    if a == b:
        return
    e1, e2 = a * xv + b * yv, b * xv + a * yv
    m.spr(4, f"{cf(a)}x + {cf(b)}y = {e1}\n{cf(b)}x + {cf(a)}y = {e2}\n\nThe lines described by these equations cross at a point (x, y). What is the value of x + y?", xv + yv,
          f"Add the equations: {a + b}x + {a + b}y = {e1 + e2}. Divide by {a + b}: x + y = {xv + yv}.")


# ---------------- ALG-05 inequalities
def alg05_smallest(m: Maker):
    a, b, c = R(m, 2, 9), R(m, 1, 30), R(m, 20, 90)
    bound = sp.Rational(c - b, a)
    ans = int(sp.floor(bound)) + 1
    m.spr(3, f"What is the smallest integer value of x that satisfies the inequality {a}x + {b} > {c}?", ans,
          f"Subtract {b}: {a}x > {c - b}. Divide by {a}: x > {fmt(bound)}. The smallest integer greater than {fmt(bound)} is {ans}.")


def alg05_budget(m: Maker):
    budget = R(m, 60, 300)
    item = R(m, 4, 19)
    fixed = R(m, 5, 40)
    ans = (budget - fixed) // item
    nm = m.rng.choice(NAMES)
    m.spr(3, f"{nm} has ${budget} to spend on a group order. There is a ${fixed} delivery fee, and each item costs ${item}. What is the greatest number of items {nm} can order?",
          ans, f"{item}n + {fixed} <= {budget} gives n <= {fmt(sp.Rational(budget - fixed, item))}, so the greatest whole number is {ans}.")


def alg05_point(m: Maker):
    a, b, c = R(m, 1, 4), R(m, 1, 4), R(m, 8, 30)
    pts = [(R(m, 0, 8), R(m, 0, 8)) for _ in range(30)]
    good = [p for p in pts if a * p[0] + b * p[1] < c]
    bad = [p for p in pts if a * p[0] + b * p[1] >= c]
    if not good or len(bad) < 3:
        return
    g = good[0]
    ws = []
    for p in bad:
        if p not in ws:
            ws.append(p)
    m.mc(4, f"Which of the following ordered pairs (x, y) is a solution to the inequality {cf(a)}x + {cf(b)}y < {c}?", g,
         [(p, f"gives {a * p[0] + b * p[1]}, which is not less than {c}") for p in ws],
         f"For {g}, {cf(a)}({g[0]}) + {cf(b)}({g[1]}) = {a * g[0] + b * g[1]}, which is less than {c}. The others give values of {c} or more.", vf=lambda v: f"({v[0]}, {v[1]})")


ALG01 = [alg01_context, alg01_solve_mc, alg01_both_sides, alg01_structure, alg01_no_solution, alg01_no_sol_mc]
ALG02 = [alg02_two_points, alg02_interpret, alg02_model, alg02_line_value]
ALG03 = [alg03_slope, alg03_intercept, alg03_perp, alg03_function]
ALG04 = [alg04_elim, alg04_word, alg04_nosol, alg04_sum]
ALG05 = [alg05_smallest, alg05_budget, alg05_point]

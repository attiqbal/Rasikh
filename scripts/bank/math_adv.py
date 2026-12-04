"""Advanced Math templates."""
from __future__ import annotations

import sympy as sp
from common import NAMES, Maker, art, cf, fmt, par

x, k, t = sp.symbols("x k t")


def R(m: Maker, a, b):
    return m.rng.randint(a, b)


def term(c, p):  # polynomial term string helper
    return None


def poly(expr) -> str:
    return str(sp.expand(expr)).replace("**", "^").replace("*", "")


# ---------------- ADV-01 equivalent expressions
def adv01_expand(m: Maker):
    a, b, c, d = R(m, 1, 5), R(m, -9, 9), R(m, 1, 5), R(m, -9, 9)
    if b == 0 or d == 0:
        return
    e = sp.expand((a * x + b) * (c * x + d))
    wrongs = [sp.expand(a * c * x**2 + (b + d) * x + b * d), sp.expand(a * c * x**2 + b * d), sp.expand(a * c * x**2 + (a * d + b * c) * x + b + d),
              sp.expand(a * c * x**2 + (a * d - b * c) * x + b * d)]
    m.mc(3, f"Which expression is equivalent to ({cf(a)}x {'+' if b > 0 else '-'} {abs(b)})({cf(c)}x {'+' if d > 0 else '-'} {abs(d)})?", e,
         [(wrongs[0], "added the outer and inner terms' coefficients incorrectly"), (wrongs[1], "dropped the middle term"), (wrongs[2], "added the constants instead of multiplying them"), (wrongs[3], "subtracted the cross terms")],
         f"Multiply each pair of terms: the x^2 term is {a * c}, the x term is {a * d + b * c}, and the constant is {b * d}.", vf=poly)


def adv01_factor(m: Maker):
    p, q = R(m, -9, 9), R(m, -9, 9)
    if p == 0 or q == 0 or p == q:
        return
    sm = p + q
    s = "x^2" + (f" {'+' if sm > 0 else '-'} {cf(abs(sm))}x" if sm != 0 else "") + f" {'+' if p * q >= 0 else '-'} {abs(p * q)}"
    def fac(a, b): return f"(x {'+' if a >= 0 else '-'} {abs(a)})(x {'+' if b >= 0 else '-'} {abs(b)})"
    cands = [(-p, -q, "flipped both signs"), (p, -q, "flipped one sign"), (-p, q, "flipped one sign"), (p + 1, q - 1, "off by one in the factors"), (p + 2, q, "arithmetic slip")]
    good = frozenset((p, q))
    wrongs = [((a, b), why) for a, b, why in cands if frozenset((a, b)) != good and a * b != p * q or (frozenset((a, b)) != good and a + b != sm)]
    wrongs = [w for w in wrongs if frozenset(w[0]) != good]
    m.mc(3, f"Which of the following is equivalent to {s}?", (p, q), wrongs,
         f"Find two numbers with product {p * q} and sum {sm}: {p} and {q}. So the expression is {fac(p, q)}.", vf=lambda v: fac(*sorted(v)))


def adv01_add_poly(m: Maker):
    c = [R(m, -6, 6) for _ in range(6)]
    if 0 in (c[0], c[3]) or c[0] + c[3] == 0:
        return
    e = (c[0] * x**2 + c[1] * x + c[2]) + (c[3] * x**2 + c[4] * x + c[5])
    def P(a, b, cc): return poly(a * x**2 + b * x + cc)
    m.mc(2, f"({P(c[0], c[1], c[2])}) + ({P(c[3], c[4], c[5])})\n\nWhich expression is equivalent to the given sum?", e,
         [(c[0] * x**2 + c[1] * x + c[2] - (c[3] * x**2 + c[4] * x + c[5]), "subtracted the second polynomial"), ((c[0] + c[3]) * x**3 + (c[1] + c[4]) * x**2 + c[2] + c[5], "added the exponents"),
          ((c[0] + c[3]) * x**2 + (c[1] - c[4]) * x + c[2] + c[5], "sign error on the x terms"), ((c[0] + c[3]) * x**2 + (c[1] + c[4]) * x + c[2] - c[5], "sign error on the constants")],
         "Combine like terms: add the x^2 coefficients, the x coefficients and the constants.", vf=poly)


def adv01_formula(m: Maker):
    forms = [
        ("A = (1/2)bh", "h", "2A/b", ["A/(2b)", "2Ab", "A/b - 2"], "The area of a triangle with base b and height h is given by A = (1/2)bh.",
         "Multiply both sides by 2 to get 2A = bh, then divide both sides by b."),
        ("V = lwh", "w", "V/(lh)", ["V - lh", "Vlh", "V/l - h"], "The volume of a box with length l, width w and height h is given by V = lwh.",
         "Divide both sides by lh."),
        ("C = (5/9)(F - 32)", "F", "(9/5)C + 32", ["(9/5)C - 32", "(5/9)C + 32", "(9/5)(C + 32)"], "The temperature C in degrees Celsius for a temperature F in degrees Fahrenheit is given by C = (5/9)(F - 32).",
         "Multiply both sides by 9/5 to get (9/5)C = F - 32, then add 32 to both sides."),
        ("P = 2l + 2w", "l", "(P - 2w)/2", ["P - 2w", "(P + 2w)/2", "P/2 - w/2"], "The perimeter of a rectangle with length l and width w is given by P = 2l + 2w.",
         "Subtract 2w from both sides, then divide both sides by 2."),
        ("d = r(t - 2)", "t", "d/r + 2", ["d/r - 2", "(d + 2)/r", "d/(r + 2)"], "A hiker starts walking 2 hours after the clock starts and then walks at a constant rate r, so the distance d covered t hours after the clock starts is given by d = r(t - 2).",
         "Divide both sides by r to get d/r = t - 2, then add 2 to both sides."),
        ("S = a/(1 - r)", "a", "S(1 - r)", ["S/(1 - r)", "S(1 + r)", "S - (1 - r)"], "The equation S = a/(1 - r) relates the quantities S, a and r, where r is not equal to 1.",
         "Multiply both sides by (1 - r)."),
    ]
    f = m.rng.choice(forms)
    m.mc(3, f"{f[4]} Which of the following expresses {f[1]} in terms of the other quantities?", f"{f[1]} = {f[2]}",
         [(f"{f[1]} = {w}", "algebra slip when isolating the variable") for w in f[3]], f"{f[5]} This gives {f[1]} = {f[2]}.", vf=str, verified="manual-check")


def adv01_exponent(m: Maker):
    a, b, c = R(m, 2, 9), R(m, 2, 9), R(m, 1, 5)
    if a + b - c <= 0:
        return
    e = a + b - c
    # Keep the original rejection rule so item numbering stays stable for review records.
    if len({a * b - c, a + b + c, (a + b) // c if c else 0} - {e}) + 1 < 3:
        return

    def xp(n: int) -> str:
        return "x" if n == 1 else f"x^{n}"

    m.mc(4, f"For x > 0, which expression is equivalent to ({xp(a)} * {xp(b)}) / {xp(c)}?", xp(e),
         [(xp(a * b - c), "multiplied the exponents"), (xp(a + b + c), "added the exponent of the denominator"), (xp(a + b), "forgot to subtract the denominator's exponent"), (xp((a + b) // c if c else 0), "divided the exponents")],
         f"Add exponents in the numerator: {xp(a + b)}. Subtract the denominator's exponent: {xp(a + b - c)}.", vf=str)


def adv01_radical(m: Maker):
    sq = m.rng.choice([4, 9, 16, 25, 36, 49])
    r = sp.sqrt(sq)
    nn = m.rng.choice([2, 3, 5, 6, 7, 10, 11])
    n_ = sq * nn
    m.mc(4, f"Which expression is equivalent to sqrt({n_})?", f"{int(r)}sqrt({nn})",
         [(f"{sq}sqrt({nn})", "took the square instead of the square root"), (f"{int(r) * nn}sqrt({nn})", "multiplied the coefficient by the remaining factor"),
          (f"{nn}sqrt({int(r)})", "swapped the factors"),  # "left the whole radicand" has the same value as "took the square"
          (f"{int(r) + 1}sqrt({nn})", "miscounted the root")],
         f"{n_} = {sq} * {nn}, so sqrt({n_}) = sqrt({sq}) * sqrt({nn}) = {int(r)}sqrt({nn}).", vf=str)


def adv01_rational(m: Maker):
    a = R(m, 2, 9)
    b = R(m, 1, 9)
    m.mc(5, f"For x not equal to {a}, which expression is equivalent to (x^2 - {a * a}) / (x - {a})?", f"x + {a}",
         [(f"x - {a}", "sign error in the factorisation"), (f"x^2 - {a}", "cancelled incorrectly"), (f"x + {a * a}", "used the constant instead of its root"), (f"x - {a * a}", "cancelled x terms")],
         f"x^2 - {a * a} = (x - {a})(x + {a}). Cancel (x - {a}) to get x + {a}.", vf=str)


# ---------------- ADV-02 nonlinear equations
def adv02_roots(m: Maker):
    p, q = R(m, -9, 9), R(m, -9, 9)
    if p == q or p == 0 or q == 0:
        return
    eq = sp.expand((x - p) * (x - q))
    which = m.rng.choice(["larger", "smaller", "sum", "product"])
    sols = sorted([p, q])
    ans = {"larger": sols[1], "smaller": sols[0], "sum": p + q, "product": p * q}[which]
    word = {"larger": "the larger solution", "smaller": "the smaller solution", "sum": "the sum of the solutions", "product": "the product of the solutions"}[which]
    chk = sp.solve(eq, x)
    assert sorted(chk) == sols
    m.spr(3 if which in ("larger", "smaller") else 4, f"{poly(eq)} = 0\n\nWhat is {word} of the given equation?", ans,
          f"Factor: ({x - p})({x - q}) = 0, so the solutions are {p} and {q}; {word} is {ans}.")


def adv02_abs(m: Maker):
    a, b = R(m, 1, 12), R(m, 2, 10)
    which = m.rng.choice(["sum", "diff"])
    sols = sorted([a + b, a - b])
    ans = sols[0] + sols[1] if which == "sum" else sols[1] - sols[0]
    word = "the sum of the solutions" if which == "sum" else "the positive difference between the solutions"
    m.spr(4, f"|x - {a}| = {b}\n\nWhat is {word} of the given equation?", ans,
          f"x - {a} = {b} or x - {a} = -{b}, so x = {a + b} or x = {a - b}. {word.capitalize()} is {ans}.")


def adv02_radical(m: Maker):
    r, a = R(m, 2, 9), R(m, 1, 15)
    sol = r * r - a
    m.spr(3, f"sqrt(x + {a}) = {r}\n\nWhat value of x satisfies the given equation?", sol,
          f"Square both sides: x + {a} = {r * r}. So x = {sol}. Check: sqrt({sol + a}) = {r}.")


def adv02_extraneous(m: Maker):
    b = R(m, 1, 6)
    # sqrt(x + c) = x - b -> choose real root r > b and extraneous root
    r = R(m, b + 2, b + 8)
    e = R(m, -6, b - 1)  # extraneous root < b
    # (x-b)^2 = x + c => x^2 - (2b+1)x + b^2 - c = 0 with roots r,e => 2b+1 = r+e
    if r + e != 2 * b + 1:
        r = 2 * b + 1 - e
        if r <= b:
            return
    c = b * b - r * e
    if c <= 0:
        return
    # verify
    sols = [s for s in sp.solve(sp.sqrt(x + c) - (x - b), x)]
    if sols != [r]:
        return
    m.spr(5, f"sqrt(x + {c}) = x - {b}\n\nWhat is the solution to the given equation?", r,
          f"Square both sides and solve the quadratic to get x = {r} or x = {e}. Checking: x = {e} makes x - {b} negative, so it is extraneous. The solution is {r}.")


def adv02_system(m: Maker):
    p = R(m, 1, 5)
    q = R(m, 1, 12)
    lin = R(m, 1, 6)
    cc = R(m, -8, 8)
    # y = x^2 + cc, y = lin*x + q ; count intersections via discriminant
    disc = lin * lin - 4 * (cc - q)
    cnt = 2 if disc > 0 else (1 if disc == 0 else 0)
    c0 = cc - q
    lhs = "x^2" + (f" {'+' if cc > 0 else '-'} {abs(cc)}" if cc else "")
    quad = f"x^2 - {cf(lin)}x" + (f" {'+' if c0 > 0 else '-'} {abs(c0)}" if c0 else "") + " = 0"
    m.mc(5, f"y = {lhs}\ny = {cf(lin)}x + {q}\n\nHow many distinct solutions (x, y) does the given system of equations have?", cnt,
         [(w, "wrong discriminant reasoning") for w in [0, 1, 2, 3] if w != cnt],
         f"Set {lhs} = {cf(lin)}x + {q}, i.e. {quad}. The discriminant is {lin}^2 - 4({c0}) = {disc}, so there are {cnt} real solutions.", vf=str)


def adv02_disc(m: Maker):
    b = R(m, 2, 12)
    # x^2 + b x + c = 0 has exactly one solution -> c = b^2/4 needs even b
    if b % 2:
        b += 1
    c = (b * b) // 4
    m.spr(4, f"For what positive value of c does x^2 + {b}x + c = 0 have a single repeated root?", c,
          f"One real solution means the discriminant is zero: {b}^2 - 4c = 0, so c = {b * b}/4 = {c}.")


def adv02_rational_eq(m: Maker):
    a, b, c = R(m, 2, 12), R(m, 1, 9), R(m, 2, 6)
    sol = b + a * c
    m.spr(4, f"{a * c}/(x - {b}) = {c}\n\nWhat value of x satisfies the given equation?" if False else f"{a}/(x - {b}) = 1/{c}\n\nWhat value of x satisfies the given equation, where x is not equal to {b}?",
          b + a * c, f"Cross-multiply: {a} * {c} = x - {b}, so x = {a * c} + {b} = {b + a * c}.")


# ---------------- ADV-03 nonlinear functions
def adv03_eval(m: Maker):
    a, b, c = R(m, 1, 5), R(m, -9, 9), R(m, -9, 9)
    v = R(m, -4, 6)
    f = a * v * v + b * v + c
    tail = "".join(f" {'+' if t > 0 else '-'} {abs(t)}" for t in (b * v, c) if t)
    m.spr(2, f"For f(x) = {poly(a * x**2 + b * x + c)}, find f({v}).", f,
          f"Substitute x = {v}: {cf(a)}({v})^2 = {a * v * v}, so f({v}) = {a * v * v}{tail} = {f}.")


def adv03_exp_growth(m: Maker):
    p0 = R(m, 2, 20) * 50
    g = m.rng.choice([2, 3])
    per = R(m, 2, 6)
    periods = R(m, 2, 4)
    thing = m.rng.choice(["bacteria in a culture", "views of a video", "members of an online group"])
    ans = p0 * g ** periods
    word = {2: "doubles", 3: "triples"}[g]
    m.spr(3, f"The number of {thing} is {p0} at the start and {word} every {per} hours. How many {thing.split(' in')[0].split(' of')[0]} are there {per * periods} hours after the start?", ans,
          f"Each {per} hours multiplies the amount by {g}. After {periods} periods: {p0} * {g}^{periods} = {ans}.")


def adv03_interpret(m: Maker):
    rate = m.rng.choice([5, 8, 12, 15, 20, 25])
    start = R(m, 2, 9) * 100
    m.mc(4, f"The value of an investment, in dollars, t years after it is made is modeled by V(t) = {start}(1.{rate:02d})^t. Which of the following is the best interpretation of 1.{rate:02d} in this model?",
         f"The investment's value is multiplied by 1.{rate:02d} each year",
         [(f"The investment's value increases by $1.{rate:02d} each year", "treated the factor as a dollar amount"), (f"The investment loses {rate} percent of its value each year", "wrong direction"),
          (f"The investment grows by {rate + 100} percent each year", "misread the factor as a percent"), (f"The investment's initial value is $1.{rate:02d}", "confused the factor with the starting value")],
         f"In an exponential model P0 * b^t, b is the yearly growth factor. 1.{rate:02d} means {art(rate)} {rate}% increase each year.", vf=str)


def adv03_vertex(m: Maker):
    h, kk = R(m, -6, 8), R(m, -9, 12)
    a = R(m, 1, 4)
    sign = m.rng.choice([1, -1])
    which = m.rng.choice(["x", "y"])
    lead = f"{'-' if sign < 0 else ''}{a if a != 1 else ''}"
    shift = f"(x {'-' if h > 0 else '+'} {abs(h)})^2" if h != 0 else "x^2"
    eq = f"y = {lead}{shift}" + (f" {'+' if kk >= 0 else '-'} {abs(kk)}" if kk else "")
    kind = "maximum" if sign < 0 else "minimum"
    ans = h if which == "x" else kk
    m.spr(3, f"The graph of {eq} in the xy-plane has a {kind} point. What is the {which}-coordinate of this point?", ans,
          f"In vertex form y = a(x - h)^2 + k the vertex is (h, k) = ({h}, {kk}). The {which}-coordinate is {ans}.")


def adv03_vertex_std(m: Maker):
    a = R(m, 1, 4)
    hh = R(m, -6, 8)
    cc = R(m, -9, 12)
    b = -2 * a * hh
    ymin = a * hh * hh + b * hh + cc
    m.spr(4, f"What is the smallest value taken by f(x) = {poly(a * x**2 + b * x + cc)} over all real numbers x?", ymin,
          f"The vertex is at x = -b/(2a) = {hh}. Then f({hh}) = {ymin}.")


def adv03_shift(m: Maker):
    a, b = R(m, 1, 6), R(m, -8, 8)
    v = R(m, -3, 5)
    if b == 0:
        return
    g = (v - a) ** 2 + b
    m.spr(4, f"Let f(x) = x^2, and let g(x) = f(x {'-' if a > 0 else '+'} {abs(a)}) {'+' if b > 0 else '-'} {abs(b)}. Find g({v}).", g,
          f"g({v}) = f({v - a}) {'+' if b > 0 else '-'} {abs(b)} = ({v - a})^2 {'+' if b > 0 else '-'} {abs(b)} = {g}.")


def adv03_decay(m: Maker):
    p0 = R(m, 1, 9) * 80
    hl = R(m, 2, 9)
    k_ = R(m, 2, 4)
    ans = sp.Rational(p0, 2**k_)
    if ans.q != 1:
        return
    m.spr(4, f"A sample of a substance has a mass of {p0} milligrams. Its mass is halved every {hl} days. How many milligrams of the substance remain after {hl * k_} days?", int(ans),
          f"{k_} half-lives pass, so the mass is {p0} * (1/2)^{k_} = {int(ans)}.")


ADV01 = [adv01_expand, adv01_factor, adv01_add_poly, adv01_formula, adv01_exponent, adv01_radical, adv01_rational]
ADV02 = [adv02_roots, adv02_abs, adv02_radical, adv02_extraneous, adv02_system, adv02_disc, adv02_rational_eq]
ADV03 = [adv03_eval, adv03_exp_growth, adv03_interpret, adv03_vertex, adv03_vertex_std, adv03_shift, adv03_decay]

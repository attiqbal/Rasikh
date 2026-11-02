"""Geometry and Trigonometry templates."""
from __future__ import annotations

import math
from fractions import Fraction

from common import Maker, fmt


def pis(fr) -> str:
    """Format a rational multiple of pi, e.g. 9pi/4."""
    fr = Fraction(fr)
    num = '' if fr.numerator == 1 else str(fr.numerator)
    return f"{num}pi" if fr.denominator == 1 else f"{num}pi/{fr.denominator}"


def R(m: Maker, a, b):
    return m.rng.randint(a, b)


TRIPLES = [(3, 4, 5), (5, 12, 13), (8, 15, 17), (7, 24, 25), (20, 21, 29), (9, 40, 41)]


# ---------------- GEO-01 area and volume
def geo01_rect(m: Maker):
    w, l = R(m, 3, 20), R(m, 4, 30)
    which = m.rng.choice(["area", "side"])
    if which == "area":
        m.spr(1, f"A rectangle has a length of {l} and a width of {w}. What is its area?", l * w, f"Area = length * width = {l} * {w} = {l * w}.")
    else:
        per = 2 * (l + w)
        m.spr(2, f"A rectangle has a perimeter of {per} and a width of {w}. What is its length?", l, f"2(l + {w}) = {per}, so l + {w} = {per // 2} and l = {l}.")


def geo01_triangle(m: Maker):
    b, h = R(m, 4, 24) * 2, R(m, 3, 20)
    m.spr(2, f"A triangle has a base of {b} and a height of {h}. What is the area of the triangle?", b * h // 2, f"Area = (1/2)(base)(height) = (1/2)({b})({h}) = {b * h // 2}.")


def geo01_circle(m: Maker):
    r = R(m, 2, 15)
    which = m.rng.choice(["area", "circumference"])
    if which == "area":
        m.mc(2, f"A circle has a radius of {r}. What is its area?", f"{r * r}pi", [(f"{2 * r}pi", "used the circumference formula"), (f"{r}pi", "forgot to square the radius"), (f"{r * r * 2}pi", "doubled the area"), (f"{4 * r * r}pi", "used the diameter squared")],
             f"Area = pi * r^2 = {r * r}pi.", vf=str, verified="formula")
    else:
        m.mc(2, f"A circle has a diameter of {2 * r}. What is its circumference?", f"{2 * r}pi", [(f"{r * r}pi", "used the area formula"), (f"{r}pi", "used the radius as the circumference factor"), (f"{4 * r}pi", "doubled the diameter"), (f"{4 * r * r}pi", "used the diameter in the area formula")],
             f"Circumference = pi * d = {2 * r}pi.", vf=str, verified="formula")


def geo01_volume(m: Maker):
    l, w, h = R(m, 2, 12), R(m, 2, 12), R(m, 2, 12)
    m.spr(2, f"A rectangular box has a length of {l}, a width of {w}, and a height of {h}. What is its volume?", l * w * h, f"Volume = {l} * {w} * {h} = {l * w * h}.")


def geo01_cyl(m: Maker):
    r, h = R(m, 2, 9), R(m, 3, 14)
    m.mc(3, f"A cylinder has a radius of {r} and a height of {h}. What is its volume?", f"{r * r * h}pi", [(f"{2 * r * h}pi", "used the lateral area formula"), (f"{r * h}pi", "forgot to square the radius"), (f"{r * r}pi", "left out the height"), (f"{r * r * h * 2}pi", "doubled the volume")],
         f"Volume = pi * r^2 * h = {r * r * h}pi.", vf=str, verified="formula")


def geo01_composite(m: Maker):
    s, r = R(m, 6, 20), R(m, 1, 4)
    if 2 * r >= s:
        return
    if 4 * math.pi * r * r < s * s:
        diam_slip, diam_why = f"{s * s} - {4 * r * r}pi", "used the diameter as the radius of the hole"
    else:
        diam_slip, diam_why = f"{s * s} - {2 * r * r}pi", "doubled the area of the hole"
    m.mc(4, f"A square with a side length of {s} has a circular hole of radius {r} cut out of its center. What is the area of the remaining region?", f"{s * s} - {r * r}pi",
         [(f"{s * s} - {2 * r}pi", "used the circumference of the hole"), (f"{s * s} + {r * r}pi", "added instead of subtracting"), (diam_slip, diam_why), (f"{s * s} - {r}pi", "forgot to square the radius")],
         f"Square area {s * s} minus circle area {r * r}pi.", vf=str, verified="formula")


# ---------------- GEO-02 lines, angles, triangles
def geo02_tri_angles(m: Maker):
    a, b = R(m, 20, 80), R(m, 20, 80)
    if a + b >= 170:
        return
    m.spr(1, f"In a triangle, two of the angles measure {a} degrees and {b} degrees. What is the measure, in degrees, of the third angle?", 180 - a - b, f"The angles of a triangle sum to 180: 180 - {a} - {b} = {180 - a - b}.")


def geo02_parallel(m: Maker):
    a = R(m, 40, 140)
    if a == 90:
        return
    if m.rng.random() < 0.5:
        m.spr(3, f"Lines p and q are parallel and are cut by a transversal. Angle 1 is formed at line p and measures {a} degrees. Angle 2 is the corresponding angle formed at line q. What is the measure, in degrees, of angle 2?", a,
              "Corresponding angles formed by a transversal across parallel lines are equal.")
    else:
        m.spr(3, f"Lines p and q are parallel and are cut by a transversal. Angle 1 and angle 2 are same-side interior angles, and angle 1 measures {a} degrees. What is the measure, in degrees, of angle 2?", 180 - a,
              f"Same-side interior angles sum to 180 degrees: 180 - {a} = {180 - a}.")


def geo02_similar(m: Maker):
    k = R(m, 2, 5)
    a, b = R(m, 3, 12), R(m, 3, 12)
    m.spr(3, f"Triangle ABC is similar to triangle DEF, with AB corresponding to DE. AB = {a}, BC = {b}, and DE = {a * k}. What is the length of EF?", b * k, f"The scale factor is {a * k}/{a} = {k}, so EF = {k} * {b} = {b * k}.")


def geo02_isosceles(m: Maker):
    ap = R(m, 30, 80)
    m.spr(3, f"In isosceles triangle XYZ, the two equal sides meet at the apex angle, which measures {2 * ap} degrees. What is the measure, in degrees, of one of the base angles?", (180 - 2 * ap) // 2,
          f"The base angles are equal and sum to 180 - {2 * ap} = {180 - 2 * ap}, so each is {(180 - 2 * ap) // 2}.")


def geo02_scale_area(m: Maker):
    k = R(m, 2, 5)
    area = R(m, 3, 15)
    m.spr(4, f"Two similar triangles have corresponding side lengths in the ratio 1 to {k}. The smaller triangle has an area of {area}. What is the area of the larger triangle?", area * k * k,
          f"Areas scale with the square of the ratio: {area} * {k}^2 = {area * k * k}.")


def geo02_exterior(m: Maker):
    a, b = R(m, 25, 70), R(m, 25, 70)
    m.spr(3, f"In triangle ABC, angle A measures {a} degrees and angle B measures {b} degrees. Side BC is extended past C. What is the measure, in degrees, of the exterior angle at C?", a + b,
          f"An exterior angle equals the sum of the two remote interior angles: {a} + {b} = {a + b}.")


# ---------------- GEO-03 right triangles and trig
def geo03_pyth(m: Maker):
    a, b, c = m.rng.choice(TRIPLES)
    s = R(m, 1, 4)
    a, b, c = a * s, b * s, c * s
    which = m.rng.choice(["hyp", "leg"])
    if which == "hyp":
        m.spr(2, f"A right triangle has legs of length {a} and {b}. What is the length of the hypotenuse?", c, f"c = sqrt({a}^2 + {b}^2) = sqrt({a * a + b * b}) = {c}.")
    else:
        m.spr(3, f"A right triangle has a hypotenuse of length {c} and one leg of length {a}. What is the length of the other leg?", b, f"sqrt({c}^2 - {a}^2) = sqrt({c * c - a * a}) = {b}.")


def geo03_ratio(m: Maker):
    a, b, c = m.rng.choice(TRIPLES)
    fn = m.rng.choice(["sin", "cos", "tan"])
    val = {"sin": Fraction(a, c), "cos": Fraction(b, c), "tan": Fraction(a, b)}[fn]
    m.mc(4, f"Triangle ABC has a right angle at C, with AC = {b}, BC = {a}, and AB = {c}. Find {fn} A.", val,
         [(Fraction(b, c) if fn != "cos" else Fraction(a, c), "used the wrong side as opposite/adjacent"), (Fraction(c, a) if fn != "sin" else Fraction(c, b), "inverted the ratio"), (Fraction(b, a) if fn != "tan" else Fraction(a, c), "swapped legs"), (Fraction(a, b + a), "used a sum of legs")],
         f"For angle A, the opposite side is BC = {a}, the adjacent side is AC = {b}, and the hypotenuse is {c}. {fn} A = {fmt(val)}.", vf=fmt)


def geo03_complement(m: Maker):
    a = R(m, 15, 75)
    m.spr(5, f"In a right triangle, the two acute angles are A and B. If sin A = cos({a} degrees), what is the measure, in degrees, of angle A?" if False else
          f"For an acute angle x, sin({a} degrees) = cos(x degrees). What is the value of x?", 90 - a, f"sin(t) = cos(90 - t), so x = 90 - {a} = {90 - a}.")


def geo03_special(m: Maker):
    s = R(m, 2, 12)
    which = m.rng.choice([("45-45-90", f"{s}sqrt(2)", f"A 45-45-90 right triangle has legs of length {s}. What is the length of its hypotenuse?", [f"{2 * s}", f"{s}sqrt(3)", f"{s}"]),
                          ("30-60-90", f"{2 * s}", f"In a 30-60-90 right triangle, the shorter leg has length {s}. What is the length of the hypotenuse?", [f"{s}sqrt(3)", f"{s}sqrt(2)", f"{3 * s}"])])
    m.mc(4, which[2], which[1], [(w, "used the wrong side ratio") for w in which[3]], (f"In a 45-45-90 triangle the hypotenuse is the leg times sqrt(2), so it is {s}sqrt(2)." if which[0] == "45-45-90" else
          f"In a 30-60-90 triangle the hypotenuse is twice the shorter leg, so it is 2 * {s} = {2 * s}."), vf=str, verified="formula")


def geo03_radians(m: Maker):
    d = m.rng.choice([30, 45, 60, 90, 120, 135, 150, 180])
    f = Fraction(d, 180)
    wrongs = [pis(1 / f), f"{d}pi", pis(Fraction(d, 90)), pis(Fraction(d, 360))]
    m.mc(5, f"An angle measures {d} degrees. What is the measure of the angle in radians?", pis(f),
         [(w, "conversion factor inverted or wrong") for w in wrongs], f"Multiply by pi/180: {d}pi/180 = {pis(f)}.", vf=str, verified="formula")


# ---------------- GEO-04 circles
def geo04_equation(m: Maker):
    h, k, r = R(m, -9, 9), R(m, -9, 9), R(m, 2, 12)
    which = m.rng.choice(["radius", "center x", "center y", "diameter"])
    ans = {"radius": r, "center x": h, "center y": k, "diameter": 2 * r}[which]
    def sg(v, var): return f"({var} {'-' if v > 0 else '+'} {abs(v)})^2" if v != 0 else f"{var}^2"
    prompt = {"radius": "the radius of the circle", "center x": "the x-coordinate of the center of the circle", "center y": "the y-coordinate of the center of the circle", "diameter": "the diameter of the circle"}[which]
    m.spr(3, f"In the xy-plane, a circle is given by the equation {sg(h, 'x')} + {sg(k, 'y')} = {r * r}. What is {prompt}?", ans,
          f"In (x - h)^2 + (y - k)^2 = r^2 the center is (h, k) = ({h}, {k}) and r = sqrt({r * r}) = {r}.")


def sq(var: str, c: int) -> str:
    """Square of (var - c) written without double signs."""
    return f"{var}^2" if c == 0 else f"({var} {'-' if c > 0 else '+'} {abs(c)})^2"


def geo04_complete(m: Maker):
    h, k, r = R(m, -6, 6), R(m, -6, 6), R(m, 2, 9)
    if h == 0 and k == 0:
        return
    B, C = -2 * h, -2 * k
    D = h * h + k * k - r * r
    def t(c, v): return "" if c == 0 else f" {'+' if c > 0 else '-'} {abs(c)}{v}"
    eq = f"x^2 + y^2{t(B, 'x')}{t(C, 'y')}{t(D, '') if D != 0 else ''} = 0"
    dterm = "" if D == 0 else f" {'-' if D > 0 else '+'} {abs(D)}"
    m.spr(5, f"The equation {eq} defines a circle in the xy-plane. What is the radius of the circle?", r,
          f"Complete the square: {sq('x', h)} + {sq('y', k)} = {h * h} + {k * k}{dterm} = {r * r}, so the radius is {r}.")


def geo04_arc(m: Maker):
    r = R(m, 3, 12)
    d = m.rng.choice([60, 90, 120, 180, 45])
    arc = Fraction(d, 360) * 2 * r
    ans = pis(arc)
    m.mc(5, f"A circle has a radius of {r}. What is the length of an arc that measures {d} degrees?", ans,
         [(pis(Fraction(d, 360) * r), "forgot the factor of 2 in the circumference"), (pis(Fraction(360 - d, 360) * 2 * r), "found the major arc instead"), (pis(Fraction(d, 180) * 2 * r), "used 180 instead of 360"), (pis(2 * r), "forgot to take a fraction of the circle"), (pis(Fraction(d, 180) * r), "used 180 instead of 360 and forgot the factor of 2"), (pis(Fraction(3, 2) * arc), "added half of the arc length a second time"), (pis(Fraction(d, 360) * r * r), "used the sector area")],
         f"The arc is {d}/360 of the circumference 2*pi*{r}: {ans}.", vf=str, verified="formula")


def geo04_sector(m: Maker):
    r = R(m, 3, 12)
    d = m.rng.choice([60, 90, 120, 180, 45, 72])
    area = Fraction(d, 360) * r * r
    ans = pis(area)
    m.mc(5, f"A circle has a radius of {r}. What is the area of a sector with a central angle of {d} degrees?", ans,
         [(pis(Fraction(360 - d, 360) * r * r), "found the major sector instead"), (pis(Fraction(d, 180) * r * r), "used 180 instead of 360"), (pis(Fraction(d, 360) * r), "forgot to square the radius"), (pis(Fraction(d, 360) * 2 * r), "used the arc length formula")],
         f"The sector is {d}/360 of the circle's area pi*{r}^2: {ans}.", vf=str, verified="formula")


GEO01 = [geo01_rect, geo01_triangle, geo01_circle, geo01_volume, geo01_cyl, geo01_composite]
GEO02 = [geo02_tri_angles, geo02_parallel, geo02_similar, geo02_isosceles, geo02_scale_area, geo02_exterior]
GEO03 = [geo03_pyth, geo03_ratio, geo03_complement, geo03_special, geo03_radians]
GEO04 = [geo04_equation, geo04_complete, geo04_arc, geo04_sector]

"""Version 2 of the SAT lessons: every number in the added worked examples is recomputed here."""

import sympy as sp

x, y, t, a = sp.symbols("x y t a")
R = sp.Rational


def test_adv02_absolute_radical_rational_and_line_parabola() -> None:
    assert sorted(sp.solve(2 * x - 5 - 9, x) + sp.solve(2 * x - 5 + 9, x)) == [-2, 7]
    assert abs(14 - 5) == 9 and abs(-4 - 5) == 9
    assert sorted(sp.solve(x**2 - x - 6, x)) == [-2, 3]
    assert sp.sqrt(3 + 6) == 3 and sp.sqrt(-2 + 6) == 2 != -2  # x = -2 is extraneous
    assert sorted(sp.solve(x**2 + x - 12, x)) == [-4, 3]
    assert R(12, -4 + 1) == -4 and R(12, 3 + 1) == 3
    assert sp.cancel((x**2 - 9) / (x - 3)) == x + 3  # equals 6 only at x = 3, which is excluded
    assert sp.solve(x + 3 - 6, x) == [3]
    s = sp.Poly(2 * x**2 - 12 * x + 5, x).all_coeffs()
    assert -R(s[1], s[0]) == 6
    assert sum(sp.solve(x**2 - 7 * x + 10, x)) == 7 and sp.prod(sp.solve(x**2 - 7 * x + 10, x)) == 10
    pts = sp.solve([y - (x**2 - 4 * x + 3), y - (x - 1)], [x, y], dict=True)
    assert {(p[x], p[y]) for p in pts} == {(1, 0), (4, 3)}


def test_adv03_vertex_shifts_exponentials() -> None:
    assert -R(-6, 2) == 3 and 3**2 - 6 * 3 + 5 == -4
    f = (x - 3) ** 2 + 1
    g = sp.expand(f.subs(x, x + 4) - 2)
    assert g == sp.expand((x + 1) ** 2 - 1)
    assert (3 - 4, 1 - 2) == (-1, -1)
    assert abs(500 * R(104, 100) ** 3 - R(562432, 1000)) == 0
    assert round(500 * 1.04**3) == 562
    assert sp.solve(sp.Eq(-4 * a, -8), a) == [2]
    assert sp.expand(2 * (x - 1) * (x - 5)) == 2 * x**2 - 12 * x + 10 and 18 - 36 + 10 == -8
    assert 100 * 2 ** (9 // 3) == 800


def test_adv01_radicals_exponents_rational() -> None:
    assert sp.sqrt(72) + sp.sqrt(8) == 8 * sp.sqrt(2)
    assert sp.sqrt(50) == 5 * sp.sqrt(2) and sp.Integer(8) ** R(2, 3) == 4
    expr = (2 * x**3 * y**-2) ** 2 / (4 * x**2 * y)
    assert sp.simplify(expr - x**4 / y**5) == 0
    assert expr.subs({x: 2, y: 3}) == R(16, 243)
    assert sp.cancel((x**2 - 9) / (x**2 + x - 6)) == (x - 3) / (x - 2)
    assert R(1 - 9, 1 + 1 - 6) == 2 and R(1 - 3, 1 - 2) == 2
    assert sp.simplify(1 / x + 1 / (x + 1) - (2 * x + 1) / (x * (x + 1))) == 0
    assert 1 + R(1, 2) == R(3, 2) == R(3, 1 * 2)


def test_geo01_area_volume_scaling_units() -> None:
    assert 12 * 8 - sp.pi * 2**2 == 96 - 4 * sp.pi and abs(float(96 - 4 * sp.pi) - 83.4) < 0.05
    assert sp.solve(sp.Eq(150 * sp.pi, sp.pi * 25 * a), a) == [6]
    assert 2 * 3 * 5 == 30 and 4 * 6 * 10 == 240 and R(240, 30) == 2**3
    assert R(3, 1) * 1000 == 3000 and 2 * R(3, 2) * 1 == 3
    assert sp.pi * 3**2 * 10 == 90 * sp.pi and abs(float(90 * sp.pi) - 282.7) < 0.05


def test_geo03_trig_radians_special_triangles() -> None:
    assert sp.sin(sp.pi / 6) == R(1, 2) and 14 * R(1, 2) == 7
    assert R(3, 4) * 8 == 6 and sp.sqrt(8**2 + 6**2) == 10
    assert sp.sqrt(8**2 - 4**2) == 4 * sp.sqrt(3) and 4**2 + (4 * sp.sqrt(3)) ** 2 == 8**2
    assert R(5, 6) * 180 == 150 and sp.sin(sp.pi / 6) == R(1, 2)
    assert sp.cos(sp.pi / 3) == R(1, 2) and sp.sin(sp.pi / 4) == sp.sqrt(2) / 2
    assert sp.sin(sp.pi / 3) == sp.sqrt(3) / 2
    for deg in (30, 45, 60, 90):
        assert sp.Rational(deg) * sp.pi / 180 == sp.pi / (180 // deg)
    assert sp.sqrt(13**2 - 5**2) == 12 and 8**2 + 15**2 == 17**2


def test_psd07_interval_for_a_majority_claim() -> None:
    assert (52 - 4, 52 + 4) == (48, 56) and 48 < 50 < 56
    assert R(400, 8000) == R(1, 20)


def test_algebra_lessons_v2() -> None:
    assert sp.solve(x / 3 + x / 4 - 14, x) == [24] and 24 / 3 + 24 / 4 == 14
    assert sp.solve(4 - 2 * (x - 3) - 12, x) == [-1] and 4 - 2 * (-1 - 3) == 12
    assert 3 * 6 - 7 == 11 and 6 * 6 - 14 == 22 == 2 * 11
    # ALG-02
    assert sp.solve(3 * x + 5 * y - 60, y) == [-R(3, 5) * x + 12] and -3 + 12 == 9 and 3 * 5 + 5 * 9 == 60
    assert R(11 - 3, 6 - 2) == 2 and 2 * 6 - 1 == 11 and 3 - 2 * 2 == -1
    assert 7 - 3 * 1 == 4 and 0 + R(1, 2) * 4 == 2 and 2 * -R(1, 2) == -1
    # ALG-03
    assert R(23 - 11, 7 - 3) == 3 and 11 - 3 * 3 == 2 and 3 * 10 + 2 == 32
    assert 18 * 6 + 25 == 133 and sp.solve(18 * x + 25 - 205, x) == [10]
    # ALG-04
    assert sp.solve([y - (2 * x - 1), 3 * x + 2 * y - 12], [x, y]) == {x: 2, y: 3}
    assert sp.solve([x + y - 12, 3 * x + 5 * y - 48], [x, y]) == {x: 6, y: 6} and 18 + 30 == 48
    assert 6 * 1 == 3 * 2 and 8 != 10  # a = 6 gives parallel, distinct lines
    # ALG-05
    assert sp.solve(-3 * x + 7 >= 22, x).as_set() == sp.Interval(-sp.oo, -5) and -3 * -6 + 7 == 25
    assert sp.solve(2 * (x - 1) < 10, x).as_set() == sp.Interval.open(-sp.oo, 6)
    assert sp.solve(x + 3 >= 1, x).as_set() == sp.Interval(-2, sp.oo)
    assert sp.solve(sp.Abs(x - 3) < 5, x).as_set() == sp.Interval.open(-2, 8) and abs(0 - 3) < 5
    assert 5 * 4 == 20 and sp.solve(20 + 2 * x <= 30, x).as_set() == sp.Interval(-sp.oo, 5)

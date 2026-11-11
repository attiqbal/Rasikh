"""High-precision reference finance maths (mpmath). Used to compute and check answer keys and to
generate the test vectors the web calculator must match. Independent of the TypeScript code."""

from __future__ import annotations

from collections.abc import Sequence

from mpmath import findroot, log, mp, mpf

mp.dps = 50


def periodic_rate(iy: float, py: int = 1, cy: int | None = None) -> mpf:
    """Rate per payment period from a nominal annual percent, compounding cy times a year."""
    cy = cy or py
    return (1 + mpf(iy) / 100 / cy) ** (mpf(cy) / py) - 1


def tvm(solve: str, *, n=None, iy=None, pv=0, pmt=0, fv=0, begin=False, py=1, cy=None):
    """Solve one of n, iy, pv, pmt, fv. Cash flow sign convention: money out is negative."""
    beg = 1 if begin else 0
    if solve == "iy":
        def f(i):  # i is per-period decimal
            return _balance(mpf(n), i, mpf(pv), mpf(pmt), mpf(fv), beg)
        i = _bracket_root(f, mpf("-0.99"), mpf("5"))
        nominal = ((1 + i) ** (mpf(py) / (cy or py)) - 1) * (cy or py) * 100
        return nominal
    i = periodic_rate(iy, py, cy)
    if solve == "fv":
        return -(_a(i, n, beg) * mpf(pmt) + mpf(pv) * (1 + i) ** n)
    if solve == "pv":
        return -(mpf(fv) + _a(i, n, beg) * mpf(pmt)) / (1 + i) ** n
    if solve == "pmt":
        return -(mpf(fv) + mpf(pv) * (1 + i) ** n) / _a(i, n, beg)
    if solve == "n":
        if i == 0:
            return -(mpf(pv) + mpf(fv)) / mpf(pmt)
        k = mpf(pmt) * (1 + i * beg) / i
        return log((k - mpf(fv)) / (k + mpf(pv))) / log(1 + i)
    raise ValueError(solve)


def _a(i, n, beg):
    """Future-value factor of a unit payment stream: ((1+i)^n - 1)/i * (1 + i*beg)."""
    if i == 0:
        return mpf(n)
    return ((1 + i) ** n - 1) / i * (1 + i * beg)


def _balance(n, i, pv, pmt, fv, beg):
    return pv * (1 + i) ** n + pmt * _a(i, n, beg) + fv


def _bracket_root(f, lo, hi, steps=400):
    """Find a root by scanning for a sign change from low to high, then refining."""
    prev_x, prev_y = lo, f(lo)
    for k in range(1, steps + 1):
        x = lo + (hi - lo) * k / steps
        y = f(x)
        if prev_y == 0:
            return prev_x
        if prev_y * y < 0:
            return findroot(f, (prev_x, x), solver="anderson", tol=mpf(10) ** -40, maxsteps=200)
        prev_x, prev_y = x, y
    raise ValueError("no root in range")


def npv(rate_pct: float, cashflows: Sequence[float]) -> mpf:
    r = mpf(rate_pct) / 100
    return sum(mpf(c) / (1 + r) ** t for t, c in enumerate(cashflows))


def irr(cashflows: Sequence[float]) -> mpf:
    """Smallest-magnitude root above -100%, percent."""
    def f(r):
        return sum(mpf(c) / (1 + r) ** t for t, c in enumerate(cashflows))
    return _bracket_root(f, mpf("-0.99"), mpf("10")) * 100


def nfv(rate_pct: float, cashflows: Sequence[float]) -> mpf:
    return npv(rate_pct, cashflows) * (1 + mpf(rate_pct) / 100) ** (len(cashflows) - 1)


def amortization(loan: float, iy: float, n: int, py: int = 12, first: int = 1, last: int | None = None):
    """Principal paid, interest paid and balance after `last`, for payments first..last."""
    last = last or n
    i = periodic_rate(iy, py, py)
    pay = -tvm("pmt", n=n, iy=iy, pv=loan, py=py)
    bal = mpf(loan)
    principal = interest = mpf(0)
    for k in range(1, last + 1):
        intr = bal * i
        prin = pay - intr
        bal -= prin
        if k >= first:
            principal += prin
            interest += intr
    return principal, interest, bal


def bond_price_on_coupon_date(face, coupon_rate_pct, ytm_pct, years, freq=2):
    c = mpf(face) * mpf(coupon_rate_pct) / 100 / freq
    y = mpf(ytm_pct) / 100 / freq
    n = int(round(years * freq))
    return sum(c / (1 + y) ** k for k in range(1, n + 1)) + mpf(face) / (1 + y) ** n


def bond_durations(face, coupon_rate_pct, ytm_pct, years, freq=2):
    c = mpf(face) * mpf(coupon_rate_pct) / 100 / freq
    y = mpf(ytm_pct) / 100 / freq
    n = int(round(years * freq))
    pvs = [(k, (c + (mpf(face) if k == n else 0)) / (1 + y) ** k) for k in range(1, n + 1)]
    price = sum(v for _, v in pvs)
    mac = sum(k * v for k, v in pvs) / price / freq
    return mac, mac / (1 + y)


def depreciation(method: str, cost, salvage, life, year, factor=2):
    cost, salvage = mpf(cost), mpf(salvage)
    if method == "sl":
        return (cost - salvage) / life
    if method == "syd":
        return (cost - salvage) * (life - year + 1) * 2 / (life * (life + 1))
    if method == "db":
        book = cost
        dep = mpf(0)
        for k in range(1, year + 1):
            dep = min(book * factor / life, max(book - salvage, 0))
            book -= dep
        return dep
    raise ValueError(method)


def stats_1v(xs: Sequence[float]):
    n = len(xs)
    xs = [mpf(x) for x in xs]
    mean = sum(xs) / n
    ss = sum((x - mean) ** 2 for x in xs)
    return {"n": n, "mean": mean, "sd_sample": (ss / (n - 1)) ** mpf("0.5"),
            "sd_pop": (ss / n) ** mpf("0.5"), "sum": sum(xs), "sum_sq": sum(x * x for x in xs)}


def regression(xs: Sequence[float], ys: Sequence[float]):
    n = len(xs)
    x = [mpf(v) for v in xs]
    y = [mpf(v) for v in ys]
    mx, my = sum(x) / n, sum(y) / n
    sxx = sum((a - mx) ** 2 for a in x)
    syy = sum((b - my) ** 2 for b in y)
    sxy = sum((a - mx) * (b - my) for a, b in zip(x, y, strict=True))
    slope = sxy / sxx
    return {"slope": slope, "intercept": my - slope * mx, "r": sxy / (sxx * syy) ** mpf("0.5")}


def effective_rate(nominal_pct: float, m: int) -> mpf:
    return ((1 + mpf(nominal_pct) / 100 / m) ** m - 1) * 100


# ---------- bonds on any settlement date (30/360 US, coupons counted back from maturity) ----------

def days360(a: tuple[int, int, int], b: tuple[int, int, int]) -> int:
    (y1, m1, d1), (y2, m2, d2) = a, b
    d1 = min(d1, 30)
    if d2 == 31 and d1 >= 30:
        d2 = 30
    return (y2 - y1) * 360 + (m2 - m1) * 30 + (d2 - d1)


def _add_months(d: tuple[int, int, int], k: int) -> tuple[int, int, int]:
    y, m, day = d
    t = (y * 12 + (m - 1)) + k
    y2, m2 = divmod(t, 12)
    m2 += 1
    dim = [31, 29 if (y2 % 4 == 0 and (y2 % 100 != 0 or y2 % 400 == 0)) else 28, 31, 30, 31, 30,
           31, 31, 30, 31, 30, 31][m2 - 1]
    return (y2, m2, min(day, dim))


def coupon_schedule(settle, maturity, freq):
    """Previous coupon date, next coupon date and the number of coupons still to be paid."""
    step = 12 // freq
    k = 0
    nxt = maturity
    while _add_months(maturity, -(k + 1) * step) > settle:
        k += 1
        nxt = _add_months(maturity, -k * step)
    prev = _add_months(maturity, -(k + 1) * step)
    return prev, nxt, k + 1


def bond_price_dates(settle, maturity, coupon_pct, yield_pct, redemption=100, freq=2):
    """Returns (clean, dirty, accrued, macaulay, modified), 30/360 basis."""
    prev, nxt, n = coupon_schedule(settle, maturity, freq)
    e = mpf(360) / freq
    a = mpf(days360(prev, settle))
    dsc = e - a
    c = mpf(redemption) * mpf(coupon_pct) / 100 / freq
    y = mpf(yield_pct) / 100 / freq
    w = dsc / e
    flows = [(k - 1 + w, c + (mpf(redemption) if k == n else 0)) for k in range(1, n + 1)]
    dirty = sum(cf / (1 + y) ** t for t, cf in flows)
    accrued = c * a / e
    mac = sum((t / freq) * cf / (1 + y) ** t for t, cf in flows) / dirty
    return dirty - accrued, dirty, accrued, mac, mac / (1 + y)


def bond_yield_dates(settle, maturity, coupon_pct, clean_price, redemption=100, freq=2):
    def f(yp):
        return bond_price_dates(settle, maturity, coupon_pct, yp, redemption, freq)[0] - mpf(clean_price)
    return _bracket_root(f, mpf("0.0"), mpf("100"), steps=2000)

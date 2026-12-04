"""Level I calculation question families. Every key is computed in code; every wrong option comes
from a named wrong method, so each distractor is traceable. Wordings are Examutor's own.

A family function takes a random generator and returns a dict:
  stem, correct (float), wrong [(value, method_name)], fmt ("money"|"pct"|"num"|"ratio"|"yrs"),
  alt (the correct value recomputed by a different route), explanation, skill (skill name).
Return None to ask the builder to try new numbers."""

from __future__ import annotations

import math
import random

import finmath as fm


def _f(x) -> float:
    return float(x)


def pick(rnd: random.Random, *choices):
    return rnd.choice(choices)


def well_spaced(correct: float, wrongs, min_gap: float) -> bool:
    """True when every option is at least min_gap from every other (so display rounding cannot decide the key)."""
    vals = [correct, *[w[0] if isinstance(w, tuple) else w for w in wrongs]]
    return all(abs(a - b) >= min_gap for i, a in enumerate(vals) for b in vals[i + 1:])


# ------------------------------------------------------------------ Quantitative Methods

def fv_lump(rnd):
    pv, r, n = rnd.randrange(2000, 60000, 500), rnd.choice([3.5, 4, 4.5, 5, 6, 7.5, 8]), rnd.randint(3, 15)
    who = pick(rnd, "An investor deposits", "A fund places", "A charity invests", "A saver puts")
    where = pick(rnd, "in an account", "in a fixed deposit", "in a savings plan")
    correct = _f(fm.tvm("fv", n=n, iy=r, pv=-pv))
    loop = pv
    for _ in range(n):
        loop *= 1 + r / 100
    return dict(
        stem=f"{who} ${pv:,} {where} that pays {r}% a year, compounded annually. "
             f"What is the balance after {n} years, with no other deposits or withdrawals?",
        correct=correct, alt=loop, fmt="money", skill="Time value of money in finance",
        wrong=[(pv * (1 + r / 100 * n), "simple interest"),
               (pv * (1 + r / 100) ** (n - 1), "one period too few"),
               (pv * (1 + r / 100) ** (n + 1), "one period too many")],
        explanation=f"FV = PV x (1 + r)^n with r = {r}% and n = {n}. Simple interest ignores interest on interest.")


def pv_lump(rnd):
    fv, r, n = rnd.randrange(10000, 250000, 1000), rnd.choice([4, 5, 6, 7, 8, 9, 10]), rnd.randint(2, 12)
    correct = _f(fm.tvm("pv", n=n, iy=r, fv=fv)) * -1
    return dict(
        stem=f"A company must pay a supplier ${fv:,} in {n} years. If funds earn {r}% a year compounded "
             f"annually, how much must it set aside today to meet the payment exactly?",
        correct=correct, alt=fv / (1 + r / 100) ** n, fmt="money", skill="Time value of money in finance",
        wrong=[(fv / (1 + r / 100 * n), "simple discounting"),
               (fv * (1 - r / 100) ** n, "compounding the discount down"),
               (fv / (1 + r / 100) ** (n - 1), "one period too few")],
        explanation="PV = FV / (1 + r)^n. The amount set aside grows to the payment.")


def loan_payment(rnd):
    pv, r, yrs = rnd.randrange(100000, 600000, 5000), rnd.choice([3, 4, 4.5, 5, 6, 7]), rnd.choice([10, 15, 20, 25, 30])
    n = yrs * 12
    pmt = -_f(fm.tvm("pmt", n=n, iy=r, pv=pv, py=12))
    i = r / 100 / 12
    alt = pv * i / (1 - (1 + i) ** -n)
    return dict(
        stem=f"A borrower takes a ${pv:,} loan at {r}% a year, compounded monthly, repaid with equal "
             f"monthly payments at the end of each month over {yrs} years. What is the monthly payment?",
        correct=pmt, alt=alt, fmt="money", skill="Time value of money in finance",
        wrong=[(pv / n, "principal only, no interest"),
               (pv * i / (1 - (1 + i) ** -n) / (1 + i), "payments at the start of the month"),
               (pv * r / 100 / (1 - (1 + r / 100) ** -yrs) / 12, "annual annuity divided by 12")],
        explanation="Payment = PV x i / (1 - (1 + i)^-n) with i = r/12 and n in months.")


def ordinary_annuity_pv(rnd):
    pmt, r, n = rnd.randrange(500, 8000, 100), rnd.choice([4, 5, 6, 8, 9]), rnd.randint(4, 20)
    correct = -_f(fm.tvm("pv", n=n, iy=r, pmt=pmt))
    i = r / 100
    alt = sum(pmt / (1 + i) ** k for k in range(1, n + 1))
    return dict(
        stem=f"A pension pays ${pmt:,} at the end of each year for {n} years. Using a discount rate of "
             f"{r}% a year, what is the present value of the payments?",
        correct=correct, alt=alt, fmt="money", skill="Time value of money in finance",
        wrong=[(pmt * n, "undiscounted total"),
               (alt * (1 + i), "annuity due formula"),
               (pmt / i, "perpetuity formula")],
        explanation="PV = PMT x [1 - (1 + r)^-n] / r for payments at the end of each period.")


def effective_annual_rate(rnd):
    nom, m = rnd.choice([4, 5, 6, 8, 9, 10, 12]), rnd.choice([2, 4, 12])
    word = {2: "semiannually", 4: "quarterly", 12: "monthly"}[m]
    correct = _f(fm.effective_rate(nom, m))
    return dict(
        stem=f"A bank quotes a stated annual rate of {nom}% compounded {word}. What is the effective "
             f"annual rate?",
        correct=correct, alt=((1 + nom / 100 / m) ** m - 1) * 100, fmt="pct", skill="Types of return measures",
        wrong=[(nom, "stated rate"), (nom / m, "periodic rate"),
               (((1 + nom / 100) ** (1 / m) - 1) * 100, "periodic rate inverted")],
        explanation="EAR = (1 + stated / m)^m - 1. More frequent compounding raises the effective rate.")


def holding_period_return(rnd):
    p0, p1 = rnd.randrange(20, 90, 1), 0
    p1 = p0 + rnd.choice([-6, -3, 4, 7, 9, 12])
    d = rnd.choice([0.5, 1, 1.5, 2, 2.5])
    correct = (p1 + d - p0) / p0 * 100
    return dict(
        stem=f"An investor buys a share for ${p0}, collects a dividend of ${d:.2f}, and sells it a year "
             f"later for ${p1}. What is the holding period return?",
        correct=correct, alt=((p1 - p0) / p0 + d / p0) * 100, fmt="pct", skill="Types of return measures",
        wrong=[((p1 - p0) / p0 * 100, "price return only"), ((p1 + d - p0) / p1 * 100, "wrong denominator"),
               (d / p0 * 100, "dividend yield only")],
        explanation="HPR = (ending price + dividends - beginning price) / beginning price.")


def geometric_mean(rnd):
    rs = [rnd.choice([-20, -12, -8, -5, 4, 8, 10, 15, 25, 30, 40]) for _ in range(4)]
    prod = 1.0
    for x in rs:
        prod *= 1 + x / 100
    correct = (prod ** (1 / 4) - 1) * 100
    arith = sum(rs) / 4
    if abs(arith - correct) < 0.6:
        return None
    lst = ", ".join(f"{x}%" for x in rs)
    return dict(
        stem=f"A fund's annual returns over four years were {lst}. What is its geometric mean annual return?",
        correct=correct, alt=math.exp(sum(math.log(1 + x / 100) for x in rs) / 4) * 100 - 100, fmt="pct",
        skill="Types of return measures",
        wrong=[(arith, "arithmetic mean"), (((prod - 1) * 100) / 4, "total return divided by years"),
               (correct + (arith - correct) * 2, "overstated arithmetic")],
        explanation="Geometric mean = (product of (1 + r))^(1/n) - 1; it is below the arithmetic mean when returns vary.")


def sample_sd(rnd):
    xs = [rnd.randint(2, 15) for _ in range(6)]
    n = len(xs)
    mean = sum(xs) / n
    ss = sum((x - mean) ** 2 for x in xs)
    correct = math.sqrt(ss / (n - 1))
    pop = math.sqrt(ss / n)
    if abs(correct - pop) < 0.15 or len(set(xs)) < 4:
        return None
    return dict(
        stem=f"The monthly returns (in %) of a small fund over six months were {', '.join(map(str, xs))}. "
             f"What is the sample standard deviation of the returns?",
        correct=correct, alt=_f(fm.stats_1v(xs)["sd_sample"]), fmt="num2", skill="Statistical features of returns",
        wrong=[(pop, "population standard deviation"), (ss / (n - 1), "variance, not standard deviation"),
               (math.sqrt(ss) / n, "divided by n after rooting")],
        explanation="Sample SD divides the sum of squared deviations by n - 1, then takes the square root.")


def portfolio_return(rnd):
    w = rnd.choice([0.3, 0.4, 0.6, 0.7]); r1, r2 = rnd.choice([6, 7, 8, 9, 11]), rnd.choice([3, 4, 5, 12, 14])
    correct = w * r1 + (1 - w) * r2
    return dict(
        stem=f"A portfolio holds {w:.0%} in Fund A (expected return {r1}%) and the rest in Fund B "
             f"(expected return {r2}%). What is the portfolio's expected return?",
        correct=correct, alt=r2 + w * (r1 - r2), fmt="pct", skill="Portfolio return and risk",
        wrong=[((r1 + r2) / 2, "equal weights"), ((1 - w) * r1 + w * r2, "weights swapped"),
               (w * r1 * (1 - w) * r2 / 100, "weights multiplied")],
        explanation="Expected portfolio return is the weighted average of the asset returns.")


def portfolio_sd(rnd):
    w = rnd.choice([0.4, 0.5, 0.6]); s1, s2 = rnd.choice([10, 12, 15, 20]), rnd.choice([6, 8, 18, 25])
    rho = rnd.choice([0.2, 0.3, 0.5, -0.2])
    var = (w * s1) ** 2 + ((1 - w) * s2) ** 2 + 2 * w * (1 - w) * rho * s1 * s2
    correct = math.sqrt(var)
    return dict(
        stem=f"Asset X has a standard deviation of {s1}% and asset Y {s2}%; their correlation is {rho}. "
             f"A portfolio has {w:.0%} in X and {1 - w:.0%} in Y. What is the portfolio standard deviation?",
        correct=correct, alt=math.sqrt(sum(a * b * c * d * (rho if i != j else 1)
                                          for i, (a, c) in enumerate([(w, s1), (1 - w, s2)])
                                          for j, (b, d) in enumerate([(w, s1), (1 - w, s2)]))),
        fmt="pct", skill="Portfolio return and risk",
        wrong=[(w * s1 + (1 - w) * s2, "weighted average of standard deviations"),
               (math.sqrt((w * s1) ** 2 + ((1 - w) * s2) ** 2), "correlation ignored"),
               (math.sqrt(var + 4 * w * (1 - w) * rho * s1 * s2), "covariance term doubled twice")],
        explanation="sigma_p^2 = w1^2 s1^2 + w2^2 s2^2 + 2 w1 w2 rho s1 s2. Diversification makes it less than the weighted average.")


# ------------------------------------------------------------------ Corporate Finance

def npv_project(rnd):
    cf0 = rnd.randrange(50000, 400000, 5000)
    flows = [round(cf0 * rnd.uniform(0.25, 0.5) / 1000) * 1000 for _ in range(4)]
    r = rnd.choice([8, 9, 10, 12])
    correct = _f(fm.npv(r, [-cf0] + flows))
    if abs(correct) < 3000:
        return None
    fl = ", ".join(f"${x:,}" for x in flows)
    return dict(
        stem=f"A project costs ${cf0:,} today and returns ${flows[0]:,}, ${flows[1]:,}, ${flows[2]:,} and "
             f"${flows[3]:,} at the end of years 1 to 4. The required return is {r}%. What is the project's NPV?",
        correct=correct, alt=sum(c / (1 + r / 100) ** t for t, c in enumerate([-cf0] + flows)),
        fmt="money", skill="Capital investment decisions",
        wrong=[(sum(flows) - cf0, "undiscounted sum"),
               (-cf0 + flows[0] + sum(c / (1 + r / 100) ** (t + 1) for t, c in enumerate(flows))
                - flows[0] / (1 + r / 100), "first inflow not discounted"),
               (sum(c / (1 + r / 100) ** (t + 1) for t, c in enumerate(flows)), "initial cost left out")],
        explanation="NPV = sum of discounted inflows minus the initial outlay. A positive NPV adds value.")


def wacc(rnd):
    we = rnd.choice([0.5, 0.6, 0.65, 0.7]); re = rnd.choice([10, 11, 12, 13]); rd = rnd.choice([4, 5, 6, 7]); t = rnd.choice([21, 25, 30])
    correct = we * re + (1 - we) * rd * (1 - t / 100)
    return dict(
        stem=f"A firm is financed {we:.0%} by equity costing {re}% and {1 - we:.0%} by debt with a pre-tax cost "
             f"of {rd}%. The tax rate is {t}%. What is the firm's weighted average cost of capital?",
        correct=correct, alt=re * we + rd * (1 - we) - rd * (1 - we) * t / 100, fmt="pct",
        skill="Capital structure",
        wrong=[(we * re + (1 - we) * rd, "no tax shield on debt"),
               ((1 - we) * re + we * rd * (1 - t / 100), "weights swapped"),
               (we * re * (1 - t / 100) + (1 - we) * rd, "tax shield applied to equity")],
        explanation="WACC = E/V x re + D/V x rd x (1 - t). Interest is tax deductible, equity returns are not.")


def cash_conversion_cycle(rnd):
    dio, dso, dpo = rnd.randint(30, 90), rnd.randint(25, 70), rnd.randint(20, 60)
    correct = dio + dso - dpo
    return dict(
        stem=f"A company holds inventory for {dio} days on average, collects receivables in {dso} days, "
             f"and pays suppliers after {dpo} days. What is its cash conversion cycle?",
        correct=correct, alt=(dso + dio) - dpo, fmt="days", skill="Working capital and liquidity",
        wrong=[(dio + dso + dpo, "payables added"), (dio - dso + dpo, "wrong signs"),
               (dso - dpo, "inventory days left out")],
        explanation="Cash conversion cycle = days inventory + days receivable - days payable.")


# ------------------------------------------------------------------ Financial Statement Analysis

def dupont_roe(rnd):
    ni, sales, assets, eq = rnd.randrange(20, 120, 5), rnd.randrange(400, 1500, 50), rnd.randrange(300, 900, 50), 0
    eq = assets * rnd.choice([0.4, 0.5, 0.6])
    correct = ni / sales * (sales / assets) * (assets / eq) * 100
    return dict(
        stem=f"A company reports net income of ${ni}m, sales of ${sales}m, total assets of ${assets}m and "
             f"shareholders' equity of ${eq:g}m. What is its return on equity?",
        correct=correct, alt=ni / eq * 100, fmt="pct", skill="Ratio and common-size techniques",
        wrong=[(ni / assets * 100, "return on assets"), (ni / sales * 100, "net margin"),
               (ni / (assets - eq) * 100, "debt used as the base")],
        explanation="ROE = net margin x asset turnover x financial leverage = net income / equity.")


def interest_coverage(rnd):
    ebit, intr, tax = rnd.randrange(100, 900, 10), rnd.randrange(20, 90, 5), rnd.choice([20, 25, 30])
    correct = ebit / intr
    return dict(
        stem=f"A firm has operating profit (EBIT) of ${ebit}m, interest expense of ${intr}m and a tax rate of "
             f"{tax}%. What is its interest coverage ratio?",
        correct=correct, alt=(ebit / 1.0) / intr, fmt="ratio", skill="Ratio and common-size techniques",
        wrong=[((ebit - intr) / intr, "EBT in the numerator"), (ebit * (1 - tax / 100) / intr, "after-tax EBIT"),
               (intr / ebit, "inverted")],
        explanation="Interest coverage = EBIT / interest expense. Tax is irrelevant to the ratio.")


def inventory_cogs(rnd):
    b_u, b_c = rnd.randint(100, 300), rnd.choice([10, 12, 14])
    p_u, p_c = rnd.randint(150, 400), b_c + rnd.choice([2, 3, 4])
    sold = rnd.randint(b_u + 20, b_u + p_u - 20)
    fifo = b_u * b_c + (sold - b_u) * p_c
    lifo = p_u * p_c + (sold - p_u) * b_c if sold > p_u else sold * p_c
    ask = pick(rnd, "FIFO", "LIFO")
    if lifo == fifo:
        return None
    correct = fifo if ask == "FIFO" else lifo
    other = lifo if ask == "FIFO" else fifo
    avg = sold * (b_u * b_c + p_u * p_c) / (b_u + p_u)
    return dict(
        stem=f"A retailer starts the year with {b_u} units at ${b_c} and buys {p_u} more at ${p_c}. It sells "
             f"{sold} units. Prices rise through the year. Under {ask}, what is cost of goods sold?",
        correct=correct, alt=(fifo if ask == "FIFO" else lifo), fmt="money", skill="Inventory accounting",
        wrong=[(other, "the other cost-flow method"), (avg, "weighted average cost"),
               (sold * b_c, "all units at the opening cost")],
        explanation="FIFO expenses the oldest costs first; LIFO expenses the newest costs first.")


def depreciation_ddb(rnd):
    cost, life, salv = rnd.randrange(40000, 200000, 5000), rnd.choice([5, 8, 10]), rnd.randrange(0, 8000, 1000)
    yr2_ddb = (cost - cost * 2 / life) * 2 / life
    sl = (cost - salv) / life
    return dict(
        stem=f"A machine costs ${cost:,}, has a {life}-year life and a salvage value of ${salv:,}. Using "
             f"double-declining-balance depreciation, what is the depreciation expense in year 2?",
        correct=yr2_ddb, alt=_f(fm.depreciation("db", cost, salv, life, 2)), fmt="money",
        skill="Long-term assets",
        wrong=[(sl, "straight-line"), (cost * 2 / life, "year 1 amount"),
               ((cost - salv) * 2 / life, "salvage deducted before applying the rate")],
        explanation="DDB uses twice the straight-line rate on opening book value and ignores salvage until the floor.")


# ------------------------------------------------------------------ Equities

def gordon_growth(rnd):
    d0, g, r = rnd.choice([1.2, 1.5, 2.0, 2.4, 3.0]), rnd.choice([2, 3, 4, 5]), rnd.choice([8, 9, 10, 11])
    d1 = d0 * (1 + g / 100)
    correct = d1 / ((r - g) / 100)
    return dict(
        stem=f"A company just paid an annual dividend of ${d0:.2f} a share. Dividends are expected to grow by "
             f"{g}% a year forever, and the required return is {r}%. What is the value of a share?",
        correct=correct, alt=d0 * (1 + g / 100) / (r / 100 - g / 100), fmt="money", skill="Discounted cash flow and growth models",
        wrong=[(d0 / ((r - g) / 100), "last dividend used"), (d1 / (r / 100), "growth ignored"),
               (d1 / ((r + g) / 100), "growth added to the rate")],
        explanation="Value = D1 / (r - g), where D1 is next year's dividend.")


def capm(rnd):
    rf, beta, mrp = rnd.choice([2, 3, 4]), rnd.choice([0.7, 0.9, 1.2, 1.4]), rnd.choice([5, 5.5, 6])
    correct = rf + beta * mrp
    return dict(
        stem=f"The risk-free rate is {rf}%, the expected market risk premium is {mrp:g}%, and a stock has a "
             f"beta of {beta}. What return does the capital asset pricing model require?",
        correct=correct, alt=rf + (rf + mrp - rf) * beta, fmt="pct", skill="CAPM and factor models for equity",
        wrong=[(beta * mrp, "risk-free rate left out"), (rf + mrp, "beta ignored"),
               (rf + beta * (mrp + rf), "market return used as the premium")],
        explanation="Required return = risk-free rate + beta x market risk premium.")


def pe_value(rnd):
    eps, pe = rnd.choice([1.8, 2.4, 3.1, 4.2, 5.5]), rnd.choice([12, 14, 16, 18, 20])
    return dict(
        stem=f"Comparable companies trade at an average price-to-earnings ratio of {pe}. A company earned "
             f"${eps:.2f} a share last year. What share price does the multiple imply?",
        correct=eps * pe, alt=pe * eps, fmt="money", skill="Relative valuation with multiples",
        wrong=[(eps / pe, "inverted"), (eps * pe * 0.5, "half the multiple"), (eps + pe, "added, not multiplied")],
        explanation="Implied price = P/E x earnings per share.")


# ------------------------------------------------------------------ Fixed Income

def bond_price_annual(rnd):
    c, y, n = rnd.choice([3, 4, 5, 6]), rnd.choice([3, 4.5, 6, 7]), rnd.randint(3, 10)
    if c == y:
        return None
    correct = _f(fm.bond_price_on_coupon_date(100, c, y, n, freq=1))
    return dict(
        stem=f"A {n}-year bond pays an annual coupon of {c}% on a face value of 100. The market yield is "
             f"{y:g}%. Immediately after a coupon payment, what is the bond's price?",
        correct=correct, alt=sum(c / (1 + y / 100) ** k for k in range(1, n + 1)) + 100 / (1 + y / 100) ** n,
        fmt="num2", skill="Bond prices and yields",
        wrong=[(100.0, "priced at par"), (c * n + 100, "undiscounted cash flows"),
               (sum(c / (1 + y / 100) ** k for k in range(1, n + 1)) + 100, "face value not discounted")],
        explanation="Price = PV of coupons + PV of face value at the market yield. A coupon below the yield means a discount.")


def modified_duration_change(rnd):
    md, dy = rnd.choice([4.2, 5.5, 6.8, 7.4, 9.1]), rnd.choice([0.25, 0.5, 0.75, 1.0])
    up = rnd.random() < 0.5
    correct = -md * dy if up else md * dy
    return dict(
        stem=f"A bond has a modified duration of {md}. If its yield {'rises' if up else 'falls'} by "
             f"{dy:g} percentage points, what is the approximate percentage change in price?",
        correct=correct, alt=(-1 if up else 1) * md * dy, fmt="pct_signed", skill="Duration measures",
        wrong=[(-correct, "wrong direction"), (correct / 100, "not converted to percent"),
               (correct * (1 + md / 100), "duration scaled twice")],
        explanation="Percentage price change is approximately -modified duration x change in yield; prices move opposite to yields.")


def forward_rate(rnd):
    s1, s2 = rnd.choice([2.0, 2.5, 3.0]), rnd.choice([3.2, 3.6, 4.0])
    correct = ((1 + s2 / 100) ** 2 / (1 + s1 / 100) - 1) * 100
    wrong = [(s2 - s1, "difference of spot rates"),
             (((1 + s2 / 100) ** 2 - (1 + s1 / 100)) * 100, "forgot to divide by one plus the one-year rate"),
             ((s1 + s2) / 2, "average of the spot rates")]
    if not well_spaced(correct, wrong, 0.15):
        return None
    return dict(
        stem=f"The one-year spot rate is {s1}% and the two-year spot rate is {s2}%, both annual. What is the "
             f"implied one-year forward rate one year from now?",
        correct=correct, alt=math.exp(2 * math.log(1 + s2 / 100) - math.log(1 + s1 / 100)) * 100 - 100,
        fmt="pct", skill="Spot, par and forward curves",
        wrong=wrong,
        explanation="(1 + s2)^2 = (1 + s1)(1 + f), so f = (1 + s2)^2 / (1 + s1) - 1.")


# ------------------------------------------------------------------ Derivatives

def forward_price(rnd):
    s, r, t = rnd.randrange(40, 160, 5), rnd.choice([2, 3, 4, 5]), rnd.choice([0.5, 1, 2])
    correct = s * (1 + r / 100) ** t
    wrong = [(s, "spot price"), (s * (1 + r / 100) ** (t + 1), "compounded one period too many"), (s / (1 + r / 100) ** t, "discounted, not compounded")]
    if not well_spaced(correct, wrong, 0.01 * s):
        return None
    return dict(
        stem=f"A stock pays no dividends and trades at ${s}. The risk-free rate is {r}% a year, compounded "
             f"annually. What is the no-arbitrage price of a forward contract on the stock expiring in {t:g} years?",
        correct=correct, alt=s * math.exp(t * math.log(1 + r / 100)), fmt="money", skill="Forward pricing and valuation",
        wrong=wrong,
        explanation="Forward price = spot x (1 + r)^T when there are no benefits or costs of holding the asset.")


def call_payoff_profit(rnd):
    x, st, prem = rnd.randrange(40, 100, 5), 0, rnd.choice([2, 3, 4, 5])
    st = x + rnd.choice([-8, 6, 9, 12, 15])
    payoff = max(st - x, 0)
    correct = payoff - prem
    return dict(
        stem=f"An investor buys a call option on a share with a strike of ${x} for a premium of ${prem}. "
             f"At expiry the share trades at ${st}. What is the investor's profit per share?",
        correct=correct, alt=max(st - x, 0) - prem, fmt="money_signed", skill="Option pricing and valuation",
        wrong=[(payoff, "premium ignored"), (x - st - prem, "put profit instead of call profit"),
               (payoff + prem, "premium added")],
        explanation="Call profit = max(S - X, 0) - premium. The most the buyer can lose is the premium.")


def put_call_parity(rnd):
    s, x, r, c = rnd.randrange(40, 100, 5), 0, rnd.choice([3, 4, 5]), rnd.choice([3.5, 4.2, 5.0, 6.1])
    x = s + rnd.choice([-5, 0, 5])
    correct = c + x / (1 + r / 100) - s
    if correct < 0.5 or c >= s or c < max(s - x / (1 + r / 100), 0) + 0.2:
        return None  # data must respect no-arbitrage bounds
    return dict(
        stem=f"A share trades at ${s}. A one-year European call with a strike of ${x} costs ${c:.2f}. The "
             f"risk-free rate is {r}% a year. According to put-call parity, what should a one-year European put "
             f"with the same strike cost?",
        correct=correct, alt=c - s + x * (1 + r / 100) ** -1, fmt="money", skill="Put-call parity and replication",
        wrong=[(c + x - s, "strike not discounted"), (c + s - x / (1 + r / 100), "signs reversed"),
               (s - c - x / (1 + r / 100), "call and strike confused")],
        explanation="c + X/(1 + r)^T = p + S, so p = c + X/(1 + r)^T - S.")


# ------------------------------------------------------------------ Economics, Alternatives, Portfolio

def cross_rate(rnd):
    eur, gbp = rnd.choice([1.08, 1.12, 1.25, 1.31]), rnd.choice([1.22, 1.27, 1.32, 1.36])
    return dict(
        stem=f"The EUR/USD quote is {eur} (USD per EUR) and the GBP/USD quote is {gbp} (USD per GBP). "
             f"What is the implied EUR/GBP cross rate (GBP per EUR)?",
        correct=eur / gbp, alt=1 / (gbp / eur), fmt="rate4", skill="Exchange rate calculations",
        wrong=[(eur * gbp, "multiplied instead of divided"), (gbp / eur, "inverted (EUR per GBP)"),
               (eur - gbp + 1, "differenced")],
        explanation="GBP per EUR = (USD per EUR) / (USD per GBP).")


def hedge_fund_fees(rnd):
    g, mgmt, perf = rnd.choice([12, 15, 18, 20]), 2, 20
    hurdle = rnd.choice([0, 0, 4])
    gross_end = 100 * (1 + g / 100)
    mfee = gross_end * mgmt / 100
    base = max(gross_end - mfee - 100 * (1 + hurdle / 100), 0)
    pfee = base * perf / 100
    correct = (gross_end - mfee - pfee) / 100 * 100 - 100
    h = "" if hurdle == 0 else f" and a {hurdle}% hurdle rate (incentive fee only on returns above the hurdle)"
    return dict(
        stem=f"A hedge fund charges a 2% management fee on year-end assets and a 20% incentive fee on profits "
             f"after the management fee{h}. It earns a gross return of {g}% on 100 invested. What is the "
             f"investor's net return?",
        correct=correct, alt=((gross_end - mfee - pfee) - 100), fmt="pct", skill="Alternatives: performance and returns",
        wrong=[(g - mgmt - perf, "fees subtracted as percentage points"),
               (g - mgmt - g * perf / 100, "incentive fee on gross return"),
               (g - mgmt, "incentive fee ignored")],
        explanation="Take the management fee from year-end assets, then charge the incentive fee on the profit above the hurdle.")


def sharpe_ratio(rnd):
    rp, rf, sd = rnd.choice([9, 10, 12, 14]), rnd.choice([2, 3, 4]), rnd.choice([8, 10, 12, 15, 18])
    correct = (rp - rf) / sd
    return dict(
        stem=f"A portfolio returned {rp}% with a standard deviation of {sd}%. The risk-free rate was {rf}%. "
             f"What is its Sharpe ratio?",
        correct=correct, alt=(rp / sd) - (rf / sd), fmt="ratio", skill="Portfolio risk and return, part 1",
        wrong=[(rp / sd, "risk-free rate ignored"), ((rp - rf) / rp, "return used as the denominator"),
               ((rp - rf) / (sd - rf), "risk-free subtracted from risk")],
        explanation="Sharpe ratio = (portfolio return - risk-free rate) / standard deviation of portfolio returns.")


FAMILIES = [fv_lump, pv_lump, loan_payment, ordinary_annuity_pv, effective_annual_rate,
            holding_period_return, geometric_mean, sample_sd, portfolio_return, portfolio_sd,
            npv_project, wacc, cash_conversion_cycle, dupont_roe, interest_coverage, inventory_cogs,
            depreciation_ddb, gordon_growth, capm, pe_value, bond_price_annual,
            modified_duration_change, forward_rate, forward_price, call_payoff_profit,
            put_call_parity, cross_rate, hedge_fund_fees, sharpe_ratio]

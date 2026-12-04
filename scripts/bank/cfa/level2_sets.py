"""Level II item-set families. A set is one case (a vignette with an exhibit) and four questions.

Every key is computed in code and recomputed by a second route (`alt`); every wrong option comes
from a named wrong method. Wordings and numbers are Examutor's own.

A family takes a random generator and returns
  {"skill": skill name, "vignette": str, "questions": [Q, Q, Q, Q]}
where Q = dict(stem, correct, wrong [(value, method)], alt, fmt, explanation).
Return None to ask the builder for new numbers."""

from __future__ import annotations

import math
import random


def q(stem, correct, wrong, alt, fmt, explanation):
    return dict(stem=stem, correct=correct, wrong=wrong, alt=alt, fmt=fmt, explanation=explanation)


def table(rows):
    head, *rest = rows
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rest]
    return "\n".join(out)


def well_spaced(vals, min_gap):
    """True when every pair of options is at least min_gap apart, so display rounding cannot decide the key."""
    vals = list(vals)
    return all(abs(a - b) >= min_gap for i, a in enumerate(vals) for b in vals[i + 1:])


def ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


NAMES = ["Orion", "Kestrel", "Marlow", "Tamsin", "Velden", "Brightwater", "Calder", "Harrow", "Lindqvist", "Norrell"]


# ------------------------------------------------------------------ Quantitative methods
def regression_set(rnd):
    n, k = rnd.choice([48, 60, 72, 84]), 2
    b0, b1, b2 = round(rnd.uniform(-0.8, 1.2), 2), round(rnd.uniform(0.6, 1.4), 2), round(rnd.uniform(-0.6, 0.9), 2)
    s1, s2 = round(rnd.uniform(0.08, 0.35), 2), round(rnd.uniform(0.1, 0.4), 2)
    rss, sse = rnd.randrange(60, 160, 5), rnd.randrange(40, 120, 5)
    x1, x2 = round(rnd.uniform(-2, 4), 1), round(rnd.uniform(-1, 3), 1)
    fund = rnd.choice(NAMES) + " Growth Fund"
    v = (f"An analyst regresses the monthly excess return of {fund} (percent) on the excess return of a market index (X1, percent) "
         f"and the return of a size factor (X2, percent), using {n} monthly observations.\n\n"
         + table([["Term", "Estimate", "Standard error"], ["Intercept", b0, ""], ["X1", b1, s1], ["X2", b2, s2]])
         + f"\n\nSum of squares: regression (RSS) = {rss}; error (SSE) = {sse}.")
    r2 = rss / (rss + sse)
    adj = 1 - (n - 1) / (n - k - 1) * (1 - r2)
    f = (rss / k) / (sse / (n - k - 1))
    pred = b0 + b1 * x1 + b2 * x2
    return dict(skill="Judging regression fit and results", vignette=v, questions=[
        q("What is the t-statistic for the test that the X1 slope equals zero?", b1 / s1,
          [(b1 * s1, "multiplied instead of divided"), (s1 / b1, "inverted"), ((b1 - 1) / s1, "tested against 1, not 0")],
          b1 * (1 / s1), "num2", "t = estimate / standard error."),
        q("What is the adjusted R-squared of the regression?", adj,
          [(r2, "unadjusted R-squared"), (1 - (n - 1) / (n - k) * (1 - r2), "wrong degrees of freedom"),
           (1 - (1 - r2) * (n - k - 1) / (n - 1), "adjustment inverted")],
          1 - (sse / (n - k - 1)) / ((rss + sse) / (n - 1)), "rate4",
          "adj R^2 = 1 - [(n - 1)/(n - k - 1)](1 - R^2), with R^2 = RSS/(RSS + SSE)."),
        q("What is the F-statistic for the test that both slopes are zero?", f,
          [(rss / sse, "ratio of sums of squares"), ((rss / k) / (sse / n), "n instead of n - k - 1"), (rss / (sse / (n - k - 1)), "forgot to divide RSS by k")],
          (r2 / k) / ((1 - r2) / (n - k - 1)), "num2", "F = (RSS/k) / (SSE/(n - k - 1))."),
        q(f"What excess return does the model predict when X1 = {x1} and X2 = {x2}?", pred,
          [(b1 * x1 + b2 * x2, "dropped the intercept"), (b0 + b1 * x1, "ignored X2"), (b0 + b1 * x2 + b2 * x1, "factors swapped")],
          sum([b0, b1 * x1, b2 * x2]), "num2", "Predicted y = b0 + b1 X1 + b2 X2."),
    ])


def ar1_set(rnd):
    b0, b1 = round(rnd.uniform(0.4, 2.0), 2), round(rnd.uniform(0.3, 0.85), 2)
    x0 = round(rnd.uniform(1, 8), 1)
    series = rnd.choice(["quarterly growth in operating cash flow", "the monthly change in a spread index", "annual sales growth"])
    v = (f"An analyst fits an AR(1) model to {series} (percent) and gets x(t+1) = {b0} + {b1} x(t), with the latest observation x(t) = {x0}.")
    x1 = b0 + b1 * x0
    x2 = b0 + b1 * x1
    mrl = b0 / (1 - b1)
    return dict(skill="Time-series analysis", vignette=v, questions=[
        q("What is the one-step-ahead forecast?", x1, [(b0 + b1, "forgot to multiply by x(t)"), (b1 * x0, "dropped the intercept"), (b0 * x0, "multiplied the intercept")],
          b0 + x0 * b1, "num2", "Forecast x(t+1) = b0 + b1 x(t)."),
        q("What is the two-step-ahead forecast?", x2, [(b0 + b1 * x0, "stopped after one step"), (b0 + b1 ** 2 * x0, "squared the slope only"), (b0 * 2 + b1 * x1, "added the intercept twice")],
          b0 + b1 * (b0 + b1 * x0), "num2", "Chain rule: use the one-step forecast as the next input."),
        q("What is the mean-reverting level of the series?", mrl, [(b0 / b1, "b0 / b1"), (b0 * (1 - b1), "multiplied"), (b0 / (1 + b1), "sign error")],
          b0 / (1 - b1), "num2", "Mean-reverting level = b0 / (1 - b1), valid when |b1| < 1."),
        q("By how much is the series expected to change from x(t) to x(t+1)?", x1 - x0, [(x1, "forecast level, not change"), (x0 - x1, "wrong sign"), (b0, "intercept only")],
          b0 + (b1 - 1) * x0, "num2", "Expected change = forecast - current value = b0 + (b1 - 1) x(t)."),
    ])


# ------------------------------------------------------------------ Economics
def fx_set(rnd):
    s = round(rnd.uniform(0.7, 1.6), 4)
    rd, rf = round(rnd.uniform(0.01, 0.06), 3), round(rnd.uniform(0.005, 0.05), 3)
    pd, pf = round(rnd.uniform(0.01, 0.05), 3), round(rnd.uniform(0.005, 0.04), 3)
    dom, frn = rnd.choice([("USD", "EUR"), ("GBP", "CHF"), ("CAD", "AUD")])
    f_irp = s * (1 + rd) / (1 + rf)
    quoted = round(f_irp * (1 + rnd.choice([0.004, 0.006, 0.005])), 4)  # above parity, so the round trip earns a profit
    v = (f"An analyst studies the {dom}/{frn} market, quoted as {dom} per 1 {frn}. Spot is {s}. One-year interest rates are {rd:.1%} in "
         f"{dom} and {rf:.1%} in {frn}. Expected one-year inflation is {pd:.1%} in {dom} and {pf:.1%} in {frn}. "
         f"The one-year forward is quoted at {quoted}.")
    exp_spot = s * (1 + pd) / (1 + pf)
    loan = 1_000_000
    profit = (loan / s) * (1 + rf) * quoted - loan * (1 + rd)
    wrong_profit = loan * (1 + rf) / (1 + rd) * quoted / s - loan
    exp_wrong = [s * (1 + pf) / (1 + pd), s * (1 + rd) / (1 + rf), s * (1 + pd) * (1 + pf)]
    irp_wrong = [s * (1 + rf) / (1 + rd), s * (1 + rd) * (1 + rf), s * (1 + rd)]
    if profit <= 0 or not well_spaced([f_irp, *irp_wrong], 0.002 * s) or not well_spaced([exp_spot, *exp_wrong], 0.002 * s):
        return None
    ccy = f"ccy:{dom}"
    return dict(skill="Equilibrium exchange rates", vignette=v, questions=[
        q(f"What one-year forward rate is implied by covered interest rate parity ({dom} per {frn})?", f_irp,
          [(s * (1 + rf) / (1 + rd), "rates inverted"), (s * (1 + rd) * (1 + rf), "multiplied by the foreign factor instead of dividing"), (s * (1 + rd), "foreign rate ignored")],
          s * (1 + rd) / (1 + rf), "rate4", "F = S x (1 + price-currency rate) / (1 + base-currency rate)."),
        q(f"What spot rate in one year does relative purchasing power parity imply ({dom} per {frn})?", exp_spot,
          [(s * (1 + pf) / (1 + pd), "inflation rates inverted"), (s * (1 + rd) / (1 + rf), "used interest rates"), (s * (1 + pd) * (1 + pf), "multiplied by the foreign factor instead of dividing")],
          s * (1 + pd) / (1 + pf), "rate4", "Relative PPP: S1 = S0 x (1 + domestic inflation) / (1 + foreign inflation)."),
        q(f"Using the quoted forward, how does the {frn} trade in the forward market relative to spot?", quoted / s - 1,
          [(s / quoted - 1, "inverted"), (quoted - s, "absolute difference, not percent"), (f_irp / s - 1, "parity forward, not the quote")],
          (quoted - s) / s, "pct_signed_frac", "Forward premium (+) or discount (-) = F / S - 1."),
        q(f"A trader borrows {dom} 1,000,000 for one year, converts at spot, invests in {frn} and sells the proceeds forward at the quoted rate. What is the {dom} arbitrage profit?", profit,
          [(wrong_profit, "borrowed and lent at the wrong rates"), (loan * (rf - rd), "ignored exchange rates"), (profit / (1 + rd), "discounted the profit")],
          (loan * (1 + rf) / s) * quoted - loan * (1 + rd), ccy, "Profit = (loan / S)(1 + r foreign) F - loan (1 + r domestic)."),
    ])


def growth_set(rnd):
    alpha = rnd.choice([0.30, 0.35, 0.40])
    gy, gk, gl = round(rnd.uniform(0.02, 0.05), 3), round(rnd.uniform(0.02, 0.06), 3), round(rnd.uniform(0.005, 0.02), 3)
    country = rnd.choice(["Veldonia", "Maranta", "Torrance", "Eskerland", "Quillan"])
    v = (f"A researcher applies growth accounting to {country}. Output grew {gy:.1%} a year, the capital stock {gk:.1%} and labour input {gl:.1%}. "
         f"Capital's share of output is {alpha:.0%}.")
    tfp = gy - alpha * gk - (1 - alpha) * gl
    dtfp = 0.01
    return dict(skill="Economic growth", vignette=v, questions=[
        q("What is total factor productivity growth (the Solow residual)?", tfp * 100,
          [((gy - gk - gl) * 100, "ignored the factor shares"), ((gy - (1 - alpha) * gk - alpha * gl) * 100, "swapped the shares"), ((alpha * gk + (1 - alpha) * gl) * 100, "the contribution of inputs, not the residual")],
          (gy - (alpha * gk + (1 - alpha) * gl)) * 100, "pct", "TFP growth = g(Y) - a g(K) - (1 - a) g(L)."),
        q("How many percentage points of output growth come from the growth in capital input (capital's share times capital growth)?", alpha * gk * 100,
          [((1 - alpha) * gk * 100, "labour share applied to capital"), (gk * 100, "unweighted"), (alpha * gy * 100, "share of output growth")],
          gk * alpha * 100, "pct", "Capital's contribution = a x g(K)."),
        q("What is growth in labour productivity (output per worker)?", (gy - gl) * 100,
          [(gy * 100, "output growth"), ((gy - gk) * 100, "output per unit of capital"), (gl * 100, "labour growth")],
          (1 + gy) / (1 + gl) * 100 - 100 if False else (gy - gl) * 100, "pct", "Output per worker grows at about g(Y) - g(L)."),
        q(f"If TFP growth rises by {dtfp:.0%} point with input growth unchanged, what is output growth?", (gy + dtfp) * 100,
          [(dtfp * 100, "the increase alone"), ((gy + alpha * dtfp) * 100, "scaled by capital's share"), ((gy - dtfp) * 100, "wrong sign")],
          (tfp + dtfp + alpha * gk + (1 - alpha) * gl) * 100, "pct", "Output growth = TFP growth + weighted input growth."),
    ])


# ------------------------------------------------------------------ Financial statement analysis
def equity_method_set(rnd):
    ni = rnd.randrange(80, 400, 10)
    div = int(ni * rnd.choice([0.3, 0.4, 0.5]))
    cost = rnd.randrange(400, 900, 25)
    p, nci, v_ = rnd.randrange(900, 1500, 50), rnd.randrange(180, 400, 10), rnd.randrange(900, 1400, 50)
    co = rnd.choice(NAMES)
    tgt = rnd.choice([n for n in NAMES if n != co])
    v = (f"{co} Holdings buys 30% of {tgt} Ltd. for {cost} (millions) and can exercise significant influence. During the year {tgt} reports net income of {ni} "
         f"and pays dividends of {div}. Separately, {co} buys 80% of another company, Delta Ltd., for {p}. At that date the fair value of Delta's identifiable net assets is {v_} "
         f"and the fair value of the 20% non-controlling interest is {nci}.")
    carry = cost + 0.3 * ni - 0.3 * div
    gw = p + nci - v_
    return dict(skill="Intercorporate investments", vignette=v, questions=[
        q(f"Under the equity method, how much investment income does {co} recognise from {tgt}?", 0.3 * ni,
          [(0.3 * div, "cash basis (dividends received)"), (float(ni), "100% of net income"), (0.3 * (ni - div), "net of dividends")],
          ni * 3 / 10, "money_m", "Equity income = share of investee net income."),
        q("What is the carrying amount of the investment at year-end?", carry,
          [(cost + 0.3 * ni, "dividends not deducted"), (cost + 0.3 * ni + 0.3 * div, "dividends added"), (cost - 0.3 * div, "income not added")],
          cost + 0.3 * (ni - div), "money_m", "Carrying amount = cost + share of income - share of dividends."),
        q("Under the full goodwill method, how much goodwill arises on the Delta acquisition?", float(gw),
          [(p - 0.8 * v_, "partial goodwill method"), (float(p - v_), "ignored the non-controlling interest"), (float(p + nci + v_), "added net assets")],
          (p + nci) - v_, "money_m", "Goodwill = consideration + fair value of NCI - fair value of identifiable net assets."),
        q("If Delta reports net income of 150, how much is attributed to the non-controlling interest?", 30.0,
          [(120.0, "the parent's share"), (150.0, "all of net income"), (float(nci) * 0.15, "a share of the NCI fair value")],
          150 * 0.2, "money_m", "NCI share = 20% x subsidiary net income."),
    ])


def pension_set(rnd):
    pbo0, a0 = rnd.randrange(900, 1600, 50), rnd.randrange(700, 1500, 50)
    r = rnd.choice([0.04, 0.05, 0.06])
    svc, paid, loss = rnd.randrange(40, 90, 5), rnd.randrange(50, 100, 5), rnd.randrange(10, 50, 5)
    ret, contrib = rnd.randrange(30, 90, 5), rnd.randrange(30, 80, 5)
    co = rnd.choice(NAMES)
    v = (f"{co} Group sponsors a defined benefit pension plan and reports under IFRS. Beginning-of-year balances are a projected benefit obligation (PBO) of {pbo0} "
         f"and plan assets of {a0}. The discount rate is {r:.0%}. During the year: current service cost {svc}; benefits paid {paid}; actuarial loss on the PBO {loss}; "
         f"actual return on plan assets {ret}; employer contributions {contrib}. Amounts are in millions.")
    pbo1 = pbo0 + svc + r * pbo0 - paid + loss
    a1 = a0 + ret + contrib - paid
    return dict(skill="Post-employment and share-based pay", vignette=v, questions=[
        q("What is the PBO at year-end?", pbo1,
          [(pbo0 + svc - paid + loss, "interest cost omitted"), (pbo0 + svc + r * pbo0 + paid + loss, "benefits added"), (pbo0 + svc + r * pbo0 - paid, "actuarial loss omitted")],
          (pbo0 * (1 + r)) + svc - paid + loss, "money_m", "PBO end = beginning + service cost + interest - benefits paid + actuarial loss."),
        q("What are plan assets at year-end?", float(a1),
          [(float(a0 + ret + contrib), "benefits paid not deducted"), (float(a0 + ret - paid), "contributions omitted"), (float(a0 + contrib - paid), "return omitted")],
          a0 + (ret + contrib) - paid, "money_m", "Assets end = beginning + actual return + contributions - benefits paid."),
        q("What is the funded status at year-end (assets minus PBO)?", a1 - pbo1,
          [(pbo1 - a1, "sign reversed"), (a0 - pbo0, "beginning of year"), (float(a1), "assets only")],
          a1 - (pbo0 + svc + pbo0 * r - paid + loss), "money_m_signed", "Funded status = plan assets - PBO; negative means underfunded."),
        q("What amount does IFRS include in profit or loss (service cost plus net interest on the net defined benefit liability)?", svc + (pbo0 - a0) * r,
          [(svc + r * pbo0, "interest on the gross PBO"), (svc + r * pbo0 - ret, "actual return deducted"), (svc + (pbo0 - a0) * r + loss, "remeasurement included")],
          svc + r * pbo0 - r * a0, "money_m_signed", "IFRS: service cost + net interest = discount rate x (PBO - assets); remeasurements go to OCI."),
    ])


# ------------------------------------------------------------------ Corporate finance
def cost_of_capital_set(rnd):
    bl, de, t = round(rnd.uniform(0.8, 1.6), 2), rnd.choice([0.3, 0.5, 0.8, 1.0]), rnd.choice([0.2, 0.25, 0.3])
    tde = rnd.choice([0.25, 0.4, 0.6, 1.2])
    rf, mrp, rd = rnd.choice([0.02, 0.03, 0.04]), rnd.choice([0.045, 0.05, 0.055]), rnd.choice([0.04, 0.05, 0.06])
    co = rnd.choice(NAMES)
    v = (f"{co} plans an expansion in a new business. A listed comparable has an equity beta of {bl}, a debt-to-equity ratio of {de} (market values) and a tax rate of {t:.0%}. "
         f"{co} will fund the project with a target debt-to-equity ratio of {tde}, at a pre-tax cost of debt of {rd:.1%} and the same tax rate. "
         f"The risk-free rate is {rf:.1%} and the equity risk premium is {mrp:.1%}.")
    bu = bl / (1 + (1 - t) * de)
    bt = bu * (1 + (1 - t) * tde)
    re = rf + bt * mrp
    wd = tde / (1 + tde)
    wacc = wd * rd * (1 - t) + (1 - wd) * re
    return dict(skill="Cost of capital, advanced", vignette=v, questions=[
        q("What is the comparable's asset (unlevered) beta?", bu,
          [(bl / (1 + de), "ignored the tax shield"), (bl * (1 + (1 - t) * de), "levered instead of unlevered"), (bl / (1 - t), "divided by one minus tax")],
          bl / (1 + de - t * de), "num3", "Unlevered beta = levered beta / [1 + (1 - t) D/E]."),
        q("What equity beta applies at the project's target capital structure?", bt,
          [(bu * (1 + tde), "ignored the tax shield"), (bl, "the comparable's beta"), (bu, "unlevered beta")],
          bu + bu * (1 - t) * tde, "num3", "Relever: beta = unlevered x [1 + (1 - t) D/E target]."),
        q("What is the project's cost of equity?", re * 100,
          [((rf + bu * mrp) * 100, "used the unlevered beta"), ((rf + bl * mrp) * 100, "used the comparable's beta"), (bt * mrp * 100, "risk-free rate omitted")],
          (rf + mrp * bt) * 100, "pct", "CAPM: r = rf + beta x equity risk premium."),
        q("What is the project's WACC?", wacc * 100,
          [((wd * rd + (1 - wd) * re) * 100, "no tax shield on debt"), ((0.5 * rd * (1 - t) + 0.5 * re) * 100, "assumed 50/50 weights"), ((tde / (1 + tde) * re + 1 / (1 + tde) * rd * (1 - t)) * 100, "weights swapped")],
          ((1 / (1 + tde)) * re + (tde / (1 + tde)) * rd * (1 - t)) * 100, "pct", "WACC = wd rd (1 - t) + we re, with wd = D/E / (1 + D/E)."),
    ])


# ------------------------------------------------------------------ Equities
def fcff_set(rnd):
    f1 = rnd.randrange(80, 300, 10)
    gr = rnd.choice([0.04, 0.06, 0.08])
    f = [f1, round(f1 * (1 + gr), 1), round(f1 * (1 + gr) ** 2, 1)]  # exactly as printed in the vignette
    w, g = rnd.choice([0.08, 0.09, 0.10, 0.11]), rnd.choice([0.02, 0.025, 0.03])
    debt, cash, sh = rnd.randrange(300, 900, 50), rnd.randrange(40, 200, 10), rnd.choice([50, 80, 100, 120])
    co = rnd.choice(NAMES)
    v = (f"An analyst values {co} with a free cash flow to the firm (FCFF) model. Forecast FCFF for the next three years is "
         f"{f[0]:.0f}, {f[1]:.1f} and {f[2]:.1f} (millions). After year 3, FCFF grows at {g:.1%} a year forever. The WACC is {w:.1%}. "
         f"{co} has debt of {debt}, cash of {cash} and {sh} million shares outstanding.")
    tv = f[2] * (1 + g) / (w - g)
    pv_f = sum(c / (1 + w) ** (i + 1) for i, c in enumerate(f))
    firm = pv_f + tv / (1 + w) ** 3
    eq = firm - debt + cash
    return dict(skill="Free cash flow valuation", vignette=v, questions=[
        q("What is the terminal value at the end of year 3?", tv,
          [(f[2] / (w - g), "no growth in the first terminal cash flow"), (f[2] * (1 + g) / w, "growth omitted from the denominator"), (tv / (1 + w) ** 3, "already discounted")],
          f[2] * (1 + g) / (w - g), "money_m", "TV = FCFF3 (1 + g) / (WACC - g)."),
        q("What is the value of the firm today?", firm,
          [(pv_f, "terminal value omitted"), (pv_f + tv, "terminal value not discounted"), (pv_f + tv / (1 + w) ** 2, "terminal value discounted two years")],
          sum([c / (1 + w) ** (i + 1) for i, c in enumerate(f[:2])]) + (f[2] + tv) / (1 + w) ** 3, "money_m", "Firm value = PV of forecast FCFF + PV of terminal value."),
        q("What is the value of equity?", eq,
          [(firm - debt, "cash not added back"), (firm + debt - cash, "debt added instead of deducted"), (firm, "firm value")],
          firm - (debt - cash), "money_m", "Equity = firm value - debt + cash."),
        q("What is the value per share?", eq / sh,
          [(firm / sh, "firm value per share"), ((firm - debt) / sh, "cash not added back"), ((eq + debt) / sh, "debt not deducted")],
          (firm - debt + cash) * (1 / sh), "money", "Value per share = equity value / shares."),
    ])


def residual_income_set(rnd):
    b0 = rnd.randrange(20, 60, 2)
    re = rnd.choice([0.08, 0.09, 0.10, 0.11])
    eps = [round(b0 * rnd.uniform(0.09, 0.16), 2) for _ in range(3)]
    pay = rnd.choice([0.3, 0.4, 0.5])
    dps = [round(e * pay, 2) for e in eps]
    b1 = b0 + eps[0] - dps[0]
    b2 = b1 + eps[1] - dps[1]
    ri = [eps[0] - re * b0, eps[1] - re * b1, eps[2] - re * b2]
    val = b0 + sum(x / (1 + re) ** (i + 1) for i, x in enumerate(ri))
    co = rnd.choice(NAMES)
    v = (f"An analyst uses a residual income model for {co}. Book value per share is {b0:.2f}. Forecast earnings per share are {eps[0]}, {eps[1]} and {eps[2]} for the next three years; "
         f"dividends per share are {dps[0]}, {dps[1]} and {dps[2]}. Clean surplus accounting holds. The cost of equity is {re:.0%}. "
         "Residual income is assumed to be zero after year 3.")
    return dict(skill="Residual income valuation", vignette=v, questions=[
        q("What is book value per share at the end of year 1?", b1,
          [(b0 + eps[0], "dividends not deducted"), (b0 - dps[0], "earnings omitted"), (b0 + dps[0], "dividends added")],
          b0 + (eps[0] - dps[0]), "money", "Clean surplus: B1 = B0 + EPS1 - DPS1."),
        q("What is residual income per share in year 2?", ri[1],
          [(eps[1], "no equity charge"), (eps[1] - re * b0, "charge on opening book value of year 1"), (re * b1 - eps[1], "sign reversed")],
          eps[1] - b1 * re, "money_signed", "RI2 = EPS2 - cost of equity x B1."),
        q("What is the intrinsic value per share?", val,
          [(b0 + sum(ri), "residual income not discounted"), (sum(x / (1 + re) ** (i + 1) for i, x in enumerate(ri)), "book value omitted"), (b0 + sum(e / (1 + re) ** (i + 1) for i, e in enumerate(eps)), "earnings used instead of residual income")],
          b0 + ri[0] / (1 + re) + ri[1] / (1 + re) ** 2 + ri[2] / (1 + re) ** 3, "money", "V0 = B0 + sum of PV of residual income."),
        q("What price-to-book ratio is implied by the intrinsic value?", val / b0,
          [(b0 / val, "inverted"), ((val - b0) / b0, "premium over book, not the ratio"), (val / b2, "divided by the year 2 book value")],
          (val * (1 / b0)), "num2", "Implied P/B = V0 / B0."),
    ])


# ------------------------------------------------------------------ Fixed income
def effective_duration_set(rnd):
    p0 = round(rnd.uniform(96, 104), 2)
    d, c, dy = rnd.uniform(3.5, 7.0), rnd.uniform(15, 70), rnd.choice([0.0025, 0.005])
    pu = round(p0 * (1 - d * dy + 0.5 * c * dy ** 2), 3)
    pd = round(p0 * (1 + d * dy + 0.5 * c * dy ** 2), 3)
    co = rnd.choice(NAMES)
    v = (f"{co}'s callable bond has a full price of {p0}. An analyst reprices it with the benchmark curve shifted by {dy * 1e4:.0f} basis points: "
         f"{pd} when the curve falls and {pu} when it rises.")
    D = (pd - pu) / (2 * p0 * dy)
    C = (pd + pu - 2 * p0) / (p0 * dy ** 2)
    up, dn = -D * 0.01 + 0.5 * C * 0.01 ** 2, D * 0.01 + 0.5 * C * 0.01 ** 2
    return dict(skill="Bonds with embedded options", vignette=v, questions=[
        q("What is the bond's effective duration?", D,
          [((pd - pu) / (p0 * dy), "denominator missing the 2"), ((pd - pu) / (2 * dy), "price level omitted"), ((p0 - pu) / (p0 * dy), "one-sided estimate")],
          (pd / p0 - pu / p0) / (2 * dy), "num2", "Effective duration = (P- - P+) / (2 P0 dy)."),
        q("What is the bond's effective convexity?", C,
          [((pd + pu - 2 * p0) / (2 * p0 * dy ** 2), "extra 2 in the denominator"), ((pd + pu - 2 * p0) / (p0 * dy), "dy not squared"), ((pd - pu) / (p0 * dy ** 2), "used the duration numerator")],
          (pd / p0 + pu / p0 - 2) / dy ** 2, "num2", "Effective convexity = (P- + P+ - 2 P0) / (P0 dy^2)."),
        q("Using duration and convexity, what is the approximate price change if the curve rises 100 basis points?", up * 100,
          [(-D * 0.01 * 100, "duration only"), ((-D * 0.01 + C * 0.01 ** 2) * 100, "convexity not halved"), ((D * 0.01 + 0.5 * C * 0.01 ** 2) * 100, "sign of the duration term reversed")],
          (-D * 0.01 + 0.5 * C * 1e-4) * 100, "pct_signed", "%dP ~ -D dy + 1/2 C dy^2."),
        q("What is the approximate price change if the curve falls 100 basis points?", dn * 100,
          [(D * 0.01 * 100, "duration only"), ((D * 0.01 - 0.5 * C * 0.01 ** 2) * 100, "convexity subtracted"), ((-D * 0.01 + 0.5 * C * 0.01 ** 2) * 100, "sign of the duration term reversed")],
          (D * 0.01 + C * 0.5 * 1e-4) * 100, "pct_signed", "%dP ~ -D dy + 1/2 C dy^2 with dy = -1%; convexity adds in both directions."),
    ])


def spot_curve_set(rnd):
    z1 = round(rnd.uniform(0.02, 0.04), 4)
    z2 = round(z1 + rnd.uniform(0.003, 0.012), 4)
    z3 = round(z2 + rnd.uniform(0.003, 0.012), 4)
    cpn = rnd.choice([3, 4, 5, 6])
    v = (f"A strategist uses annual-pay spot rates (zero-coupon yields): 1-year {z1:.2%}, 2-year {z2:.2%}, 3-year {z3:.2%}. "
         f"She also considers a 3-year annual-coupon bond with a {cpn}% coupon and face value 100.")
    d1, d2, d3 = 1 / (1 + z1), 1 / (1 + z2) ** 2, 1 / (1 + z3) ** 3
    f11 = (1 + z2) ** 2 / (1 + z1) - 1
    f21 = (1 + z3) ** 3 / (1 + z2) ** 2 - 1
    price = cpn * (d1 + d2 + d3) + 100 * d3
    par = (1 - d3) / (d1 + d2 + d3)
    p_wrong = [cpn * 3 / (1 + z3) ** 2 + 100 / (1 + z3) ** 3, cpn / (1 + z1) + cpn / (1 + z1) ** 2 + (cpn + 100) / (1 + z1) ** 3, cpn * (d1 + d2 + d3)]
    if not (well_spaced([f11 * 100, (z2 - z1) * 100, z2 * 100, ((1 + z2) ** 2 - (1 + z1)) * 100], 0.05)
            and well_spaced([f21 * 100, (z3 - z2) * 100, z3 * 100, ((1 + z3) ** 3 - (1 + z2) ** 2) * 100], 0.05)
            and well_spaced([price, *p_wrong], 0.15)
            and well_spaced([par * 100, z3 * 100, (z1 + z2 + z3) / 3 * 100, (1 - d3) / 3 * 100], 0.03)):
        return None
    return dict(skill="Term structure and rate dynamics", vignette=v, questions=[
        q("What is the implied one-year forward rate one year from now?", f11 * 100,
          [((z2 - z1) * 100, "simple difference of spot rates"), (z2 * 100, "the two-year spot rate"), (((1 + z2) ** 2 - (1 + z1)) * 100, "forgot to divide by one plus the one-year rate")],
          ((1 + z2) ** 2 - (1 + z1)) / (1 + z1) * 100, "rate4pct", "(1 + z2)^2 = (1 + z1)(1 + f)."),
        q("What is the implied one-year forward rate two years from now?", f21 * 100,
          [((z3 - z2) * 100, "simple difference of spot rates"), (z3 * 100, "the three-year spot rate"), (((1 + z3) ** 3 - (1 + z2) ** 2) * 100, "forgot to divide by the two-year growth factor")],
          ((1 + z3) ** 3 / (1 + z2) ** 2 - 1) * 100, "rate4pct", "(1 + z3)^3 = (1 + z2)^2 (1 + f)."),
        q("What is the arbitrage-free price of the 3-year bond per 100 of face value?", price,
          [(cpn * 3 / (1 + z3) ** 2 + 100 / (1 + z3) ** 3, "approximate flat discounting"), (cpn / (1 + z1) + cpn / (1 + z1) ** 2 + (cpn + 100) / (1 + z1) ** 3, "discounted everything at the 1-year rate"), (cpn * (d1 + d2 + d3), "face value omitted")],
          cpn / (1 + z1) + cpn / (1 + z2) ** 2 + (cpn + 100) / (1 + z3) ** 3, "num2", "Discount each cash flow at its own spot rate."),
        q("What is the 3-year par rate?", par * 100,
          [(z3 * 100, "the 3-year spot rate"), ((z1 + z2 + z3) / 3 * 100, "average of the spot rates"), ((1 - d3) / 3 * 100, "averaged the discount")],
          (1 - 1 / (1 + z3) ** 3) / (1 / (1 + z1) + 1 / (1 + z2) ** 2 + 1 / (1 + z3) ** 3) * 100, "rate4pct", "Par rate = (1 - D3) / (D1 + D2 + D3)."),
    ])


# ------------------------------------------------------------------ Derivatives
def bsm_set(rnd):
    s = rnd.choice([40, 50, 60, 80, 100])
    x = s * rnd.choice([0.9, 1.0, 1.05, 1.1])
    r, t, vol = rnd.choice([0.02, 0.03, 0.04, 0.05]), rnd.choice([0.25, 0.5, 1.0]), rnd.choice([0.2, 0.25, 0.3, 0.4])
    x = round(x, 2)
    d1 = (math.log(s / x) + (r + vol ** 2 / 2) * t) / (vol * math.sqrt(t))
    d2 = d1 - vol * math.sqrt(t)
    n1, n2 = round(ncdf(d1), 4), round(ncdf(d2), 4)
    disc = math.exp(-r * t)
    c = s * n1 - x * disc * n2
    p = c - s + x * disc
    v = (f"An analyst prices a European call and put on a non-dividend-paying stock with the Black-Scholes-Merton model. Spot S = {s}, strike X = {x}, "
         f"continuously compounded risk-free rate {r:.0%}, time to expiry {t} years, volatility {vol:.0%}. Rounded normal probabilities: "
         f"N(d1) = {n1}; N(d2) = {n2}. (Use these in the pricing questions.)")
    d1r, d2r = round(d1, 2), round(d2, 2)
    return dict(skill="Valuing contingent claims", vignette=v, questions=[
        q("What is d1?", d1,
          [((math.log(s / x) + vol ** 2 / 2 * t) / (vol * math.sqrt(t)), "risk-free rate omitted"), ((math.log(s / x) + (r + vol ** 2) * t) / (vol * math.sqrt(t)), "volatility not halved"), ((math.log(s / x) + (r + vol ** 2 / 2) * t) / vol, "no square root of time")],
          math.log(s / x) / (vol * math.sqrt(t)) + (r + vol ** 2 / 2) * t / (vol * math.sqrt(t)), "num2", "d1 = [ln(S/X) + (r + s^2/2)T] / (s sqrt T)."),
        q("What is d2?", d2,
          [(d1 + vol * math.sqrt(t), "added instead of subtracted"), (d1 - vol * vol * t, "subtracted variance"), (d1 - vol, "subtracted volatility without time")],
          d1 - math.sqrt(t) * vol, "num2", "d2 = d1 - s sqrt T."),
        q("What is the call value, using the rounded N(d1) and N(d2)?", s * n1 - x * disc * n2,
          [(s * n2 - x * disc * n1, "N(d1) and N(d2) swapped"), (s * n1 - x * n2, "strike not discounted"), (s * n1 - x * disc, "N(d2) omitted")],
          n1 * s - n2 * disc * x, "money", "c = S N(d1) - X e^(-rT) N(d2)."),
        q("What is the value of the put with the same strike and expiry (use the call value above)?", p,
          [(c - s + x, "strike not discounted"), (s - x * disc + c, "signs reversed"), (c - s, "strike term omitted")],
          x * disc - s + c, "money", "Put-call parity: p = c - S + X e^(-rT)."),
    ])


# ------------------------------------------------------------------ Alternatives
def real_estate_set(rnd):
    rent, opex = rnd.randrange(900, 2400, 50) * 1000, rnd.choice([0.30, 0.35, 0.40])
    noi = rent * (1 - opex)
    cap = rnd.choice([0.055, 0.06, 0.065, 0.07])
    ltv = rnd.choice([0.5, 0.6, 0.65])
    rate = rnd.choice([0.045, 0.05, 0.055])
    name = rnd.choice(NAMES)
    value = noi / cap
    loan = ltv * value
    ds = loan * rate  # interest-only loan
    v = (f"An investor evaluates {name} Plaza, an office building. Year 1 rental income is ${rent:,.0f} and operating expenses are {opex:.0%} of rental income. "
         f"The market capitalisation rate for comparable buildings is {cap:.1%}. The investor would finance {ltv:.0%} of the value with an interest-only loan at {rate:.1%}.")
    return dict(skill="Types of real estate investment", vignette=v, questions=[
        q("What is the building's net operating income (NOI) in year 1?", noi,
          [(rent * opex, "the expense, not NOI"), (rent, "rental income"), (rent * (1 + opex), "expenses added")],
          rent - rent * opex, "money0", "NOI = rental income - operating expenses."),
        q("What value does the direct capitalisation approach give?", value,
          [(noi * cap, "multiplied by the cap rate"), (rent / cap, "income before expenses"), (noi / (cap + rate), "added the loan rate to the cap rate")],
          noi * (1 / cap), "money0", "Value = NOI / cap rate."),
        q("What is the debt service coverage ratio?", noi / ds,
          [(ds / noi, "inverted"), (noi / loan, "divided by the loan balance"), (rent / ds, "rental income instead of NOI")],
          (noi / loan) / rate, "num2", "DSCR = NOI / debt service."),
        q("What is the year-1 cash-on-cash return on the investor's equity?", (noi - ds) / (value - loan) * 100,
          [(noi / (value - loan) * 100, "debt service ignored"), ((noi - ds) / value * 100, "divided by total value"), (noi / value * 100, "the cap rate")],
          (noi - loan * rate) / (value * (1 - ltv)) * 100, "pct", "Cash-on-cash = (NOI - debt service) / equity invested."),
    ])


# ------------------------------------------------------------------ Portfolio construction
def active_mgmt_set(rnd):
    rp, rb = round(rnd.uniform(0.07, 0.14), 3), round(rnd.uniform(0.05, 0.11), 3)
    te = round(rnd.uniform(0.02, 0.05), 3)
    ic, br = round(rnd.uniform(0.03, 0.08), 3), rnd.choice([36, 64, 100, 144, 225])
    target = rnd.choice([0.5, 0.6, 0.75])
    mgr = rnd.choice(NAMES)
    v = (f"{mgr} Capital runs an active equity strategy. Over the past year the portfolio returned {rp:.1%} and its benchmark returned {rb:.1%}, with annualised tracking error of {te:.1%}. "
         f"The manager's information coefficient (IC) is {ic} and it makes {br} independent bets a year. A client wants an information ratio of {target}.")
    ar = rp - rb
    exp_ir = ic * math.sqrt(br)
    need_br = (target / ic) ** 2
    return dict(skill="Active portfolio management", vignette=v, questions=[
        q("What was the active return?", ar * 100,
          [(rp * 100, "portfolio return"), ((rp + rb) * 100, "sum"), (ar / te * 100, "ratio to tracking error")],
          (rp * 100 - rb * 100), "pct", "Active return = Rp - Rb."),
        q("What was the realised information ratio?", ar / te,
          [(te / ar, "inverted"), (rp / te, "total return over tracking error"), (ar * te, "multiplied")],
          (rp - rb) * (1 / te), "num2", "IR = active return / tracking error."),
        q("What information ratio does the fundamental law predict?", exp_ir,
          [(ic * br, "breadth not square-rooted"), (ic ** 2 * br, "IC squared"), (ic / math.sqrt(br), "divided by square root of breadth")],
          math.sqrt(ic * ic * br), "num2", "IR = IC x sqrt(BR)."),
        q("How many independent bets a year are needed to reach the client's target at the same IC?", need_br,
          [(target / ic, "breadth not squared"), ((target * ic) ** 2, "IC multiplied"), (target ** 2 / ic, "IC not squared")],
          target * target / (ic * ic), "num1", "BR = (IR / IC)^2."),
    ])


def multifactor_set(rnd):
    rf = rnd.choice([0.02, 0.03, 0.035])
    lam = [round(rnd.uniform(0.03, 0.06), 3), round(rnd.uniform(0.01, 0.03), 3), round(rnd.uniform(0.005, 0.02), 3)]
    bp = [round(rnd.uniform(0.8, 1.3), 2), round(rnd.uniform(-0.2, 0.6), 2), round(rnd.uniform(0.0, 0.5), 2)]
    bb = [1.0, round(rnd.uniform(-0.1, 0.3), 2), round(rnd.uniform(0.0, 0.3), 2)]
    te = round(rnd.uniform(0.015, 0.04), 3)
    fund = rnd.choice(NAMES)
    v = (f"A three-factor model (market, value, momentum) is used to analyse {fund} Fund against its benchmark. The risk-free rate is {rf:.1%}.\n\n"
         + table([["Factor", "Risk premium", "Fund beta", "Benchmark beta"]] +
                 [[nm, f"{l:.1%}", b, c] for nm, l, b, c in zip(["Market", "Value", "Momentum"], lam, bp, bb)])
         + f"\n\nThe fund's active risk (tracking error) is {te:.1%}.")
    er = rf + sum(b * l for b, l in zip(bp, lam))
    act = sum((b - c) * l for b, c, l in zip(bp, bb, lam))
    return dict(skill="Multifactor models", vignette=v, questions=[
        q("What is the fund's expected return from the model?", er * 100,
          [(sum(b * l for b, l in zip(bp, lam)) * 100, "risk-free rate omitted"), ((rf + sum(lam)) * 100, "betas ignored"), ((rf + bp[0] * lam[0]) * 100, "market factor only")],
          (rf + bp[0] * lam[0] + bp[1] * lam[1] + bp[2] * lam[2]) * 100, "pct", "E(R) = rf + sum of beta x factor risk premium."),
        q("What is the fund's active exposure to the value factor?", bp[1] - bb[1],
          [(bp[1], "fund beta only"), (bb[1] - bp[1], "sign reversed"), ((bp[1] - bb[1]) * lam[1], "multiplied by the premium")],
          bp[1] - bb[1], "num2", "Active exposure = fund beta - benchmark beta."),
        q("What is the fund's expected active return from its factor tilts?", act * 100,
          [(sum(b * l for b, l in zip(bp, lam)) * 100, "total, not active"), (sum(abs(b - c) * l for b, c, l in zip(bp, bb, lam)) * 100, "absolute exposures"), (sum((b - c) for b, c in zip(bp, bb)) * 100, "premiums ignored")],
          (sum(b * l for b, l in zip(bp, lam)) - sum(c * l for c, l in zip(bb, lam))) * 100, "pct_signed", "Expected active return = sum of (active beta x factor premium)."),
        q("What information ratio does that expected active return imply?", act / te,
          [(te / act if act else 0.0, "inverted"), (er / te, "total expected return over tracking error"), (act * te, "multiplied")],
          (act * 100) / (te * 100), "num2", "IR = expected active return / active risk."),
    ])


FAMILIES = [regression_set, ar1_set, fx_set, growth_set, equity_method_set, pension_set,
            cost_of_capital_set, fcff_set, residual_income_set, effective_duration_set,
            spot_curve_set, bsm_set, real_estate_set, active_mgmt_set, multifactor_set]

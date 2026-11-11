"""More Level III essays: portfolio management, private markets and private wealth pathways, plus
performance standards, trading and currency. Same construction rules as l3_essays.py. Numbers are
computed here from the vignette, never typed by hand."""

from __future__ import annotations

# --- numbers, computed -------------------------------------------------------------------------
LIAB_PV, LIAB_DUR, ASSET_DUR = 200.0, 12.0, 8.0
LIAB_GAIN = LIAB_PV * LIAB_DUR * 0.01          # liability value rise for a 1% fall in rates
ASSET_GAIN = LIAB_PV * ASSET_DUR * 0.01
PAID_IN, DISTRIBUTED, CARRY_RATE = 100.0, 150.0, 0.20
CARRY = (DISTRIBUTED - PAID_IN) * CARRY_RATE
TVPI_NET = (DISTRIBUTED - CARRY) / PAID_IN
TAXABLE_YIELD, TAX_RATE, MUNI_YIELD = 5.0, 0.40, 3.4
AFTER_TAX = TAXABLE_YIELD * (1 - TAX_RATE)
TEY = MUNI_YIELD / (1 - TAX_RATE)
DECISION, AVG_FILL, COMM = 40.00, 40.30, 0.02
SHORTFALL_PCT = (AVG_FILL - DECISION + COMM) / DECISION * 100
SPOT, R_USD, R_EUR = 1.10, 0.04, 0.02
FORWARD = SPOT * (1 + R_USD) / (1 + R_EUR)

MORE = [
 {
  "essay_id": "CFA3-ESS-PMP-0001", "topic": "PMP", "skill": "Liability-driven and index-based strategies",
  "command_word": "Calculate / Explain", "minutes": 6,
  "vignette": ("The Alder Pension Plan has liabilities with a present value of $200 million and a duration of "
               "12 years. It is fully funded, holding $200 million of bonds with a duration of 8 years."),
  "question": ("1. Calculate the approximate dollar rise in the value of the liabilities if interest rates fall "
               "by 1 percentage point.\n2. Explain what this duration gap does to the plan's funding position "
               "when rates fall."),
  "rubric": [
   {"id": "liab", "kind": "numeric", "points": 1, "value": round(LIAB_GAIN, 1), "tolerance": 0.5, "item": "1",
    "description": "Liabilities rise by about $24 million"},
   {"id": "asset", "kind": "numeric", "points": 1, "value": round(ASSET_GAIN, 1), "tolerance": 0.5, "item": "1",
    "description": "Assets rise by about $16 million"},
   {"id": "gap", "kind": "concept", "points": 2, "item": "2",
    "description": "Says liabilities rise by more than assets, so the surplus shrinks (funded status worsens)"},
  ],
  "phrasings": {
   "gap": ["Assets gain less than liabilities when rates fall, so the plan's funded status gets worse.",
           "The liabilities grow faster than the bonds, which shrinks the surplus and leaves a funding shortfall.",
           "Because asset duration is shorter, the plan falls behind its liabilities and the surplus erodes."]},
  "wrong": {"gap": ["The plan benefits because lower rates lift bond prices.",
                    "The plan is unaffected because it is fully funded."]},
  "number_text": {"liab": ["Liabilities rise by about $24 million.", "200 x 12 x 1% = 24 million."],
                  "asset": ["Assets rise by about $16 million.", "200 x 8 x 1% = 16 million."]},
  "wrong_number_text": {"liab": ["Liabilities rise by about $20 million."], "asset": ["Assets rise by about $20 million."]},
 },
 {
  "essay_id": "CFA3-ESS-PMK-0001", "topic": "PMK", "skill": "Private equity",
  "command_word": "Calculate / Explain", "minutes": 6,
  "vignette": ("Fenwick Capital Fund II took in $100 million of paid-in capital from investors. It later "
               "distributed $150 million in total. The general partner earns carried interest of 20% of profit "
               "(distributions above paid-in capital). Ignore any hurdle rate and management fees."),
  "question": ("1. Calculate the carried interest paid to the general partner and the investors' net multiple "
               "of paid-in capital.\n2. Explain why a private equity fund's reported returns are usually "
               "negative in its early years."),
  "rubric": [
   {"id": "carry", "kind": "numeric", "points": 1, "value": CARRY, "tolerance": 0.1, "item": "1",
    "description": "Carried interest is $10 million"},
   {"id": "mult", "kind": "numeric", "points": 1, "value": round(TVPI_NET, 2), "tolerance": 0.01, "item": "1",
    "description": "Investors' net multiple is 1.40 times"},
   {"id": "jc", "kind": "concept", "points": 2, "item": "2",
    "description": "Says fees and costs are charged from the start while investments have not yet matured or been revalued upward (the J-curve)"},
  ],
  "phrasings": {
   "jc": ["Management fees and costs come out from day one, but the portfolio companies have not yet grown, giving the J-curve.",
          "Early on the fund pays fees while its holdings are still at cost, so reported returns dip below zero before they rise.",
          "Fees are drawn straight away and value gains arrive later as companies mature, which creates the J-curve."]},
  "wrong": {"jc": ["Private equity managers make poor early investments.",
                   "Early returns are negative because the carried interest is paid first."]},
  "number_text": {"carry": ["Carried interest = $10 million.", "20% x (150 - 100) = 10 million."],
                  "mult": ["Net multiple = 1.40 times.", "(150 - 10) / 100 = 1.40x."]},
  "wrong_number_text": {"carry": ["Carried interest = $30 million."], "mult": ["Net multiple = 1.50 times."]},
 },
 {
  "essay_id": "CFA3-ESS-PWP-0001", "topic": "PWP", "skill": "Investment planning",
  "command_word": "Calculate / Determine / Justify", "minutes": 6,
  "vignette": ("A client in the top tax bracket pays 40% tax on interest income. She is choosing between a "
               "taxable bond fund yielding 5.0% before tax and a tax-exempt municipal bond fund yielding 3.4%. "
               "The two funds have similar risk and liquidity."),
  "question": ("1. Calculate the after-tax yield of the taxable fund and the tax-equivalent yield of the "
               "municipal fund.\n2. Determine which fund to recommend, and justify your answer."),
  "rubric": [
   {"id": "at", "kind": "numeric", "points": 1, "value": round(AFTER_TAX, 2), "tolerance": 0.01, "item": "1",
    "description": "After-tax yield of the taxable fund is 3.0%"},
   {"id": "tey", "kind": "numeric", "points": 1, "value": round(TEY, 2), "tolerance": 0.01, "item": "1",
    "description": "Tax-equivalent yield of the municipal fund is about 5.67%"},
   {"id": "det", "kind": "concept", "points": 1, "item": "2",
    "description": "Recommends the municipal bond fund"},
   {"id": "why", "kind": "concept", "points": 1, "item": "2", "requires": "det",
    "description": "Says the municipal fund leaves her with more after tax than the taxable fund (a higher after-tax or tax-equivalent yield)"},
  ],
  "phrasings": {
   "det": ["I recommend the municipal bond fund.", "The client should choose the tax-exempt municipal fund."],
   "why": ["After tax it pays 3.4% against 3.0% for the taxable fund, and risk is similar.",
           "Its tax-equivalent yield is higher than the taxable fund's 5.0%, so she keeps more."]},
  "wrong": {"det": ["I recommend the taxable bond fund because 5.0% is higher.", "Choose the taxable fund."],
            "why": ["The municipal fund has a lower stated yield so it is worse.", "Taxes do not matter here."]},
  "number_text": {"at": ["After-tax yield of the taxable fund = 3.0%.", "5.0% x (1 - 0.40) = 3.0%."],
                  "tey": ["Tax-equivalent yield of the municipal fund = 5.67%.", "3.4 / 0.60 = 5.67%."]},
  "wrong_number_text": {"at": ["After-tax yield of the taxable fund = 4.0%."], "tey": ["Tax-equivalent yield = 2.04%."]},
  "stuffing": "municipal taxable after-tax tax-equivalent yield recommend fund keeps more risk similar",
 },
 {
  "essay_id": "CFA3-ESS-PC-0001", "topic": "PC", "skill": "Trading costs and electronic markets",
  "command_word": "Calculate / Explain", "minutes": 6,
  "vignette": ("A portfolio manager decided to buy 10,000 shares when the price was $40.00. The order was "
               "completely filled at an average price of $40.30, plus commissions of $0.02 a share."),
  "question": ("1. Calculate the implementation shortfall as a percentage of the decision price.\n"
               "2. Explain one trade-off the trader faces between trading quickly and trading slowly."),
  "rubric": [
   {"id": "is", "kind": "numeric", "points": 1, "value": round(SHORTFALL_PCT, 2), "tolerance": 0.01, "item": "1",
    "description": "Implementation shortfall is 0.80% of the decision price"},
   {"id": "trade", "kind": "concept", "points": 2, "item": "2",
    "description": "Says trading faster raises market impact, while trading slowly exposes the order to adverse price drift (delay risk)"},
  ],
  "phrasings": {
   "trade": ["Trading quickly moves the price against the order, but trading slowly risks the price drifting away before it is filled.",
             "Fast execution has more market impact; slow execution has more timing risk as prices may move.",
             "Aggressive trading pays a bigger price concession, whereas patient trading leaves the order exposed to price moves."]},
  "wrong": {"trade": ["Trading slowly always has the lowest total cost.",
                      "There is no trade-off because commissions are fixed."]},
  "number_text": {"is": ["Implementation shortfall = 0.80%.", "(40.30 - 40.00 + 0.02) / 40.00 = 0.80%."]},
  "wrong_number_text": {"is": ["Implementation shortfall = 0.75%."]},
 },
 {
  "essay_id": "CFA3-ESS-PM-0002", "topic": "PM", "skill": "Global investment performance standards",
  "command_word": "Determine / Recommend", "minutes": 6,
  "vignette": ("Corbel Asset Management claims GIPS compliance. Its growth composite history leaves out a "
               "portfolio that was closed after it lost 20% in a year. The firm says the portfolio is gone, so "
               "it need not be shown."),
  "question": ("1. Determine whether the firm's treatment complies with GIPS, and justify your answer.\n"
               "2. Recommend what the firm should do to correct the composite."),
  "rubric": [
   {"id": "det", "kind": "concept", "points": 1, "item": "1",
    "description": "Says the treatment does not comply with GIPS"},
   {"id": "why", "kind": "concept", "points": 2, "item": "1", "requires": "det",
    "description": "Says terminated portfolios must stay in the composite history up to the date they closed (avoiding survivorship bias)"},
   {"id": "fix", "kind": "concept", "points": 1, "item": "2",
    "description": "Recommends restating the composite history to include the closed portfolio"},
  ],
  "phrasings": {
   "det": ["No, this does not comply with GIPS.", "The firm is not following GIPS here."],
   "why": ["A closed portfolio must remain in the composite until its termination date, otherwise results are biased by survivorship.",
           "Removing the portfolio flatters the record; terminated accounts stay in the history up to the date they closed."],
   "fix": ["Restate the composite history to include the closed portfolio through its termination date.",
           "Add the terminated portfolio back and restate the past returns."]},
  "wrong": {"det": ["Yes, it complies because the portfolio no longer exists.", "It is compliant."],
            "why": ["GIPS only covers portfolios that are still open.", "Only the best portfolios must be shown."],
            "fix": ["Keep the composite as it is and add a footnote."]},
  "number_text": {}, "wrong_number_text": {},
 },
 {
  "essay_id": "CFA3-ESS-DRM-0002", "topic": "DRM", "skill": "Currency management",
  "command_word": "Calculate / Explain", "minutes": 6,
  "vignette": ("A US-based investor holds EUR 10 million of European bonds and wants to hedge the euro with a "
               "one-year forward contract. The spot rate is USD 1.1000 per EUR. One-year interest rates are 4% "
               "in USD and 2% in EUR."),
  "question": ("1. Calculate the one-year forward rate (USD per EUR) using covered interest parity.\n"
               "2. Explain why selling the euro forward gives the US investor an extra return here."),
  "rubric": [
   {"id": "fwd", "kind": "numeric", "points": 2, "value": round(FORWARD, 4), "tolerance": 0.0005, "item": "1",
    "description": "Forward rate is about USD 1.1216 per EUR"},
   {"id": "prem", "kind": "concept", "points": 2, "item": "2",
    "description": "Says the euro trades at a forward premium because its interest rate is lower, so the investor sells euros forward above spot (positive hedge carry)"},
  ],
  "phrasings": {
   "prem": ["The euro has the lower interest rate, so it trades at a forward premium and the investor sells it forward above spot.",
            "Because euro interest rates are lower than USD rates, the euro trades at a forward premium, so selling it forward earns more than spot and the hedge adds return.",
            "Because the euro has the lower interest rate, selling euros forward at a premium locks in a rate better than spot, a positive carry."]},
  "wrong": {"prem": ["The euro trades at a discount, which costs the investor.",
                     "Hedging always reduces the investor's return."]},
  "number_text": {"fwd": ["Forward rate = 1.1216.", "1.10 x 1.04 / 1.02 = 1.1216."]},
  "wrong_number_text": {"fwd": ["Forward rate = 1.0784."]},
 },
]

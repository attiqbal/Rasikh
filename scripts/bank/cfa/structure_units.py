"""Unit groupings and study order for the CFA learning paths (Examutor's own organisation).

Each unit lists skills by their 1-based position inside the topic, in teaching order. Positions come
from the blueprint skills files, so the unit titles never copy curriculum text.
"""

# level -> topic -> [(unit title, summary, [positions])]
UNITS = {
 "cfa-l1": {
  "ETH": [
   ("Why ethics matters and the Code", "Why trust is the product, and how the Code and Standards are laid out.", [1, 2]),
   ("Standards I and II", "Professionalism and the integrity of capital markets.", [3, 4]),
   ("Standards III and IV", "What you owe clients and what you owe your employer.", [5, 6]),
   ("Standards V to VII", "Analysis and recommendations, conflicts of interest, and your duties as a candidate.", [7, 8, 9]),
   ("Ethics cases", "Spot the breach in a short case and name the Standard.", [10]),
  ],
  "QM": [
   ("Returns and the time value of money", "Return measures, benchmarks, and the compounding and discounting you will use all exam.", [1, 2, 3, 4]),
   ("Describing and testing returns", "Averages and spread, common distributions, and testing a claim from a sample.", [5, 6, 7]),
   ("Portfolios, simulation and regression", "Combine assets, simulate prices, fit a line, and meet financial data science.", [8, 9, 10, 11]),
  ],
  "ECO": [
   ("Markets and the business cycle", "How firms behave in different market structures, and the phases of the cycle.", [1, 2]),
   ("Government and central bank policy", "Fiscal and monetary tools, and how politics moves markets.", [3, 4, 5]),
   ("Trade and currencies", "Gains from trade, capital flows, exchange rates and the arithmetic of quotes.", [6, 7, 8]),
  ],
  "FSA": [
   ("The three statements", "Why we analyse statements, then the income statement and the balance sheet.", [1, 2, 3]),
   ("Cash flow statements", "How cash flow is built, and how to analyse it.", [4, 5]),
   ("Assets, liabilities and tax", "Inventory, long-term assets, long-term liabilities and income taxes.", [6, 7, 8, 9]),
   ("Quality, ratios and models", "Judge reporting quality, use ratios and common-size statements, and build a simple model.", [10, 11, 12]),
  ],
  "CF": [
   ("Firms, owners and governance", "Organisational forms, who holds a stake, and how governance works.", [1, 2, 3]),
   ("Working capital and investment decisions", "Liquidity, then NPV, IRR and capital allocation.", [4, 5]),
   ("Capital structure and business models", "Debt versus equity, and how a firm makes its money.", [6, 7]),
  ],
  "EQ": [
   ("Equity instruments and markets", "What shares are, how they are classed, issued and traded.", [1, 2, 3]),
   ("Equity returns and valuation", "Sources of return, CAPM, then discounted cash flow and growth models.", [4, 12, 5, 6]),
   ("Relative valuation and company analysis", "Multiples, forecasting, industry and company analysis, and reading research.", [7, 8, 9, 10, 11]),
  ],
  "FI": [
   ("Bond basics", "Features, cash flows, issuance, trading, and the corporate and government markets.", [1, 2, 3, 4, 5]),
   ("Prices, yields and curves", "Price a bond, measure yield and spread, and read spot, par and forward curves.", [6, 7, 8, 9]),
   ("Interest rate risk", "Return from rates, then duration, convexity and other risk measures.", [10, 11, 12, 13]),
   ("Credit", "Credit risk, and credit analysis of governments and companies.", [14, 15, 16]),
   ("Securitisation", "Pools of loans: asset-backed and mortgage-backed securities.", [17, 18, 19]),
  ],
  "DER": [
   ("Derivative basics", "Instruments, markets, forward commitments versus contingent claims, and why use them.", [1, 2, 3]),
   ("Forwards, futures and swaps", "No-arbitrage pricing, cost of carry, and valuing forwards, futures and swaps.", [4, 5, 6, 7]),
   ("Options", "Option value, put-call parity and the one-period binomial model.", [8, 9, 10]),
  ],
  "AI": [
   ("Alternatives overview", "Features, structures, and how to measure their returns.", [1, 2]),
   ("Private and real assets", "Private equity and debt, real estate and infrastructure, and natural resources.", [3, 4, 5]),
   ("Hedge funds and digital assets", "Strategies and fees, then digital assets.", [6, 7]),
  ],
  "PC": [
   ("Portfolio risk and return", "Expected return, risk, diversification and the efficient set.", [1, 2]),
   ("Managing a portfolio", "The portfolio management process and building a portfolio.", [3, 4]),
   ("Behaviour and risk management", "Biases that cost money, and an introduction to risk management.", [5, 6]),
  ],
 },
 "cfa-l2": {
  "ETH": [
   ("Code and Standards I to III", "The Code, professionalism, market integrity and client duties.", [1, 2, 3, 4]),
   ("Standards IV to VII", "Employer duties, analysis, conflicts and candidate responsibilities.", [5, 6, 7, 8]),
   ("Ethics cases", "Longer cases, graded by the Standard that was broken.", [9]),
  ],
  "QM": [
   ("Multiple regression", "Set it up, check the assumptions, judge the fit, and fix misspecification.", [1, 2, 3, 4]),
   ("Time series and machine learning", "Time-series models, machine learning, and big data projects.", [5, 6, 7]),
  ],
  "ECO": [("Exchange rates and growth", "Equilibrium exchange rates and what drives long-run growth.", [1, 2])],
  "FSA": [
   ("Complex reporting", "Intercorporate investments, post-employment benefits, share-based pay and multinational operations.", [1, 2, 3]),
   ("Institutions, quality and integration", "Analysing financial institutions, report quality, and bringing the techniques together.", [4, 5, 6]),
  ],
  "CF": [
   ("Payouts and sustainability", "Dividends, repurchases and ESG factors.", [1, 2]),
   ("Cost of capital and restructuring", "Advanced cost of capital, then mergers and restructurings.", [3, 4]),
  ],
  "EQ": [
   ("Valuation process and dividends", "Applications of valuation and discounted dividend models.", [1, 2]),
   ("Cash flow and multiples", "Free cash flow valuation, price and enterprise value multiples.", [3, 4]),
   ("Residual income and private companies", "Residual income valuation and valuing private firms.", [5, 6]),
  ],
  "FI": [
   ("Term structure and arbitrage-free valuation", "Rate dynamics and the arbitrage-free framework.", [1, 2]),
   ("Embedded options and credit", "Bonds with options, credit models, and credit default swaps.", [3, 4, 5]),
  ],
  "DER": [("Forward commitments and contingent claims", "Pricing forwards and valuing options.", [1, 2])],
  "AI": [
   ("Commodities and real estate", "Commodity derivatives, real estate investment types and listed real estate.", [1, 2, 3]),
   ("Hedge fund strategies", "How each strategy earns, and where it hurts.", [4]),
  ],
  "PC": [
   ("Markets, active management and ETFs", "Economic links to markets, active management, and exchange-traded funds.", [1, 2, 3]),
   ("Factors, risk and backtesting", "Multifactor models, market risk, and testing a strategy.", [4, 5, 6]),
  ],
 },
 "cfa-l3": {
  "AA": [
   ("Capital market expectations", "A framework for forecasting, and forecasting returns.", [1, 2]),
   ("Asset allocation", "Overview, principles, and allocating under real-world constraints.", [3, 4, 5]),
  ],
  "PC": [
   ("Asset class portfolios", "Equity, fixed-income and alternatives portfolios.", [1, 2, 3]),
   ("Investors and trading", "Private wealth overview, institutions, trading costs and a sovereign wealth fund case.", [4, 5, 6, 7]),
  ],
  "PM": [("Performance and managers", "Evaluate performance, select managers, and the global performance standards.", [1, 2, 3])],
  "DRM": [("Derivative strategies", "Options, swaps, forwards and futures, and currency management.", [1, 2, 3])],
  "ETH": [
   ("Code and Standards I to III", "The Code and the first three Standards, applied.", [1, 2, 3, 4]),
   ("Standards IV to VII", "Employer duties, analysis, conflicts and responsibilities.", [5, 6, 7, 8]),
   ("Cases and the manager code", "Written ethics cases and the asset manager code of conduct.", [9, 10]),
  ],
  "PMP": [
   ("Equity strategies", "Index-based and active equity strategies, and how to build the portfolio.", [1, 2, 3]),
   ("Fixed-income strategies", "Liability-driven, yield curve and credit strategies.", [4, 5, 6]),
   ("Trading and institutions", "Trade strategy and execution, and an endowment case.", [7, 8]),
  ],
  "PMK": [
   ("Private structures and process", "How private investments are structured, and how GPs and investors see the process.", [1, 2]),
   ("Private equity, debt and special situations", "How each earns and how each fails.", [3, 4, 5]),
   ("Real estate and infrastructure", "Private real assets.", [6, 7]),
  ],
  "PWP": [
   ("The industry and its clients", "How private wealth firms work and how to work with wealthy clients.", [1, 2]),
   ("Planning and preserving wealth", "Wealth and investment planning, and protecting what was built.", [3, 4, 5]),
   ("Advising and transferring wealth", "Advice and passing wealth on.", [6, 7]),
  ],
 },
}

# Suggested order to study topics, with the reason. ETH is woven in: one ethics unit a week.
STUDY_ORDER = {
 "cfa-l1": (["ETH", "QM", "ECO", "FSA", "CF", "EQ", "FI", "DER", "AI", "PC"],
            "Quantitative methods first because every later topic uses it. Economics and statement "
            "analysis next, then corporate finance, equities and fixed income, then derivatives, "
            "alternatives and portfolio construction. Do one ethics unit each week rather than all at once."),
 "cfa-l2": (["ETH", "QM", "FSA", "CF", "EQ", "FI", "DER", "AI", "PC", "ECO"],
            "Regression and time series first, then statement analysis, then valuation (equities, fixed "
            "income, derivatives), then alternatives and portfolio topics. Economics is small, so fit it in "
            "last. Do one ethics unit each week."),
 "cfa-l3": (["ETH", "AA", "PC", "PM", "DRM", "PMP", "PMK", "PWP"],
            "Asset allocation first, as the other core topics build on it. Then portfolio construction, "
            "performance and derivative strategies. Study only your chosen pathway. Constructed-response "
            "practice starts in week one: write answers, do not just read."),
}

"""Generate web/lib/fincalc.vectors.json from the independent Python reference (finmath.py).
Run from backend/: uv run python ../scripts/bank/cfa/fincalc_vectors.py"""

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import finmath as fm  # noqa: E402

OUT = Path(__file__).resolve().parents[3] / "web" / "lib" / "fincalc.vectors.json"
rnd = random.Random(20261111)
f = float


def r(x, d=2):
    return round(x, d)


def tvm_cases(count=220):
    out = []
    while len(out) < count:
        py = rnd.choice([1, 1, 2, 4, 12, 12])
        cy = rnd.choice([py, py, 1, 2, 4, 12, 365])
        n = rnd.randint(1, 60) * (py if py > 1 and rnd.random() < 0.5 else 1)
        iy = rnd.choice([0, r(rnd.uniform(0.25, 15)), r(rnd.uniform(0.25, 15)), r(rnd.uniform(-2, 0.5))])
        begin = rnd.random() < 0.3
        pv = r(-rnd.uniform(500, 90000)) if rnd.random() < 0.8 else 0
        pmt = r(rnd.uniform(-2000, 2000)) if rnd.random() < 0.7 else 0
        if pv == 0 and pmt == 0:
            continue
        fv = f(fm.tvm("fv", n=n, iy=iy, pv=pv, pmt=pmt, begin=begin, py=py, cy=cy))
        base = dict(n=n, iy=iy, pv=pv, pmt=pmt, fv=fv, begin=begin, py=py, cy=cy)
        key = rnd.choice(["n", "iy", "pv", "pmt", "fv"])
        given = {k: v for k, v in base.items() if k != key}
        try:
            if key == "fv":
                exp = fv
            elif key == "iy":
                if iy == 0 or pmt == 0 and pv == 0:
                    continue
                exp = f(fm.tvm("iy", n=n, pv=pv, pmt=pmt, fv=fv, begin=begin, py=py, cy=cy))
            else:
                exp = f(fm.tvm(key, **{k: v for k, v in given.items() if k in
                        ("n", "iy", "pv", "pmt", "fv")}, begin=begin, py=py, cy=cy))
        except (ValueError, ZeroDivisionError):
            continue
        if key == "iy" and not (-50 < exp < 400):
            continue
        out.append({"solve": key, "input": given, "expected": exp})
    return out


def cashflow_cases(count=80):
    out = []
    for _ in range(count):
        n = rnd.randint(2, 9)
        flows = [r(rnd.uniform(100, 2500)) for _ in range(n)]
        cf0 = -r(sum(flows) * rnd.uniform(0.45, 0.95))
        rate = r(rnd.uniform(1, 20))
        cfs = [cf0] + flows
        out.append({"cf0": cf0, "flows": [{"amount": x, "count": 1} for x in flows], "rate": rate,
                    "npv": f(fm.npv(rate, cfs)), "nfv": f(fm.nfv(rate, cfs)),
                    "irr": f(fm.irr(cfs))})
    return out


def amort_cases(count=40):
    out = []
    for _ in range(count):
        n = rnd.choice([60, 120, 180, 240, 360])
        pv = r(rnd.uniform(20000, 600000))
        iy = r(rnd.uniform(2, 9))
        first = rnd.randint(1, n // 2)
        last = rnd.randint(first, n)
        p, i, b = fm.amortization(pv, iy, n, 12, first, last)
        out.append({"n": n, "pv": pv, "iy": iy, "first": first, "last": last,
                    "principal": f(p), "interest": f(i), "balance": f(b),
                    "payment": f(-fm.tvm("pmt", n=n, iy=iy, pv=pv, py=12))})
    return out


def bond_cases(count=60):
    out = []
    for _ in range(count):
        freq = rnd.choice([1, 2, 2, 4])
        my = rnd.randint(2026, 2045)
        mm, md = rnd.randint(1, 12), rnd.choice([1, 15, 28])
        sy, sm, sd = rnd.randint(2020, my - 1), rnd.randint(1, 12), rnd.choice([1, 10, 15, 20, 28])
        settle, mat = (sy, sm, sd), (my, mm, md)
        if settle >= mat:
            continue
        cp, yp = r(rnd.uniform(0, 9)), r(rnd.uniform(0.5, 11))
        clean, dirty, acc, mac, mod = fm.bond_price_dates(settle, mat, cp, yp, 100, freq)
        out.append({"settle": list(settle), "maturity": list(mat), "coupon": cp, "yield": yp,
                    "freq": freq, "clean": f(clean), "dirty": f(dirty), "accrued": f(acc),
                    "macaulay": f(mac), "modified": f(mod)})
    return out


def misc_cases():
    dep = []
    for _ in range(30):
        cost, salv, life = r(rnd.uniform(1000, 90000)), r(rnd.uniform(0, 900)), rnd.randint(3, 12)
        year = rnd.randint(1, life)
        dep.append({"cost": cost, "salvage": salv, "life": life, "year": year,
                    "sl": f(fm.depreciation("sl", cost, salv, life, year)),
                    "syd": f(fm.depreciation("syd", cost, salv, life, year)),
                    "db": f(fm.depreciation("db", cost, salv, life, year))})
    st = []
    for _ in range(30):
        xs = [r(rnd.uniform(-50, 120)) for _ in range(rnd.randint(3, 12))]
        ys = [r(2.1 * x + rnd.uniform(-9, 9)) for x in xs]
        s1, rg = fm.stats_1v(xs), fm.regression(xs, ys)
        st.append({"xs": xs, "ys": ys, "mean": f(s1["mean"]), "sd_sample": f(s1["sd_sample"]),
                   "sd_pop": f(s1["sd_pop"]), "slope": f(rg["slope"]),
                   "intercept": f(rg["intercept"]), "r": f(rg["r"])})
    eff = [{"nominal": n, "m": m, "effective": f(fm.effective_rate(n, m))}
           for n in (1.5, 4, 6, 8.25, 12) for m in (1, 2, 4, 12, 365)]
    return dep, st, eff


if __name__ == "__main__":
    dep, st, eff = misc_cases()
    data = {"generator": "scripts/bank/cfa/fincalc_vectors.py", "seed": 20261111,
            "tvm": tvm_cases(), "cashflows": cashflow_cases(), "amortization": amort_cases(),
            "bonds": bond_cases(), "depreciation": dep, "statistics": st, "effective": eff,
            "published": [{"name": "Excel PRICE example (Microsoft documentation)",
                           "settle": [2008, 2, 15], "maturity": [2017, 11, 15], "coupon": 5.75,
                           "yield": 6.5, "freq": 2, "clean": 94.63436162}]}
    OUT.write_text(json.dumps(data) + "\n", encoding="utf-8")
    print({k: len(v) for k, v in data.items() if isinstance(v, list)})

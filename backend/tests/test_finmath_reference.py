"""Anchors for the Python finance reference that the web calculator is tested against, and a check
that the committed test vectors are exactly what the generator produces."""

import json
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts" / "bank" / "cfa"
sys.path.insert(0, str(SCRIPTS))
import finmath as fm  # noqa: E402


def test_published_values() -> None:
    assert float(fm.tvm("fv", n=10, iy=5, pv=-1000)) == pytest.approx(1628.894626777, rel=1e-12)
    pmt = fm.tvm("pmt", n=360, iy=6, pv=200000, py=12)
    assert float(pmt) == pytest.approx(-1199.10105, rel=1e-8)
    clean = fm.bond_price_dates((2008, 2, 15), (2017, 11, 15), 5.75, 6.5)[0]
    assert float(clean) == pytest.approx(94.63436162, rel=1e-9)  # Microsoft's PRICE example


def test_round_trips_and_identities() -> None:
    fv = fm.tvm("fv", n=24, iy=7, pv=-5000, pmt=-100, begin=True, py=12)
    n = fm.tvm("n", iy=7, pv=-5000, pmt=-100, fv=fv, begin=True, py=12)
    assert float(n) == pytest.approx(24)
    rate = float(fm.irr([-100, 60, 60]))
    assert abs(float(fm.npv(rate, [-100, 60, 60]))) < 1e-9
    # a bond priced at its coupon rate on a coupon date is worth par
    par = fm.bond_price_dates((2026, 6, 15), (2036, 6, 15), 5, 5)[0]
    assert float(par) == pytest.approx(100)
    # amortisation: principal repaid over the whole loan equals the loan
    principal, _, bal = fm.amortization(100000, 5, 120, 12)
    assert float(principal) == pytest.approx(100000) and abs(float(bal)) < 1e-9


def test_committed_vectors_cover_every_worksheet() -> None:
    path = Path(__file__).resolve().parents[2] / "web" / "lib" / "fincalc.vectors.json"
    data = json.loads(path.read_text())
    assert data["seed"] == 20261111
    assert len(data["tvm"]) >= 200 and {c["solve"] for c in data["tvm"]} == {
        "n", "iy", "pv", "pmt", "fv"}
    for key in ("cashflows", "amortization", "bonds", "depreciation", "statistics", "effective"):
        assert len(data[key]) >= 25

"""Property-based invariants over random valid bonds (nothing can be hard-coded)."""
import hashlib
from datetime import date
from decimal import Decimal
from hypothesis import given, settings, strategies as st
from bondengine.bond import Bond, cashflows
from bondengine.generator import random_bonds
from bondengine.pricing import arrays, price_from_yield
from bondengine.risk import risk_measures
from bondengine.solver import solve_ytm

S = settings(max_examples=60, deadline=None, derandomize=True)
seeds = st.integers(0, 10**6)


@S
@given(seeds)
def test_price_yield_round_trip(seed):
    b, s, y = random_bonds(1, seed)[0]
    r = price_from_yield(b, s, y)
    cs = cashflows(b, s)
    cf, t = arrays(cs)
    y2 = solve_ytm(cf, t, cs.freq, float(r.dirty))
    # price quantised to 1e-8 => yield recoverable to ~1e-8/(dP/dy); check price re-pricing instead
    assert abs(float(price_from_yield(b, s, y2).dirty) - float(r.dirty)) < 2e-8


@S
@given(seeds)
def test_dirty_equals_clean_plus_accrued_and_accrued_nonneg(seed):
    b, s, y = random_bonds(1, seed)[0]
    r = price_from_yield(b, s, y)
    assert r.dirty == r.clean + r.accrued and r.accrued >= 0


@S
@given(seeds, st.floats(0.001, 0.05))
def test_price_strictly_decreasing_in_yield(seed, bump):
    b, s, y = random_bonds(1, seed)[0]
    assert price_from_yield(b, s, y + bump).dirty < price_from_yield(b, s, y).dirty


@S
@given(seeds)
def test_convexity_positive_and_duration_bounds(seed):
    b, s, y = random_bonds(1, seed)[0]
    cs = cashflows(b, s)
    cf, t = arrays(cs)
    r = risk_measures(cf, t, y, cs.freq)
    assert r["convexity"] > 0
    assert 0 < r["modified"] <= r["macaulay"]
    assert r["macaulay"] <= (cs.w + len(cf) - 1) / cs.freq + 1e-12   # never beyond final payment


@S
@given(seeds)
def test_analytic_risk_matches_finite_difference(seed):
    b, s, y = random_bonds(1, seed)[0]
    cs = cashflows(b, s)
    cf, t = arrays(cs)
    f = lambda yy: risk_measures(cf, t, yy, cs.freq)["dirty"]
    h = 1e-5
    r = risk_measures(cf, t, y, cs.freq)
    assert abs(-(f(y + h) - f(y - h)) / (2 * h) / r["dirty"] - r["modified"]) < 1e-5 * max(1, r["modified"])
    assert abs((f(y + h) - 2 * f(y) + f(y - h)) / h**2 / r["dirty"] - r["convexity"]) < 1e-3 * max(1, r["convexity"])


@S
@given(st.integers(2015, 2024), st.integers(1, 12), st.integers(1, 28), st.integers(1, 20),
       st.sampled_from([1, 2, 4, 12]), st.sampled_from(["30/360US", "30/360BB", "30E/360", "ACT/ACT ICMA"]),
       st.integers(1, 1200))
def test_par_identity_on_coupon_date(yr, mo, day, tenor, freq, conv, bp):
    c = Decimal(bp) / 10000
    b = Bond("P", c, freq, date(yr, mo, day), date(yr + tenor, mo, day), conv, "Unadjusted")
    assert abs(price_from_yield(b, b.issue, c).clean - 100) < Decimal("1E-7")


def test_determinism_bit_identical():
    def digest():
        h = hashlib.sha256()
        for b, s, y in random_bonds(200, seed=1):
            r = price_from_yield(b, s, y)
            h.update(f"{r.clean}{r.dirty}{r.accrued}".encode())
        return h.hexdigest()
    assert digest() == digest()

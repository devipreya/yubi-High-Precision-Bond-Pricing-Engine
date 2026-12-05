from datetime import date
from decimal import Decimal
import pytest
from bondengine.bond import Bond, cashflows
from bondengine.pricing import arrays, price_from_yield
from bondengine.solver import yield_from_clean

B = Bond("T", Decimal("0.06"), 2, date(2025, 1, 15), date(2030, 1, 15), "30/360US", "Unadjusted")


def test_textbook_values():
    assert price_from_yield(B, date(2025, 1, 15), "0.06").clean == Decimal("100")
    assert abs(price_from_yield(B, date(2025, 1, 15), "0.05").clean - Decimal("104.3760")) < Decimal("0.0001")


def test_accrued_hand_calculation():
    # 85 days of 30/360 accrual on 6%: 100*0.06*85/360 (Apr 10 vs Jan 15 -> 85 days)
    r = price_from_yield(B, date(2025, 4, 10), "0.055")
    assert r.accrued == (Decimal(100) * Decimal("0.06") * 85 / 360).quantize(Decimal("1E-8"))
    assert r.dirty == r.clean + r.accrued


def test_zero_coupon_closed_form():
    z = Bond("Z", Decimal(0), 2, date(2025, 1, 15), date(2030, 1, 15), "ACT/365F", "Unadjusted")
    p = price_from_yield(z, date(2025, 1, 15), "0.07").clean
    assert abs(p - Decimal(100) / Decimal("1.035") ** 10) < Decimal("1E-7")


def test_short_stub_coupon_is_pro_rata():
    b = Bond("S", Decimal("0.08"), 2, date(2025, 3, 10), date(2027, 1, 15), "30/360US", "Unadjusted")
    cs = cashflows(b, date(2025, 3, 10))
    assert abs(cs.amounts[0] - Decimal(100) * Decimal("0.08") * 125 / 360) < Decimal("1E-20")   # 3/10 -> 7/15 = 125 days
    assert cs.amounts[1] == Decimal("4")


def test_settlement_on_coupon_date_has_zero_accrued():
    assert price_from_yield(B, date(2026, 1, 15), "0.05").accrued == 0


def test_bad_inputs():
    with pytest.raises(ValueError):
        price_from_yield(B, date(2030, 1, 15), "0.05")      # at maturity
    with pytest.raises(ValueError):
        price_from_yield(B, date(2024, 1, 1), "0.05")       # before issue
    with pytest.raises(ValueError):
        price_from_yield(B, date(2025, 1, 15), "-5")        # base <= 0
    with pytest.raises(ValueError):
        yield_from_clean(B, date(2025, 1, 15), "1e40")       # unattainable price


ql = pytest.importorskip("QuantLib", reason="optional independent oracle")


@pytest.mark.parametrize("settle,y", [("2025-01-15", 0.05), ("2025-04-10", 0.0725),
                                      ("2026-10-01", 0.031), ("2029-12-31", 0.09)])
def test_against_quantlib(settle, y):
    s = date.fromisoformat(settle)
    ql_d = lambda d: ql.Date(d.day, d.month, d.year)
    ql.Settings.instance().evaluationDate = ql_d(s)
    sched = ql.Schedule(ql_d(B.issue), ql_d(B.maturity), ql.Period(ql.Semiannual), ql.NullCalendar(),
                        ql.Unadjusted, ql.Unadjusted, ql.DateGeneration.Backward, False)
    dc = ql.Thirty360(ql.Thirty360.BondBasis)
    bond = ql.FixedRateBond(0, 100.0, sched, [0.06], dc, ql.Unadjusted, 100.0)
    rate = ql.InterestRate(y, dc, ql.Compounded, ql.Semiannual)
    mine = price_from_yield(B, s, y)
    assert abs(float(mine.clean) - ql.BondFunctions.cleanPrice(bond, rate, ql_d(s))) < 1e-6
    assert abs(float(mine.accrued) - bond.accruedAmount(ql_d(s))) < 1e-6
    # solver round trip against QuantLib's own YTM
    qy = ql.BondFunctions.bondYield(bond, ql.BondPrice(float(mine.clean), ql.BondPrice.Clean), dc, ql.Compounded, ql.Semiannual, ql_d(s))
    assert abs(yield_from_clean(B, s, mine.clean) - qy) < 1e-8

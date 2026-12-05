from datetime import date
from decimal import Decimal
import numpy as np
import pytest
from bondengine.bond import Bond
from bondengine.elasticity import fit_loglog, synthetic_rfq

B = Bond("E", Decimal("0.07"), 2, date(2024, 1, 15), date(2034, 1, 15), "30/360US", "Unadjusted")


def test_recovers_known_power_law():
    p = np.linspace(90, 110, 200)
    f = fit_loglog(p, 5e6 * p ** -2.5)
    assert abs(f.eps + 2.5) < 1e-9 and f.r2 > 0.999999


def test_yield_based_demand_ties_to_duration():
    d = synthetic_rfq(B, date(2025, 1, 15), 0.07, beta=40, n=2000, noise=0.05)
    f = fit_loglog(d["price"], d["qty"])
    assert f.eps < 0                                                     # demand falls as price rises
    assert abs(f.eps - d["theory_eps"]) < 0.1 * abs(d["theory_eps"])     # duration link holds
    assert f.ci95[0] < f.eps < f.ci95[1]


def test_longer_duration_means_less_price_elastic():
    short = Bond("S", Decimal("0.07"), 2, date(2024, 1, 15), date(2028, 1, 15), "30/360US", "Unadjusted")
    es = fit_loglog(*(lambda d: (d["price"], d["qty"]))(synthetic_rfq(short, date(2025, 1, 15), 0.07)))
    el = fit_loglog(*(lambda d: (d["price"], d["qty"]))(synthetic_rfq(B, date(2025, 1, 15), 0.07)))
    assert abs(es.eps) > abs(el.eps)


def test_rejects_degenerate_input():
    with pytest.raises(ValueError):
        fit_loglog(np.array([100.0, 100.0, 100.0]), np.array([1.0, 2.0, 3.0]))

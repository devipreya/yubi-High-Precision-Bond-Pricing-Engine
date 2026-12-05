import numpy as np
from bondengine.batch import Batch
from bondengine.bond import cashflows
from bondengine.generator import random_bonds
from bondengine.pricing import arrays, price_from_yield
from bondengine.risk import risk_measures

DATA = random_bonds(400, seed=2024)
B = Batch([(b, s) for b, s, _ in DATA])
Y = np.array([y for *_, y in DATA])


def test_scalar_vector_price_parity():
    ref = np.array([float(price_from_yield(b, s, y).clean) for b, s, y in DATA])
    assert np.max(np.abs(B.clean(Y) - ref)) < 2e-8      # float64 vs 50-digit Decimal (+1e-8 quantum)


def test_vector_solver_recovers_yields():
    y2 = B.solve(B.clean(Y))
    assert np.max(np.abs(y2 - Y)) < 1e-9


def test_vector_risk_matches_scalar():
    r = B.risk(Y)
    for i in (0, 57, 199, 399):
        b, s, y = DATA[i]
        cf, t = arrays(cashflows(b, s))
        sr = risk_measures(cf, t, y, int(B.f[i]))
        for k in ("macaulay", "modified", "convexity", "dv01"):
            assert abs(r[k][i] - sr[k]) < 1e-9 * max(1, abs(sr[k]))


def test_batch_is_deterministic():
    assert np.array_equal(B.clean(Y), B.clean(Y))

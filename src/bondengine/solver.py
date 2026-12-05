"""Yield-to-maturity solver: Newton step safeguarded by a bisection bracket
(guaranteed convergence because price is strictly decreasing in yield)."""
from __future__ import annotations
from datetime import date
from decimal import Decimal
import numpy as np
from .bond import Bond, cashflows
from .pricing import arrays


def solve_ytm(cf: np.ndarray, t: np.ndarray, f: int, target_dirty: float,
              tol: float = 1e-14, max_iter: int = 200) -> float:
    lo, hi = -f * 0.999, 10.0
    p = lambda y: float(np.sum(cf * (1 + y / f) ** -t))
    if not (p(hi) <= target_dirty <= p(lo)):
        raise ValueError("price outside attainable range for yields in (-99.9%, 1000%)")
    y = 0.05
    for _ in range(max_iter):
        b = 1 + y / f
        val = float(np.sum(cf * b ** -t)) - target_dirty
        if val > 0:
            lo = y
        else:
            hi = y
        slope = float(-np.sum(cf * t * b ** (-t - 1)) / f)
        ny = y - val / slope if slope != 0 else (lo + hi) / 2
        if not (lo < ny < hi):
            ny = (lo + hi) / 2
        if abs(ny - y) < tol:
            return ny
        y = ny
    return y


def yield_from_clean(bond: Bond, settle: date, clean: Decimal | float | str) -> float:
    cs = cashflows(bond, settle)
    cf, t = arrays(cs)
    return solve_ytm(cf, t, cs.freq, float(Decimal(str(clean)) + cs.accrued))

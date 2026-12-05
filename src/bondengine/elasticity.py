"""Price elasticity of demand, tied to bond price sensitivity.

Model: investors respond to YIELD:  ln Q = a + beta * (y - y0)   (beta > 0: more yield, more demand).
Since dln(P)/dy = -ModDur, a log-log regression of quantity on price recovers
    eps = dlnQ/dlnP = -beta / ModDur * (clean/dirty)       (negative; |eps| shrinks with duration)
This is a LOCAL elasticity (valid near y0); the synthetic RFQ generator is an explicit assumption."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date
import numpy as np
from .bond import Bond, cashflows
from .pricing import arrays, dirty_float
from .risk import risk_measures


@dataclass(frozen=True)
class Fit:
    eps: float
    se: float
    ci95: tuple[float, float]
    r2: float
    n: int


def fit_loglog(price: np.ndarray, qty: np.ndarray) -> Fit:
    x, yv = np.log(np.asarray(price, float)), np.log(np.asarray(qty, float))
    n = len(x)
    if n < 3 or np.ptp(x) == 0:
        raise ValueError("need >= 3 observations with varying price")
    X = np.column_stack([np.ones(n), x])
    coef, *_ = np.linalg.lstsq(X, yv, rcond=None)
    res = yv - X @ coef
    s2 = res @ res / (n - 2)
    se = float(np.sqrt(s2 / ((x - x.mean()) ** 2).sum()))
    r2 = float(1 - (res @ res) / ((yv - yv.mean()) ** 2).sum())
    e = float(coef[1])
    return Fit(e, se, (e - 1.96 * se, e + 1.96 * se), r2, n)


def synthetic_rfq(bond: Bond, settle: date, y0: float, beta: float = 40.0, n: int = 400,
                  spread_bp: float = 60.0, noise: float = 0.10, seed: int = 7) -> dict:
    """Seeded RFQ sample: quoted clean prices from yields y0 +/- spread, lognormal demand noise."""
    rng = np.random.default_rng(seed)
    cs = cashflows(bond, settle)
    cf, t = arrays(cs)
    ys = y0 + rng.uniform(-spread_bp, spread_bp, n) / 1e4
    clean = np.array([dirty_float(cf, t, y, cs.freq) for y in ys]) - float(cs.accrued)
    qty = 1e6 * np.exp(beta * (ys - y0) + rng.normal(0, noise, n))
    r = risk_measures(cf, t, y0, cs.freq)
    theory = -beta / r["modified"] * (dirty_float(cf, t, y0, cs.freq) - float(cs.accrued)) / r["dirty"]
    return {"price": clean, "qty": qty, "theory_eps": float(theory), "mod_duration": r["modified"]}

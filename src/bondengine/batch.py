"""Vectorised batch engine. Cash flows are built once with the exact scalar code
(so schedules/day-counts are identical), then priced/solved as padded matrices."""
from __future__ import annotations
from datetime import date
import numpy as np
from .bond import Bond, cashflows


class Batch:
    def __init__(self, items: list[tuple[Bond, date]]):
        sets = [cashflows(b, s) for b, s in items]
        n, m = len(sets), max(len(c.amounts) for c in sets)
        self.cf = np.zeros((n, m))
        self.t = np.zeros((n, m))
        for i, c in enumerate(sets):
            k = len(c.amounts)
            self.cf[i, :k] = [float(a) for a in c.amounts]
            self.t[i, :k] = float(c.w) + np.arange(k)
        self.f = np.array([c.freq for c in sets], dtype=float)
        self.accrued = np.array([float(c.accrued) for c in sets])

    def dirty(self, y: np.ndarray) -> np.ndarray:
        b = 1.0 + y / self.f
        return (self.cf * b[:, None] ** -self.t).sum(axis=1)

    def clean(self, y: np.ndarray) -> np.ndarray:
        return self.dirty(y) - self.accrued

    def solve(self, clean: np.ndarray, tol: float = 1e-13, max_iter: int = 100) -> np.ndarray:
        """Vectorised bracketed Newton for YTM on an active set (converged rows drop out)."""
        target = clean + self.accrued
        n = len(target)
        lo, hi = -0.999 * self.f, np.full(n, 10.0)
        last = self.t.max(axis=1)
        coupon_pa = self.cf[:, 0] * self.f                       # rough annual coupon per 100
        red = 100.0
        y = np.clip((coupon_pa + (red - target) / np.maximum(last / self.f, 0.25))
                    / ((red + target) / 2), -0.5, 1.0)           # approximate-YTM start
        act = np.arange(n)
        for _ in range(max_iter):
            if act.size == 0:
                break
            ya, f, cf, t = y[act], self.f[act], self.cf[act], self.t[act]
            b = 1.0 + ya / f
            val = (cf * b[:, None] ** -t).sum(axis=1) - target[act]
            lo[act] = np.where(val > 0, ya, lo[act])
            hi[act] = np.where(val <= 0, ya, hi[act])
            slope = -(cf * t * b[:, None] ** (-t - 1)).sum(axis=1) / f
            with np.errstate(divide="ignore", invalid="ignore"):
                ny = ya - val / slope
            bad = ~np.isfinite(ny) | (ny <= lo[act]) | (ny >= hi[act])
            ny = np.where(bad, (lo[act] + hi[act]) / 2, ny)
            y[act] = ny
            act = act[np.abs(ny - ya) >= tol]
        return y

    def risk(self, y: np.ndarray) -> dict[str, np.ndarray]:
        b = 1.0 + y / self.f
        pv = self.cf * b[:, None] ** -self.t
        P = pv.sum(axis=1)
        mac = (self.t / self.f[:, None] * pv).sum(axis=1) / P
        mod = mac / b
        conv = (self.cf * self.t * (self.t + 1) * b[:, None] ** (-self.t - 2)).sum(axis=1) / self.f ** 2 / P
        return {"macaulay": mac, "modified": mod, "convexity": conv, "dv01": mod * P * 1e-4}

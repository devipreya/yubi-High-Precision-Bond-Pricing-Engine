"""Analytic risk measures (closed form, no bumping)."""
from __future__ import annotations
import numpy as np


def risk_measures(cf: np.ndarray, t: np.ndarray, y: float, f: int) -> dict:
    b = 1 + y / f
    pv = cf * b ** -t
    P = pv.sum()
    mac = float((t / f * pv).sum() / P)                       # years
    mod = mac / b
    conv = float((cf * t * (t + 1) * b ** (-t - 2)).sum() / (f * f) / P)
    return {"dirty": float(P), "macaulay": mac, "modified": mod, "convexity": conv,
            "dv01": mod * float(P) * 1e-4}                     # per 100 face, per 1bp

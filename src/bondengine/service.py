"""Pure functions behind the CLI and the dashboard API (no I/O)."""
from __future__ import annotations
import json, time
from datetime import date
from decimal import Decimal
from pathlib import Path
import numpy as np
from .batch import Batch
from .bond import Bond, cashflows
from .elasticity import fit_loglog, synthetic_rfq
from .generator import random_bonds
from .pricing import arrays, dirty_float, price_from_yield
from .risk import risk_measures
from .solver import yield_from_clean, solve_ytm

SAMPLE = Path(__file__).resolve().parents[2] / "data" / "sample_bonds.json"


def load_sample(path: Path | str = SAMPLE) -> list[dict]:
    d = json.loads(Path(path).read_text())
    return d["bonds"] if isinstance(d, dict) else d


def price_request(req: dict) -> dict:
    """req: bond fields + settle + exactly one of yield / clean."""
    bond = Bond.from_dict(req)
    settle = date.fromisoformat(req["settle"])
    if (req.get("yield") in (None, "")) == (req.get("clean") in (None, "")):
        raise ValueError("provide exactly one of 'yield' or 'clean'")
    cs = cashflows(bond, settle)
    if req.get("yield") not in (None, ""):
        y = float(Decimal(str(req["yield"])))
        r = price_from_yield(bond, settle, req["yield"])
    else:
        y = yield_from_clean(bond, settle, req["clean"])
        r = price_from_yield(bond, settle, repr(y))
    cf, t = arrays(cs)
    risk = risk_measures(cf, t, y, cs.freq)
    lo, hi = max(y - 0.03, -cs.freq * 0.9), y + 0.03
    ys = np.linspace(lo, hi, 61)
    curve = [{"y": float(v), "clean": dirty_float(cf, t, float(v), cs.freq) - float(cs.accrued)} for v in ys]
    return {"id": bond.id, "settle": settle.isoformat(), "yield": y,
            "clean": str(r.clean), "dirty": str(r.dirty), "accrued": str(r.accrued),
            "risk": {k: risk[k] for k in ("macaulay", "modified", "convexity", "dv01")},
            "cashflows": [{"date": d.isoformat(), "amount": float(a),
                           "pv": float(a) * (1 + y / cs.freq) ** -(float(cs.w) + i)}
                          for i, (d, a) in enumerate(zip(cs.pay_dates, cs.amounts))],
            "curve": curve}


def elasticity_request(req: dict) -> dict:
    p = price_request({**req, "yield": req.get("yield", "0.07")})
    bond, settle = Bond.from_dict(req), date.fromisoformat(req["settle"])
    beta = float(req.get("beta", 40))
    d = synthetic_rfq(bond, settle, p["yield"], beta=beta, n=int(req.get("n", 400)),
                      seed=int(req.get("seed", 7)))
    f = fit_loglog(d["price"], d["qty"])
    idx = np.linspace(0, len(d["price"]) - 1, min(160, len(d["price"]))).astype(int)
    xs = np.array([d["price"].min(), d["price"].max()])
    x0 = np.log(d["price"]); y0 = np.log(d["qty"])
    icpt = y0.mean() - f.eps * x0.mean()
    return {"eps": f.eps, "se": f.se, "ci95": f.ci95, "r2": f.r2, "n": f.n,
            "theory_eps": d["theory_eps"], "mod_duration": d["mod_duration"], "beta": beta,
            "points": [{"p": float(d["price"][i]), "q": float(d["qty"][i])} for i in idx],
            "line": [{"p": float(x), "q": float(np.exp(icpt + f.eps * np.log(x)))} for x in xs]}


def benchmark(n: int = 20000, seed: int = 11) -> dict:
    data = random_bonds(n, seed)
    t0 = time.perf_counter(); B = Batch([(b, s) for b, s, _ in data]); t_build = time.perf_counter() - t0
    Y = np.array([y for *_, y in data])
    ts = []
    for _ in range(5):
        t0 = time.perf_counter(); B.clean(Y); ts.append(time.perf_counter() - t0)
    t0 = time.perf_counter(); y2 = B.solve(B.clean(Y)); t_solve = time.perf_counter() - t0
    t0 = time.perf_counter(); B.risk(Y); t_risk = time.perf_counter() - t0
    m = min(500, n)
    t0 = time.perf_counter()
    ref = np.array([float(price_from_yield(b, s, y).clean) for b, s, y in data[:m]])
    t_ref = (time.perf_counter() - t0) / m
    lat = []
    for b, s, y in data[:300]:
        t0 = time.perf_counter(); price_from_yield(b, s, y); lat.append((time.perf_counter() - t0) * 1e6)
    pr = min(ts)
    return {"n": n, "build_s": t_build, "price_s": pr, "solve_s": t_solve, "risk_s": t_risk,
            "price_per_sec": n / pr, "solve_per_sec": n / t_solve,
            "scalar_decimal_us": t_ref * 1e6, "speedup_vs_scalar": t_ref * n / pr,
            "parity_max_abs_err": float(np.max(np.abs(B.clean(Y)[:m] - ref))),
            "yield_roundtrip_max_err": float(np.max(np.abs(y2 - Y))),
            "scalar_latency_us": {"p50": float(np.percentile(lat, 50)), "p95": float(np.percentile(lat, 95)),
                                  "p99": float(np.percentile(lat, 99))}}


def sample_table(path=SAMPLE) -> list[dict]:
    out = []
    for d in load_sample(path):
        r = price_request(d)
        out.append({"id": d["id"], "name": d.get("name", ""), "coupon": d["coupon"], "maturity": d["maturity"],
                    "daycount": d.get("daycount"), "freq": d["freq"], "yield": r["yield"], "clean": r["clean"],
                    "dirty": r["dirty"], "accrued": r["accrued"], **r["risk"], "request": d})
    return out

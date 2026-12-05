# Problem 1 – High-Precision Bond Pricing Engine

Deterministic bond pricing with exact day-count/schedule arithmetic, a 50-digit `Decimal`
reference pricer, a vectorised NumPy batch path, analytic risk, a yield solver, a price-elasticity
model, and a web dashboard. Python 3.12, one runtime dependency (NumPy), everything else is stdlib.

![Dashboard: Pricer tab](data/dashboard1.png)

## Run it (one command)

```bash
docker build -t bondengine . && docker run --rm bondengine
```
Builds the pinned image, runs all 35 tests, then the demo and benchmark on the sample data (~30-40 s; limit is 3 min).

## Run the pieces separately (Docker)

| What | Command |
|---|---|
| Tests only | `docker run --rm bondengine python -m pytest tests -q` |
| Demo + benchmark only | `docker run --rm bondengine python -m bondengine demo` |
| Bigger benchmark (100k bonds) | `docker run --rm bondengine python -m bondengine demo --n 100000` |
| **Dashboard** | `docker run --rm -p 8000:8000 bondengine python -m bondengine serve --host 0.0.0.0` then open http://localhost:8000 |
| Price **your own** bonds | `docker run --rm -v "${PWD}:/work" bondengine python -m bondengine price-file /work/my_bonds.json` (same fields as `data/sample_bonds.json`) |

## Without Docker (optional)
Linux/Mac/WSL: `make run` (also `make test`, `make demo`, `make dashboard`, `make price FILE=...`, `make clean`).
Otherwise: `pip install -r requirements.txt`, set `PYTHONPATH=src` (PowerShell: `$env:PYTHONPATH="src"`), then
`python -m pytest tests -q`, `python -m bondengine demo`, `python -m bondengine serve`.

## Execution flow

```
term sheet (Bond)
   └─ schedule.generate()      backward from maturity, EOM, short/long stub, business-day adjust
        └─ bond.cashflows()    exact Fraction year-fractions -> Decimal coupons, accrued, w
             ├─ pricing.py     Decimal reference: dirty = Σ CF_k /(1+y/f)^(w+k), clean = dirty − accrued
             ├─ solver.py      YTM: Newton step inside a bisection bracket (always converges)
             ├─ risk.py        Macaulay, modified, convexity, DV01 (closed form)
             ├─ batch.py       padded-matrix NumPy pricer / solver / risk for 10^4–10^5 bonds
             └─ elasticity.py  log-log demand fit, tied to modified duration
service.py → server.py (JSON API + dashboard) / cli.py
```

## Layout
```
src/bondengine/  daycount calendars schedule bond pricing solver risk batch elasticity generator service server cli static/index.html
tests/           daycount, schedule, golden+QuantLib oracle, property-based invariants, batch parity, elasticity
data/            sample_bonds.json (illustrative term sheets)
```

## Conventions (so results are reproducible)
Street yield with periodic compounding at the coupon frequency; prices per 100 face; money rounded
with `ROUND_HALF_EVEN` to 1e-8 and `dirty == clean + accrued` holds exactly after rounding.
Day counts: 30/360US, 30/360BB, 30E/360, ACT/360, ACT/365F, ACT/ACT ISDA, ACT/ACT ICMA.
Holiday calendars (`IN`, `US`) are small illustrative fixed-date lists; replace for production.

## Scope notes
- "Market data" is treated as a quoted yield or clean price per bond (price -> yield and yield -> price). A yield-curve input is not built.
- Out of scope for this submission: callable/putable, amortising and floating-rate bonds, and real holiday calendars.
- Elasticity uses a seeded synthetic RFQ generator (see SUBMISSION.md section 4); it is a local model, not real demand data.
- `QuantLib` is an *optional* independent oracle (`requirements-oracle.txt`); its tests skip if it cannot install.
# Problem 1 – High-Precision Bond Pricing Engine

**Candidate Name:** Devipreya R \
**Institution & Roll Identifier:** Vit Chennai & 23BRS1140 \
**GitHub Repository Link:** https://github.com/devipreya/yubi-High-Precision-Bond-Pricing-Engine \
**Target Commit Hash:** ceab6d1b28b63d16c744cf7e765f155b1b8e42d2 \

## 1. Problem Definition
A deterministic, fast pricer for fixed-coupon bonds: build schedules from term-sheet conventions, count days,
price (clean/dirty/accrued), invert a quoted price to yield, measure risk, and estimate price elasticity of demand.
"Market data" is taken as a quoted yield or clean price per bond. Same input gives bit-identical output.

## 2. Solution Approach
1. Enter a term sheet (dashboard, JSON file or API), a settlement date, and a yield or clean price.
2. The engine returns prices, yield, duration, convexity, DV01, a price-yield curve and cash flows.
3. Batch/portfolio paths price thousands of bonds; the elasticity tab fits demand against price.

Trade-offs: **exact Fraction/Decimal reference, float64 batch.** Batch is hundreds of times faster and agrees to
5e-9 (the rounding quantum): numerically equal, not bit-equal. **Street (periodic) yield** over continuous
compounding: it is the market convention and matches QuantLib.

## 3. User Interface
Single-page dashboard (stdlib server, light/dark): term-sheet form, price readout, yield slider along the
price-yield curve, cash-flow bars, portfolio table, elasticity scatter, live benchmark panel.

## 4. System Architecture & Technical Approach
**Pricing:** dirty = Σ CF_k·(1+y/f)^−(w+k); w = 1 − elapsed/period in the bond's day-count; clean = dirty − accrued.
Year fractions are `Fraction`s, so no float error enters before discounting; short first stubs are pro-rated.
**Solver:** price is strictly decreasing and convex in y, so Newton inside a bisection bracket always converges
(a hybrid, not Brent's method). **Risk:** closed-form Macaulay, modified, convexity, DV01.
**Batch:** cash flows built once, then padded matrices; the solver iterates only on unconverged rows.
**Elasticity:** assume demand responds to yield, ln Q = a + β(y−y₀). Since dlnP/dy = −ModDur, the log-log
elasticity is ε = −β/ModDur·(clean/dirty); OLS recovers it with a 95% CI. *Assumption: demand data is synthetic,
seeded, and the model is local (±60 bp).*

## 5. Invariants, Concurrency & Edge Conditions
35 tests, zero warnings (RuntimeWarnings are configured as errors). Property tests (60 derandomised random bonds each):
price–yield round trip; price decreasing in yield; dirty = clean + accrued (exact); convexity > 0; modified ≤
Macaulay ≤ time to last payment; analytic risk = finite differences; par identity (30/360, ICMA); bit-identical
reruns; scalar/batch parity; **QuantLib 1.44** agreement (price, accrued, YTM) at four settlement dates.
Edge cases: Feb 28/29, 31st, leap years, ISDA year split, EOM rolling, month-end business-day rules, stubs,
zero-coupon, settlement on a coupon date/at maturity/before issue, unattainable prices, bad API input.
**Mutation check:** five injected bugs were all caught.
Concurrency: engine is pure and stateless; server shares no mutable state (not load-tested).

## 6. Empirical Benchmarks
Environment: Docker Desktop on Windows, 12 logical CPUs (code is single-threaded), 3.9 GB RAM, Python 3.12.3,
NumPy 2.5.4. Data: seeded random bonds (1–30y, all conventions). Ranges: three 20,000-bond runs; one 100,000 run.

| Metric | Result |
|---|---|
| Full `docker run` (tests + demo + benchmark) | 31–38 s (limit 180 s); cold build 68 s |
| Batch repricing | 136k–182k bonds/s |
| Batch YTM solve | 1.3k–3.8k bonds/s; round-trip error ≤1.2e-13 |
| Scalar Decimal latency | p50 1.9–4.5 ms, p99 27–54 ms |
| Batch vs scalar | 560–2,300× (noisy baseline); max price gap 5.0e-9 |
| Exact cash-flow build | 17–22 s per 20k; 67 s per 100k (~1,500 bonds/s) |
| Elasticity (β=40) | fitted −6.11, CI (−6.52, −5.69), theory −6.13 |

## 7. Trade-Off Analysis & Scalability Limits
Bottleneck is exact cash-flow construction, not pricing: at 200k bonds (10× the 20k size) the build alone is
roughly 2–3 minutes single-core. Padded tables (monthly 30y = 360 columns) need ~1.2 GB before temporaries
(estimate), straining a 3.9 GB container. Remediation: cache schedules, process pool, Rust/Numba construction,
ragged (CSR) layout. Out of scope: yield curves, real holiday calendars, callable, amortising and
floating-rate bonds.

## 8. AI Assistance Audit Log
Tool used: Claude (Anthropic). Flaws found and fixed:
1. **Rounding bug:** clean, dirty and accrued were rounded independently, so dirty ≠ clean + accrued by 1e-8.
   Caught by a test; fix: round accrued and clean, define dirty as their exact sum.
2. **Wrong test oracle:** a 30E/360 expectation (62) was wrong; hand calculation gives 61.
3. **Slow solver:** fixed 5% start and iterating converged rows; an approximate-YTM start plus an active
   set made it about 4× faster.
4. **Vacuous mutation run:** broken shell escaping applied no mutation; rewritten in Python.
5. **Overflow warning:** the solver's bracket test at y ≈ −12 overflowed to infinity. Found via `pytest -W error`;
   fixed with a scoped `np.errstate`; RuntimeWarnings now fail the suite.
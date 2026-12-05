"""CLI: demo | serve | price-file | bench"""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
from . import service


def _table(rows):
    print(f"{'bond':26}{'yield%':>8}{'clean':>13}{'accrued':>11}{'dirty':>13}{'ModDur':>8}{'Convx':>9}{'DV01':>9}")
    for r in rows:
        print(f"{r['id']:26}{r['yield']*100:8.3f}{float(r['clean']):13.6f}{float(r['accrued']):11.6f}"
              f"{float(r['dirty']):13.6f}{r['modified']:8.3f}{r['convexity']:9.2f}{r['dv01']:9.5f}")


def cmd_demo(a):
    rows = service.sample_table()
    print("== Sample portfolio ==")
    _table(rows)
    print("\n== Elasticity (synthetic RFQ, beta=40) ==")
    e = service.elasticity_request({**rows[0]["request"], "yield": str(rows[0]["yield"])})
    print(f"fitted eps={e['eps']:.3f}  95% CI=({e['ci95'][0]:.3f},{e['ci95'][1]:.3f})  "
          f"theory(-beta/ModDur)={e['theory_eps']:.3f}  R2={e['r2']:.3f}")
    print(f"\n== Benchmark (n={a.n}) ==")
    b = service.benchmark(a.n)
    for k, v in b.items():
        if k != "scalar_latency_us":
            print(f"  {k:26}{v:.6g}" if isinstance(v, float) else f"  {k:26}{v}")
    print("scalar latency (us):", {k: round(v, 1) for k, v in b["scalar_latency_us"].items()})
    out = Path(a.out); out.mkdir(exist_ok=True)
    (out / "report.json").write_text(json.dumps({"portfolio": [{k: v for k, v in r.items() if k != "request"} for r in rows],
                                                 "elasticity": {k: v for k, v in e.items() if k not in ("points", "line")},
                                                 "benchmark": b}, indent=1, default=str))
    print(f"\nWrote {out/'report.json'}.  Dashboard: make dashboard")


def cmd_price_file(a):
    rows = service.sample_table(a.file)
    json.dump([{k: v for k, v in r.items() if k != "request"} for r in rows], sys.stdout, indent=1, default=str)
    print()


def main(argv=None):
    p = argparse.ArgumentParser(prog="bondengine")
    s = p.add_subparsers(dest="cmd", required=True)
    d = s.add_parser("demo"); d.add_argument("--n", type=int, default=20000); d.add_argument("--out", default="artifacts")
    d.set_defaults(fn=cmd_demo)
    v = s.add_parser("serve"); v.add_argument("--host", default="127.0.0.1"); v.add_argument("--port", type=int, default=8000)
    v.set_defaults(fn=lambda a: __import__("bondengine.server", fromlist=["serve"]).serve(a.host, a.port))
    f = s.add_parser("price-file", help="price any JSON file of bonds (fields as in data/sample_bonds.json)")
    f.add_argument("file"); f.set_defaults(fn=cmd_price_file)
    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()

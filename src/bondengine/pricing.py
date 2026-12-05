"""Reference (scalar) pricer in 50-digit Decimal + float helpers used by solver/risk.
Convention: street yield, periodic compounding at the coupon frequency,
dirty = sum CF_k / (1 + y/f)^(w + k), clean = dirty - accrued."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_EVEN, Decimal, localcontext
import numpy as np
from .bond import PREC, Bond, CashflowSet, _dec, cashflows

Q8 = Decimal("1E-8")


@dataclass(frozen=True)
class PriceResult:
    clean: Decimal
    dirty: Decimal
    accrued: Decimal


def q(x: Decimal, quantum: Decimal = Q8) -> Decimal:
    """Explicit money rounding: banker's rounding to `quantum`."""
    return x.quantize(quantum, rounding=ROUND_HALF_EVEN)


def dirty_decimal(cs: CashflowSet, y: Decimal) -> Decimal:
    with localcontext() as c:
        c.prec = PREC
        base = 1 + y / cs.freq
        if base <= 0:
            raise ValueError("yield too negative: 1 + y/f must be > 0")
        w = _dec(cs.w)
        return sum((cf * base ** -(w + k) for k, cf in enumerate(cs.amounts)), Decimal(0))


def price_from_yield(bond: Bond, settle: date, y: Decimal | float | str) -> PriceResult:
    cs = cashflows(bond, settle)
    d = dirty_decimal(cs, Decimal(str(y)))
    acc = q(cs.accrued)
    clean = q(d - cs.accrued)
    return PriceResult(clean, clean + acc, acc)     # identity dirty == clean + accrued holds exactly


# ---- float helpers -------------------------------------------------------
def arrays(cs: CashflowSet) -> tuple[np.ndarray, np.ndarray]:
    cf = np.array([float(a) for a in cs.amounts])
    t = float(cs.w) + np.arange(len(cf))
    return cf, t


def dirty_float(cf: np.ndarray, t: np.ndarray, y: float, f: int) -> float:
    return float(np.sum(cf * (1.0 + y / f) ** -t))

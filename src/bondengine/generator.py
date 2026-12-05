"""Seeded random-but-valid bond generator (proves nothing is hard-coded)."""
from __future__ import annotations
from datetime import date, timedelta
from decimal import Decimal
import numpy as np
from .bond import Bond
from .calendars import BDCS, FIXED_HOLIDAYS
from .daycount import CONVENTIONS
from .schedule import add_months


def random_bonds(n: int, seed: int = 42) -> list[tuple[Bond, date, float]]:
    """Returns (bond, settlement, yield) triples."""
    rng = np.random.default_rng(seed)
    out = []
    for i in range(n):
        issue = date(2012, 1, 1) + timedelta(days=int(rng.integers(0, 365 * 13)))
        tenor = int(rng.integers(1, 31))
        maturity = add_months(issue, 12 * tenor + int(rng.integers(0, 12)), bool(rng.integers(0, 2)))
        settle = issue + timedelta(days=int(rng.integers(0, (maturity - issue).days - 1)))
        coupon = Decimal(int(rng.integers(0, 1301))) / Decimal(10000)
        b = Bond(f"RND{i:06d}", coupon, int(rng.choice([1, 2, 4, 12])), issue, maturity,
                 str(rng.choice(CONVENTIONS)), str(rng.choice(BDCS)),
                 str(rng.choice(list(FIXED_HOLIDAYS))), bool(rng.integers(0, 2)))
        out.append((b, settle, float(rng.uniform(0.005, 0.14))))
    return out

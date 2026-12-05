"""Coupon schedule generation (backward from maturity, short/long first stub, EOM)."""
from __future__ import annotations
import calendar as _cal
from dataclasses import dataclass
from datetime import date
from .calendars import adjust


@dataclass(frozen=True)
class Period:
    start: date        # accrual start (issue date for a stub first period)
    end: date          # unadjusted coupon date
    ref_start: date    # notional regular-period start (== start unless stub)
    pay_date: date     # business-day-adjusted payment date


def add_months(anchor: date, n: int, eom: bool) -> date:
    """Anchor-based month shift (no drift). eom keeps month-end anchors on month-end."""
    m = anchor.year * 12 + anchor.month - 1 + n
    y, mo = divmod(m, 12)
    mo += 1
    last = _cal.monthrange(y, mo)[1]
    if eom and anchor.day == _cal.monthrange(anchor.year, anchor.month)[1]:
        return date(y, mo, last)
    return date(y, mo, min(anchor.day, last))


def generate(issue: date, maturity: date, freq: int, bdc: str = "Unadjusted",
             cal: str = "NONE", eom: bool = False) -> list[Period]:
    if freq not in (1, 2, 4, 12):
        raise ValueError("freq must be 1, 2, 4 or 12")
    if maturity <= issue:
        raise ValueError("maturity must be after issue")
    step = 12 // freq
    dates, k = [maturity], 1
    while True:
        d = add_months(maturity, -step * k, eom)
        if d <= issue:
            break
        dates.append(d)
        k += 1
    dates.reverse()
    starts = [issue] + dates[:-1]
    refs = [d] + dates[:-1]           # d = first notional date at or before issue
    return [Period(s, e, r, adjust(e, bdc, cal)) for s, e, r in zip(starts, dates, refs)]

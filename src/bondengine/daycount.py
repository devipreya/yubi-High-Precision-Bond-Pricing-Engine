"""Day-count conventions. Year fractions are exact rationals (fractions.Fraction),
so no binary-float error enters until a caller explicitly converts."""
from __future__ import annotations
import calendar as _cal
from datetime import date
from fractions import Fraction

CONVENTIONS = ("30/360US", "30/360BB", "30E/360", "ACT/360", "ACT/365F",
               "ACT/ACT ISDA", "ACT/ACT ICMA")


def _is_feb_eom(d: date) -> bool:
    return d.month == 2 and d.day == _cal.monthrange(d.year, 2)[1]


def days_between(d1: date, d2: date, conv: str) -> int:
    """Day count between two dates under `conv` (30/360 variants use the 360 calendar)."""
    if conv not in CONVENTIONS:
        raise ValueError(f"unknown day-count convention {conv!r}")
    if conv.startswith("ACT"):
        return (d2 - d1).days
    a, b = d1.day, d2.day
    if conv == "30/360US":          # ISDA/NASD rules incl. end-of-February
        if _is_feb_eom(d1) and _is_feb_eom(d2):
            b = 30
        if _is_feb_eom(d1):
            a = 30
        if b == 31 and a >= 30:
            b = 30
        if a == 31:
            a = 30
    elif conv == "30/360BB":        # Bond Basis: no February rule
        if a == 31:
            a = 30
        if b == 31 and a == 30:
            b = 30
    else:                           # 30E/360
        a, b = min(a, 30), min(b, 30)
    return 360 * (d2.year - d1.year) + 30 * (d2.month - d1.month) + (b - a)


def year_fraction(d1: date, d2: date, conv: str, freq: int | None = None,
                  ref_start: date | None = None, ref_end: date | None = None) -> Fraction:
    """Exact year fraction. ACT/ACT ICMA needs freq and the notional reference period."""
    if d2 < d1:
        raise ValueError("d2 must not precede d1")
    if conv in ("30/360US", "30/360BB", "30E/360", "ACT/360"):
        return Fraction(days_between(d1, d2, conv), 360)
    if conv == "ACT/365F":
        return Fraction((d2 - d1).days, 365)
    if conv == "ACT/ACT ISDA":
        if d1 == d2:
            return Fraction(0)
        dy = lambda y: 366 if _cal.isleap(y) else 365
        if d1.year == d2.year:
            return Fraction((d2 - d1).days, dy(d1.year))
        first = Fraction((date(d1.year + 1, 1, 1) - d1).days, dy(d1.year))
        last = Fraction((d2 - date(d2.year, 1, 1)).days, dy(d2.year))
        return first + (d2.year - d1.year - 1) + last
    if conv == "ACT/ACT ICMA":
        if not (freq and ref_start and ref_end):
            raise ValueError("ACT/ACT ICMA requires freq and reference period")
        return Fraction((d2 - d1).days, freq * (ref_end - ref_start).days)
    raise ValueError(f"unknown day-count convention {conv!r}")

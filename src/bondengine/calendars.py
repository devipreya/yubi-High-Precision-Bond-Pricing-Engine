"""Business calendars and business-day adjustment.
Holiday sets are small ILLUSTRATIVE fixed-date lists (weekends always closed);
plug in an official list for production use."""
from __future__ import annotations
from datetime import date, timedelta

FIXED_HOLIDAYS = {
    "NONE": frozenset(),
    "IN": frozenset({(1, 26), (8, 15), (10, 2), (12, 25)}),
    "US": frozenset({(1, 1), (7, 4), (12, 25)}),
}
BDCS = ("Following", "ModifiedFollowing", "Preceding", "Unadjusted")


def is_business_day(d: date, cal: str = "NONE") -> bool:
    if cal not in FIXED_HOLIDAYS:
        raise ValueError(f"unknown calendar {cal!r}")
    return d.weekday() < 5 and (d.month, d.day) not in FIXED_HOLIDAYS[cal]


def adjust(d: date, bdc: str, cal: str = "NONE") -> date:
    if bdc not in BDCS:
        raise ValueError(f"unknown business-day convention {bdc!r}")
    if bdc == "Unadjusted":
        return d
    step = -1 if bdc == "Preceding" else 1
    r = d
    while not is_business_day(r, cal):
        r += timedelta(days=step)
    if bdc == "ModifiedFollowing" and r.month != d.month:
        r = d
        while not is_business_day(r, cal):
            r -= timedelta(days=1)
    return r

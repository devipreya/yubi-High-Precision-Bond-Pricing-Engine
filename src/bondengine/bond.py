"""Bond term sheet and exact cash-flow construction."""
from __future__ import annotations
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, localcontext
from fractions import Fraction
from . import daycount as dc
from .calendars import BDCS, FIXED_HOLIDAYS
from .schedule import Period, generate

PREC = 50


@dataclass(frozen=True)
class Bond:
    id: str
    coupon: Decimal               # annual rate, e.g. Decimal("0.0725")
    freq: int
    issue: date
    maturity: date
    daycount: str = "30/360US"
    bdc: str = "ModifiedFollowing"
    calendar: str = "NONE"
    eom: bool = False
    redemption: Decimal = Decimal(100)   # per 100 face
    face: Decimal = Decimal(100)

    def __post_init__(self):
        if self.daycount not in dc.CONVENTIONS:
            raise ValueError(f"unknown day-count {self.daycount!r}")
        if self.bdc not in BDCS:
            raise ValueError(f"unknown business-day convention {self.bdc!r}")
        if self.calendar not in FIXED_HOLIDAYS:
            raise ValueError(f"unknown calendar {self.calendar!r}")
        if self.coupon < 0 or self.redemption <= 0 or self.face <= 0:
            raise ValueError("coupon must be >= 0; redemption and face must be > 0")
        if self.freq not in (1, 2, 4, 12):
            raise ValueError("freq must be 1, 2, 4 or 12")
        if self.maturity <= self.issue:
            raise ValueError("maturity must be after issue")

    def periods(self) -> list[Period]:
        return generate(self.issue, self.maturity, self.freq, self.bdc, self.calendar, self.eom)

    @staticmethod
    def from_dict(d: dict) -> "Bond":
        return Bond(id=str(d.get("id", "BOND")), coupon=Decimal(str(d["coupon"])),
                    freq=int(d["freq"]), issue=date.fromisoformat(d["issue"]),
                    maturity=date.fromisoformat(d["maturity"]),
                    daycount=d.get("daycount", "30/360US"), bdc=d.get("bdc", "ModifiedFollowing"),
                    calendar=d.get("calendar", "NONE"), eom=bool(d.get("eom", False)),
                    redemption=Decimal(str(d.get("redemption", 100))),
                    face=Decimal(str(d.get("face", 100))))


@dataclass(frozen=True)
class CashflowSet:
    """Remaining cash flows per 100 face as of a settlement date."""
    pay_dates: tuple[date, ...]
    amounts: tuple[Decimal, ...]     # coupon (+ redemption on last), per 100
    w: Fraction                      # fraction of current period left until next coupon
    accrued: Decimal                 # per 100
    freq: int


def _dec(f: Fraction) -> Decimal:
    with localcontext() as c:
        c.prec = PREC
        return Decimal(f.numerator) / Decimal(f.denominator)


def cashflows(bond: Bond, settle: date) -> CashflowSet:
    if settle < bond.issue:
        raise ValueError("settlement before issue")
    if settle >= bond.maturity:
        raise ValueError("settlement on/after maturity")
    per = bond.periods()
    idx = next(i for i, p in enumerate(per) if p.end > settle)
    rate = Fraction(bond.coupon)

    def yf(p: Period, a: date, b: date) -> Fraction:
        return dc.year_fraction(a, b, bond.daycount, bond.freq, p.ref_start, p.end)

    amounts = []
    for p in per[idx:]:
        amounts.append(_dec(100 * rate * yf(p, p.start, p.end)))
    amounts[-1] += bond.redemption
    cur = per[idx]
    accrued = _dec(100 * rate * yf(cur, cur.start, settle))
    n = dc.days_between(cur.start, cur.end, bond.daycount)
    elapsed = dc.days_between(cur.start, settle, bond.daycount)
    w = 1 - Fraction(elapsed, n)
    return CashflowSet(tuple(p.pay_date for p in per[idx:]), tuple(amounts), w, accrued, bond.freq)


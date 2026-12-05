from datetime import date
import pytest
from bondengine.calendars import adjust, is_business_day
from bondengine.schedule import generate, add_months


def test_regular_schedule_and_count():
    p = generate(date(2025, 1, 15), date(2030, 1, 15), 2)
    assert len(p) == 10 and p[0].start == date(2025, 1, 15) and p[-1].end == date(2030, 1, 15)
    assert all(a.end == b.start for a, b in zip(p, p[1:]))


def test_short_first_stub():
    p = generate(date(2025, 3, 10), date(2027, 1, 15), 2)
    assert p[0].start == date(2025, 3, 10) and p[0].ref_start == date(2025, 1, 15)
    assert p[0].end == date(2025, 7, 15) and len(p) == 4


def test_eom_rolling_no_drift():
    p = generate(date(2025, 1, 1), date(2027, 2, 28), 2, eom=True)
    assert [x.end for x in p] == [date(2025, 2, 28), date(2025, 8, 31), date(2026, 2, 28),
                                  date(2026, 8, 31), date(2027, 2, 28)]
    assert add_months(date(2024, 1, 31), 1, eom=False) == date(2024, 2, 29)


def test_business_day_conventions():
    sat = date(2024, 8, 31)
    assert adjust(sat, "Following") == date(2024, 9, 2)
    assert adjust(sat, "Preceding") == date(2024, 8, 30)
    assert adjust(sat, "ModifiedFollowing") == date(2024, 8, 30)   # would cross month
    assert adjust(sat, "Unadjusted") == sat
    assert not is_business_day(date(2025, 8, 15), "IN") and is_business_day(date(2025, 8, 15), "NONE")


def test_invalid():
    with pytest.raises(ValueError):
        generate(date(2025, 1, 1), date(2025, 1, 1), 2)
    with pytest.raises(ValueError):
        generate(date(2025, 1, 1), date(2026, 1, 1), 3)

from datetime import date
from fractions import Fraction
import pytest
from bondengine.daycount import days_between as D, year_fraction as YF


def test_30_360_variants_month_end():
    assert D(date(2023, 1, 31), date(2023, 3, 31), "30/360US") == 60
    assert D(date(2023, 2, 28), date(2023, 3, 31), "30/360US") == 30     # Feb-EOM rule
    assert D(date(2023, 2, 28), date(2023, 3, 31), "30/360BB") == 33     # no Feb rule
    assert D(date(2023, 1, 30), date(2023, 3, 31), "30E/360") == 60
    assert D(date(2023, 1, 29), date(2023, 3, 31), "30E/360") == 61


def test_leap_year_edges():
    assert D(date(2024, 2, 28), date(2024, 3, 1), "ACT/360") == 2
    assert YF(date(2024, 2, 28), date(2024, 3, 1), "ACT/365F") == Fraction(2, 365)
    assert D(date(2024, 2, 29), date(2024, 3, 31), "30/360US") == 30
    assert D(date(2024, 2, 29), date(2025, 2, 28), "30/360US") == 360   # both Feb EOM


def test_act_act_isda_split_across_years():
    # ISDA reference example: 31/365 + 60/366
    assert YF(date(2023, 12, 1), date(2024, 3, 1), "ACT/ACT ISDA") == Fraction(31, 365) + Fraction(60, 366)
    assert YF(date(2023, 1, 1), date(2025, 1, 1), "ACT/ACT ISDA") == 2


def test_act_act_icma_regular_period_is_one_over_f():
    f = YF(date(2024, 1, 15), date(2024, 7, 15), "ACT/ACT ICMA", 2, date(2024, 1, 15), date(2024, 7, 15))
    assert f == Fraction(1, 2)


def test_rejects_bad_input():
    with pytest.raises(ValueError):
        D(date(2024, 1, 1), date(2024, 2, 1), "BOGUS")
    with pytest.raises(ValueError):
        YF(date(2024, 2, 1), date(2024, 1, 1), "ACT/360")
    with pytest.raises(ValueError):
        YF(date(2024, 1, 1), date(2024, 2, 1), "ACT/ACT ICMA")

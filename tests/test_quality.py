import numpy as np
import pandas as pd

from time_flies import quality
from time_flies.faults import FAULTS, inject
from time_flies.ingest import to_long


def daily_series(weeks: int = 20) -> pd.Series:
    rng = np.random.default_rng(1)
    hours = np.arange(weeks * 168)
    values = 100 + 30 * np.sin(2 * np.pi * hours / 24) + rng.normal(0, 2, len(hours))
    return pd.Series(values, index=pd.date_range("2016-01-04", periods=len(hours), freq="h"))


def test_clean_series_has_no_flags():
    assert not quality.run_checks(daily_series(), "electricity").any().any()


def test_every_injected_fault_is_caught_on_a_clean_series():
    corrupted, events = inject(daily_series(), np.random.default_rng(0))
    flags = quality.run_checks(corrupted, "electricity")
    for name, start, stop in events:
        assert flags[FAULTS[name][1]].iloc[start:stop].all(), name


def test_flatline_flags_only_the_long_run():
    values = pd.Series([1.0] + [5.0] * 4 + [2.0] * 2 + [3.0])
    assert quality.flatline(values, min_hours=4).tolist() == [False] + [True] * 4 + [False] * 3


def test_adjacent_short_runs_are_not_merged():
    values = pd.Series([5.0] * 3 + [6.0] * 3)
    assert not quality.flatline(values, min_hours=4).any()


def test_zero_flatline_depends_on_meter_type():
    zeros = pd.Series([0.0] * 48)
    assert quality.flatline(zeros).all()
    assert not quality.flatline(zeros, zero_is_normal=True).any()


def test_daily_totals_spread_over_hours_are_detected():
    index = pd.date_range("2016-01-01", periods=72, freq="h")
    values = pd.Series([10 / 24] * 24 + list(range(24)) + [0.0] * 24, index=index)
    flags = quality.daily_resolution(values)
    assert flags.iloc[:24].all()
    assert not flags.iloc[24:].any()


def test_ingest_makes_missing_hours_explicit():
    wide = pd.DataFrame({"timestamp": ["2016-01-01 00:00", "2016-01-01 02:00"], "a": [1.0, 2.0]})
    long = to_long(wide, "water")
    assert len(long) == 3
    assert long["value"].isna().sum() == 1


def test_a_meter_that_starts_working_again_is_not_spiking():
    values = daily_series()
    values.iloc[: 15 * 168] = 0.0002  # stuck on a placeholder
    values.iloc[-100] = 5000.0  # a real spike after the recovery must still be caught
    flags = quality.spike(values)
    assert flags[flags].index.tolist() == [values.index[-100]]

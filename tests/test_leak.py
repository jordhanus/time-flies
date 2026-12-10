import numpy as np
import pandas as pd

from time_flies.evaluate_leak import inject_leak
from time_flies.leak import leak_alarms, night_minimum


def water(days: int = 150) -> pd.Series:
    """Almost nothing at night, steady use in the day."""
    index = pd.date_range("2017-01-01", periods=24 * days, freq="h")
    noise = np.random.default_rng(0).uniform(0, 0.5, len(index))
    return pd.Series(1 + 10 * ((index.hour >= 8) & (index.hour < 18)) + noise, index=index)


def test_night_minimum_ignores_negatives_and_sparse_nights():
    values = water(2)
    values.iloc[2] = -5
    values.iloc[24:27] = np.nan
    nightly = night_minimum(values)
    assert nightly.iloc[0] >= 1
    assert np.isnan(nightly.iloc[1])


def test_a_leak_alarms_after_seven_nights_and_a_clean_series_does_not():
    start = pd.Timestamp("2017-04-01")
    assert not leak_alarms(water()).any()
    alarms = leak_alarms(inject_leak(water(), 0.25, start))
    assert alarms[alarms].index[0] == start + pd.Timedelta(days=6)


def test_one_busy_night_is_not_a_leak():
    values = water()
    values.loc["2017-04-01"] += 20
    assert not leak_alarms(values).any()

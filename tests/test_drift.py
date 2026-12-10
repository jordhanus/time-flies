import numpy as np
import pandas as pd

from time_flies.drift import bootstrap_threshold, cusum, first_alarm
from time_flies.evaluate_drift import inject_shift


def noisy_office(start: str, days: int, seed: int) -> pd.DataFrame:
    index = pd.date_range(start, periods=24 * days, freq="h")
    noise = np.random.default_rng(seed).normal(0, 2, len(index))
    value = 50 + 20 * ((index.hour >= 8) & (index.hour < 18)) + noise
    return pd.DataFrame({"value": value, "temperature": 10.0}, index=index)


def test_cusum_accumulates_only_beyond_the_slack_and_skips_gaps():
    z = np.array([0.4, 1.5, np.nan, 1.5, -3.0])
    np.testing.assert_allclose(cusum(z), [0.0, 1.0, 1.0, 2.0, 2.5])


def test_threshold_rises_with_autocorrelation():
    rng = np.random.default_rng(0)
    white = rng.normal(0, 1, 720)
    smooth = np.convolve(rng.normal(0, 1, 726), np.ones(7) / np.sqrt(7), mode="valid")
    assert bootstrap_threshold(smooth) > bootstrap_threshold(white)


def test_level_shift_is_detected_soon_after_it_starts():
    baseline = noisy_office("2016-01-01", 365, seed=0)
    monitored = noisy_office("2017-01-01", 200, seed=1)
    start = pd.Timestamp("2017-04-01")
    alarm = first_alarm(baseline, inject_shift(monitored, 1.05, start))
    assert start <= alarm < start + pd.Timedelta(days=14)

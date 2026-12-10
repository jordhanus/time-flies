"""Detect sustained shifts: CUSUM on daily residuals from a frozen baseline model.

The baseline is the regression part of the harmonic model, fitted once. It has no lags, so it
cannot absorb a shift by learning from the shifted data.
"""

import numpy as np
import pandas as pd

from time_flies.models import fit_harmonic, harmonic_design


def daily_residuals(data: pd.DataFrame, beta: np.ndarray) -> pd.Series:
    """Mean actual minus expected per day; NaN for days with under 18 readings."""
    residual = data["value"] - harmonic_design(data) @ beta
    daily = residual.resample("D")
    return daily.mean().where(daily.count() >= 18)


def cusum(z: np.ndarray, slack: float = 0.5) -> np.ndarray:
    """Two-sided CUSUM: the larger of the upward and downward sums. NaN adds nothing."""
    up = down = 0.0
    out = np.zeros(len(z))
    for i, value in enumerate(z):
        if not np.isnan(value):
            up = max(0.0, up + value - slack)
            down = max(0.0, down - value - slack)
        out[i] = max(up, down)
    return out


def bootstrap_threshold(
    z: np.ndarray,
    days: int = 365,
    false_alarm: float = 0.05,
    block: int = 28,
    draws: int = 1000,
    seed: int = 0,
) -> float:
    """Level that a CUSUM of unchanged data exceeds with probability `false_alarm` in `days`.

    Resamples blocks of baseline residuals, which keeps their short-range autocorrelation.
    """
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, len(z) - block + 1, size=(draws, int(np.ceil(days / block))))
    peaks = [cusum(np.concatenate([z[s : s + block] for s in row])[:days]).max() for row in starts]
    return float(np.quantile(peaks, 1 - false_alarm))


def first_alarm(
    baseline: pd.DataFrame, monitored: pd.DataFrame, beta: np.ndarray | None = None
) -> pd.Timestamp | None:
    """First day the CUSUM of the monitored data crosses the baseline's threshold."""
    if beta is None:
        beta = fit_harmonic(baseline)[0]
    reference = daily_residuals(baseline, beta)
    scale = reference.std()
    threshold = bootstrap_threshold((reference / scale).to_numpy())
    z = daily_residuals(monitored, beta) / scale
    above = z.index[cusum(z.to_numpy()) > threshold]
    return above[0] if len(above) else None

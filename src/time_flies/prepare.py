"""Turn a flagged series into model input. Works on a copy; stored readings are untouched."""

import pandas as pd

from time_flies.quality import WEEK, run_checks


def mask_flagged(values: pd.Series, meter_type: str) -> pd.Series:
    """Replace readings that fail a check with NaN.

    Call this on the training slice only: some checks look both ways in time.
    """
    return values.mask(run_checks(values, meter_type).any(axis=1))


def fill_weekly(values: pd.Series, max_weeks: int = 4) -> pd.Series:
    """Fill gaps from the same hour in earlier weeks, then later weeks, then interpolate."""
    filled = values.copy()
    for direction in (1, -1):
        for k in range(1, max_weeks + 1):
            filled = filled.fillna(values.shift(direction * k * WEEK))
    return filled.interpolate(limit_direction="both")

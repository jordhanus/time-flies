"""Water leaks from minimum night flow: a leak raises the floor under every night."""

import pandas as pd

NIGHT_HOURS = range(6)
RECENT = 7
REFERENCE = 56


def night_minimum(values: pd.Series) -> pd.Series:
    """Lowest flow per night; NaN with under four readings. Negative readings are ignored."""
    night = values[values.index.hour.isin(NIGHT_HOURS)]
    daily = night.where(night >= 0).resample("D")
    return daily.min().where(daily.count() >= 4)


def leak_alarms(values: pd.Series, min_rise: float = 0.1) -> pd.Series:
    """True on days when every recent night stayed above what used to be a high night.

    "Used to be" is the 90th percentile of nightly minima over the eight weeks before the
    last seven nights. `min_rise` adds a margin, as a share of mean flow in those weeks, so
    that tiny changes on very steady meters do not count. Only past data is used.
    """
    nightly = night_minimum(values)
    floor = nightly.rolling(RECENT, min_periods=RECENT).min()
    high = nightly.rolling(REFERENCE, min_periods=REFERENCE // 2).quantile(0.9)
    flow = values.where(values >= 0).resample("D").mean()
    typical = flow.rolling(REFERENCE, min_periods=REFERENCE // 2).mean()
    return floor > (high + min_rise * typical).shift(RECENT)

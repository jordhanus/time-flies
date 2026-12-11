"""Quality checks for one hourly meter series. Each returns a boolean flag per timestamp."""

import numpy as np
import pandas as pd

WEEK = 168


def run_length(mask: pd.Series) -> pd.Series:
    """For each True value, the length of the consecutive True run it belongs to."""
    run_id = (mask != mask.shift()).cumsum()
    return mask.groupby(run_id).transform("size").where(mask, 0)


def missing(values: pd.Series) -> pd.Series:
    return values.isna()


def negative(values: pd.Series) -> pd.Series:
    return values < 0


def flatline(values: pd.Series, min_hours: int = 24, zero_is_normal: bool = False) -> pd.Series:
    """The same reading repeated. Long zero runs are expected for water, not for electricity."""
    repeated = values.eq(values.shift())
    # include the first reading of each run
    flags = run_length(repeated | repeated.shift(-1, fill_value=False)) >= min_hours
    # two different adjacent runs must not add up to one long run
    run_id = values.ne(values.shift()).cumsum()
    flags &= values.groupby(run_id).transform("size") >= min_hours
    if zero_is_normal:
        flags &= values != 0
    return flags


def dropout(values: pd.Series, max_zero_share: float = 0.05) -> pd.Series:
    """Zeros on a meter that is almost never zero, such as a building's electricity supply.

    Short dropouts slip past both the flatline and the spike check.
    """
    zeros = values == 0
    return zeros if zeros.mean() <= max_zero_share else zeros & False


def daily_resolution(values: pd.Series) -> pd.Series:
    """All 24 hours of a day identical and non-zero.

    Typical of daily totals spread over hourly slots, which has no usable intraday shape.
    """
    day = values.groupby(values.index.normalize())
    flat_day = (day.transform("count") == 24) & (day.transform("nunique") == 1)
    return flat_day & (values != 0)


def spike_reference(
    values: pd.Series, threshold: float = 8.0, weeks: int = 4
) -> tuple[pd.Series, pd.Series, float]:
    """What the spike check compares against: readings it judges, usual level and allowed gap.

    Usual is the median of the same hour-of-week in the surrounding weeks. The window is centred,
    so it uses future data: right for cleaning history, not for live alerts. One value repeated
    for a week or more (zero or a tiny placeholder) is a dead meter, not a guide to what is usual,
    so those hours are NaN in the readings judged.
    """
    dead = flatline(values, min_hours=WEEK)
    live = values.mask(dead)
    expected = live.groupby(np.arange(len(values)) % WEEK).transform(
        lambda s: s.rolling(2 * weeks + 1, center=True, min_periods=3).median()
    )
    residual = live - expected
    mad = 1.4826 * (residual - residual.median()).abs().median()
    # Floor the spread: mostly-zero meters have a MAD of 0, which would flag every reading.
    positive = live[live > 0]
    floor = 0.25 * positive.median() if len(positive) else 1.0
    return live, expected, threshold * max(mad, floor)


def spike(values: pd.Series) -> pd.Series:
    """Far from what is usual for that hour of the week."""
    live, expected, limit = spike_reference(values)
    return (live - expected).abs() > limit


def run_checks(values: pd.Series, meter_type: str) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "missing": missing(values),
            "negative": negative(values),
            "flatline": flatline(values, zero_is_normal=meter_type == "water"),
            "spike": spike(values),
            "daily_resolution": daily_resolution(values),
            "dropout": dropout(values) if meter_type == "electricity" else values.isna() & False,
        }
    )

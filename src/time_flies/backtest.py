"""Rolling-origin backtest with an expanding training window."""

from collections.abc import Callable, Iterator

import pandas as pd

from time_flies.prepare import mask_flagged

HORIZON = 168


def origins(
    index: pd.DatetimeIndex, start: str, step_hours: int, horizon: int = HORIZON
) -> Iterator[int]:
    """Positions where a forecast is made: the first hour that is predicted."""
    position = index.searchsorted(pd.Timestamp(start))
    while position + horizon <= len(index):
        yield position
        position += step_hours


def backtest(
    data: pd.DataFrame,
    models: dict[str, Callable],
    meter_type: str,
    start: str = "2017-01-01",
    step_hours: int = 4 * HORIZON,
    horizon: int = HORIZON,
) -> pd.DataFrame:
    """One row per (fold, hour) with the actual and each model's forecast."""
    folds = []
    for fold, position in enumerate(origins(data.index, start, step_hours, horizon)):
        history = data.iloc[:position][["value", "temperature"]].copy()
        # Cleaned using the training slice alone, so nothing leaks back from the future.
        history["value"] = mask_flagged(history["value"], meter_type)
        future = data.iloc[position : position + horizon]
        rows = pd.DataFrame({"fold": fold, "actual": future["value"]})
        for name, model in models.items():
            rows[name] = model(history, future[["temperature"]])
        folds.append(rows)
    return pd.concat(folds)

"""Week-ahead forecasters.

Each takes `history` (columns value, temperature) ending at the forecast origin, and `future`
(column temperature) for the hours to predict. Future temperature is the observed one, which
stands in for a perfect weather forecast.
"""

import numpy as np
import pandas as pd

WEEK = 168


def seasonal_naive(history: pd.DataFrame, future: pd.DataFrame) -> np.ndarray:
    """The same hour in the last observed week."""
    recent = history["value"]
    for k in range(1, 5):  # fall back to earlier weeks where the last one has gaps
        recent = recent.fillna(history["value"].shift(k * WEEK))
    last_week = recent.iloc[-WEEK:].to_numpy()
    return np.resize(last_week, len(future))


MODELS = {"seasonal_naive": seasonal_naive}

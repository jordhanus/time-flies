import numpy as np
import pandas as pd
import pytest

from time_flies.models import MODELS


def office(weeks: int = 20) -> pd.DataFrame:
    """Higher use in weekday office hours, plus a heating effect."""
    index = pd.date_range("2016-01-04", periods=weeks * 168, freq="h")
    rng = np.random.default_rng(0)
    temperature = 10 + 8 * np.sin(2 * np.pi * np.arange(len(index)) / (24 * 61))
    busy = (index.day_of_week < 5) & (index.hour >= 8) & (index.hour < 18)
    value = 20 + 30 * busy + 2 * np.clip(15.5 - temperature, 0, None) + rng.normal(0, 1, len(index))
    return pd.DataFrame({"value": value, "temperature": temperature}, index=index)


@pytest.mark.parametrize("name", ["harmonic_regression", "gradient_boosting"])
def test_models_beat_seasonal_naive_when_temperature_drives_demand(name):
    data = office()
    history, future = data.iloc[:-168], data.iloc[-168:]
    errors = {
        model: np.abs(MODELS[model](history, future[["temperature"]]) - future["value"]).mean()
        for model in (name, "seasonal_naive")
    }
    assert errors[name] < errors["seasonal_naive"]

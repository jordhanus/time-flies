import numpy as np
import pandas as pd

from time_flies import metrics
from time_flies.backtest import backtest
from time_flies.models import seasonal_naive
from time_flies.prepare import fill_weekly


def weekly_data(weeks: int = 12) -> pd.DataFrame:
    index = pd.date_range("2016-01-04", periods=weeks * 168, freq="h")
    values = 100 + 10 * np.sin(2 * np.pi * np.arange(len(index)) / 168)
    return pd.DataFrame({"value": values, "temperature": 10.0}, index=index)


def test_models_never_see_the_period_they_predict():
    data = weekly_data()
    seen = []

    def spy(history, future):
        seen.append((history.index.max(), future.index.min()))
        assert "value" not in future
        return np.zeros(len(future))

    backtest(data, {"spy": spy}, "electricity", start="2016-02-01", step_hours=168)
    assert len(seen) == 8
    assert all(last < first for last, first in seen)


def test_seasonal_naive_is_exact_on_a_repeating_week():
    out = backtest(weekly_data(), {"naive": seasonal_naive}, "electricity", start="2016-02-01")
    np.testing.assert_allclose(out["naive"], out["actual"])


def test_fill_weekly_uses_the_same_hour_last_week():
    values = weekly_data(3)["value"]
    holed = values.copy()
    holed.iloc[200:210] = np.nan
    np.testing.assert_allclose(fill_weekly(holed), values)


def test_metrics_on_a_constant_bias():
    actual, forecast = np.full(10, 100.0), np.full(10, 90.0)
    assert metrics.cv_rmse(actual, forecast) == 0.1
    assert metrics.nmbe(actual, forecast) == 0.1


def test_diebold_mariano_sign_and_significance():
    rng = np.random.default_rng(0)
    small, large = rng.normal(1, 0.1, 200), rng.normal(2, 0.1, 200)
    statistic, p = metrics.diebold_mariano(small, large)
    assert statistic < 0 and p < 0.01
    assert metrics.diebold_mariano(small, small) == (0.0, 1.0)

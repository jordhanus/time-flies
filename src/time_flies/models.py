"""Week-ahead forecasters.

Each takes `history` (columns value, temperature) ending at the forecast origin, and `future`
(column temperature) for the hours to predict. Future temperature is the observed one, which
stands in for a perfect weather forecast.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from statsmodels.tsa.ar_model import AutoReg

from time_flies.prepare import fill_weekly

WEEK = 168


def seasonal_naive(history: pd.DataFrame, future: pd.DataFrame) -> np.ndarray:
    """The same hour in the last observed week."""
    recent = history["value"]
    for k in range(1, 5):  # fall back to earlier weeks where the last one has gaps
        recent = recent.fillna(history["value"].shift(k * WEEK))
    last_week = recent.iloc[-WEEK:].to_numpy()
    return np.resize(last_week, len(future))


def degrees(temperature: pd.Series) -> pd.DataFrame:
    """Heating and cooling degrees around fixed base temperatures (Celsius)."""
    temperature = temperature.interpolate(limit_direction="both")
    return pd.DataFrame(
        {"heating": (15.5 - temperature).clip(lower=0), "cooling": (temperature - 18).clip(lower=0)}
    )


def harmonic_design(frame: pd.DataFrame, harmonics: int = 6) -> np.ndarray:
    """Daily Fourier terms per type of day, day-of-week levels, and degrees."""
    index = frame.index
    weekend = index.day_of_week >= 5
    angle = 2 * np.pi * np.outer(index.hour, np.arange(1, harmonics + 1)) / 24
    fourier = np.hstack([np.sin(angle), np.cos(angle)])
    days = np.eye(7)[index.day_of_week]  # replaces the intercept
    return np.hstack(
        [
            days,
            fourier * ~weekend[:, None],
            fourier * weekend[:, None],
            degrees(frame["temperature"]),
        ]
    )


def fit_harmonic(history: pd.DataFrame, window: int = 52 * WEEK):
    """Least squares on the design, then an autoregression on its residuals.

    Fitted in two steps, a fast approximation to estimating both jointly. Returns the
    regression coefficients and the fitted autoregression.
    """
    history = history.iloc[-window:]
    values = fill_weekly(history["value"]).to_numpy()
    design = harmonic_design(history)
    beta = np.linalg.lstsq(design, values, rcond=None)[0]
    errors = AutoReg(values - design @ beta, lags=[1, 2, 24, 168], trend="n").fit()
    return beta, errors


def harmonic_regression(history: pd.DataFrame, future: pd.DataFrame) -> np.ndarray:
    """Dynamic harmonic regression: calendar, Fourier and degree terms with AR errors."""
    beta, errors = fit_harmonic(history)
    end = errors.model.endog.shape[0]
    correction = errors.predict(start=end, end=end + len(future) - 1)
    return np.clip(harmonic_design(future) @ beta + correction, 0, None)


def boosting_features(frame: pd.DataFrame, values: pd.Series) -> pd.DataFrame:
    """Features known at the forecast origin for any hour up to a week ahead.

    `values` covers the history plus the (unknown, NaN) horizon. Every lag is at least 168 hours.
    """
    return pd.DataFrame(
        {
            "hour": frame.index.hour,
            "weekday": frame.index.day_of_week,
            "temperature": frame["temperature"],
            "lag_1w": values.shift(WEEK),
            "lag_2w": values.shift(2 * WEEK),
            "lag_3w": values.shift(3 * WEEK),
            # same hour, averaged over the four most recent weeks
            "level": pd.concat([values.shift(k * WEEK) for k in range(1, 5)], axis=1).mean(axis=1),
        },
        index=frame.index,
    )


def gradient_boosting(history: pd.DataFrame, future: pd.DataFrame) -> np.ndarray:
    if len(future) > WEEK:
        raise ValueError("lags only support horizons up to one week")
    frame = pd.concat([history, future])
    features = boosting_features(frame, frame["value"])
    train = history["value"].notna().to_numpy()
    model = HistGradientBoostingRegressor(
        learning_rate=0.05, max_iter=300, min_samples_leaf=50, random_state=0
    )
    model.fit(features.iloc[: len(history)][train], history["value"][train])
    return np.clip(model.predict(features.iloc[len(history) :]), 0, None)


MODELS = {
    "seasonal_naive": seasonal_naive,
    "harmonic_regression": harmonic_regression,
    "gradient_boosting": gradient_boosting,
}

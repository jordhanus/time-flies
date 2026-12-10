"""Forecast accuracy measures and the Diebold-Mariano test."""

import numpy as np
from scipy import stats


def cv_rmse(actual: np.ndarray, forecast: np.ndarray) -> float:
    return float(np.sqrt(np.mean((actual - forecast) ** 2)) / np.mean(actual))


def nmbe(actual: np.ndarray, forecast: np.ndarray) -> float:
    """Normalised mean bias. Positive means the forecast is too low."""
    return float(np.mean(actual - forecast) / np.mean(actual))


def mase(actual: np.ndarray, forecast: np.ndarray, history: np.ndarray, season: int = 168) -> float:
    """Mean absolute error relative to the in-sample seasonal-naive error."""
    scale = np.nanmean(np.abs(history[season:] - history[:-season]))
    return float(np.mean(np.abs(actual - forecast)) / scale)


def diebold_mariano(loss_a: np.ndarray, loss_b: np.ndarray, lags: int = 7) -> tuple[float, float]:
    """Test whether two forecasts have equal expected loss.

    Takes one loss per period (we use daily means). The variance of the mean difference is
    Newey-West, because neighbouring losses are correlated. Returns (statistic, two-sided p);
    a negative statistic means forecast a has the lower loss.
    """
    d = np.asarray(loss_a) - np.asarray(loss_b)
    n = len(d)
    centred = d - d.mean()
    variance = centred @ centred / n
    for k in range(1, lags + 1):
        variance += 2 * (1 - k / (lags + 1)) * (centred[k:] @ centred[:-k]) / n
    if variance <= 0:
        return 0.0, 1.0
    statistic = d.mean() / np.sqrt(variance / n)
    return float(statistic), float(2 * stats.norm.sf(abs(statistic)))

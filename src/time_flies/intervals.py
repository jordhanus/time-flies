"""Split conformal prediction intervals from earlier forecast errors."""

import numpy as np
import pandas as pd


def conformal_quantile(scores: np.ndarray, alpha: float) -> float:
    """The ceil((n + 1)(1 - alpha))-th smallest score; infinite if there are too few."""
    scores = np.sort(scores[~np.isnan(scores)])
    rank = int(np.ceil((len(scores) + 1) * (1 - alpha)))
    return float(scores[rank - 1]) if rank <= len(scores) else np.inf


def half_widths(
    out: pd.DataFrame, model: str, alpha: float = 0.1, min_folds: int = 4, by_hour: bool = False
) -> pd.Series:
    """Interval half-width for every forecast hour of one meter's backtest.

    A fold is calibrated on the absolute errors of earlier folds only. With `by_hour`, each
    hour of the day gets its own quantile. The first `min_folds` folds get NaN.
    """
    error = (out["actual"] - out[model]).abs().to_numpy()
    fold = out["fold"].to_numpy()
    group = out.index.hour.to_numpy() if by_hour else np.zeros(len(out), dtype=int)
    width = np.full(len(out), np.nan)
    for k in range(min_folds, fold.max() + 1):
        for g in np.unique(group):
            calibration = error[(fold < k) & (group == g)]
            width[(fold == k) & (group == g)] = conformal_quantile(calibration, alpha)
    return pd.Series(width, index=out.index)

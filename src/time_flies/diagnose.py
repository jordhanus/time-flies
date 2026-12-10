"""Residual diagnostics and prediction-interval coverage. Run `make compare` first."""

import numpy as np
import pandas as pd
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.stattools import acf

from time_flies.compare import RESULTS_DIR
from time_flies.intervals import half_widths
from time_flies.models import fit_harmonic
from time_flies.prepare import mask_flagged
from time_flies.store import load_many

LAGS = [1, 24, 168]
MODEL = "gradient_boosting"


def innovation_diagnostics(data: pd.DataFrame, origin: pd.Timestamp) -> dict:
    """Are the harmonic regression's one-step errors white noise? Training data only."""
    history = data[data.index < origin][["value", "temperature"]].copy()
    history["value"] = mask_flagged(history["value"], "electricity")
    residual = fit_harmonic(history)[1].resid
    correlation = acf(residual, nlags=max(LAGS), fft=True)
    return {
        **{f"acf_{k}": correlation[k] for k in LAGS},
        "ljung_box_p": acorr_ljungbox(residual, lags=[168])["lb_pvalue"].iloc[0],
    }


def interval_scores(out: pd.DataFrame, by_hour: bool) -> dict:
    width = half_widths(out, MODEL, by_hour=by_hour)
    used = width.notna() & out["actual"].notna()
    inside = (out["actual"] - out[MODEL]).abs()[used] <= width[used]
    night = inside.index.hour < 6
    day = (inside.index.hour >= 9) & (inside.index.hour < 17)
    return {
        "coverage": inside.mean(),
        "coverage_night": inside[night].mean(),
        "coverage_day": inside[day].mean(),
        "relative_width": 2 * width[used].mean() / out["actual"][used].mean(),
    }


def main() -> None:
    forecasts = pd.read_parquet(RESULTS_DIR / "forecasts.parquet")
    meters = forecasts["building_id"].unique().tolist()
    series = load_many("electricity", meters)
    origin = forecasts.index.min()

    innovations = pd.DataFrame([innovation_diagnostics(series[b], origin) for b in meters])
    print(f"harmonic regression one-step residuals, {len(meters)} meters")
    print(innovations[[f"acf_{k}" for k in LAGS]].median().round(3).to_string())
    rejected = (innovations["ljung_box_p"] < 0.05).sum()
    print(f"Ljung-Box (168 lags) rejects white noise on {rejected}/{len(meters)} meters")

    print(f"\n90% conformal intervals for {MODEL}")
    for by_hour in (False, True):
        scores = pd.DataFrame(
            [interval_scores(out, by_hour) for _, out in forecasts.groupby("building_id")]
        )
        print(f"calibrated {'per hour of day' if by_hour else 'on all hours'}:")
        print(scores.median().round(3).to_string())
        low, high = np.quantile(scores["coverage"], [0.1, 0.9])
        print(f"coverage across meters, 10th to 90th percentile: {low:.3f} to {high:.3f}")


if __name__ == "__main__":
    main()

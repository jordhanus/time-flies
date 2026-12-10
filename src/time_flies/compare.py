"""Backtest every model on a random sample of electricity meters and summarise."""

import warnings

import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from scipy.stats import wilcoxon

from time_flies import metrics
from time_flies.backtest import HORIZON, backtest
from time_flies.config import DATA_DIR
from time_flies.models import MODELS
from time_flies.prepare import mask_flagged
from time_flies.selection import load_wide, usable_meters
from time_flies.store import load_many

RESULTS_DIR = DATA_DIR / "results"
BASELINE = "seasonal_naive"
WORKERS = 4  # one per core ran out of memory on an 8 GB machine


def run_one(building_id: str, data: pd.DataFrame, meter_type: str) -> pd.DataFrame:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        out = backtest(data, MODELS, meter_type)
    out["building_id"] = building_id
    return out


def score(out: pd.DataFrame, history: np.ndarray) -> list[dict]:
    """Accuracy per model for one meter, scored on every observed actual."""
    seen = out.dropna(subset=["actual"])
    actual = seen["actual"].to_numpy()
    daily = {
        name: ((seen["actual"] - seen[name]) ** 2).groupby(seen.index.normalize()).mean()
        for name in MODELS
    }
    rows = []
    for name in MODELS:
        forecast = seen[name].to_numpy()
        _, p = metrics.diebold_mariano(daily[name], daily[BASELINE])
        rows.append(
            {
                "model": name,
                "cv_rmse": metrics.cv_rmse(actual, forecast),
                "nmbe": metrics.nmbe(actual, forecast),
                "mase": metrics.mase(actual, forecast, history),
                "beats_naive": p < 0.05 and daily[name].mean() < daily[BASELINE].mean(),
                "loses_to_naive": p < 0.05 and daily[name].mean() > daily[BASELINE].mean(),
            }
        )
    return rows


def summarise(scores: pd.DataFrame) -> pd.DataFrame:
    return scores.groupby("model", sort=False).agg(
        cv_rmse=("cv_rmse", "median"),
        nmbe=("nmbe", "median"),
        mase=("mase", "median"),
        beats_naive=("beats_naive", "sum"),
        loses_to_naive=("loses_to_naive", "sum"),
    )


def main(n_meters: int = 50, seed: int = 0, meter_type: str = "electricity") -> None:
    wide = load_wide(meter_type)
    usable = usable_meters(wide, meter_type)
    sample = np.random.default_rng(seed).choice(usable, size=n_meters, replace=False).tolist()
    del wide  # every meter at once is large; from here on only the sample is needed
    series = load_many(meter_type, sample)
    outputs = Parallel(n_jobs=WORKERS)(
        delayed(run_one)(b, series[b][["value", "temperature"]], meter_type) for b in sample
    )

    rows = []
    for building, out in zip(sample, outputs, strict=True):
        # MASE scale: cleaned readings from before the first forecast.
        values = series[building]["value"]
        history = mask_flagged(values[values.index < out.index.min()], meter_type).to_numpy()
        rows += [{"building_id": building, **row} for row in score(out, history)]
    scores = pd.DataFrame(rows)

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    pd.concat(outputs).to_parquet(RESULTS_DIR / "forecasts.parquet")
    scores.to_csv(RESULTS_DIR / "scores.csv", index=False)

    folds = outputs[0]["fold"].nunique()
    print(f"{len(usable)} usable {meter_type} meters; sampled {n_meters}")
    print(f"{folds} folds of {HORIZON} hours in 2017")
    print(summarise(scores).round(3).to_string())
    pivot = scores.pivot(index="building_id", columns="model", values="mase")
    for a, b in [("gradient_boosting", "harmonic_regression")]:
        wins = (pivot[a] < pivot[b]).sum()
        p = wilcoxon(pivot[a], pivot[b]).pvalue
        print(f"{a} has lower MASE than {b} on {wins}/{len(pivot)} meters, Wilcoxon p={p:.4f}")


if __name__ == "__main__":
    main()

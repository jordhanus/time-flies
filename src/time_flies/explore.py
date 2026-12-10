"""Exploratory analysis of a few contrasting meters: decomposition, autocorrelation, stationarity."""

import warnings

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.graphics.tsaplots import plot_acf, plot_pacf
from statsmodels.tools.sm_exceptions import InterpolationWarning
from statsmodels.tsa.seasonal import MSTL
from statsmodels.tsa.stattools import adfuller, kpss

from time_flies.config import CLEAN_DIR, DOCS_DIR
from time_flies.prepare import fill_weekly, mask_flagged
from time_flies.selection import load_wide, usable_meters
from time_flies.store import load_series

PERIODS = (24, 168)


def seasonal_strength(seasonal: pd.Series, resid: pd.Series) -> float:
    """Hyndman's strength of seasonality: 0 means none, 1 means all signal."""
    return max(0.0, 1 - np.var(resid) / np.var(seasonal + resid))


def stationarity(values: pd.Series) -> tuple[float, float]:
    """p-values of ADF (null: unit root) and KPSS (null: stationary)."""
    with warnings.catch_warnings():
        # KPSS p-values are tabulated only between 0.01 and 0.1
        warnings.simplefilter("ignore", InterpolationWarning)
        return (
            adfuller(values, maxlag=PERIODS[-1], autolag=None, result_object=False)[1],
            kpss(values, regression="c", nlags="auto", result_object=False)[1],
        )


def analyse(meter_type: str, building_id: str) -> dict:
    values = fill_weekly(mask_flagged(load_series(meter_type, building_id)["value"], meter_type))
    result = MSTL(values, periods=PERIODS).fit()
    daily, weekly = (result.seasonal.iloc[:, i] for i in range(2))
    differenced = values.diff(PERIODS[-1]).dropna()
    adf, kp = stationarity(values)
    adf_d, kp_d = stationarity(differenced)

    name = f"{meter_type}_{building_id}"
    figure = result.plot()
    figure.set_size_inches(10, 11)
    figure.savefig(DOCS_DIR / "figures" / f"mstl_{name}.png", dpi=80, bbox_inches="tight")
    figure, axes = plt.subplots(2, 1, figsize=(10, 6))
    plot_acf(differenced, lags=200, ax=axes[0], title="ACF after weekly differencing")
    plot_pacf(differenced, lags=200, ax=axes[1], title="PACF after weekly differencing")
    figure.tight_layout()
    figure.savefig(DOCS_DIR / "figures" / f"acf_{name}.png", dpi=80)
    plt.close("all")

    return {
        "meter": meter_type,
        "building": building_id,
        "daily strength": seasonal_strength(daily, result.resid),
        "weekly strength": seasonal_strength(weekly, result.resid),
        "ADF p": adf,
        "KPSS p": kp,
        "ADF p (diff 168)": adf_d,
        "KPSS p (diff 168)": kp_d,
    }


def pick(meter_type: str, usage: str, buildings: pd.DataFrame, usable: list[str]) -> str:
    """First usable meter of a usage type, alphabetically: arbitrary but reproducible."""
    of_type = set(buildings.loc[buildings["usage"] == usage, "building_id"])
    return min(of_type.intersection(usable))


def to_markdown(rows: list[dict]) -> str:
    header = list(rows[0])
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    for row in rows:
        cells = [f"{v:.3f}" if isinstance(v, float) else str(v) for v in row.values()]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main() -> None:
    (DOCS_DIR / "figures").mkdir(parents=True, exist_ok=True)
    buildings = pd.read_parquet(CLEAN_DIR / "buildings.parquet")
    rows = []
    for meter_type, usages in {"electricity": ["Office", "Education"], "water": ["Office"]}.items():
        usable = usable_meters(load_wide(meter_type), meter_type)
        for usage in usages:
            try:
                building = pick(meter_type, usage, buildings, usable)
            except ValueError:
                building = usable[0]
            rows.append(analyse(meter_type, building))
    print(to_markdown(rows))


if __name__ == "__main__":
    main()

"""Pick meters that are fit for hourly modelling."""

import pandas as pd

from time_flies.config import CLEAN_DIR
from time_flies.quality import daily_resolution, flatline


def load_wide(meter_type: str) -> pd.DataFrame:
    long = pd.read_parquet(CLEAN_DIR / f"{meter_type}.parquet")
    return long.pivot(index="ts_local", columns="building_id", values="value")


def usable_meters(wide: pd.DataFrame, meter_type: str) -> list[str]:
    """Mostly present, hourly in substance, and not stuck for long periods."""
    keep = []
    for name, values in wide.items():
        if values.isna().mean() > 0.05 or not (values > 0).mean() > 0.2:
            continue
        stuck = flatline(values, zero_is_normal=meter_type == "water")
        if stuck.mean() > 0.05 or daily_resolution(values).mean() > 0.05:
            continue
        keep.append(name)
    return keep

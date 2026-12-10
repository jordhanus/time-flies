"""Pick meters that are fit for hourly modelling."""

import pandas as pd

from time_flies.config import CLEAN_DIR
from time_flies.quality import daily_resolution, flatline


def load_wide(meter_type: str) -> pd.DataFrame:
    """One column per meter, in alphabetical order."""
    long = pd.read_parquet(
        CLEAN_DIR / f"{meter_type}.parquet",
        columns=["building_id", "ts_local", "value"],
        read_dictionary=["building_id"],  # far smaller than millions of repeated strings
    )
    # Built meter by meter: pivoting all of electricity at once peaked above 4 GB.
    meters = {
        str(name): group.set_index("ts_local")["value"]
        for name, group in long.groupby("building_id", observed=True)
    }
    return pd.DataFrame({name: meters[name] for name in sorted(meters)})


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

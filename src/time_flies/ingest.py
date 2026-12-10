"""Turn the wide source CSVs into one long, canonical table per meter type."""

import pandas as pd

from time_flies.config import CLEAN_DIR, METER_TYPES, RAW_DIR


def to_long(wide: pd.DataFrame, meter_type: str) -> pd.DataFrame:
    """One row per (building, hour). Missing hours become explicit NaN rows."""
    wide = wide.assign(timestamp=pd.to_datetime(wide["timestamp"])).set_index("timestamp")
    if wide.index.duplicated().any():
        raise ValueError(f"{meter_type}: duplicate timestamps in source")
    grid = pd.date_range(wide.index.min(), wide.index.max(), freq="h", name="ts_local")
    long = wide.reindex(grid).reset_index().melt("ts_local", var_name="building_id")
    long["meter_type"] = meter_type
    return long[["building_id", "meter_type", "ts_local", "value"]]


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    for meter_type in METER_TYPES:
        long = to_long(pd.read_csv(RAW_DIR / f"{meter_type}.csv"), meter_type)
        long.to_parquet(CLEAN_DIR / f"{meter_type}.parquet", index=False)
        print(f"{meter_type}: {long['building_id'].nunique()} meters, {len(long):,} rows")


if __name__ == "__main__":
    main()

"""Turn the source CSVs into canonical tables: readings, buildings and weather."""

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


def to_buildings(metadata: pd.DataFrame) -> pd.DataFrame:
    columns = ["building_id", "site_id", "primaryspaceusage", "sqm", "timezone"]
    return metadata[columns].rename(columns={"primaryspaceusage": "usage"})


def to_weather(weather: pd.DataFrame) -> pd.DataFrame:
    """Outdoor temperature on a complete hourly grid per site. Missing hours stay NaN."""
    weather = weather.assign(ts_local=pd.to_datetime(weather["timestamp"]))
    series = weather.set_index(["site_id", "ts_local"])["airTemperature"]
    hours = pd.date_range(weather["ts_local"].min(), weather["ts_local"].max(), freq="h")
    grid = pd.MultiIndex.from_product(
        [sorted(weather["site_id"].unique()), hours], names=["site_id", "ts_local"]
    )
    return series.reindex(grid).rename("temperature").reset_index()


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    for meter_type in METER_TYPES:
        long = to_long(pd.read_csv(RAW_DIR / f"{meter_type}.csv"), meter_type)
        long.to_parquet(CLEAN_DIR / f"{meter_type}.parquet", index=False)
        print(f"{meter_type}: {long['building_id'].nunique()} meters, {len(long):,} rows")
    buildings = to_buildings(pd.read_csv(RAW_DIR / "metadata.csv"))
    buildings.to_parquet(CLEAN_DIR / "buildings.parquet", index=False)
    weather = to_weather(pd.read_csv(RAW_DIR / "weather.csv"))
    weather.to_parquet(CLEAN_DIR / "weather.parquet", index=False)
    print(f"buildings: {len(buildings):,}, weather: {len(weather):,} rows")


if __name__ == "__main__":
    main()

"""Read the canonical tables."""

import pandas as pd

from time_flies.config import CLEAN_DIR


def join_weather(
    readings: pd.DataFrame, buildings: pd.DataFrame, weather: pd.DataFrame
) -> pd.DataFrame:
    """Attach building metadata and site temperature to readings, keeping every reading."""
    out = readings.merge(buildings, on="building_id", how="left", validate="many_to_one")
    return out.merge(weather, on=["site_id", "ts_local"], how="left", validate="many_to_one")


def load_many(meter_type: str, building_ids: list[str]) -> dict[str, pd.DataFrame]:
    """Several meters from one read, each indexed by local time, with temperature."""
    readings = pd.read_parquet(
        CLEAN_DIR / f"{meter_type}.parquet", filters=[("building_id", "in", building_ids)]
    )
    missing = set(building_ids) - set(readings["building_id"])
    if missing:
        raise KeyError(f"no {meter_type} meter for {sorted(missing)}")
    joined = join_weather(
        readings,
        pd.read_parquet(CLEAN_DIR / "buildings.parquet"),
        pd.read_parquet(CLEAN_DIR / "weather.parquet"),
    )
    return {
        str(name): group.set_index("ts_local").sort_index()
        for name, group in joined.groupby("building_id")
    }


def load_series(meter_type: str, building_id: str) -> pd.DataFrame:
    """One meter, indexed by local time, with temperature."""
    return load_many(meter_type, [building_id])[building_id]

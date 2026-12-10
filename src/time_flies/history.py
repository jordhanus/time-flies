"""One building's full history, reduced to daily values and laid out as SVG coordinates."""

import pandas as pd

from time_flies.config import CLEAN_DIR, METER_TYPES
from time_flies.quality import run_checks

WIDTH, HEIGHT, LEFT = 1000, 220, 60  # SVG units; LEFT leaves room for the y labels


def daily_history(values: pd.Series, meter_type: str) -> pd.DataFrame:
    """Mean, lowest and highest reading per day, and the share of its hours that were flagged."""
    daily = values.resample("D").agg(["mean", "min", "max"])
    daily["flagged"] = run_checks(values, meter_type).any(axis=1).resample("D").mean()
    return daily


def segments(present: pd.Series) -> list[list[int]]:
    """Positions of consecutive days with data, so that gaps stay visible as breaks."""
    out: list[list[int]] = [[]]
    for position, here in enumerate(present):
        if here:
            out[-1].append(position)
        elif out[-1]:
            out.append([])
    return [run for run in out if run]


def chart(daily: pd.DataFrame) -> dict:
    """Coordinates for the template: mean line, range band, flag cells and axis ticks."""
    low = min(0.0, daily["min"].min()) if daily["mean"].notna().any() else 0.0
    high = daily["max"].max() if daily["max"].max() > low else low + 1
    step = (WIDTH - LEFT) / len(daily)

    def x(i: int) -> float:
        return round(LEFT + (i + 0.5) * step, 1)

    def y(value: float) -> float:
        return round(HEIGHT - (value - low) / (high - low) * (HEIGHT - 10), 1)

    line, band = "", ""
    for run in segments(daily["mean"].notna()):
        line += "M" + "L".join(f"{x(i)},{y(daily['mean'].iloc[i])}" for i in run)
        top = [f"{x(i)},{y(daily['max'].iloc[i])}" for i in run]
        bottom = [f"{x(i)},{y(daily['min'].iloc[i])}" for i in reversed(run)]
        band += "M" + "L".join(top + bottom) + "Z"

    days = daily.index
    return {
        "line": line,
        "band": band,
        "cells": [
            {
                "x": round(LEFT + i * step, 1),
                "level": 1 if share < 0.25 else 2 if share < 0.75 else 3,
            }
            for i, share in enumerate(daily["flagged"])
            if share > 0
        ],
        "cell_width": round(step, 2),
        "y_ticks": [{"y": y(v), "label": f"{v:,.3g}"} for v in (low, (low + high) / 2, high)],
        "x_ticks": [
            {"x": x(i), "label": f"{day:%b %Y}"}
            for i, day in enumerate(days)
            if day.day == 1 and day.month in (1, 4, 7, 10)
        ],
        # significant digits, not decimals: a meter stuck at 0.0002 must not read as 0
        "hover": [
            [f"{d.day} {d:%b %Y}", *(None if pd.isna(v) else float(f"{v:.3g}") for v in row)]
            for d, row in zip(
                days, daily[["mean", "min", "max", "flagged"]].to_numpy(), strict=True
            )
        ],
    }


def building_charts(building_id: str) -> dict[str, dict]:
    """A chart for each meter the building has."""
    charts = {}
    for meter_type in METER_TYPES:
        readings = pd.read_parquet(
            CLEAN_DIR / f"{meter_type}.parquet",
            columns=["ts_local", "value"],
            filters=[("building_id", "==", building_id)],
        )
        if len(readings):
            values = readings.set_index("ts_local")["value"].sort_index()
            charts[meter_type] = chart(daily_history(values, meter_type))
    return charts

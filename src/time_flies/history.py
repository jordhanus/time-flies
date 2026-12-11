"""One building's full history, reduced to daily values and laid out as SVG coordinates."""

import pandas as pd

from time_flies.config import CLEAN_DIR, METER_TYPES
from time_flies.leak import leak_reference
from time_flies.quality import run_checks, spike_reference

WIDTH, HEIGHT, LEFT = 1000, 220, 60  # SVG units; LEFT leaves room for the y labels


def number(value: float) -> str:
    """Three significant digits (so 0.0002 stays visible), without scientific notation."""
    if pd.isna(value):
        return "-"
    return f"{value:,.0f}" if abs(value) >= 1000 else f"{value:.3g}"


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
        "start": f"{days[0]:%Y-%m-%d}",
        "end": f"{days[-1]:%Y-%m-%d}",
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
        "y_ticks": [{"y": y(v), "label": number(v)} for v in (low, (low + high) / 2, high)],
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


def load_values(building_id: str, meter_type: str) -> pd.Series | None:
    """One meter's hourly readings, or None if the building has no such meter."""
    readings = pd.read_parquet(
        CLEAN_DIR / f"{meter_type}.parquet",
        columns=["ts_local", "value"],
        filters=[("building_id", "==", building_id)],
    )
    return readings.set_index("ts_local")["value"].sort_index() if len(readings) else None


def building_charts(building_id: str) -> dict[str, dict]:
    """A chart for each meter the building has."""
    charts = {}
    for meter_type in METER_TYPES:
        values = load_values(building_id, meter_type)
        if values is not None:
            charts[meter_type] = chart(daily_history(values, meter_type))
    return charts


def day_detail(values: pd.Series, meter_type: str, day: pd.Timestamp) -> dict | None:
    """One day, hour by hour: readings, what was usual, and which checks fired."""
    day = day.normalize()
    on_day = values.index.normalize() == day
    if not on_day.any():
        return None
    # Checks run on the whole series, exactly as for the list, then the day is cut out.
    flags = run_checks(values, meter_type)[on_day]
    _, expected, limit = spike_reference(values)
    reading, usual = values[on_day], expected[on_day]

    seen = [*reading.dropna(), *(usual + limit).dropna(), *(usual - limit).clip(lower=0).dropna()]
    low = min([0.0, *seen])
    high = max(seen, default=low) if max(seen, default=low) > low else low + 1

    def x(hour: int) -> float:
        return round(LEFT + (hour + 0.5) * (WIDTH - LEFT) / 24, 1)

    def y(value: float) -> float:
        return round(HEIGHT - (value - low) / (high - low) * (HEIGHT - 10), 1)

    def path(series: pd.Series) -> str:
        runs = segments(series.notna())
        return "".join(
            "M" + "L".join(f"{x(series.index[i].hour)},{y(series.iloc[i])}" for i in run)
            for run in runs
        )

    band = ""
    for run in segments(usual.notna()):
        hours = [usual.index[i].hour for i in run]
        top = [f"{x(h)},{y(usual.iloc[i] + limit)}" for h, i in zip(hours, run, strict=True)]
        bottom = [
            f"{x(h)},{y(max(low, usual.iloc[i] - limit))}" for h, i in zip(hours, run, strict=True)
        ]
        band += "M" + "L".join(top + bottom[::-1]) + "Z"

    rows = [
        {
            "hour": f"{stamp:%H:00}",
            "reading": number(value),
            "usual": number(usual[stamp]),
            "checks": [name for name in flags.columns if flags.at[stamp, name]],
        }
        for stamp, value in reading.items()
    ]
    night = None
    if meter_type == "water":
        today = leak_reference(values).loc[day]
        night = {key: number(value) for key, value in today.items()}
        night["alarm"] = bool(today["floor"] > today["level"])

    return {
        "title": f"{day:%A} {day.day} {day:%B %Y}",
        "previous": f"{day - pd.Timedelta(days=1):%Y-%m-%d}",
        "next": f"{day + pd.Timedelta(days=1):%Y-%m-%d}",
        "limit": number(limit),
        "rows": rows,
        "fired": {name: int(count) for name, count in flags.sum().items() if count},
        "night": night,
        "line": path(reading),
        "usual_line": path(usual),
        "band": band,
        "points": [
            {"x": x(stamp.hour), "y": y(value), "flagged": bool(flags.loc[stamp].any())}
            for stamp, value in reading.dropna().items()
        ],
        "y_ticks": [{"y": y(v), "label": number(v)} for v in (low, (low + high) / 2, high)],
        "x_ticks": [{"x": x(h), "label": f"{h:02d}:00"} for h in range(0, 24, 3)],
    }

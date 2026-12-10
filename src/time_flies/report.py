"""Build the list of buildings that need attention, as of the last day of data."""

import json

import pandas as pd

from time_flies.config import CLEAN_DIR, DATA_DIR, METER_TYPES
from time_flies.drift import first_alarm
from time_flies.leak import leak_alarms
from time_flies.prepare import mask_flagged
from time_flies.quality import run_checks
from time_flies.selection import load_wide, usable_meters

REPORT_PATH = DATA_DIR / "results" / "attention.json"
WINDOW_DAYS = 30
MIN_FLAGGED = 0.05
DEAD = 0.99  # nearly every hour flagged


def quality_reason(values: pd.Series, meter_type: str) -> dict | None:
    """Reason to look at a meter if enough of its recent hours fail a check."""
    recent = run_checks(values, meter_type).iloc[-24 * WINDOW_DAYS :]
    share = float(recent.any(axis=1).mean())
    if share < MIN_FLAGGED:
        return None
    # A day of identical readings is also a flatline; name it by the more specific check.
    named = recent.assign(flatline=recent["flatline"] & ~recent["daily_resolution"])
    worst = named.mean().idxmax()
    return {
        "kind": "quality",
        "check": worst,
        "meter": meter_type,
        "share": share,
        "daily": recent.any(axis=1).resample("D").mean().round(2).tolist(),
        "text": f"{meter_type}: {share:.0%} of hours flagged, mostly {worst.replace('_', ' ')}",
    }


def leak_reason(values: pd.Series) -> dict | None:
    alarms = leak_alarms(values).iloc[-WINDOW_DAYS:]
    if not alarms.any():
        return None
    first = alarms[alarms].index[0].date()
    return {
        "kind": "leak",
        "check": "leak",
        "meter": "water",
        "share": float(alarms.mean()),
        "daily": alarms.astype(float).tolist(),
        "text": f"water: night flow raised on {alarms.sum()} days, first on {first}",
    }


def drift_status(values: pd.Series, temperature: pd.Series) -> str:
    """Experimental: first day of the last year that left the earlier year's baseline."""
    data = pd.DataFrame({"value": values, "temperature": temperature.reindex(values.index)})
    split = values.index.max().normalize() - pd.DateOffset(years=1) + pd.Timedelta(days=1)
    baseline, monitored = data[data.index < split].copy(), data[data.index >= split]
    if baseline["temperature"].isna().all() or monitored["temperature"].isna().all():
        return "not checked"
    baseline["value"] = mask_flagged(baseline["value"], "electricity")
    alarm = first_alarm(baseline, monitored)
    return "no alarm" if alarm is None else f"since {alarm.date()}"


def rank(reasons_by_building: dict[str, list[dict]]) -> list[str]:
    """Leaks first, then partly bad meters (worst first), then completely bad ones.

    A dead meter is easy to spot; a half-broken one is easy to miss.
    """

    def key(name: str):
        reasons = reasons_by_building[name]
        leaking = any(r["kind"] == "leak" for r in reasons)
        partly = [r["share"] for r in reasons if r["share"] < DEAD]
        return (not leaking, not partly, -max(partly, default=0), name)

    return sorted(reasons_by_building, key=key)


def main() -> None:
    reasons: dict[str, list[dict]] = {}
    checked = 0
    for meter_type in METER_TYPES:
        wide = load_wide(meter_type)
        checked += wide.shape[1]
        usable = set(usable_meters(wide, meter_type))
        for name, values in wide.items():
            found = [quality_reason(values, meter_type)]
            if meter_type == "water" and name in usable:
                found.append(leak_reason(values))
            if any(found):
                reasons.setdefault(name, []).extend(r for r in found if r)

    buildings = pd.read_parquet(CLEAN_DIR / "buildings.parquet").set_index("building_id")
    weather = pd.read_parquet(CLEAN_DIR / "weather.parquet")
    temperature = {
        site: group.set_index("ts_local")["temperature"]
        for site, group in weather.groupby("site_id")
    }
    electricity = load_wide("electricity")
    usable = set(usable_meters(electricity, "electricity"))

    rows = []
    for name in rank(reasons):
        site = buildings.at[name, "site_id"]
        drift = "not checked"
        if name in usable and site in temperature:
            drift = drift_status(electricity[name], temperature[site])
        usage = buildings.at[name, "usage"]
        rows.append(
            {
                "building_id": name,
                "site_id": site,
                "usage": None if pd.isna(usage) else usage,
                "reasons": reasons[name],
                "drift": drift,
            }
        )

    as_of = str(electricity.index.max().date())
    leaks = sum(any(r["kind"] == "leak" for r in row["reasons"]) for row in rows)
    report = {"as_of": as_of, "window_days": WINDOW_DAYS, "meters_checked": checked}
    report["possible_leaks"] = leaks
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps({**report, "buildings": rows}, indent=1))
    print(f"as of {as_of}: {checked} meters checked")
    print(f"{len(rows)} buildings need attention, {leaks} of them for a possible leak")


if __name__ == "__main__":
    main()

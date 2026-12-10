"""Inject a level shift into 2017 and see whether the CUSUM notices. Run `make compare` first."""

import numpy as np
import pandas as pd

from time_flies.compare import RESULTS_DIR
from time_flies.drift import daily_residuals, first_alarm
from time_flies.models import fit_harmonic
from time_flies.prepare import mask_flagged
from time_flies.store import load_many

MONITOR_FROM = pd.Timestamp("2017-01-01")
SHIFT_FROM = pd.Timestamp("2017-07-01")
WINDOW = pd.Timedelta(days=60)


def inject_shift(data: pd.DataFrame, factor: float, start: pd.Timestamp) -> pd.DataFrame:
    out = data.copy()
    out.loc[out.index >= start, "value"] *= factor
    return out


def evaluate_meter(data: pd.DataFrame, factors: list[float]) -> dict:
    baseline = data[data.index < MONITOR_FROM][["value", "temperature"]].copy()
    baseline["value"] = mask_flagged(baseline["value"], "electricity")
    monitored = data[data.index >= MONITOR_FROM][["value", "temperature"]]
    beta = fit_harmonic(baseline)[0]
    alarms = {"none": first_alarm(baseline, monitored, beta)}
    for factor in factors:
        shifted = inject_shift(monitored, factor, SHIFT_FROM)
        alarms[factor] = first_alarm(baseline, shifted, beta)
    # How far the untouched first half of 2017 sits from the baseline, in baseline spreads.
    reference = daily_residuals(baseline, beta)
    later = daily_residuals(monitored[monitored.index < SHIFT_FROM], beta)
    alarms["error_ratio"] = np.sqrt((later**2).mean()) / reference.std()
    return alarms


def main(factors: tuple[float, ...] = (1.05, 1.15, 1.30)) -> None:
    meters = pd.read_parquet(RESULTS_DIR / "forecasts.parquet")["building_id"].unique().tolist()
    series = load_many("electricity", meters)
    alarms = [evaluate_meter(series[b], list(factors)) for b in meters]

    # Without any injection: how often does a real meter leave its 2016 baseline?
    natural = [a["none"] for a in alarms]
    before = sum(t is not None and t < SHIFT_FROM for t in natural)
    total = sum(t is not None for t in natural)
    print(f"no injection: {total}/{len(meters)} meters alarm in 2017, {before} before July")

    ratio = np.median([a["error_ratio"] for a in alarms])
    print(f"daily error in Jan-Jun 2017 is {ratio:.2f} times the 2016 spread (median meter)")

    # Injection can only be judged on meters that are still quiet when it starts.
    quiet = [a for a in alarms if a["none"] is None or a["none"] >= SHIFT_FROM]
    end = SHIFT_FROM + WINDOW
    control = sum(a["none"] is not None and a["none"] < end for a in quiet)
    print(f"{len(quiet)} meters quiet until July; without a shift {control} alarm by {end.date()}")
    for factor in factors:
        delays = [
            (a[factor] - SHIFT_FROM).days
            for a in quiet
            if a[factor] is not None and a[factor] < end
        ]
        median = pd.Series(delays).median()
        print(
            f"+{factor - 1:.0%}: {len(delays)}/{len(quiet)} alarm within {WINDOW.days} days, "
            f"median delay {median:.0f} days"
        )


if __name__ == "__main__":
    main()

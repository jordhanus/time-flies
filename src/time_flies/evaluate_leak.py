"""Inject a constant leak into water meters and see whether night flow reveals it."""

import numpy as np
import pandas as pd

from time_flies.leak import leak_alarms
from time_flies.selection import load_wide, usable_meters

WINDOW = pd.Timedelta(days=30)


def inject_leak(values: pd.Series, share: float, start: pd.Timestamp) -> pd.Series:
    """Add a constant flow, sized as a share of the mean flow before it starts."""
    out = values.copy()
    out[out.index >= start] += share * values[values.index < start].mean()
    return out


def detected(values: pd.Series, start: pd.Timestamp) -> int | None:
    """Days from `start` to the first alarm within the window."""
    alarms = leak_alarms(values)
    hits = alarms[(alarms.index >= start) & (alarms.index < start + WINDOW) & alarms]
    return (hits.index[0] - start).days if len(hits) else None


def main(shares: tuple[float, ...] = (0.1, 0.25, 0.5), seed: int = 0) -> None:
    wide = load_wide("water")
    meters = usable_meters(wide, "water")
    rng = np.random.default_rng(seed)
    days = pd.date_range("2017-01-01", "2017-11-30", freq="D")
    starts = pd.DatetimeIndex(rng.choice(days, size=len(meters)))

    # Without injection every alarm episode is either false or a real, unlabelled rise.
    episodes = []
    for name in meters:
        alarms = leak_alarms(wide[name]).loc["2017"]
        episodes.append((alarms & ~alarms.shift(fill_value=False)).sum())
    print(f"{len(meters)} usable water meters")
    print(
        f"no injection, 2017: {np.mean(episodes):.2f} alarm episodes per meter, "
        f"{np.count_nonzero(episodes)}/{len(meters)} meters with at least one"
    )

    for share in (0.0, *shares):
        delays = [
            detected(inject_leak(wide[name], share, start), start)
            for name, start in zip(meters, starts, strict=True)
        ]
        found = [d for d in delays if d is not None]
        print(
            f"leak of {share:.0%} of mean flow: {len(found)}/{len(meters)} alarm within "
            f"{WINDOW.days} days, median delay {pd.Series(found).median():.0f} days"
        )


if __name__ == "__main__":
    main()

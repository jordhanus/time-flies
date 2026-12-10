"""Score the quality checks against injected faults on reasonably complete meters."""

import numpy as np
import pandas as pd

from time_flies.config import CLEAN_DIR, METER_TYPES
from time_flies.faults import FAULTS, inject
from time_flies.quality import run_checks


def score_meter(values: pd.Series, meter_type: str, rng: np.random.Generator) -> list[dict]:
    corrupted, events = inject(values, rng)
    before = run_checks(values, meter_type)
    after = run_checks(corrupted, meter_type)
    rows = []
    for name, start, stop in events:
        if name == "dropout" and meter_type == "water":
            continue  # zero water use is normal
        check = FAULTS[name][1]
        # Only score hours the fault really changed: 0 * 1000 is still 0, and NaN stays NaN.
        old, new = values.iloc[start:stop], corrupted.iloc[start:stop]
        changed = old.notna() & old.ne(new)
        rows.append(
            {
                "fault": name,
                # share of the changed hours that were flagged
                "hours_caught": after[check].iloc[start:stop][changed].mean(),
                # share of all hours the same check already flags on the untouched series
                "background_rate": before[check].mean(),
            }
        )
    return rows


def main(n_meters: int = 50, seed: int = 0) -> None:
    rng = np.random.default_rng(seed)
    for meter_type in METER_TYPES:
        long = pd.read_parquet(CLEAN_DIR / f"{meter_type}.parquet")
        wide = long.pivot(index="ts_local", columns="building_id", values="value")
        usable = wide.columns[(wide.isna().mean() < 0.1) & ((wide > 0).mean() > 0.2)]
        chosen = rng.choice(usable, size=min(n_meters, len(usable)), replace=False)
        rows = [row for b in chosen for row in score_meter(wide[b], meter_type, rng)]
        print(f"\n{meter_type} ({len(chosen)} meters)")
        print(pd.DataFrame(rows).groupby("fault").mean().round(4).to_string())


if __name__ == "__main__":
    main()

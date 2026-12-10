"""Inject known faults into a series, so the quality checks can be scored."""

import numpy as np
import pandas as pd

# fault name -> (duration in hours, check expected to catch it)
FAULTS = {
    "gap": (24, "missing"),
    "negative": (3, "negative"),
    "flatline": (48, "flatline"),
    "spike": (1, "spike"),
    "dropout": (3, "dropout"),
    "unit_error": (24, "spike"),
}


def inject(values: pd.Series, rng: np.random.Generator) -> tuple[pd.Series, list[tuple]]:
    """Return a corrupted copy and a list of (fault, start, stop) positions.

    Each fault lands in its own slice of the series, so faults never overlap.
    """
    corrupted = values.copy()
    events = []
    slot = len(values) // len(FAULTS)
    for i, name in enumerate(rng.permutation(list(FAULTS))):
        hours = FAULTS[name][0]
        start = i * slot + int(rng.integers(0, slot - hours))
        stop = start + hours
        window = corrupted.iloc[start:stop]
        typical = values[values > 0].median()
        if name == "gap":
            window = window * np.nan
        elif name == "negative":
            window = -(window.abs() + typical)
        elif name == "flatline":
            window = pd.Series(typical, index=window.index)
        elif name == "spike":
            window = window + 20 * typical
        elif name == "dropout":
            window = window * 0
        elif name == "unit_error":  # e.g. a feed switching from kWh to Wh
            window = window * 1000
        corrupted.iloc[start:stop] = window
        events.append((str(name), start, stop))
    return corrupted, events

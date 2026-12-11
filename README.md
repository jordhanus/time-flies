# time-flies

Building meter data is messy: gaps, stuck sensors, spikes, dropouts to zero. This turns two years
of hourly electricity and water readings into a list of buildings that need attention, and
measures how far each method can be trusted.

**[Try the demo](https://jordhanus.github.io/time-flies/)**, no install needed. It is a static
snapshot: ten buildings can be opened, with hourly readings for the last 30 days of data.

[![The list of buildings that need attention](docs/figures/dashboard.png)](https://jordhanus.github.io/time-flies/)

```mermaid
flowchart LR
  A[Meter, weather and<br>building CSVs] --> B[Parquet<br>one row per hour]
  B --> C[Quality checks<br>flag, never overwrite]
  C --> D[Forecasts and<br>prediction intervals]
  B --> E[Leak rule on<br>night flow]
  C --> F[Attention list<br>page and JSON API]
  E --> F
  D -.-> G[Drift monitor<br>experimental] -.-> F
```

## Run it
Needs [uv](https://docs.astral.sh/uv/) and `make`.

```bash
make demo   # download (~210 MB), build the list, serve it on http://127.0.0.1:5000
```

## Results
Faults and leaks are injected, because the data has no labels.

| Question | Answer |
|---|---|
| Are injected faults flagged? | Gaps, negatives and stuck values 100% of changed hours, spikes 94%, unit errors 96%, short dropouts 83%. The flatline check also flags 12% of untouched electricity hours |
| Week-ahead electricity forecast, median MASE (50 meters) | gradient boosting 0.82, harmonic regression 0.86, repeat last week 0.95 |
| Clearly better than repeating last week? | Gradient boosting on 26 of 50 meters, worse on 1 |
| 90% prediction intervals | cover 90%, but are about half the mean load wide |
| Leak of 25% of mean flow found within 30 days | 77 of 103 water meters |
| Level-shift detection (CUSUM) | **not usable yet**: 40 of 50 meters alarm with nothing injected |

Forecasts were given the observed temperature, as if the weather forecast were perfect. Details
and caveats are in [`docs/results.md`](docs/results.md).

## Look further
- [`docs/exploration.md`](docs/exploration.md): seasonality and stationarity.
- [`docs/decisions.md`](docs/decisions.md): choices made and their limits.
- Reproduce the numbers: `make evaluate`, `make compare`, `make diagnose`, `make drift`,
  `make leak` (`diagnose` and `drift` use the output of `compare`).

## How this was built
Built with an AI coding agent (Claude Code) working from [`docs/spec.md`](docs/spec.md), under the
rules in [`CLAUDE.md`](CLAUDE.md), with `make check` as the gate locally and in CI.

## Data
[Building Data Genome Project 2](https://github.com/buds-lab/building-data-genome-project-2),
CC BY-SA 4.0. The data is downloaded, not committed.

> Miller, C. et al. "The Building Data Genome Project 2, energy meter data from the ASHRAE Great
> Energy Predictor III competition." *Scientific Data* 7, 368 (2020).
> https://doi.org/10.1038/s41597-020-00712-x

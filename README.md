# time-flies

Data quality and time series analysis for building energy and water meters. Work in progress.

```bash
make data      # download (~210 MB) and convert to Parquet
make evaluate  # score the quality checks on injected faults
make check     # lint and tests
```

## How this was built

Built with an AI coding agent (Claude Code) working from [`docs/spec.md`](docs/spec.md), under the
rules in [`CLAUDE.md`](CLAUDE.md), with `make check` as the gate locally and in CI. Design choices
are logged in [`docs/decisions.md`](docs/decisions.md).

## Data

[Building Data Genome Project 2](https://github.com/buds-lab/building-data-genome-project-2),
CC BY-SA 4.0. The data is downloaded, not committed.

> Miller, C. et al. "The Building Data Genome Project 2, energy meter data from the ASHRAE Great
> Energy Predictor III competition." *Scientific Data* 7, 368 (2020).
> https://doi.org/10.1038/s41597-020-00712-x

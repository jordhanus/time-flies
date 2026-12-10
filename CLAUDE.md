# time-flies

Data quality and time series analysis for building energy and water meters. A two-day demo:
prefer small, readable code that its author can explain over features.

## Commands
- `make check`: lint, format check and tests. Must pass before any work is called done.
- `make data`: download and ingest. `make evaluate`: score the quality checks.

## Workflow
1. Work from one item in `docs/spec.md`. If it is not there, add it with acceptance criteria first.
2. Write or update tests with the code. Tests use small synthetic series, never the downloaded data.
3. Run `make check`, then tick the item in the spec.
4. Record non-obvious choices in `docs/decisions.md`.

## Rules
- Raw values are never overwritten; checks only add flags.
- Timestamps are naive local time (`ts_local`). Do not convert to UTC (see decisions).
- No look-ahead in forecasting or alerting: training data must precede what is predicted.
- Every model is compared with a seasonal-naive baseline.
- Quote only numbers produced by code in this repo, including unflattering ones.
- Never commit `data/`.

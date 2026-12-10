# Spec

**Goal:** show how messy building meter data becomes trustworthy time series insights.

**Non-goals:** streaming, orchestration, deep learning, authentication, a rich frontend.

## M1: Data foundation
- [x] Download and ingest electricity and water into one long format; missing hours are explicit.
- [x] Checks for missing, negative, flatline and spike values, flagging only.
- [x] Fault injection that reports the share of changed hours caught and the background flag rate.
- [x] Detect short electricity dropouts to zero (found during M2 exploration).
- [x] Detect daily totals disguised as hourly data.
- [x] Building metadata and weather ingested and joined.

## M2: Time series analysis
Accuracy is reported as CV(RMSE), NMBE and MASE. Models only see data before the forecast origin.

- [x] Exploration: MSTL decomposition (daily and weekly), ACF/PACF, ADF and KPSS tests, and
      seasonal strength, for a few contrasting buildings.
- [x] Backtest harness: rolling origin, seasonal-naive baseline, metrics per building.
- [x] Dynamic harmonic regression: Fourier and calendar terms, heating and cooling degrees,
      autoregressive errors.
- [x] Gradient boosting on lags, calendar and temperature; compared with the above across many
      buildings, with a Diebold-Mariano test on the differences.
- [x] Residual diagnostics, and conformal prediction intervals with measured coverage.
- [x] Drift and changepoint detection (CUSUM) on residuals, tested on an injected level shift.
- [ ] Water leak detection from minimum night flow, tested on an injected leak.

Backtests use observed temperature as if it were a perfect weather forecast. Say so in results.

## M3: Presentation
- [ ] Flask API and one page listing which buildings need attention and why.
- [ ] README readable in two minutes: problem, diagram, results, one command to run.

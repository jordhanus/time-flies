# Spec

**Goal:** show how messy building meter data becomes trustworthy time series insights.

**Non-goals:** streaming, orchestration, deep learning, authentication, a rich frontend.

## M1: Data foundation
- [x] Download and ingest electricity and water into one long format; missing hours are explicit.
- [x] Checks for missing, negative, flatline and spike values, flagging only.
- [x] Fault injection that reports the share of changed hours caught and the background flag rate.
- [x] Detect daily totals disguised as hourly data.
- [ ] Building metadata and weather ingested and joined.

## M2: Time series analysis
- [ ] Decomposition: daily and weekly seasonality and trend for a chosen building.
- [ ] Forecasting: seasonal-naive, calendar and temperature regression, gradient boosting;
      rolling-origin backtest; CV(RMSE) and NMBE per model across many buildings.
- [ ] Residual diagnostics and prediction intervals with measured coverage.
- [ ] Drift and changepoint detection on residuals, tested on an injected level shift.
- [ ] Water leak detection from minimum night flow, tested on an injected leak.

## M3: Presentation
- [ ] Flask API and one page listing which buildings need attention and why.
- [ ] README readable in two minutes: problem, diagram, results, one command to run.

# Spec

**Goal:** show how messy building meter data becomes trustworthy time series insights.

**Non-goals:** streaming, orchestration, deep learning, authentication, a rich frontend.

## M1: Data foundation
- [x] Download and ingest electricity and water into one long format; missing hours are explicit.
- [x] Checks for missing, negative, flatline and spike values, flagging only.
- [x] Fault injection that reports the share of changed hours caught and the background flag rate.
- [x] Detect short electricity dropouts to zero (found during M2 exploration).
- [x] Detect daily totals disguised as hourly data.
- [x] Spike check ignores dead stretches (one value for a week or more) when working out what is
      usual, so a meter that starts working again is not reported as spiking.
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
- [x] Water leak detection from minimum night flow, tested on an injected leak.

Backtests use observed temperature as if it were a perfect weather forecast. Say so in results.

## M3: Presentation
- [x] Flask API and one page listing which buildings need attention and why.
      `make report` builds the list as of the last day of data, looking at the 30 days before.
      A building is listed for a leak alarm, or for a meter with at least 5% of hours flagged.
      Drift is shown as experimental and never puts a building on the list.
      Order: leaks, then partly bad meters (worst first), then those with 99% or more flagged.
- [x] README readable in two minutes: problem, diagram, results, one command to run.
- [x] Easier page to scan: summary tiles, counts per problem that filter the list, search, and a
      30-day strip per meter. Light and dark. No build step or external assets.
- [x] A page per building: for each meter, daily mean and range over the full history, flagged
      days marked underneath, values on hover.
- [x] Click a day for its hourly readings, what the spike check considered usual, which checks
      fired, and for water the night-flow test. Methods are explained on the page. The numbers
      shown come from the same functions that raise the flags.
- [x] Static snapshot of the pages on GitHub Pages, so visitors need no install. `make site` renders
      the app's own pages: the full list, building pages for the first two of each main problem,
      and hourly views for the 30 days of the report. Nothing links to a page that was not
      exported, the pages say they are a snapshot and credit the data, and no data is committed.

# Decisions

## Timestamps stay in local time
The source has a regular hourly grid in local time, with no DST gaps or repeats. Converting to
UTC would mean guessing what happened in the skipped and repeated hours, so we keep `ts_local`
and store the building's timezone as metadata.

## Quality checks flag, they never overwrite
Raw values are kept as received. Each check adds a boolean column, so a consumer decides what to
exclude and every decision can be traced.

## Parquet instead of a time series database
Two meter types and two years fit comfortably on one machine. At thousands of buildings with live
ingest, a time series database (for example TimescaleDB) would be the next step.

## Daily data disguised as hourly is its own check
At site Gator, 89% of electricity meter-days hold one value for all 24 hours, changing at midnight.
Sample values are multiples of 1/24, which suggests daily totals spread over hours (an inference;
the source does not say). The sensor is not necessarily broken, but hourly models must skip these.

## Fault scores count only changed hours
Multiplying a zero night reading by 1000 changes nothing, so it cannot be detected. A 1.0 score
means these blunt faults are caught, not that the checks catch subtle ones.

## Harmonic regression is fitted in two steps
Least squares on the calendar, Fourier and degree terms, then an autoregression (lags 1, 2, 24,
168) on the residuals. This is faster than estimating both jointly with ARIMA errors, and there is
no moving-average part. It uses the last 52 weeks; gradient boosting uses all earlier data.

## How the comparison is scored
- 13 one-week forecasts per meter, one every four weeks through 2017.
- Training data is cleaned by the checks, using the training slice only. Actuals are scored as
  received, so faults in the test weeks count against every model.
- The MASE scale is the seasonal-naive error on cleaned data before the first forecast.
- Diebold-Mariano uses daily mean squared error with Newey-West variance (7 lags). The days are
  not contiguous (one week in four), so a few lags span a break between folds.
- The per-meter p < 0.05 counts are not corrected for testing 50 meters.
- Meters are chosen as usable from both years, so eligibility (not training) sees the test year.

## Memory limits shape the loading
Comparing models first ran out of memory on an 8 GB machine. `load_wide` now builds the table
meter by meter, workers receive only their own meter, and there are four of them.

## Split conformal intervals, calibrated on past folds
Each week's interval uses absolute errors from earlier weeks of the same meter, so there is no
look-ahead and no normality assumption. The coverage guarantee of conformal prediction assumes
exchangeable errors, which time series do not give, so coverage is measured rather than assumed.
The first four folds only calibrate. Adaptive conformal methods would be the next step.

## Drift is measured against a frozen baseline
The forecasting models use recent values, so they would learn a shift and hide it. The monitor
instead uses the regression part of the harmonic model, fitted once on 2016. CUSUM (slack 0.5)
runs on daily mean residuals, and its threshold comes from a 28-day block bootstrap of the 2016
residuals, which keeps autocorrelation that a textbook table would ignore. Monitored readings are
not cleaned. Settings were not tuned after seeing the results. Likely next steps: set the
threshold from out-of-sample errors (needs more history) and re-baseline after confirmed changes.

## Leak alarms use a rule, not a forecast
A leak adds flow at all hours, and is easiest to see when real demand is lowest. The rule compares
the lowest of the last seven nightly minima with the eight weeks before, so one busy night cannot
trigger it. It only looks backwards. It finds new leaks, not ones present from the start, and a
leak left running becomes the new normal after some weeks, so alarms need to be kept open.

## The attention list is built ahead, then served
`make report` writes one JSON file and Flask only reads it, so the page is instant and the
analysis can be tested without a server. It is a snapshot as of the last day of data, not live
monitoring. Leak alarms are only run on the water meters that pass the usability filter. The 5%
threshold for listing a meter is a judgement call, not something measured.

## Partly broken meters rank above dead ones
A meter with nearly every hour flagged is obvious to anyone who opens it. A half-broken one still
produces plausible totals, so it is listed first. This is a product judgement, not a measured one.

## Dead stretches do not define what is usual
The spike check used to treat a meter stuck for months as the normal level, so real readings
after a recovery looked like spikes. One value repeated for a week or more is now left out.
The trade, on the injected faults for electricity: untouched hours flagged as spikes fell from
0.65% to 0.28%, while injected spikes caught fell from 100% to 94% and unit errors from 98% to
96%. The misses were faults placed inside dead stretches, where there is nothing to compare with,
so a lone large value in the middle of a long dead period can now pass every check.

## The public demo is a static snapshot
GitHub Pages only serves files, so `make site` asks the Flask app for its own pages and saves them:
one set of templates, and no server to look after. Only a few buildings and the report's 30 days
are exported. The data ends in 2017, so a live server would show the same thing. The workflow
downloads the data and rebuilds on each push to `main`, so the data stays out of the repository.

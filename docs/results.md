# Forecast comparison
Produced by `make compare`: week-ahead forecasts for 50 electricity meters, sampled at random
(seed 0) from 885 usable ones. Values are medians across meters. How it is scored: see decisions.

| model | CV(RMSE) | NMBE | MASE | better than naive | worse than naive |
|---|---|---|---|---|---|
| seasonal naive | 0.200 | 0.015 | 0.950 | - | - |
| harmonic regression | 0.172 | 0.003 | 0.855 | 25 | 2 |
| gradient boosting | 0.161 | -0.000 | 0.823 | 26 | 1 |

The last two columns count meters where Diebold-Mariano gives p < 0.05.

- Gradient boosting has the lower MASE than harmonic regression on 33 of 50 meters (Wilcoxon
  signed-rank p = 0.009).
- On about half the meters, neither model is detectably better than repeating last week.
- Both models were given observed temperature, as if the weather forecast were perfect, so real
  accuracy would likely be worse.

## Residual diagnostics
Produced by `make diagnose`, same 50 meters. One-step residuals of the harmonic regression,
fitted on data before 2017: median autocorrelation 0.014 at lag 1, 0.094 at lag 24 and 0.121 at
lag 168. Ljung-Box over 168 lags rejects white noise on 50 of 50 meters. The model leaves daily
and weekly structure unexplained.

## 90% prediction intervals
Split conformal intervals around gradient boosting. Medians across meters.

| calibration | coverage | 00-06h | 09-17h | width / mean load |
|---|---|---|---|---|
| all hours together | 0.901 | 0.944 | 0.860 | 0.490 |
| per hour of day | 0.902 | 0.893 | 0.909 | 0.516 |

- One quantile for all hours reaches 90% on average by being too wide at night and too narrow in
  working hours. Calibrating per hour fixes that for slightly wider intervals.
- Coverage still differs between meters: 0.844 to 0.961 (10th to 90th percentile, per hour).
- The intervals are wide: about half the mean load from top to bottom.

## Level-shift detection (CUSUM)
Produced by `make drift`, same 50 meters. Baseline fitted on 2016, monitored through 2017.

- **With nothing injected, 40 of 50 meters alarm during 2017** (23 before July), although the
  threshold was set for a 5% chance per year of unchanged data.
- Daily errors in January to June 2017 are 1.19 times the 2016 spread on the median meter, so
  the in-sample threshold is too low. Real changes in building use are probably part of it too;
  without labels the two cannot be separated.

Shifts injected on 1 July, judged on the 27 meters still quiet by then, within 60 days:

| injected shift | meters alarming | median delay (days) |
|---|---|---|
| none | 9 | - |
| +5% | 8 | 28 |
| +15% | 12 | 28 |
| +30% | 19 | 16 |

As it stands this is not usable for alerting: only the 30% shift stands well clear of no shift.

## Water leak detection
Produced by `make leak`: 103 usable water meters. A constant leak is added from a random day in
2017 (seed 0) and counted if an alarm follows within 30 days.

| leak, share of mean flow | meters alarming | median delay (days) |
|---|---|---|
| none | 0 of 103 | - |
| 10% | 41 of 103 | 6 |
| 25% | 77 of 103 | 6 |
| 50% | 87 of 103 | 6 |

- Without injection, 2017 gives 0.25 alarm episodes per meter; 19 meters have at least one. These
  are false alarms or real rises, and there are no labels to tell which.
- A delay of 6 days is the fastest possible, because seven raised nights are required.
- 16 meters miss even the 50% leak.

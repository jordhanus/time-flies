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

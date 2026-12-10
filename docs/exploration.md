# Exploration

Three meters, one per case, picked reproducibly by `make explore`. Series are cleaned with the
quality checks and gaps filled from the same hour in other weeks, for analysis only.

| meter | building | daily strength | weekly strength | ADF p | KPSS p | ADF p (diff 168) | KPSS p (diff 168) |
|---|---|---|---|---|---|---|---|
| electricity | Bull_office_Anne | 0.300 | 0.501 | 0.000 | 0.011 | 0.000 | 0.100 |
| electricity | Bear_education_Alfredo | 0.520 | 0.526 | 0.016 | 0.010 | 0.000 | 0.100 |
| water | Bobcat_office_Justine | 0.763 | 0.686 | 0.549 | 0.010 | 0.000 | 0.100 |

**Reading the table**
- *Strength* runs from 0 (no seasonality) to 1 (Hyndman's measure on the MSTL components).
- ADF's null hypothesis is a unit root; KPSS's null is stationarity. Using both guards against
  reading a failure to reject as proof.
- On the raw series KPSS rejects stationarity for all three. After differencing at lag 168, ADF
  rejects a unit root and KPSS no longer rejects. (KPSS p-values are only tabulated between 0.01
  and 0.10, so those are bounds.)
- The water meter has the strongest daily and weekly pattern, as use stops at night.

**What it changed**
- Both a daily and a weekly cycle matter, so models need both.
- The office series showed short drops to zero that no quality check caught. That led to the
  `dropout` check.
- Quality changes conclusions: masking those dropouts raised the office meter's weekly strength
  from 0.50 to 0.74, and ADF then no longer rejected a unit root (p = 0.30, was below 0.001).

## Office electricity
![MSTL decomposition](figures/mstl_electricity_Bull_office_Anne.png)
![ACF and PACF](figures/acf_electricity_Bull_office_Anne.png)

## Education electricity
![MSTL decomposition](figures/mstl_electricity_Bear_education_Alfredo.png)

## Office water
![MSTL decomposition](figures/mstl_water_Bobcat_office_Justine.png)

Figures are derived from the Building Data Genome Project 2 (CC BY-SA 4.0).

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

# Results

Every number here is filled in from a file a script wrote: `docs/results/` or `site/data/`. Measured
<!--n:summary.measured_at:-->x<!--/n--> at commit `<!--n:summary.commit:-->x<!--/n-->`.

| ID | Status | Evidence |
|---|---|---|
| M0 gate | **Go** | <!--n:summary.gate_operators_90pct:d-->x<!--/n--> operators have forecast and demand for 90% of the last 12 months' hours. 40 were needed |
| AC1 | **Pass** | <!--n:summary.duplicate_operator_hours:d-->x<!--/n--> duplicates in <!--n:summary.operator_hours:,-->x<!--/n--> operator-hours. `operator_hour_is_unique`, `demand_is_positive_unless_flagged` and `gaps_over_3h_are_flagged` pass in CI and on the full data. <!--n:summary.flagged_pct:.2f-->x<!--/n-->% of hours are flagged |
| AC2 | **Pass** | Five random dates, below |
| AC3 | **Pass** | Compared with EIA's totals, below |
| AC4 | **Pass** | Cold Airflow backfill, below |
| AC5 | 0 of 14 days | Starts when the page is public |
| AC6 | **Pass** | `scored_hours_are_complete`, `scorecard_hours_match_scored_hours` and `every_operator_is_ranked_or_explained`. <!--n:summary.excluded:d-->x<!--/n--> operators are left out, each with a reason on the page. Fixed exclusions are in `dbt/seeds/excluded_operators.csv` |
| AC7 | **Pass** | [finding.md](finding.md) and `site/data/finding.json` |
| AC8 | Not run | Needs a Snowflake account. `make parity` writes `docs/parity.json` |

## AC2: reruns

`make rerun-check DATE="..."` pulls, loads and rebuilds a date, then does it again and compares row counts
and column sums across the raw, core and mart tables.

| Date | Totals compared | Changed |
|---|---|---|
| <!--n:rerun.0.date:-->x<!--/n--> | <!--n:rerun.0.totals_compared:d-->x<!--/n--> | none |
| <!--n:rerun.1.date:-->x<!--/n--> | <!--n:rerun.1.totals_compared:d-->x<!--/n--> | none |
| <!--n:rerun.2.date:-->x<!--/n--> | <!--n:rerun.2.totals_compared:d-->x<!--/n--> | none |
| <!--n:rerun.3.date:-->x<!--/n--> | <!--n:rerun.3.totals_compared:d-->x<!--/n--> | none |
| <!--n:rerun.4.date:-->x<!--/n--> | <!--n:rerun.4.totals_compared:d-->x<!--/n--> | none |

## AC3: against EIA's own totals

The sum of operators' reported demand minus EIA's total, by UTC day. EIA repairs bad readings before it
adds up. This sum uses them as reported, so the worst days are single impossible readings, such as 2.1
billion MW from PJM in October 2021. Those hours are flagged and not scored.

| Region | Days | Middle day, absolute | Worst day | Difference that day |
|---|---|---|---|---|
| <!--n:reconciliation.rows.0.region:-->x<!--/n--> | <!--n:reconciliation.rows.0.days:,-->x<!--/n--> | <!--n:reconciliation.rows.0.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.0.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.0.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.1.region:-->x<!--/n--> | <!--n:reconciliation.rows.1.days:,-->x<!--/n--> | <!--n:reconciliation.rows.1.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.1.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.1.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.2.region:-->x<!--/n--> | <!--n:reconciliation.rows.2.days:,-->x<!--/n--> | <!--n:reconciliation.rows.2.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.2.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.2.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.3.region:-->x<!--/n--> | <!--n:reconciliation.rows.3.days:,-->x<!--/n--> | <!--n:reconciliation.rows.3.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.3.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.3.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.4.region:-->x<!--/n--> | <!--n:reconciliation.rows.4.days:,-->x<!--/n--> | <!--n:reconciliation.rows.4.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.4.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.4.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.5.region:-->x<!--/n--> | <!--n:reconciliation.rows.5.days:,-->x<!--/n--> | <!--n:reconciliation.rows.5.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.5.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.5.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.6.region:-->x<!--/n--> | <!--n:reconciliation.rows.6.days:,-->x<!--/n--> | <!--n:reconciliation.rows.6.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.6.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.6.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.7.region:-->x<!--/n--> | <!--n:reconciliation.rows.7.days:,-->x<!--/n--> | <!--n:reconciliation.rows.7.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.7.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.7.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.8.region:-->x<!--/n--> | <!--n:reconciliation.rows.8.days:,-->x<!--/n--> | <!--n:reconciliation.rows.8.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.8.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.8.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.9.region:-->x<!--/n--> | <!--n:reconciliation.rows.9.days:,-->x<!--/n--> | <!--n:reconciliation.rows.9.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.9.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.9.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.10.region:-->x<!--/n--> | <!--n:reconciliation.rows.10.days:,-->x<!--/n--> | <!--n:reconciliation.rows.10.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.10.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.10.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.11.region:-->x<!--/n--> | <!--n:reconciliation.rows.11.days:,-->x<!--/n--> | <!--n:reconciliation.rows.11.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.11.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.11.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.12.region:-->x<!--/n--> | <!--n:reconciliation.rows.12.days:,-->x<!--/n--> | <!--n:reconciliation.rows.12.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.12.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.12.worst_diff_pct:,.1f-->x<!--/n-->% |
| <!--n:reconciliation.rows.13.region:-->x<!--/n--> | <!--n:reconciliation.rows.13.days:,-->x<!--/n--> | <!--n:reconciliation.rows.13.median_abs_diff_pct:.4f-->x<!--/n-->% | <!--n:reconciliation.rows.13.worst_day:-->x<!--/n--> | <!--n:reconciliation.rows.13.worst_diff_pct:,.1f-->x<!--/n-->% |

## AC4: cold backfill

`make backfill START=2019-01`, starting from an empty `data/` folder and an empty Airflow database.
From `docs/results/backfill.json`:

- State: <!--n:backfill.state:-->x<!--/n-->. Started <!--n:backfill.started:-->x<!--/n-->, took <!--n:backfill.minutes:.0f-->x<!--/n--> minutes.
- <!--n:backfill.months:d-->x<!--/n--> monthly pulls from the EIA API, at most three at once.
- <!--n:backfill.tasks:d-->x<!--/n--> tasks, <!--n:backfill.failed:d-->x<!--/n--> failed, <!--n:backfill.retried:d-->x<!--/n--> needed a retry. No manual step.
- Loaded <!--n:summary.raw_eia_rows:,-->x<!--/n--> EIA rows and <!--n:summary.raw_weather_rows:,-->x<!--/n--> temperature readings.

# Results

Every number here is filled in from a file a script wrote: `docs/results/` or `site/data/`. Measured
<!--n:summary.measured_at:-->2026-12-28T02:02:49Z<!--/n--> at commit `<!--n:summary.commit:-->46f1300<!--/n-->`.

| ID | Status | Evidence |
|---|---|---|
| M0 gate | **Go** | <!--n:summary.gate_operators_90pct:d-->49<!--/n--> operators have forecast and demand for 90% of the last 12 months' hours. 40 were needed |
| AC1 | **Pass** | <!--n:summary.duplicate_operator_hours:d-->0<!--/n--> duplicates in <!--n:summary.operator_hours:,-->3,743,813<!--/n--> operator-hours. `operator_hour_is_unique`, `demand_is_positive_unless_flagged` and `gaps_over_3h_are_flagged` pass in CI and on the full data. <!--n:summary.flagged_pct:.2f-->1.55<!--/n-->% of hours are flagged |
| AC2 | **Pass** | Five random dates, below |
| AC3 | **Pass** | Compared with EIA's totals, below |
| AC4 | **Pass** | Cold Airflow backfill, below |
| AC5 | <!--n:refreshes.days_in_a_row:d-->3<!--/n--> of 14 days | <!--n:refreshes.first_day:-->2026-12-29<!--/n--> to <!--n:refreshes.last_day:-->2026-12-31<!--/n-->, from the deploy history: `uv run python -m scripts.refresh_streak` writes `docs/results/refreshes.json` |
| AC6 | **Pass** | `scored_hours_are_complete`, `scorecard_hours_match_scored_hours` and `every_operator_is_ranked_or_explained`. <!--n:summary.excluded:d-->31<!--/n--> operators are left out, each with a reason on the page. Fixed exclusions are in `dbt/seeds/excluded_operators.csv` |
| AC7 | **Pass** | [finding.md](finding.md) and `site/data/finding.json` |
| AC8 | **Pass** | Same marts on DuckDB and Snowflake, below |

## AC2: reruns

`make rerun-check DATE="..."` pulls, loads and rebuilds a date, then does it again and compares row counts
and column sums across the raw, core and mart tables.

| Date | Totals compared | Changed |
|---|---|---|
| <!--n:rerun.0.date:-->2019-03-26<!--/n--> | <!--n:rerun.0.totals_compared:d-->34<!--/n--> | none |
| <!--n:rerun.1.date:-->2022-11-17<!--/n--> | <!--n:rerun.1.totals_compared:d-->34<!--/n--> | none |
| <!--n:rerun.2.date:-->2023-08-26<!--/n--> | <!--n:rerun.2.totals_compared:d-->34<!--/n--> | none |
| <!--n:rerun.3.date:-->2026-04-07<!--/n--> | <!--n:rerun.3.totals_compared:d-->34<!--/n--> | none |
| <!--n:rerun.4.date:-->2026-05-17<!--/n--> | <!--n:rerun.4.totals_compared:d-->34<!--/n--> | none |

## AC3: against EIA's own totals

The sum of operators' reported demand minus EIA's total, by UTC day. EIA repairs bad readings before it
adds up. This sum uses them as reported, so the worst days are single impossible readings, such as 2.1
billion MW from PJM in October 2021. Those hours are flagged and not scored.

| Region | Days | Middle day, absolute | Worst day | Difference that day |
|---|---|---|---|---|
| <!--n:reconciliation.rows.0.region:-->US48<!--/n--> | <!--n:reconciliation.rows.0.days:,-->2,917<!--/n--> | <!--n:reconciliation.rows.0.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.0.worst_day:-->2021-10-19<!--/n--> | <!--n:reconciliation.rows.0.worst_diff_pct:,.1f-->41,998.9<!--/n-->% |
| <!--n:reconciliation.rows.1.region:-->CAL<!--/n--> | <!--n:reconciliation.rows.1.days:,-->2,917<!--/n--> | <!--n:reconciliation.rows.1.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.1.worst_day:-->2019-05-04<!--/n--> | <!--n:reconciliation.rows.1.worst_diff_pct:,.1f-->−2,708.7<!--/n-->% |
| <!--n:reconciliation.rows.2.region:-->CAR<!--/n--> | <!--n:reconciliation.rows.2.days:,-->2,917<!--/n--> | <!--n:reconciliation.rows.2.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.2.worst_day:-->2019-03-10<!--/n--> | <!--n:reconciliation.rows.2.worst_diff_pct:,.1f-->−71.0<!--/n-->% |
| <!--n:reconciliation.rows.3.region:-->CENT<!--/n--> | <!--n:reconciliation.rows.3.days:,-->2,917<!--/n--> | <!--n:reconciliation.rows.3.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.3.worst_day:-->2023-06-13<!--/n--> | <!--n:reconciliation.rows.3.worst_diff_pct:,.1f-->486.0<!--/n-->% |
| <!--n:reconciliation.rows.4.region:-->FLA<!--/n--> | <!--n:reconciliation.rows.4.days:,-->2,917<!--/n--> | <!--n:reconciliation.rows.4.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.4.worst_day:-->2020-04-12<!--/n--> | <!--n:reconciliation.rows.4.worst_diff_pct:,.1f-->149.8<!--/n-->% |
| <!--n:reconciliation.rows.5.region:-->MIDA<!--/n--> | <!--n:reconciliation.rows.5.days:,-->2,905<!--/n--> | <!--n:reconciliation.rows.5.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.5.worst_day:-->2021-10-19<!--/n--> | <!--n:reconciliation.rows.5.worst_diff_pct:,.1f-->218,122.8<!--/n-->% |
| <!--n:reconciliation.rows.6.region:-->MIDW<!--/n--> | <!--n:reconciliation.rows.6.days:,-->2,917<!--/n--> | <!--n:reconciliation.rows.6.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.6.worst_day:-->2021-05-11<!--/n--> | <!--n:reconciliation.rows.6.worst_diff_pct:,.1f-->−979.6<!--/n-->% |
| <!--n:reconciliation.rows.7.region:-->NE<!--/n--> | <!--n:reconciliation.rows.7.days:,-->2,915<!--/n--> | <!--n:reconciliation.rows.7.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.7.worst_day:-->2025-12-06<!--/n--> | <!--n:reconciliation.rows.7.worst_diff_pct:,.1f-->−0.5<!--/n-->% |
| <!--n:reconciliation.rows.8.region:-->NW<!--/n--> | <!--n:reconciliation.rows.8.days:,-->2,917<!--/n--> | <!--n:reconciliation.rows.8.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.8.worst_day:-->2023-10-24<!--/n--> | <!--n:reconciliation.rows.8.worst_diff_pct:,.1f-->−14.5<!--/n-->% |
| <!--n:reconciliation.rows.9.region:-->NY<!--/n--> | <!--n:reconciliation.rows.9.days:,-->2,916<!--/n--> | <!--n:reconciliation.rows.9.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.9.worst_day:-->2019-01-30<!--/n--> | <!--n:reconciliation.rows.9.worst_diff_pct:,.1f-->0.0<!--/n-->% |
| <!--n:reconciliation.rows.10.region:-->SE<!--/n--> | <!--n:reconciliation.rows.10.days:,-->2,917<!--/n--> | <!--n:reconciliation.rows.10.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.10.worst_day:-->2019-11-03<!--/n--> | <!--n:reconciliation.rows.10.worst_diff_pct:,.1f-->−78.0<!--/n-->% |
| <!--n:reconciliation.rows.11.region:-->SW<!--/n--> | <!--n:reconciliation.rows.11.days:,-->2,917<!--/n--> | <!--n:reconciliation.rows.11.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.11.worst_day:-->2019-03-12<!--/n--> | <!--n:reconciliation.rows.11.worst_diff_pct:,.1f-->41.7<!--/n-->% |
| <!--n:reconciliation.rows.12.region:-->TEN<!--/n--> | <!--n:reconciliation.rows.12.days:,-->2,904<!--/n--> | <!--n:reconciliation.rows.12.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.12.worst_day:-->2021-08-20<!--/n--> | <!--n:reconciliation.rows.12.worst_diff_pct:,.1f-->−1,978.3<!--/n-->% |
| <!--n:reconciliation.rows.13.region:-->TEX<!--/n--> | <!--n:reconciliation.rows.13.days:,-->2,916<!--/n--> | <!--n:reconciliation.rows.13.median_abs_diff_pct:.4f-->0.0000<!--/n-->% | <!--n:reconciliation.rows.13.worst_day:-->2025-12-01<!--/n--> | <!--n:reconciliation.rows.13.worst_diff_pct:,.1f-->−0.3<!--/n-->% |

## AC4: cold backfill

`make backfill START=2019-01`, starting from an empty `data/` folder and an empty Airflow database.
From `docs/results/backfill.json`:

- State: <!--n:backfill.state:-->success<!--/n-->. Started <!--n:backfill.started:-->2026-12-27 17:36 UTC<!--/n-->, took <!--n:backfill.minutes:.0f-->23<!--/n--> minutes.
- <!--n:backfill.months:d-->96<!--/n--> monthly pulls from the EIA API, at most three at once.
- <!--n:backfill.tasks:d-->198<!--/n--> tasks, <!--n:backfill.failed:d-->0<!--/n--> failed, <!--n:backfill.retried:d-->0<!--/n--> needed a retry. No manual step.
- Loaded <!--n:summary.raw_eia_rows:,-->9,398,698<!--/n--> EIA rows and <!--n:summary.raw_weather_rows:,-->12,584,220<!--/n--> temperature readings.

## AC8: DuckDB against Snowflake

`make parity`, run on 2026-12-28 on a Snowflake trial account with the smallest warehouse. It copies
the same raw rows up, builds the whole dbt project on both sides, and compares every value to 6
decimals. All models and tests also passed on Snowflake. From `docs/results/parity.json`:

| Table | Rows, DuckDB | Rows, Snowflake | Values compared | Different | Largest difference |
|---|---|---|---|---|---|
| <!--n:parity.0.table:-->marts.operator_scorecard<!--/n--> | <!--n:parity.0.rows_duckdb:,-->112<!--/n--> | <!--n:parity.0.rows_snowflake:,-->112<!--/n--> | <!--n:parity.0.values_compared:,-->1,008<!--/n--> | <!--n:parity.0.values_different:d-->0<!--/n--> | <!--n:parity.0.largest_difference:.1g-->2e−16<!--/n--> |
| <!--n:parity.1.table:-->marts.error_by_weather_band<!--/n--> | <!--n:parity.1.rows_duckdb:,-->270<!--/n--> | <!--n:parity.1.rows_snowflake:,-->270<!--/n--> | <!--n:parity.1.values_compared:,-->810<!--/n--> | <!--n:parity.1.values_different:d-->0<!--/n--> | <!--n:parity.1.largest_difference:.1g-->0<!--/n--> |
| <!--n:parity.2.table:-->marts.reconciliation<!--/n--> | <!--n:parity.2.rows_duckdb:,-->40,809<!--/n--> | <!--n:parity.2.rows_snowflake:,-->40,809<!--/n--> | <!--n:parity.2.values_compared:,-->122,427<!--/n--> | <!--n:parity.2.values_different:d-->0<!--/n--> | <!--n:parity.2.largest_difference:.1g-->0<!--/n--> |

The first run did not pass: 11 values in the weather table differed. The cause was in the model, and it
was fixed there. See number 6 in [INCIDENTS.md](INCIDENTS.md).

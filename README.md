# Grid Miss

**Which U.S. grid operators forecast tomorrow's electricity demand best, and does extreme weather break
the forecasts?**

<!--n:scorecard.rows.0.name:-->x<!--/n--> leads the last 12 months: its day-ahead forecast missed by
<!--n:scorecard.rows.0.skill_vs_naive:.0%-->x<!--/n--> less than simply reusing last week's demand. In percentage
terms, extreme heat and cold did not clearly make forecasts worse. In megawatts, they did.

| | |
|---|---|
| **<!--n:summary.beat_last_week:d-->x<!--/n--> of <!--n:summary.ranked:d-->x<!--/n-->** | ranked operators clearly beat last week's demand as a forecast (95% interval above zero) |
| **<!--n:summary.scored_hours:,-->x<!--/n-->** | operator-hours scored since January 2019, out of <!--n:summary.operator_hours:,-->x<!--/n--> collected |
| **<!--n:finding.specs.error_over_median_demand.cdd.estimate:+.2f-->x<!--/n--> points** | larger misses per degree above 65F, as a share of an operator's typical demand (95% interval <!--n:finding.specs.error_over_median_demand.cdd.lo:.2f-->x<!--/n--> to <!--n:finding.specs.error_over_median_demand.cdd.hi:.2f-->x<!--/n-->). As a share of demand at the time, there is no clear change: <!--n:finding.specs.main.cdd.estimate:.2f-->x<!--/n--> (<!--n:finding.specs.main.cdd.lo:.2f-->x<!--/n--> to <!--n:finding.specs.main.cdd.hi:.2f-->x<!--/n-->) |

Numbers are from the snapshot in `site/data/`. The live page refreshes daily once the repo is public.

```mermaid
flowchart LR
  EIA[EIA demand and forecasts] --> RAW[(raw, append only)]
  NOAA[NOAA temperatures] --> RAW
  RAW --> DBT[dbt: staging, core, marts] --> JSON[page data] --> PAGE[static page]
  DBT --> MODEL[weather model]
  AIR[Airflow: backfill] -.runs.-> DBT
  GHA[GitHub Actions: daily] -.runs.-> DBT
```

## Run it

Needs [uv](https://docs.astral.sh/uv/) and make. No account or key.

```sh
make setup
make verify   # lint, types, tests, and the whole pipeline on three bundled weeks
make demo     # the same sample as a page, at localhost:20100
```

For the full history, copy `.env.example` to `.env`, then run `make backfill START=2019-01`. That starts
Airflow in Docker. An EIA key is free but optional.

## How sure is this?

- **The ranking is about usefulness, not effort.** Skill compares each operator with its own last week,
  which puts small and large grids on one scale. It does not make their weather or customers equal.
- **Neighbors in the ranking are often tied.** Each score has an interval, from resampling whole weeks.
  When two overlap, do not read much into the order.
- **<!--n:summary.excluded:d-->x<!--/n--> operators are not ranked,** each with a reason on the page. Eight are
  named by EIA because their forecast and demand cover different customers.
- **The bottom may be a definition problem.** Some operators forecast steadily above or below reported
  demand. The page marks them with a hollow dot.
- **The totals add up.** On the middle day, the operators' sum is within
  <!--n:reconciliation.rows.0.median_abs_diff_pct:.4f-->x<!--/n-->% of EIA's own Lower 48 total. On
  <!--n:summary.us48_days_over_1pct:d-->x<!--/n--> of <!--n:summary.us48_days:,-->x<!--/n--> days it is off by over 1%, mostly
  because of impossible readings that are flagged here and never scored.

The weather result, its model and its limits are in [docs/finding.md](docs/finding.md). Evidence for every
acceptance row is in [docs/RESULTS.md](docs/RESULTS.md).

## What went wrong

- **An airport at 360 degrees Celsius** had passed NOAA's quality checks. A range test caught it.
- **Four hours of 330,000 MW in Orlando** were half scored, because the spike rule only saw its edges.
- **EIA's two sources round differently,** which would have logged 6,912 false revisions in one month.

More in [docs/INCIDENTS.md](docs/INCIDENTS.md).

## Still open

- 14 days in a row of refreshes: 0 of 14. The count starts when the page is public.
- The Snowflake comparison is written and tested on DuckDB, and has not run on Snowflake yet.

## What could come next

Humidity, wind and cloud as causes of misses. An alert when an operator has its worst day in a year. A simple
forecast of our own, scored on the same page. One page per operator.

## Sources

- [EIA Hourly Electric Grid Monitor](https://www.eia.gov/electricity/gridmonitor/) (Form EIA-930): demand
  and day-ahead forecasts.
- [NOAA NCEI Global Historical Climatology Network hourly](https://www.ncei.noaa.gov/products/global-historical-climatology-network-hourly):
  temperatures. The data was modified: filtered, converted to Fahrenheit and averaged by operator.
- U.S. Census Bureau 2024 metro population estimates: station weights.

Neither agency endorses this project.

## AI assistance

Built with AI coding tools: Claude (Anthropic) via Claude Code generated most of the pipeline, the dbt models, the tests and the page, working from a spec I supplied and accounts I set up.

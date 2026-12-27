# Grid Miss: architecture

> How `SPEC.md` gets built. If the two disagree, `SPEC.md` wins.

Versions were checked on December 27, 2026. Pin exact versions in the lockfile during setup, and use the newest patch release of the version shown.

## 1. System at a glance

```mermaid
flowchart LR
  EIA[EIA API v2] --> X[extract] --> RAW[(raw JSON, append only)]
  NOAA[GHCNh files] --> X
  RAW --> STG[dbt staging] --> CORE[dbt core] --> MART[dbt marts]
  MART --> JSON[page data JSON] --> PAGE[GitHub Pages]
  AIR[Airflow] -.runs.-> X & STG & JSON
```
DuckDB is the main warehouse. Snowflake is a second dbt target used for a parity run.

## 2. Tech stack

| Tool | Version | Job, and why this one |
|---|---|---|
| Python | 3.13 | Extraction and analysis |
| Airflow | 3.4 | Daily schedule, mapped tasks, backfill, retries. Runs in Docker with LocalExecutor |
| httpx | 0.29 | API client with timeouts, retries and connection reuse |
| DuckDB | 2.0 | Main warehouse. Free, local and fast at this size |
| dbt | 1.12 with dbt-duckdb and dbt-snowflake | Transformations, tests, docs. Stay on 1.12; dbt 2.0 is still a preview |
| Snowflake | 30-day trial | Parity run only |
| statsmodels | 0.15 | Fixed-effects regression with clustered errors |
| Page | Plain HTML, Observable Plot | Static leaderboard |

## 3. Folder tree

```text
grid-miss/
  dags/eia_daily.py            # extract >> load >> dbt build >> publish
  gridmiss/
    eia.py  ghcnh.py           # paged pulls, file downloads
    load.py                    # raw files to warehouse, by target
    publish.py                 # marts to site/data/*.json
    weather_model.py
  dbt/
    seeds/
      operators.csv            # name, region, time zone, retirement
      ba_station_map.csv       # operator, station, weight, source
      excluded_operators.csv   # operator, reason, source
      us_holidays.csv
    models/staging/            stg_eia__demand, stg_eia__forecast, stg_ghcnh__hourly
    models/core/               dim_operator, dim_hour, fct_forecast_hour
    models/marts/              operator_scorecard, error_by_weather_band, reconciliation
    macros/  tests/
  site/                        index.html, method.html, data/
  docker/compose.yaml
  tests/fixtures/              # recorded API pages, one station-year
  data/                        # git-ignored
```

Every repo also has `README.md`, `SPEC.md`, `ARCHITECTURE.md`, `Makefile`, `.env.example`, `.github/workflows/ci.yml`, and `docs/` with `PLAN.md`, `DECISIONS.md`, `INCIDENTS.md` and `RESULTS.md`.

## 4. Data and external services

| Source or service | Access | Limits and traps |
|---|---|---|
| EIA hourly grid data | `GET https://api.eia.gov/v2/electricity/rto/region-data/data/`. Free key | At most 5,000 rows per request; page with `offset` and `length`. Types `D` (demand) and `DF` (day-ahead forecast). `frequency=hourly` returns UTC periods. The respondent list mixes operators with regions and the U.S. total, so filter to operators |
| EIA bulk file | `https://www.eia.gov/opendata/bulk/EBA.zip`, 700 MB, no key | The same series, used when no API key is set. Not rounded to whole MW like the API, and it leaves out SWPW |
| EIA revisions | Same route | Values change after first release. Re-pull a trailing 10 days each run |
| NOAA GHCNh | Yearly station files (PSV or Parquet) from NCEI and the AWS open data bucket. No key | Replaces ISD. Temperature is in Celsius with quality flags; keep only values that pass. Several reports can fall in one hour |
| Snowflake | Trial account | Ends after 30 days or when the balance runs out. Start at M6 only |

## 5. Schemas and interfaces

```sql
raw_eia(respondent TEXT, period_utc TIMESTAMP, type TEXT, value_mw DOUBLE,
        source_file TEXT, loaded_at TIMESTAMP)            -- append only

dim_operator(operator_id PK, name, region, timezone, median_demand_mw, is_ranked, exclude_reason)
dim_hour(hour_utc PK, date_utc, is_us_holiday, hour_of_week)

fct_forecast_hour(operator_id, hour_utc, demand_mw, forecast_mw, naive_mw,
        error_mw, abs_pct_error, temp_f, hdd, cdd, is_flagged, flag_reason, loaded_at)
        -- unique (operator_id, hour_utc); incremental merge on that key

operator_scorecard(operator_id, score_window, n_hours, mae_mw, wape, mape, bias_pct,
        skill_vs_naive, skill_lo, skill_hi, skill_rank)
error_by_weather_band(operator_id, band, n_hours, wape, bias_pct)
reconciliation(date_utc, region, sum_operators_mwh, eia_total_mwh, diff_pct)
```
Page contract: `site/data/scorecard.json` with `generated_at`, `window`, `rows[]`. The page shows a warning if `generated_at` is over 48 hours old.

## 6. Core logic

**Latest version wins.** Staging keeps one row per operator, hour and type: `QUALIFY ROW_NUMBER() OVER (PARTITION BY respondent, period_utc, type ORDER BY loaded_at DESC) = 1`. Raw rows are never updated.

**Scores**
- `error_mw = forecast_mw - demand_mw`, so positive means over-forecast.
- Naive forecast: demand in the same hour one week earlier.
- `skill = 1 - MAE(forecast) / MAE(naive)`, on the same hours for both. Zero means no better than last week. This puts small and large grids on one scale.
- WAPE is total absolute error divided by total demand.
- Skill intervals: block bootstrap by week, 1,000 draws, fixed seed.

**Flags.** Flag, don't delete: demand at or below zero, a jump over 5 times the operator's median hourly change, a forecast equal to demand for 24 hours straight, gaps over 3 hours, a forecast at or below zero, and demand or forecast over 4 times or under a fifth of the operator's usual demand. Flagged hours stay in the table and out of the scores.

**Weather.** Each operator maps to 1 to 5 stations with population weights that sum to 1. Average within the hour, then across stations. `cdd = max(0, temp_f - 65)`, `hdd = max(0, 65 - temp_f)`.

**Regression.** Absolute percentage error on `cdd`, `hdd`, hour of week and holiday, with operator fixed effects. Cluster errors by operator and by date.

**Backfill.** One mapped task per month, at most 3 at once.

## 7. Environment variables

"Human" means a person must create the value. Everything else has a working default in `.env.example`.

| Variable | Purpose | Who | Where it goes |
|---|---|---|---|
| `EIA_API_KEY` | EIA API access. Optional: without it the bulk file is used | Human (free sign-up) | `.env`, GitHub Secrets |
| `WAREHOUSE` | `duckdb` or `snowflake` | Default `duckdb` | `.env` |
| `DUCKDB_PATH` | Warehouse file | Default `data/gridmiss.duckdb` | `.env` |
| `SNOWFLAKE_ACCOUNT` | Parity run | Human, M6 only | `.env` |
| `SNOWFLAKE_USER` | Parity run | Human, M6 only | `.env` |
| `SNOWFLAKE_PRIVATE_KEY_PATH` | Key-pair sign-in | Human, M6 only | `.env` |

## 8. Commands

| Command | What it does |
|---|---|
| `make setup` | Install Python packages, dbt packages and git hooks |
| `make verify` | Lint, unit tests, then load fixtures, `dbt build` and page data on the sample |
| `make demo` | Build the leaderboard from bundled sample data and open it |
| `make backfill START=2019-01` | Trigger the Airflow backfill |
| `make rerun-check DATE=2026-07-01` | Load one date again and compare totals |
| `make parity` | Build on both warehouses and diff the marts |
| `make release-check` | Fresh clone, full verify, README numbers against result files, AI assistance note, secrets scan |
| `make clean-data` | List downloaded and rebuilt data with sizes, then delete it. Results and fixtures stay |

## 9. Testing

- **Unit:** paging, retry, UTC parsing, the two daylight-saving days, naive baseline, skill formula on a hand-worked example.
- **dbt:** unique keys, not null, accepted ranges, relationships, station weights sum to 1, and unit tests for the revision rule.
- **End to end in CI:** two operators, 21 days, one station each, on DuckDB. No network.
- **Live, only with a key:** one page of real data matches the recorded shape.

## 10. Failure handling

| What goes wrong | What the system does |
|---|---|
| API error or rate limit | Retry with backoff up to 5 times, then fail that operator-day only |
| Missing hours | Flag the gap, leave scores for that window marked partial |
| A revision changes old values | New raw row, marts rebuild for the trailing window |
| Weather station stops reporting | Reweight the remaining stations and record it; if none remain, weather is null |
| Publish step fails | The last good page stays up and shows its age |

## 11. Decisions already made

| Decision | Why | Reconsider when |
|---|---|---|
| DuckDB first, Snowflake second | A 30-day trial can't host a daily project | A long-term warehouse account is available |
| Append-only raw data | Revisions are part of the story, and replays stay possible | Raw size passes 20 GB |
| Rank on skill | Fair across grid sizes |  |
| Static page | Nothing to keep running | Visitors need custom queries |

## 12. Cost and limits

$0. EIA and NOAA are free, GitHub Pages is free once the repo is public, and Snowflake stays inside its trial. About 8 million hourly values since 2019, well under 5 GB on disk.

Downloaded and rebuilt data stays in `data/`, out of git. `make clean-data` frees that space once the results are saved.

## 13. Extension points

New work goes through these, so what already works keeps working.

| To add | Do this | Keep stable |
|---|---|---|
| Forecast source | Add rows with a new `source` name | The skill formula and its baseline |
| Warehouse | Add a dbt target | Models use only SQL that both warehouses support |
| Page | Add a file to `site/data/` | The shape of `scorecard.json`; add fields, don't rename them |

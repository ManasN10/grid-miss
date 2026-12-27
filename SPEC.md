# Grid Miss: spec

> Scores every U.S. grid operator's next-day electricity demand forecast against what happened, and shows which weather breaks them.

**Project 1 of 30** · Data engineering · Repo: `grid-miss` · Spec version 3, December 27, 2026

This file is the single source of truth for what to build and what "done" means. How it's built is in `ARCHITECTURE.md`.

## 1. Overview

Each grid operator publishes a forecast of tomorrow's electricity demand, then reports what demand turned out to be. Nobody publishes a fair ranking of how good those forecasts are. This project collects every hourly forecast and actual since January 2019, joins local weather, and scores each operator.

**The question:** which operators forecast best once size and difficulty are accounted for, and how much does error grow per degree of extreme heat or cold?

**Output:** a public leaderboard that refreshes daily, plus one finding with a confidence interval.

**Audience:** recruiters and data engineers first, energy analysts second.

## 2. Goals

- **G1.** Collect hourly demand and day-ahead forecasts for every operator from January 2019, with full history of revisions.
- **G2.** Rank operators on a measure that is fair to small grids.
- **G3.** Estimate how forecast error changes with extreme temperature.
- **G4.** Run unattended: daily refresh, safe reruns, and a complete backfill from one command.
- **G5.** Show the same dbt project running on two warehouses.

## 3. Non-goals

- Building a better forecast than the operators.
- Real-time or intraday scoring.
- Electricity prices, generation mix or outages.
- Explaining why one named operator misses, beyond weather, hour and holiday.

## 4. Deliverables

1. Airflow pipeline: extract, load, transform, publish.
2. dbt project with staging, core and mart layers that passes on DuckDB and Snowflake.
3. Static leaderboard page with a method section and the date of the last refresh.
4. `docs/finding.md`: the weather result, with model, interval and limits.
5. README with three measured numbers.

## 5. Acceptance criteria

The project is done when every row is true, with evidence in `docs/RESULTS.md`. Thresholds are targets to test against, not results. If one is missed, publish the measured value and the reason.

| ID | Must be true | How it is checked | Type |
|---|---|---|---|
| AC1 | Every operator-hour is unique, demand is above zero, and any gap over 3 hours is flagged | dbt tests in CI and on the full data | Build |
| AC2 | Rerunning any date changes no row count or total | `make rerun-check DATE=...` on 5 random dates, compared by row count and column sums | Build |
| AC3 | Summed operator demand is compared with EIA's own U.S. and regional totals, and the difference is published | `reconciliation` mart, with the median and worst day in `docs/RESULTS.md` | Build |
| AC4 | A cold backfill from January 2019 finishes with no manual step | Airflow run log from an empty database | Build |
| AC5 | The leaderboard refreshes on schedule for 14 days in a row | Page timestamps in the deploy history | Time |
| AC6 | Skill scores use only operator-hours with both a forecast and a naive baseline, and excluded operators are listed by name with a reason | dbt test plus `seeds/excluded_operators.csv` | Build |
| AC7 | The weather estimate reports an interval that allows for errors clustered by operator and by day | Model output file and method note | Build |
| AC8 | The same marts build on Snowflake and match DuckDB to 6 decimals | `make parity`, saved as a table | Build |

**Time** rows need days on the calendar. They start as early as possible and keep counting after publishing. The README shows progress, such as "9 of 14 days", until they finish.

## 6. Build plan

**Build this as fast as quality allows.** There's no deadline and no padding. It's ready when the rows in section 5 are met, whether that takes 30 minutes or two days, and nothing in section 5 gets cut to save time.

| Part | Estimate |
|---|---|
| Building, including tests and fixes | 45 to 60 minutes |
| Runs unattended | 1 to 2 hours: backfill from 2019 |
| Owner's time | 45 minutes: EIA key, Snowflake trial, turning on Pages |
| Ready to publish | About 2 hours |
| Keeps counting afterward | 14 days of daily refreshes |

These are estimates made before building. They leave out pauses for usage limits. Building and unattended runs overlap. Actual times go in `docs/PLAN.md`.

**Fastest order:** start the EIA backfill as soon as one operator-week loads correctly. Build scoring and the page on the first loaded year while it runs.

| ID | Milestone | Work | Done when |
|---|---|---|---|
| M0 | Source check | Pull one operator, one week, both series. Count usable hours per operator for the last 12 months. Read the pseudo-tie notes. Download one GHCNh station-year | Forecast and actual line up hour by hour in UTC, and the weather file has usable temperature |
| M1 | Raw layer | Paged extractor, one JSON file per operator-day, `loaded_at` on every row | One month for all operators loads twice with identical results |
| M2 | Core model | Staging, dimensions, `fct_forecast_hour`, tests | AC1 passes on one year |
| M3 | Leaderboard | Skill, bias, reconciliation, static page | Page is ready with 12 months, AC6 passes and AC3 is filled in |
| M4 | Automation | Airflow DAG, 2019 backfill, daily refresh through GitHub Actions | AC2 and AC4 pass, and AC5 has started counting |
| M5 | Weather finding | Station weights, degree measures, regression | AC7 passes and the finding is written |
| M6 | Snowflake | Start the trial, run the same project, compare | AC8 passes, then the account is closed |
| M7 | **Publish** | README, final check from a fresh clone, tag `v1.0.0` | Every Build row has evidence, `make release-check` passes, and the owner makes the repo public |

**M0 is a gate.** Go if at least 40 operators have both a forecast and an actual for 90% of hours in the last 12 months. With fewer, rank only those that qualify and say how many were left out.

## 7. Rules for data and claims

- EIA says forecasts from some operators include pseudo-ties, so comparing them isn't meaningful. Exclude those by name, on the page, with the reason.
- Never rank on raw percentage error alone. Show skill first.
- Write "error was higher on hotter days", not "heat caused the miss".
- Cite EIA and NOAA on the page. Say that weather data was modified, as NOAA asks.

## 8. Changes from the original plan

| Plan said | Now | Why |
|---|---|---|
| NOAA hourly station weather | GHCNh, the hourly successor | NOAA replaced the Integrated Surface Database with GHCNh and retired its direct downloads in 2026 |
| Streamlit or a static page | Static page | No server to keep alive, and it loads fast |
| MAPE, bias, skill | Skill first, plus weighted error (WAPE); MAPE kept for reference | MAPE explodes when demand is small |
| Daily Airflow run | Airflow does the backfill and local runs. A scheduled GitHub Action does the public daily refresh with the same tasks | The page stays fresh with the laptop closed |

## 9. Decisions open to the owner

None blocking. The public refresh runs on GitHub Actions, so no computer has to stay on.

## 10. Later versions

The project is complete without these. Each can be added at any time, in any order. `ARCHITECTURE.md` section 13 shows where each kind of change goes.

| Feature | What it adds | Where it plugs in |
|---|---|---|
| More weather | Humidity, wind and cloud as causes of misses | New staging model plus columns in `error_by_weather_band` |
| Alerts | An email or post when an operator has its worst day in a year | Reads `operator_scorecard`; new task at the end of the DAG |
| Own forecast | A simple model scored on the same page as the operators | Adds rows with a new `source` value; the scoring code stays the same |
| Regional pages | One page per operator with history | New template in `site/`, same JSON |

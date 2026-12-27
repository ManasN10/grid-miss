# Decisions

Small choices made while building: what, why, and how to undo it.

| Date | Decision | Why | To undo |
|---|---|---|---|
| 2026-12-27 | Two sources for the same EIA series: the API, and EIA's public bulk file when there is no key | A fresh clone works without an account. The bulk file also rebuilds everything since 2019 in minutes | Set `EIA_SOURCE=api` |
| 2026-12-27 | Values are rounded to whole MW, halves up | The API rounds and the bulk file does not. Mixing them would record fake revisions. A month compared value by value differed by at most 0.5 MW | Remove `whole_mw` |
| 2026-12-27 | A load adds a raw row only if the value is new or changed | Raw stays append only, and a rerun adds nothing | Change `APPEND_EIA` |
| 2026-12-27 | Raw files are overwritten only after the old version is renamed beside them | Keeps EIA's revisions on disk too | |
| 2026-12-27 | `window` and `rank` are stored as `score_window` and `skill_rank` | Both are reserved words. The page JSON still says `window` and `rank` | |
| 2026-12-27 | Extra flags: `forecast_not_positive`, `demand_implausible`, `forecast_implausible` (over 4 times or under a fifth of the operator's usual demand) | The jump rule only catches the edges of a spike that lasts hours. See incident 2 | Delete the lines in `fct_forecast_hour` |
| 2026-12-27 | "Usual" for the flags is the median of the year before | A finished year's thresholds never move, so incremental and full builds agree | |
| 2026-12-27 | An hour with a bad forecast can still be next week's baseline. An hour with bad demand cannot | The baseline only needs demand | |
| 2026-12-27 | Ranked means 90% of the last 12 months' hours can be scored | The M0 gate's rule, applied to every operator | `min_coverage` in `dbt_project.yml` |
| 2026-12-27 | Operators whose bias is over 5% and over three quarters of their error stay ranked, with a hollow dot | EIA does not name them as pseudo-tie operators, so dropping them would be our guess. Hiding the pattern would mislead | `steady_gap` in `publish.py` |
| 2026-12-27 | The flag rules for implausible values were added after the first weather model run | They came from finding 330,000 MW hours in Florida, not from the slopes. Heat went from 0.00 to -0.03 points per degree and cold from -0.03 to -0.04. All intervals included zero before and after | |
| 2026-12-27 | Station weights come from 2024 metro populations of cities we chose per operator | Simple and checkable. Rough for operators that span many states | `scripts/build_seeds.py` |
| 2026-12-27 | Weather is read from NOAA's AWS bucket as yearly Parquet, and only temperature is kept | 1.1 GB of downloads becomes about 100 MB | |
| 2026-12-27 | The daily GitHub Action keeps its DuckDB file in the Actions cache | No server. If the cache is lost it rebuilds from 2019 by itself, losing only the log of older revisions | |

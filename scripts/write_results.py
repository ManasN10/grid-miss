"""Write docs/results/summary.json: the measured numbers the README and docs quote."""

import datetime as dt
import json
import subprocess

import duckdb

from gridmiss import config

GATE = """
with last as (select max(hour_utc) as t from core.fct_forecast_hour),
c as (
    select operator_id,
           count(case when demand_mw is not null and forecast_mw is not null then 1 end)
               / 8760.0 as share
    from core.fct_forecast_hour, last where hour_utc > t - interval 365 day group by 1)
select count(*) filter (share >= 0.9) from c
"""
ONE = {
    "gate_operators_90pct": GATE,
    "operator_hours": "select count(*) from core.fct_forecast_hour",
    "scored_hours": "select count(*) from core.fct_forecast_hour where is_scored",
    "flagged_pct": "select 100 * avg(is_flagged::int) from core.fct_forecast_hour",
    "raw_eia_rows": "select count(*) from raw.raw_eia",
    "raw_weather_rows": "select count(*) from raw.raw_ghcnh",
    "ranked": "select count(*) from core.dim_operator where is_ranked",
    "excluded": "select count(*) from core.dim_operator where not is_ranked",
    "beat_last_week": """select count(*) from marts.operator_scorecard
        where score_window = 'last_12_months' and skill_rank is not null and skill_lo > 0""",
    "median_skill": """select median(skill_vs_naive) from marts.operator_scorecard
        where score_window = 'last_12_months' and skill_rank is not null""",
    "duplicate_operator_hours": """select count(*) - count(distinct (operator_id, hour_utc))
        from core.fct_forecast_hour""",
    "us48_days": "select count(*) from marts.reconciliation where region = 'US48'",
    "us48_days_over_1pct": """select count(*) from marts.reconciliation
        where region = 'US48' and abs(diff_pct) > 1""",
}

with duckdb.connect(str(config.duckdb_path()), read_only=True) as con:
    out = {k: con.execute(q).fetchall()[0][0] for k, q in ONE.items()}
out = {k: round(float(v), 6) if isinstance(v, float) else int(v) for k, v in out.items()}
out["measured_at"] = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
out["commit"] = subprocess.run(
    ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
).stdout.strip()
folder = config.ROOT / "docs" / "results"
folder.mkdir(parents=True, exist_ok=True)
(folder / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
print(json.dumps(out, indent=1))

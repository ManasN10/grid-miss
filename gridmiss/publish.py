"""Write the page's JSON from the marts. The page keeps the last good files."""

import datetime as dt
import json
import logging
from typing import Any

import duckdb

from . import config

log = logging.getLogger(__name__)
WINDOWS = ("last_12_months", "since_2019")

ROWS = """
select s.operator_id, o.name, o.region, o.median_demand_mw, s.n_hours, s.mae_mw, s.wape,
       s.mape, s.bias_pct, s.skill_vs_naive, s.skill_lo, s.skill_hi, s.skill_rank as rank,
       abs(s.bias_pct) > 0.05 and abs(s.bias_pct) > 0.75 * s.wape as steady_gap
from marts.operator_scorecard s join core.dim_operator o using (operator_id)
where s.score_window = ? and o.is_ranked order by s.skill_rank, s.operator_id
"""
EXCLUDED = """
select o.operator_id, o.name, o.exclude_reason as reason, s.skill_vs_naive, s.wape, s.bias_pct
from core.dim_operator o
left join marts.operator_scorecard s
    on s.operator_id = o.operator_id and s.score_window = 'last_12_months'
where not o.is_ranked order by o.operator_id
"""
BANDS = """
select operator_id, band, n_hours, wape, bias_pct
from marts.error_by_weather_band order by operator_id, band
"""
RECON = """
select region, count(*) as days, median(abs(diff_pct)) as median_abs_diff_pct,
       median(diff_pct) as median_diff_pct,
       arg_max(date_utc, abs(diff_pct)) as worst_day,
       arg_max(diff_pct, abs(diff_pct)) as worst_diff_pct
from marts.reconciliation group by 1 order by region = 'US48' desc, region
"""


def _clean(v: Any) -> Any:
    if isinstance(v, float):
        return round(v, 6)
    if isinstance(v, dt.date | dt.datetime):
        return v.isoformat()
    return v


def rows(con: duckdb.DuckDBPyConnection, sql: str, params: list | None = None) -> list[dict]:
    cur = con.execute(sql, params or [])
    assert cur.description
    names = [d[0] for d in cur.description]
    return [dict(zip(names, map(_clean, r), strict=True)) for r in cur.fetchall()]


def write_json(name: str, body: dict) -> None:
    folder = config.site_data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    part = folder / f"{name}.part"
    part.write_text(json.dumps(body, indent=1, allow_nan=False) + "\n")
    part.replace(folder / name)


def publish() -> None:
    now = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    with duckdb.connect(str(config.duckdb_path()), read_only=True) as con:
        latest = con.execute("select max(hour_utc) from core.fct_forecast_hour").fetchall()
        through = f"{latest[0][0]:%Y-%m-%dT%H:%M:%SZ}"
        board, since = (rows(con, ROWS, [w]) for w in WINDOWS)
        if not board:
            raise RuntimeError("no ranked operators: refusing to publish an empty page")
        excluded, bands, recon = rows(con, EXCLUDED), rows(con, BANDS), rows(con, RECON)
    stamp = {"generated_at": now, "data_through": through}
    write_json("bands.json", {**stamp, "rows": bands})
    write_json("reconciliation.json", {**stamp, "rows": recon})
    write_json(
        "scorecard.json",
        {
            **stamp,
            "window": WINDOWS[0],
            "rows": board,
            "rows_since_2019": since,
            "excluded": excluded,
        },
    )
    log.info("published %d ranked and %d excluded operators", len(board), len(excluded))

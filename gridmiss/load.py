"""Load raw files into the warehouse. Raw tables are append only.

A load adds a row only when it is new or its value differs from the latest
version already stored, so loading the same files twice changes nothing.
"""

import datetime as dt
import logging
import random

import duckdb
import pyarrow as pa

from . import config, ghcnh

log = logging.getLogger(__name__)

DDL = """
create schema if not exists raw;
create table if not exists raw.raw_eia (
    respondent text, period_utc timestamp, type text, value_mw double,
    source_file text, loaded_at timestamp);
create table if not exists raw.raw_ghcnh (
    station_id text, obs_utc timestamp, report_type text, temp_c double, quality_code text,
    source_file text, loaded_at timestamp);
create table if not exists raw.bootstrap_draws (draw integer, slot integer, u double);
"""

APPEND_EIA = """
insert into raw.raw_eia
with latest as (
    select * from raw.raw_eia
    where period_utc >= $start and period_utc < $stop
    qualify row_number() over (
        partition by respondent, period_utc, type order by loaded_at desc) = 1
)
select s.respondent, s.period_utc, s.type, s.value_mw, s.source_file, $now
from stage s left join latest l using (respondent, period_utc, type)
where l.respondent is null or l.value_mw is distinct from s.value_mw
"""

APPEND_GHCNH = """
insert into raw.raw_ghcnh
with latest as (
    select * from raw.raw_ghcnh where source_file in (select distinct source_file from stage)
    qualify row_number() over (
        partition by station_id, obs_utc, report_type order by loaded_at desc) = 1
)
select s.station_id, s.obs_utc, s.report_type, s.temp_c, s.quality_code, s.source_file, $now
from stage s left join latest l using (station_id, obs_utc, report_type)
where l.station_id is null
   or l.temp_c is distinct from s.temp_c or l.quality_code is distinct from s.quality_code
"""

DRAWS, SLOTS, SEED = 1000, 600, 20100


def connect() -> duckdb.DuckDBPyConnection:
    path = config.duckdb_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute(DDL)
    return con


def _now() -> dt.datetime:
    return dt.datetime.now(dt.UTC).replace(tzinfo=None)


def _count(con: duckdb.DuckDBPyConnection, table: str) -> int:
    return int(con.execute(f"select count(*) from {table}").fetchall()[0][0])


def months(start: dt.date, end: dt.date) -> list[str]:
    out, d = [], start.replace(day=1)
    while d <= end:
        out.append(f"{d:%Y-%m}")
        d = (d + dt.timedelta(days=32)).replace(day=1)
    return out


def load_eia(con: duckdb.DuckDBPyConnection, start: dt.date, end: dt.date) -> int:
    """Append new or changed values for the UTC days start to end. Returns rows added."""
    before = _count(con, "raw.raw_eia")
    now = _now()
    seen = 0
    for month in months(start, end):
        folder = config.data_dir() / "raw" / "eia" / month
        if not folder.exists():
            continue
        con.execute(
            """
            create or replace temp table stage as
            select respondent, r.period as period_utc, r.type as type, r.value as value_mw,
                   parse_filename(filename) as source_file
            from (
                select respondent, date, unnest(rows) as r, filename
                from read_json($glob, filename = true, columns = {
                    respondent: 'varchar', date: 'date',
                    rows: 'struct(period timestamp, type varchar, value double)[]'})
                where date between $start and $end
            )
            """,
            {"glob": f"{folder}/*.json", "start": start, "end": end},
        )
        seen += _count(con, "stage")
        con.execute(
            APPEND_EIA, {"start": start, "stop": end + dt.timedelta(days=1), "now": now}
        )
    if seen == 0:
        raise RuntimeError(f"no raw EIA files for {start} to {end}: run extract first")
    added = _count(con, "raw.raw_eia") - before
    log.info("EIA load %s to %s: %d rows read, %d added", start, end, seen, added)
    return added


def load_weather(con: duckdb.DuckDBPyConnection, first_year: int, last_year: int) -> int:
    before = _count(con, "raw.raw_ghcnh")
    now = _now()
    for year in range(first_year, last_year + 1):
        files = [ghcnh.raw_path(s, year) for s in ghcnh.stations()]
        files = [f for f in files if f.exists()]
        if not files:
            continue
        con.execute(
            """
            create or replace temp table stage as
            select station_id, obs_utc, report_type, temp_c, quality_code,
                   $year || '/' || parse_filename(filename) as source_file
            from read_parquet($files, filename = true)
            qualify row_number() over (
                partition by station_id, obs_utc, report_type order by quality_code, temp_c) = 1
            """,
            {"files": [str(f) for f in files], "year": str(year)},
        )
        con.execute(APPEND_GHCNH, {"now": now})
    added = _count(con, "raw.raw_ghcnh") - before
    log.info("weather load %d to %d: %d rows added", first_year, last_year, added)
    return added


def load_draws(con: duckdb.DuckDBPyConnection) -> None:
    """Fixed random numbers for the week bootstrap, so every warehouse resamples alike."""
    if _count(con, "raw.bootstrap_draws") == DRAWS * SLOTS:
        return
    rng = random.Random(SEED)
    draws = [d for d in range(DRAWS) for _ in range(SLOTS)]
    slots = list(range(SLOTS)) * DRAWS
    us = [round(rng.random(), 9) for _ in range(DRAWS * SLOTS)]
    con.register("t", pa.table({"draw": draws, "slot": slots, "u": us}))
    con.execute("delete from raw.bootstrap_draws")
    con.execute("insert into raw.bootstrap_draws select draw, slot, u from t")
    con.unregister("t")

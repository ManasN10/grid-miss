"""Download NOAA GHCNh station-years and keep only the temperature columns."""

import csv
import datetime as dt
import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import duckdb
import httpx

from . import config
from .net import FetchError, download

log = logging.getLogger(__name__)
URL = "https://noaa-ghcnh-pds.s3.amazonaws.com/hourly/access/by-year/{y}/parquet/GHCNh_{s}_{y}.parquet"
SLIM = """
copy (
    select STATION as station_id, cast(DATE as timestamp) as obs_utc,
           temperature as temp_c,
           cast(temperature_Quality_Code as varchar) as quality_code,
           coalesce(cast(temperature_Report_Type as varchar), '') as report_type
    from read_parquet('{src}') where temperature is not null
    order by obs_utc
) to '{dst}' (format parquet)
"""


def stations() -> list[str]:
    with (config.ROOT / "dbt" / "seeds" / "ba_station_map.csv").open() as f:
        return sorted({r["station_id"] for r in csv.DictReader(f)})


def raw_path(station: str, year: int) -> Path:
    return config.data_dir() / "raw" / "ghcnh" / str(year) / f"{station}.parquet"


def slim(src: Path, dst: Path) -> None:
    part = dst.with_suffix(".part")
    duckdb.connect().execute(SLIM.format(src=src, dst=part))
    part.replace(dst)


def fetch(client: httpx.Client, station: str, year: int, refresh: bool) -> bool:
    out = raw_path(station, year)
    if out.exists() and not refresh:
        return True
    full = out.with_name(f"{station}.full")
    try:
        download(client, URL.format(s=station, y=year), full)
    except FetchError as e:
        log.warning("no weather for %s in %d (%s)", station, year, e)
        return False
    slim(full, out)
    full.unlink()
    return True


def extract(first_year: int, last_year: int, client: httpx.Client | None = None) -> int:
    """Finished years are kept once downloaded. A year stays open for 45 days."""
    fresh = (dt.date.today() - dt.timedelta(days=45)).year
    jobs = [(s, y) for y in range(first_year, last_year + 1) for s in stations()]
    with client or httpx.Client(timeout=120) as client, ThreadPoolExecutor(8) as pool:
        ok = sum(pool.map(lambda j: fetch(client, j[0], j[1], j[1] >= fresh), jobs))
    log.info("weather: %d of %d station-years available", ok, len(jobs))
    if ok == 0:
        raise RuntimeError("no weather files could be downloaded")
    return ok

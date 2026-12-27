"""Command line. The Airflow DAG and the GitHub Action call the same steps."""

import argparse
import datetime as dt
import logging
import os
import subprocess
import sys
from pathlib import Path

from . import config, eia, ghcnh, load, publish, sample, weather_model


def day(text: str) -> dt.date:
    """`2019-01` or `2019-01-31`."""
    return dt.date.fromisoformat(text if len(text) > 7 else f"{text}-01")


def month_end(d: dt.date) -> dt.date:
    return (d.replace(day=1) + dt.timedelta(days=32)).replace(day=1) - dt.timedelta(days=1)


def bounds(a: argparse.Namespace) -> tuple[dt.date, dt.date]:
    """--month, or --start and --end, or the trailing days."""
    if a.month:
        start = day(a.month)
        return start, month_end(start)
    today = dt.datetime.now(dt.UTC).date()
    start = day(a.start) if a.start else today - dt.timedelta(days=a.days)
    return start, day(a.end) if a.end else today + dt.timedelta(days=1)


def dbt(*args: str) -> None:
    """Run dbt against the current warehouse, from the project's own environment."""
    folder = config.ROOT / "dbt"
    env = {
        **os.environ,
        "DBT_PROFILES_DIR": str(folder),
        "DUCKDB_PATH": str(config.duckdb_path().resolve()),
    }
    exe = Path(sys.executable).with_name("dbt")
    subprocess.run([str(exe), *args], cwd=folder, env=env, check=True)


def main(argv: list[str] | None = None) -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    p = argparse.ArgumentParser(prog="gridmiss")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("extract", "load", "refresh"):
        s = sub.add_parser(name)
        s.add_argument("--month")
        s.add_argument("--start")
        s.add_argument("--end")
        s.add_argument("--days", type=int, default=10, help="trailing days to pull again")
    for name in ("extract-weather", "load-weather"):
        s = sub.add_parser(name)
        s.add_argument("--first-year", type=int, default=2019)
        s.add_argument("--last-year", type=int, default=dt.date.today().year)
    s = sub.add_parser("dbt")
    s.add_argument("args", nargs=argparse.REMAINDER)
    sub.add_parser("publish")
    sub.add_parser("weather-model")
    sub.add_parser("sample")
    a = p.parse_args(argv)

    if a.cmd == "extract":
        eia.extract(*bounds(a))
    elif a.cmd == "load":
        with load.connect() as con:
            load.load_draws(con)
            load.load_eia(con, *bounds(a))
    elif a.cmd == "extract-weather":
        ghcnh.extract(a.first_year, a.last_year)
    elif a.cmd == "load-weather":
        with load.connect() as con:
            load.load_weather(con, a.first_year, a.last_year)
    elif a.cmd == "dbt":
        dbt(*a.args)
    elif a.cmd == "publish":
        publish.publish()
    elif a.cmd == "weather-model":
        weather_model.run()
    elif a.cmd == "sample":
        sample.build(dbt)
    elif a.cmd == "refresh":
        start, end = bounds(a)
        eia.extract(start, end)
        ghcnh.extract(start.year, dt.date.today().year)
        with load.connect() as con:
            load.load_draws(con)
            load.load_eia(con, start, end)
            load.load_weather(con, start.year, dt.date.today().year)
        dbt("build")
        publish.publish()


if __name__ == "__main__":
    main()

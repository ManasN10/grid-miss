"""Build the whole project from the bundled three weeks of data, with no network.

Only the two outside services are replaced. Everything after the HTTP response
is the real code: paging, raw files, loading, dbt, publishing.
"""

import datetime as dt
import json
import os
import re
import shutil
from collections.abc import Callable
from pathlib import Path

import httpx

from . import config, eia, ghcnh, load, publish

FIXTURES = config.ROOT / "tests" / "fixtures"
START, END = dt.date(2026, 3, 2), dt.date(2026, 3, 22)


def respond(request: httpx.Request) -> httpx.Response:
    if request.url.host == "api.eia.gov":
        data = [
            row
            for p in sorted(FIXTURES.glob("eia_page_*.json"))
            for row in json.loads(p.read_text())["response"]["data"]
        ]
        q = request.url.params
        data = [r for r in data if q["start"] <= r["period"] <= q["end"]]
        at = int(q["offset"])
        page = data[at : at + min(1500, int(q["length"]))]
        return httpx.Response(200, json={"response": {"total": str(len(data)), "data": page}})
    m = re.search(r"GHCNh_\w+_\d{4}\.parquet$", request.url.path)
    file = FIXTURES / m.group() if m else None
    if file and file.exists():
        return httpx.Response(200, content=file.read_bytes())
    return httpx.Response(404)


def client() -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(respond))


def build(dbt: Callable[..., None]) -> Path:
    home = config.data_dir() / "sample"
    if home.exists():
        shutil.rmtree(home)
    os.environ |= {
        "GRIDMISS_DATA": str(home),
        "DUCKDB_PATH": str(home / "sample.duckdb"),
        "SITE_DATA_DIR": str(home / "site" / "data"),
        "WAREHOUSE": "duckdb",
    }
    eia.extract(START, END, "api", client())
    ghcnh.extract(START.year, END.year, client())
    with load.connect() as con:
        load.load_draws(con)
        load.load_eia(con, START, END)
        load.load_weather(con, START.year, END.year)
        assert load.load_eia(con, START, END) == 0, "a second load must add nothing"
    dbt("build", "--vars", '{"window_days": 13}')
    publish.publish()
    site = home / "site"
    shutil.copytree(config.ROOT / "site", site, dirs_exist_ok=True, ignore=_skip_data)
    shutil.copy(config.ROOT / "site" / "data" / "finding.json", site / "data")
    return site


def _skip_data(folder: str, names: list[str]) -> list[str]:
    return [n for n in names if n == "data"]

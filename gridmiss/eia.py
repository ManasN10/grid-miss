"""Pull hourly demand (D) and day-ahead forecast (DF) from EIA.

Both sources write the same thing: one JSON file per respondent and UTC day.
Periods are hour-ending UTC, as EIA publishes them.
"""

import datetime as dt
import json
import logging
import math
import zipfile
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path

import duckdb
import httpx
import pyarrow as pa
import pyarrow.parquet as pq

from . import config
from .net import download, with_retry

log = logging.getLogger(__name__)
API_URL = "https://api.eia.gov/v2/electricity/rto/region-data/data/"
BULK_URL = "https://www.eia.gov/opendata/bulk/EBA.zip"
PAGE = 5000
TYPES = ("D", "DF")
FIRST_DAY = dt.date(2019, 1, 1)

Row = tuple[str, str, str, float | None]  # respondent, type, period, value


def parse_period(text: str) -> dt.datetime:
    """`2026-03-08T09` or `20260308T09` to a naive UTC timestamp."""
    return dt.datetime.strptime(text.replace("-", ""), "%Y%m%dT%H")


# --- API -------------------------------------------------------------------


def api_params(
    start: dt.date, end: dt.date, offset: int
) -> list[tuple[str, str | int | float | bool | None]]:
    return [
        ("frequency", "hourly"),
        ("data[0]", "value"),
        *[("facets[type][]", t) for t in TYPES],
        ("start", f"{start}T00"),
        ("end", f"{end}T23"),
        ("sort[0][column]", "period"),
        ("sort[0][direction]", "asc"),
        ("sort[1][column]", "respondent"),
        ("sort[1][direction]", "asc"),
        ("sort[2][column]", "type"),
        ("sort[2][direction]", "asc"),
        ("offset", str(offset)),
        ("length", str(PAGE)),
    ]


def api_rows(
    client: httpx.Client, start: dt.date, end: dt.date, key: str | None = None
) -> Iterator[Row]:
    """Every row between two UTC days, inclusive. Stops when `total` is reached."""
    headers = {"X-Api-Key": key} if key else {}
    offset = 0
    while True:

        def call(offset: int = offset) -> dict:
            r = client.get(API_URL, params=api_params(start, end, offset), headers=headers)
            r.raise_for_status()
            return r.json()["response"]

        page = with_retry(call, f"EIA {start} offset {offset}")
        for d in page["data"]:
            v = d["value"]
            yield d["respondent"], d["type"], d["period"], None if v is None else float(v)
        offset += len(page["data"])
        if not page["data"] or offset >= int(page["total"]):
            if offset < int(page["total"]):
                raise RuntimeError(f"EIA returned {offset} of {page['total']} rows for {start}")
            return


# --- Bulk file -------------------------------------------------------------


def bulk_series(lines: Iterable[bytes]) -> Iterator[tuple[str, str, list]]:
    for line in lines:
        head = line[:80]
        if b'-ALL.D.H"' not in head and b'-ALL.DF.H"' not in head:
            continue
        d = json.loads(line)
        _, name, kind, _ = d["series_id"].split(".")
        yield name.removesuffix("-ALL"), kind, d["data"]


def fetch_bulk(client: httpx.Client, max_age_hours: float = 6) -> Path:
    """Download the bulk file and keep its D and DF series as Parquet."""
    out = config.data_dir() / "cache" / "eba.parquet"
    if out.exists():
        age = dt.datetime.now().timestamp() - out.stat().st_mtime
        if age < max_age_hours * 3600:
            return out
    zipped = download(client, BULK_URL, out.with_name("EBA.zip"))
    schema = pa.schema(
        [
            ("respondent", pa.string()),
            ("type", pa.string()),
            ("period", pa.string()),
            ("value", pa.float64()),
        ]
    )
    part = out.with_name("eba.part")
    with (
        zipfile.ZipFile(zipped) as z,
        z.open(z.namelist()[0]) as f,
        pq.ParquetWriter(part, schema) as w,
    ):
        for respondent, kind, data in bulk_series(f):
            n = len(data)
            w.write_table(
                pa.table(
                    {
                        "respondent": [respondent] * n,
                        "type": [kind] * n,
                        "period": [p for p, _ in data],
                        "value": [None if v in (None, "") else float(v) for _, v in data],
                    },
                    schema=schema,
                )
            )
    part.replace(out)
    zipped.unlink()
    return out


def bulk_rows(cache: Path, start: dt.date, end: dt.date) -> Iterator[Row]:
    con = duckdb.connect()
    cur = con.execute(
        "select respondent, type, period, value from read_parquet(?) "
        "where period between ? and ? order by 1, 3, 2",
        [str(cache), f"{start:%Y%m%d}T00", f"{end:%Y%m%d}T23"],
    )
    while batch := cur.fetchmany(50_000):
        yield from batch


# --- Raw files -------------------------------------------------------------


def raw_path(respondent: str, day: dt.date) -> Path:
    return config.data_dir() / "raw" / "eia" / f"{day:%Y-%m}" / f"{respondent}_{day}.json"


def whole_mw(value: float | None) -> float | None:
    """The API rounds to whole megawatts, halves up. The bulk file does not, so match it."""
    return None if value is None else float(math.floor(value + 0.5))


def write_raw(rows: Iterable[Row]) -> int:
    """One file per respondent-day. A changed day keeps its old version beside it."""
    days: dict[tuple[str, dt.date], list] = defaultdict(list)
    for respondent, kind, period, value in rows:
        t = parse_period(period)
        days[respondent, t.date()].append(
            {"period": f"{t:%Y-%m-%d %H:%M:%S}", "type": kind, "value": whole_mw(value)}
        )
    for (respondent, day), items in days.items():
        items.sort(key=lambda i: (i["period"], i["type"]))
        body = json.dumps({"respondent": respondent, "date": str(day), "rows": items})
        path = raw_path(respondent, day)
        if path.exists():
            if path.read_text() == body:
                continue
            old = dt.datetime.fromtimestamp(path.stat().st_mtime, dt.UTC)
            path.replace(path.with_name(f"{path.stem}.{old:%Y%m%dT%H%M%S%f}.old"))
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".part")
        part.write_text(body)
        part.replace(path)
    return len(days)


def extract(
    start: dt.date,
    end: dt.date,
    source: str | None = None,
    client: httpx.Client | None = None,
) -> int:
    source = source or config.eia_source()
    with client or httpx.Client(timeout=120, follow_redirects=True) as client:
        if source == "api":
            n = write_raw(api_rows(client, start, end, config.eia_api_key()))
        else:
            n = write_raw(bulk_rows(fetch_bulk(client), start, end))
    log.info("extracted %s to %s from %s: %d operator-days", start, end, source, n)
    if n == 0:
        raise RuntimeError(f"EIA returned nothing for {start} to {end}")
    return n

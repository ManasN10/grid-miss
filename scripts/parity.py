"""Build the same dbt project on Snowflake and compare every mart with DuckDB.

Needs SNOWFLAKE_ACCOUNT, SNOWFLAKE_USER and SNOWFLAKE_PRIVATE_KEY_PATH. Both
sides start from the same raw rows, copied up as Parquet. Writes
docs/results/parity.json and exits 1 if any value differs at 6 decimals.
"""

import json
import math
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

import duckdb

from gridmiss import config
from gridmiss.__main__ import dbt

NEEDED = ("SNOWFLAKE_ACCOUNT", "SNOWFLAKE_USER", "SNOWFLAKE_PRIVATE_KEY_PATH")
RAW = {
    "raw_eia": "respondent text, period_utc timestamp_ntz, type text, value_mw double, "
    "source_file text, loaded_at timestamp_ntz",
    "raw_ghcnh": "station_id text, obs_utc timestamp_ntz, report_type text, temp_c double, "
    "quality_code text, source_file text, loaded_at timestamp_ntz",
    "bootstrap_draws": "draw integer, slot integer, u double",
}
MARTS = {
    "marts.operator_scorecard": 2,
    "marts.error_by_weather_band": 2,
    "marts.reconciliation": 2,
}


def upload(cur: Any, duck: duckdb.DuckDBPyConnection, folder: Path) -> None:
    cur.execute("create warehouse if not exists GRIDMISS_WH warehouse_size = XSMALL "
                "auto_suspend = 60 auto_resume = true initially_suspended = true")  # fmt: skip
    cur.execute("create database if not exists GRIDMISS")
    cur.execute("create or replace schema GRIDMISS.RAW")
    cur.execute("use warehouse GRIDMISS_WH")
    cur.execute("create or replace stage GRIDMISS.RAW.UP file_format = (type = parquet "
                "use_logical_type = true)")  # fmt: skip
    for table, ddl in RAW.items():
        file = folder / f"{table}.parquet"
        duck.execute(f"copy raw.{table} to '{file}' (format parquet)")
        cur.execute(f"create or replace table GRIDMISS.RAW.{table} ({ddl})")
        cur.execute(f"put file://{file} @GRIDMISS.RAW.UP auto_compress = false overwrite = true")
        cur.execute(f"copy into GRIDMISS.RAW.{table} from @GRIDMISS.RAW.UP/{file.name} "
                    "match_by_column_name = case_insensitive")  # fmt: skip


def norm(v: Any) -> Any:
    if v is None or isinstance(v, str | bool):
        return v
    try:
        return float(v)
    except (TypeError, ValueError):
        return str(v)


def fetch(con: Any, table: str, columns: list[str], keys: int) -> dict[tuple, tuple]:
    rows = con.execute(f"select {', '.join(columns)} from {table}").fetchall()
    return {tuple(map(str, r[:keys])): tuple(map(norm, r[keys:])) for r in rows}


def same(a: Any, b: Any) -> bool:
    if isinstance(a, float) and isinstance(b, float):
        # Six decimals, or six significant digits beyond a million, where doubles run out.
        return math.isclose(a, b, abs_tol=5e-7, rel_tol=1e-12)
    return a == b


def compare(duck: Any, snow: Any) -> list[dict[str, Any]]:
    out = []
    for table, keys in MARTS.items():
        columns = [r[0] for r in duck.execute(f"describe {table}").fetchall()]
        a, b = (fetch(c, table, columns, keys) for c in (duck, snow))
        worst, different = 0.0, 0
        for key in a.keys() & b.keys():
            for x, y in zip(a[key], b[key], strict=True):
                different += not same(x, y)
                if isinstance(x, float) and isinstance(y, float):
                    worst = max(worst, abs(x - y))
        out.append(
            {
                "table": table,
                "rows_duckdb": len(a),
                "rows_snowflake": len(b),
                "keys_missing": len(a.keys() ^ b.keys()),
                "values_compared": len(a.keys() & b.keys()) * (len(columns) - keys),
                "values_different": different,
                "largest_difference": worst,
            }
        )
    return out


def main() -> None:
    missing = [n for n in NEEDED if not os.environ.get(n)]
    if missing:
        sys.exit(f"parity: not run, set {', '.join(missing)} first")
    import snowflake.connector

    os.environ["WAREHOUSE"] = "duckdb"
    dbt("build", "--full-refresh")
    duck = duckdb.connect(str(config.duckdb_path()), read_only=True)
    snow = snowflake.connector.connect(
        account=os.environ["SNOWFLAKE_ACCOUNT"],
        user=os.environ["SNOWFLAKE_USER"],
        private_key_file=os.environ["SNOWFLAKE_PRIVATE_KEY_PATH"],
    )
    cur = snow.cursor()
    with tempfile.TemporaryDirectory() as tmp:
        upload(cur, duck, Path(tmp))
    os.environ["WAREHOUSE"] = "snowflake"
    dbt("build", "--full-refresh")
    cur.execute("use database GRIDMISS")
    result = compare(duck, cur)
    (config.ROOT / "docs" / "results" / "parity.json").write_text(
        json.dumps(result, indent=1) + "\n"
    )
    print(json.dumps(result, indent=1))
    if any(r["keys_missing"] or r["values_different"] for r in result):
        sys.exit("parity: the marts differ")


if __name__ == "__main__":
    main()

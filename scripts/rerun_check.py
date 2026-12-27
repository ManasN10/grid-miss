"""Rerun one date and show that no row count or column total changes.

Usage: rerun_check.py DATE [DATE ...]. Values EIA revised since the last pull
are loaded first, so the comparison sees only the effect of the rerun itself.
"""

import json
import sys

import duckdb

from gridmiss import config
from gridmiss.__main__ import main

TABLES = [
    "raw.raw_eia",
    "core.fct_forecast_hour",
    "core.dim_operator",
    "marts.operator_scorecard",
    "marts.error_by_weather_band",
    "marts.reconciliation",
]


def totals() -> dict[str, dict[str, float]]:
    out = {}
    with duckdb.connect(str(config.duckdb_path()), read_only=True) as con:
        for table in TABLES:
            cols = con.execute(f"describe {table}").fetchall()
            sums = [
                f'round(sum("{c[0]}"::decimal(38, 6)), 4)::varchar as "{c[0]}"'
                for c in cols
                if c[1] in ("DOUBLE", "BIGINT", "INTEGER", "HUGEINT")
            ]
            q = f"select count(*)::varchar as row_count, {', '.join(sums)} from {table}"
            cur = con.execute(q)
            names = [d[0] for d in cur.description]
            out[table] = dict(zip(names, cur.fetchall()[0], strict=True))
    return out


def run(date: str) -> None:
    span = ["--start", date, "--end", date]
    main(["extract", *span])
    main(["load", *span])
    main(["dbt", "run", "-q"])


failed = False
results = []
for date in sys.argv[1:]:
    run(date)
    before = totals()
    run(date)
    after = totals()
    diff = {
        f"{t}.{c}": [v, after[t][c]] for t, cs in before.items() for c, v in cs.items()
        if after[t][c] != v
    }  # fmt: skip
    n = sum(len(c) for c in before.values())
    results.append({"date": date, "totals_compared": n, "changed": diff})
    print(json.dumps(results[-1]))
    failed |= bool(diff)
folder = config.ROOT / "docs" / "results"
folder.mkdir(parents=True, exist_ok=True)
(folder / "rerun.json").write_text(json.dumps(results, indent=1) + "\n")
sys.exit(failed)

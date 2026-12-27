import os

import duckdb
import pytest

from scripts import parity


def mart(shift=0.0):
    con = duckdb.connect()
    con.execute("create schema marts")
    con.execute(f"""create table marts.operator_scorecard as
        select 'AAA' as operator_id, 'last_12_months' as score_window, 0.5 + {shift} as skill""")
    con.execute("create table marts.error_by_weather_band as select 'AAA' a, '1' b, 2.0 c")
    con.execute("create table marts.reconciliation as select date '2026-01-01' a, 'NW' b, null c")
    return con


@pytest.mark.parametrize("shift, different", [(0, 0), (1e-9, 0), (2e-6, 1)])
def test_differences_at_six_decimals_are_found(shift, different):
    out = parity.compare(mart(), mart(shift))
    assert [r["values_different"] for r in out] == [different, 0, 0]
    assert all(r["keys_missing"] == 0 for r in out)


@pytest.mark.skipif(not os.environ.get("SNOWFLAKE_ACCOUNT"), reason="needs a Snowflake account")
def test_live_parity():
    parity.main()

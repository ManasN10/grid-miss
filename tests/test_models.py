"""Rules of the core model, checked by running dbt on small made-up histories."""

import datetime as dt

import duckdb
import pytest

from gridmiss import load
from gridmiss.__main__ import dbt

T0 = dt.datetime(2026, 2, 23, 1)


def hours(op, demand, forecast=None):
    """Rows for raw_eia: demand[i] at T0 + i hours, None for a missing hour."""
    forecast = forecast or [100.5] * len(demand)
    for i, (d, f) in enumerate(zip(demand, forecast, strict=True)):
        t = T0 + dt.timedelta(hours=i)
        if d is not None:
            yield (op, t, "D", d)
        if f is not None:
            yield (op, t, "DF", f)


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    home = tmp_path_factory.mktemp("models")
    mp = pytest.MonkeyPatch()
    mp.setenv("GRIDMISS_DATA", str(home))
    mp.setenv("DUCKDB_PATH", str(home / "m.duckdb"))
    n = 24 * 15
    wave = [100 + (i % 2) for i in range(n)]  # changes by 1 MW every hour
    flags = list(wave)
    flags[200] = 0
    flags[210] = 150
    flags[220:223] = [None] * 3
    flags[230:234] = [None] * 4
    flags[250:254] = [900, 901, 900, 901]
    copied = [100.5] * n
    copied[270:300] = wave[270:300]
    grown = [d + 3 if i >= 168 else d for i, d in enumerate(wave)]
    rows = [
        *hours("SCL", grown, [d + 1 for d in grown]),
        *hours("GCPD", flags, copied),
        *hours("US48", [500] * n),
    ]
    with load.connect() as c:
        load.load_draws(c)
        c.executemany(
            "insert into raw.raw_eia values (?, ?, ?, ?, 'test', '2026-04-01')",
            [(r, t, k, v) for r, t, k, v in rows],
        )
    dbt("build", "-q", "--exclude", "test_type:data", "--vars", '{"window_days": 7}')
    out = duckdb.connect(str(home / "m.duckdb"), read_only=True)
    yield out
    out.close()
    mp.undo()


def reason(con, i, op="GCPD"):
    row = con.execute(
        "select flag_reason from core.fct_forecast_hour where operator_id = ? and hour_utc = ?",
        [op, T0 + dt.timedelta(hours=i)],
    ).fetchall()
    return row[0][0]


@pytest.mark.parametrize(
    "i, expected",
    [
        (100, None),
        (200, "demand_not_positive"),
        (210, "demand_jump"),
        (221, None),  # a 3-hour hole is not flagged
        (230, "gap_over_3h"),
        (233, "gap_over_3h"),
        (251, "demand_implausible"),  # the middle of a long spike
        (285, "forecast_equals_demand_24h"),
    ],
)
def test_flags(con, i, expected):
    assert reason(con, i) == expected


def test_naive_is_the_same_hour_last_week(con):
    rows = con.execute(
        "select hour_utc, naive_mw from core.fct_forecast_hour where operator_id = 'SCL'"
    ).fetchall()
    naive = dict(rows)
    assert naive[T0 + dt.timedelta(hours=167)] is None
    # 168 is even, so the wave repeats exactly.
    assert naive[T0 + dt.timedelta(hours=168)] == 100
    assert naive[T0 + dt.timedelta(hours=169)] == 101


def test_flagged_demand_is_never_a_baseline(con):
    row = con.execute(
        "select count(*) from core.fct_forecast_hour f join core.fct_forecast_hour b "
        "on b.operator_id = f.operator_id and b.hour_utc = f.hour_utc - interval 7 day "
        "where f.naive_mw is not null and b.flag_reason like 'demand%'"
    ).fetchall()
    assert row == [(0,)]


def test_local_hours_follow_daylight_saving(con):
    """Clocks in Seattle jump from 2 to 3 a.m. on 8 March 2026: that week skips one hour."""
    rows = con.execute(
        "select hour_utc, hour_of_week_local from core.fct_forecast_hour "
        "where operator_id = 'SCL' and date_local = '2026-03-08' order by 1"
    ).fetchall()
    assert [h for _, h in rows] == [0, 1, *range(3, 24)]
    assert rows[2][0] == dt.datetime(2026, 3, 8, 11)  # 3 to 4 a.m. PDT ends at 11:00 UTC


def test_autumn_day_has_25_hours():
    q = """select count(*), count(distinct extract(hour from l)) from (
        select timezone('America/New_York', timezone('UTC', h)) as l
        from generate_series(timestamp '2026-11-01 00:00', timestamp '2026-11-02 12:00',
             interval 1 hour) t(h)) where cast(l as date) = '2026-11-01'"""
    assert duckdb.connect().execute(q).fetchall() == [(25, 24)]


def test_skill_on_a_hand_worked_example(con):
    """15 days leave 192 scored hours. The forecast misses by 1 MW in all of them.
    Last week's demand misses by 3 MW in 168 and by 0 in 24, so 2.625 MW on average.
    Skill is 1 - 1 / 2.625."""
    rows = con.execute(
        "select n_hours, mae_mw, round(skill_vs_naive, 6) from marts.operator_scorecard "
        "where operator_id = 'SCL' and score_window = 'since_2019'"
    ).fetchall()
    assert rows == [(192, 1.0, 0.619048)]

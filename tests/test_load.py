import datetime as dt

from gridmiss import eia, load

DAY = dt.date(2026, 1, 1)


def put(value):
    eia.write_raw([("AAA", "D", "2026-01-01T05", value), ("AAA", "DF", "2026-01-01T05", 9.0)])


def test_loads_are_append_only_and_repeatable(home):
    with load.connect() as con:
        put(10.0)
        assert load.load_eia(con, DAY, DAY) == 2
        assert load.load_eia(con, DAY, DAY) == 0
        put(12.0)
        assert load.load_eia(con, DAY, DAY) == 1
        put(10.0)  # EIA changes its mind back: the latest version must win again
        assert load.load_eia(con, DAY, DAY) == 1
        rows = con.execute(
            "select value_mw from raw.raw_eia where type = 'D' order by loaded_at"
        ).fetchall()
        assert rows == [(10.0,), (12.0,), (10.0,)]


def test_bootstrap_draws_never_change(home):
    with load.connect() as con:
        load.load_draws(con)
        first = con.execute("select sum(u), count(*) from raw.bootstrap_draws").fetchall()
        load.load_draws(con)
        assert con.execute("select sum(u), count(*) from raw.bootstrap_draws").fetchall() == first
        assert first[0][1] == load.DRAWS * load.SLOTS


def test_months():
    assert load.months(dt.date(2025, 11, 30), dt.date(2026, 2, 1)) == [
        "2025-11", "2025-12", "2026-01", "2026-02",
    ]  # fmt: skip

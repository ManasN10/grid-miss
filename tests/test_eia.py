import datetime as dt
import json
import os

import httpx
import pytest

from gridmiss import eia, net, sample

START, END = sample.START, sample.END


def test_pages_until_total():
    calls = []

    def spy(request):
        calls.append(int(request.url.params["offset"]))
        return sample.respond(request)

    client = httpx.Client(transport=httpx.MockTransport(spy))
    rows = list(eia.api_rows(client, START, END))
    assert calls == [0, 1500, 3000]
    assert len(rows) == 3023 == len({r[:3] for r in rows})


def test_short_answer_is_an_error():
    def lying(request):
        return httpx.Response(200, json={"response": {"total": "10", "data": []}})

    with pytest.raises(RuntimeError, match="0 of 10"):
        list(eia.api_rows(httpx.Client(transport=httpx.MockTransport(lying)), START, END))


def test_retry_then_success_and_give_up(monkeypatch):
    waits = []
    answers = iter([429, 503, 200])

    def call():
        r = httpx.Response(next(answers), request=httpx.Request("GET", "https://x.test"))
        r.raise_for_status()
        return "ok"

    assert net.with_retry(call, "x", sleep=waits.append) == "ok"
    assert len(waits) == 2

    def always():
        httpx.Response(500, request=httpx.Request("GET", "https://x.test")).raise_for_status()

    with pytest.raises(net.FetchError, match="after 5 tries"):
        net.with_retry(always, "x", sleep=waits.append)


def test_client_error_is_not_retried():
    waits = []

    def denied():
        httpx.Response(403, request=httpx.Request("GET", "https://x.test?k=1")).raise_for_status()

    with pytest.raises(net.FetchError, match="after 1 tries"):
        net.with_retry(denied, "x", sleep=waits.append)
    assert waits == []


@pytest.mark.parametrize("text", ["2026-03-08T09", "20260308T09"])
def test_periods_are_utc_hours(text):
    assert eia.parse_period(text) == dt.datetime(2026, 3, 8, 9)


def test_a_changed_day_keeps_its_old_file(home):
    day = [("AAA", "D", "2026-01-01T05", 10.0)]
    assert eia.write_raw(day) == 1
    path = eia.raw_path("AAA", dt.date(2026, 1, 1))
    first = path.read_text()
    eia.write_raw(day)
    assert len(list(path.parent.iterdir())) == 1
    eia.write_raw([("AAA", "D", "2026-01-01T05", 11.0)])
    old = [p for p in path.parent.iterdir() if p.suffix == ".old"]
    assert [p.read_text() for p in old] == [first]
    assert json.loads(path.read_text())["rows"][0]["value"] == 11.0


def test_bulk_series_reads_only_demand_and_forecast():
    line = '{"series_id":"EBA.%s","data":[["20260101T00","5.5"]]}'
    names = ["AAA-ALL.D.H", "AAA-ALL.DF.H", "AAA-ALL.D.HL", "AAA-BBB.ID.H", "AAA-ALL.NG.H"]
    got = list(eia.bulk_series([(line % n).encode() for n in names]))
    assert [(r, t) for r, t, _ in got] == [("AAA", "D"), ("AAA", "DF")]


def test_both_sources_round_alike():
    assert [eia.whole_mw(v) for v in (1337.5, 2.4, -0.2, None)] == [1338, 2, 0, None]


@pytest.mark.skipif(
    not (os.environ.get("EIA_API_KEY") or os.environ.get("EIA_LIVE")),
    reason="needs EIA_API_KEY",
)
def test_live_page_matches_the_recorded_shape():
    params = eia.api_params(START, START, 0)
    key = os.environ.get("EIA_API_KEY")
    headers = {"X-Api-Key": key} if key else {}
    live = httpx.get(eia.API_URL, params=params, headers=headers, timeout=60).json()["response"]
    saved = json.loads((sample.FIXTURES / "eia_page_0.json").read_text())["response"]
    assert live["data"][0].keys() == saved["data"][0].keys()
    assert live["frequency"] == saved["frequency"]

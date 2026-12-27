"""extract >> load >> dbt build >> publish.

The daily run pulls the last 10 days again to catch EIA's corrections. A manual
run with {"start": "2019-01"} is the backfill: one mapped task per month, three
at a time. Loads run one at a time because DuckDB allows a single writer.
"""

import datetime as dt

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag, get_current_context, task

RUN = "/opt/gridmiss/bin/python -m gridmiss"
RETRY = {"retries": 3, "retry_delay": dt.timedelta(minutes=1), "retry_exponential_backoff": True}


@dag(
    schedule="0 14 * * *",
    start_date=dt.datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    params={"start": ""},
    default_args=RETRY,
    tags=["grid-miss"],
)
def eia_daily():
    @task
    def spans() -> list[dict[str, str]]:
        """Months to pull for a backfill, or one trailing span for a daily run."""
        today = dt.datetime.now(dt.UTC).date()
        start = get_current_context()["params"]["start"]
        if not start:
            return [{"SPAN": f"--start {today - dt.timedelta(days=10)}"}]
        d, out = dt.date.fromisoformat(f"{start[:7]}-01"), []
        while d <= today:
            out.append({"SPAN": f"--month {d:%Y-%m}"})
            d = (d + dt.timedelta(days=32)).replace(day=1)
        return out

    @task
    def first_year(items: list[dict[str, str]]) -> int:
        return int(items[0]["SPAN"].split()[1][:4])

    todo = spans()
    year = first_year(todo)
    extract = BashOperator.partial(
        task_id="extract",
        bash_command=f"{RUN} extract $SPAN",
        append_env=True,
        max_active_tis_per_dagrun=3,
    ).expand(env=todo)
    load = BashOperator.partial(
        task_id="load",
        bash_command=f"{RUN} load $SPAN",
        append_env=True,
        max_active_tis_per_dagrun=1,
    ).expand(env=todo)
    weather = BashOperator(
        task_id="extract_weather", bash_command=f"{RUN} extract-weather --first-year {year}"
    )
    load_weather = BashOperator(
        task_id="load_weather", bash_command=f"{RUN} load-weather --first-year {year}"
    )
    build = BashOperator(task_id="dbt_build", bash_command=f"{RUN} dbt build")
    publish = BashOperator(task_id="publish", bash_command=f"{RUN} publish")

    extract >> load >> load_weather
    # The year reaches these commands as text, which Airflow does not count as a dependency.
    year >> [weather, load_weather]
    weather >> load_weather >> build >> publish


eia_daily()

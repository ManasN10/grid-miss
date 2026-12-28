# Incidents

Real failures, and the test that now catches each one.

1. **A Florida airport at 360 degrees Celsius.** NOAA files marked 191, 267, 310 and 360 C readings
   at Lakeland as having passed quality checks. A range test on the finished table failed for seven
   hours and pointed straight at them. Readings outside the Lower 48 records are now dropped.
   Caught by: the `temp_f` range test in `dbt/models/core/core.yml`.
2. **Four hours of 330,000 MW in Orlando.** The jump rule flagged the first and last hour of the
   spike and scored the ones in the middle, because nothing jumped there. Caught by:
   `test_flags` (the `demand_implausible` case).
3. **The bulk file and the API disagree.** Same series, but the API rounds to whole megawatts, and
   the bulk file leaves out one operator, Southwest Power Pool West. Switching sources would have
   logged 6,912 false revisions in one month. Caught by: `test_both_sources_round_alike`.
4. **"--first-year None".** The Airflow task read the start year before the task that works it out
   had run. Passing a value inside a text command does not create a dependency. Fixed by naming the
   dependency in `dags/eia_daily.py`, and proven by the backfill run in `docs/RESULTS.md`.
5. **A missing temperature counted as 65F.** DuckDB's `greatest(0, null)` is 0, so hours with no
   weather got zero heating and cooling degrees. Snowflake returns null for the same line. No result
   was affected, because the model already skipped those hours. Caught by:
   `degrees_need_a_temperature`.
6. **An hour at exactly 95F landed in two bands.** The first Snowflake run matched DuckDB except for
   11 of 810 values in the weather table. An operator's temperature is a weighted sum over stations,
   and its last digit depends on the order they are added in, so a few hours sat on either side of a
   band's limit. The temperature is now rounded to 6 decimals before it is used. Caught by:
   `temperature_on_a_limit_stays_there`, and by `make parity`.

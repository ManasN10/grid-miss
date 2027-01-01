# Plan and progress

To resume: continue at the first unchecked item. `HUMAN_TODO.md` (local only) lists what waits on the
owner. All times are UTC on 2026-12-27.

- [x] **M0 Source check** (17:05 to 17:12). Go: see the gate count in `docs/RESULTS.md`
- [x] **M1 Raw layer** (17:12 to 17:18). One month loaded twice adds 0 rows the second time
- [x] **M2 Core model** (17:15 to 17:21). All dbt tests pass on the full history
- [x] **M3 Leaderboard** (17:20 to 17:28)
- [ ] **M4 Automation** (17:27 to 18:03, mostly waiting for the backfill)
  - [x] DAG, Docker setup, CI, daily GitHub Action
  - [x] Cold backfill from January 2019 through Airflow (17:36 to 17:59)
  - [x] Rerun check on 5 random dates: `make rerun-check DATE="..."`
  - [x] First green run of the daily Action
  - [ ] 14 days in a row on the public page (first public day: 2026-12-29). Check with
        `uv run python -m scripts.refresh_streak`
- [x] **M5 Weather finding** (17:20 to 17:27), repeated on the backfilled data at 18:03
- [x] **M6 Snowflake** (2026-12-28, 01:56 to 02:01, after waiting for the trial account). First run found a rounding fault, second passed
- [x] **M7 Publish**
  - [x] README and results filled in: `uv run python scripts/check_readme.py --write`
  - [x] `make release-check`
  - [x] Owner reviewed the work and confirmed the AI assistance note (2026-12-28). Tagged `v1.0.0`
  - [x] Owner made the repo public, published `v1.0.0` and turned on Pages (2026-12-28)

Estimated building time was 45 to 60 minutes, plus a 1 to 2 hour backfill.

# Plan and progress

To resume: continue at the first unchecked item. `HUMAN_TODO.md` (local only) lists what waits on the
owner. All times are UTC on 2026-12-27.

- [x] **M0 Source check** (17:05 to 17:12). Go: see the gate count in `docs/RESULTS.md`
- [x] **M1 Raw layer** (17:12 to 17:18). One month loaded twice adds 0 rows the second time
- [x] **M2 Core model** (17:15 to 17:21). All dbt tests pass on the full history
- [x] **M3 Leaderboard** (17:20 to 17:28)
- [ ] **M4 Automation** (17:27 to )
  - [x] DAG, Docker setup, CI, daily GitHub Action
  - [ ] Cold backfill from January 2019 through Airflow (started 17:36). To resume: `make backfill START=2019-01`
        in an empty `data/` folder. Watch it at localhost:20180
  - [ ] Rerun check on 5 random dates: `make rerun-check DATE="..."`
  - [ ] First green run of the daily Action
  - [ ] 14 days in a row on the public page (starts when the repo is public)
- [x] **M5 Weather finding** (17:20 to 17:27). Rerun after the backfill: `make weather`
- [ ] **M6 Snowflake**. Script and offline test done. Needs the owner's trial account, then `make parity`
- [ ] **M7 Publish**
  - [ ] README and results filled in: `uv run python scripts/check_readme.py --write`
  - [ ] `make release-check`
  - [ ] Owner confirms the AI assistance note, then tag `v1.0.0`
  - [ ] Owner makes the repo public and turns on Pages

Estimated building time was 45 to 60 minutes, plus a 1 to 2 hour backfill.

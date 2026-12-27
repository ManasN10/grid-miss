"""Write docs/results/backfill.json from Airflow's own log of the latest manual run."""

import json
import subprocess

from gridmiss import config

QUERY = """
with r as (select * from dag_run where dag_id = 'eia_daily' and run_type = 'manual'
           order by id desc limit 1)
select json_build_object(
    'run_id', r.run_id, 'state', r.state, 'conf', r.conf,
    'started', to_char(r.start_date at time zone 'UTC', 'YYYY-MM-DD HH24:MI "UTC"'),
    'minutes', round(extract(epoch from r.end_date - r.start_date) / 60, 1),
    'months', count(*) filter (where t.task_id = 'extract'),
    'tasks', count(*),
    'failed', count(*) filter (where t.state <> 'success'),
    'retried', count(*) filter (where t.try_number > 1))
from r join task_instance t on t.run_id = r.run_id and t.dag_id = r.dag_id
group by r.run_id, r.state, r.conf, r.start_date, r.end_date
"""

out = subprocess.run(
    ["docker", "exec", "grid-miss-postgres-1", "psql", "-U", "airflow", "-qtAc", QUERY],
    capture_output=True, text=True, check=True,
)  # fmt: skip
body = json.loads(out.stdout)
folder = config.ROOT / "docs" / "results"
folder.mkdir(parents=True, exist_ok=True)
(folder / "backfill.json").write_text(json.dumps(body, indent=1) + "\n")
print(json.dumps(body, indent=1))
